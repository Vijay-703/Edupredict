from contextlib import asynccontextmanager

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (admin_only, create_token, current_user, hash_password,
                      verify_password)
from app.database import Base, engine, get_db
from app.models import Prediction, Student, User
from app.schemas import StudentIn, StudentOut, UserIn
from ml.data_processing import FILES, ROOT, load, summarise
from ml.train import NUMERIC, TEXT


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="EduPredict API", lifespan=lifespan)
LOGGED_IN = [Depends(current_user)]


def public(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


@app.post("/auth/register", status_code=201)
def register(data: UserIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(name=data.name, email=email, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    return public(user)


@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.strip().lower()))
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": create_token(user), "token_type": "bearer"}


@app.get("/auth/me")
def me(user: User = Depends(current_user)):
    return public(user)


def find_student(student_id, db):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(404, "Student not found")
    return student


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/students", response_model=StudentOut, status_code=201, dependencies=LOGGED_IN)
def add_student(data: StudentIn, db: Session = Depends(get_db)):
    student = Student(**data.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@app.get("/students", response_model=list[StudentOut], dependencies=LOGGED_IN)
def list_students(search: str = "", subject: str | None = None, skip: int = 0,
                  limit: int = 50, db: Session = Depends(get_db)):
    query = select(Student).order_by(Student.id)
    if search:
        query = query.where(Student.student_reference.contains(search, autoescape=True))
    if subject:
        query = query.where(Student.subject == subject)
    return db.scalars(query.offset(max(skip, 0)).limit(max(1, min(limit, 100)))).all()


@app.get("/students/{student_id}", response_model=StudentOut, dependencies=LOGGED_IN)
def get_student(student_id: int, db: Session = Depends(get_db)):
    return find_student(student_id, db)


@app.put("/students/{student_id}", response_model=StudentOut, dependencies=LOGGED_IN)
def edit_student(student_id: int, data: StudentIn, db: Session = Depends(get_db)):
    student = find_student(student_id, db)
    for key, value in data.model_dump().items():
        setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return student


@app.delete("/students/{student_id}", status_code=204, dependencies=[Depends(admin_only)])
def delete_student(student_id: int, db: Session = Depends(get_db)):
    db.delete(find_student(student_id, db))  # predictions are deleted by the database
    db.commit()


def support_actions(s):
    """Simple rules for follow-up. These do not explain the model's decision."""
    actions = []
    if s.failures > 0:
        actions.append("Review topics from previously failed classes")
    if s.absences > 10:
        actions.append("Discuss attendance with the student")
    if s.studytime == 1:
        actions.append("Help the student plan regular study time")
    if s.G2 is not None and s.G2 < 10:
        actions.append("Offer tutoring before the final assessment")
    return actions or ["Continue regular monitoring"]


@app.post("/students/{student_id}/predict", dependencies=LOGGED_IN)
def predict(student_id: int, db: Session = Depends(get_db)):
    student = find_student(student_id, db)
    scenario = "with_grades" if student.G2 is not None else "without_grades"
    name = f"{student.subject}_{scenario}"
    path = ROOT / "models" / f"{name}.joblib"
    if not path.exists():
        raise HTTPException(503, "Model not found. Run: python -m ml.train")
    columns = NUMERIC + (["G1", "G2"] if scenario == "with_grades" else []) + TEXT
    row = pd.DataFrame([{c: getattr(student, c) for c in columns}])
    model = joblib.load(path)  # only load model files you trained yourself
    risk = float(model.predict_proba(row)[0, 1])
    label = "At Risk" if risk >= 0.5 else "Pass"
    db.add(Prediction(student_id=student.id, predicted_class=label,
                      risk_probability=risk, model_name=name))
    db.commit()
    return {"predicted_class": label, "risk_score": round(risk, 3), "model_used": name,
            "suggested_actions": support_actions(student),
            "note": "An estimate, not a guaranteed outcome."}


@app.get("/predictions", dependencies=LOGGED_IN)
def history(db: Session = Depends(get_db)):
    items = db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(100)).all()
    return [{c.name: getattr(p, c.name) for c in Prediction.__table__.columns} for p in items]


@app.get("/model-metrics", dependencies=LOGGED_IN)
def model_metrics():
    path = ROOT / "reports" / "model_metrics.csv"
    if not path.exists():
        raise HTTPException(503, "Metrics not found. Run: python -m ml.train")
    return pd.read_csv(path).to_dict(orient="records")


@app.get("/analytics", dependencies=LOGGED_IN)
def analytics(subject: str = "maths"):
    if subject not in FILES:
        raise HTTPException(422, "Unknown subject")
    df = load(subject)
    grades = df.G3.value_counts().reindex(range(21), fill_value=0)
    study = df.groupby("studytime").G3.mean().round(2)
    return {**summarise(df),
            "grades": [{"grade": int(g), "count": int(n)} for g, n in grades.items()],
            "studytime": [{"studytime": int(s), "average": float(a)} for s, a in study.items()]}


@app.get("/students/{student_id}/predictions", dependencies=LOGGED_IN)
def student_history(student_id: int, db: Session = Depends(get_db)):
    find_student(student_id, db)
    query = select(Prediction).where(Prediction.student_id == student_id).order_by(Prediction.id.desc())
    return [{c.name: getattr(p, c.name) for c in Prediction.__table__.columns} for p in db.scalars(query)]


@app.get("/watchlist", dependencies=LOGGED_IN)
def watchlist(db: Session = Depends(get_db)):
    """Students whose latest prediction is At Risk, highest score first."""
    latest = {}
    query = select(Prediction, Student).join(Student, Student.id == Prediction.student_id)
    for p, s in db.execute(query.order_by(Prediction.id)):
        latest[s.id] = {"id": s.id, "student_reference": s.student_reference, "subject": s.subject,
                        "predicted_class": p.predicted_class, "risk_score": round(p.risk_probability, 3)}
    risky = [r for r in latest.values() if r["predicted_class"] == "At Risk"]
    return sorted(risky, key=lambda r: -r["risk_score"])
