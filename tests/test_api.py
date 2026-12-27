import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient

from app.main import app

STUDENT = dict(student_reference="S1", subject="maths", school="GP", age=17, studytime=1,
               failures=1, absences=12, Medu=2, Fedu=2, schoolsup="no", famsup="yes",
               internet="yes", higher="yes")


def test_add_and_predict():
    with TestClient(app) as client:
        student = client.post("/students", json=STUDENT).json()
        result = client.post(f"/students/{student['id']}/predict").json()
        assert result["model_used"] == "maths_without_grades"
        assert 0 <= result["risk_score"] <= 1
        assert len(client.get("/predictions").json()) == 1


def test_one_grade_rejected():
    with TestClient(app) as client:
        assert client.post("/students", json={**STUDENT, "G1": 10}).status_code == 422
