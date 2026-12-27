import os
import tempfile
import uuid

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models import User

STUDENT = dict(student_reference="S1", subject="maths", school="GP", age=17, studytime=1,
               failures=1, absences=12, Medu=2, Fedu=2, schoolsup="no", famsup="yes",
               internet="yes", higher="yes")


def login(client):
    user = dict(name="T", email=f"{uuid.uuid4().hex}@test.com", password="test-pass-123")
    assert client.post("/auth/register", json=user).status_code == 201
    token = client.post("/auth/login", data={"username": user["email"],
                                             "password": user["password"]}).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return user["email"]


def test_login_required():
    with TestClient(app) as client:
        assert client.get("/students").status_code == 401


def test_cannot_register_as_admin():
    with TestClient(app) as client:
        body = dict(name="X", email="x@test.com", password="test-pass-123", role="admin")
        assert client.post("/auth/register", json=body).status_code == 422


def test_predict_edit_and_delete():
    with TestClient(app) as client:
        email = login(client)
        url = f"/students/{client.post('/students', json=STUDENT).json()['id']}"
        result = client.post(f"{url}/predict").json()
        assert result["model_used"] == "maths_without_grades"
        assert client.put(url, json={**STUDENT, "age": 18}).json()["age"] == 18
        assert client.delete(url).status_code == 403
        with SessionLocal() as db:
            db.query(User).filter(User.email == email).update({"role": "admin"})
            db.commit()
        assert client.delete(url).status_code == 204
        assert client.get("/predictions").json() == []


def test_one_grade_rejected():
    with TestClient(app) as client:
        login(client)
        assert client.post("/students", json={**STUDENT, "G1": 10}).status_code == 422
