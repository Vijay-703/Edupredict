from contextlib import asynccontextmanager

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Prediction, Student
from app.schemas import StudentIn, StudentOut
from ml.data_processing import ROOT
from ml.train import NUMERIC, TEXT


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="EduPredict API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/students", response_model=StudentOut, status_code=201)
def add_student(data: StudentIn, db: Session = Depends(get_db)):
    student = Student(**data.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


@app.get("/students", response_model=list[StudentOut])
def list_students(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.scalars(select(Student).order_by(Student.id).offset(skip).limit(min(limit, 100))).all()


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


@app.post("/students/{student_id}/predict")
def predict(student_id: int, db: Session = Depends(get_db)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(404, "Student not found")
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


@app.get("/predictions")
def history(db: Session = Depends(get_db)):
    items = db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(100)).all()
    return [{c.name: getattr(p, c.name) for c in Prediction.__table__.columns} for p in items]


@app.get("/model-metrics")
def model_metrics():
    path = ROOT / "reports" / "model_metrics.csv"
    if not path.exists():
        raise HTTPException(503, "Metrics not found. Run: python -m ml.train")
    return pd.read_csv(path).to_dict(orient="records")
