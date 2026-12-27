from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):  # used by authentication in Phase 4
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    hashed_password: Mapped[str]
    role: Mapped[str] = mapped_column(default="teacher")
    created_at: Mapped[datetime] = mapped_column(default=now)


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (CheckConstraint("subject IN ('maths','portuguese')"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    student_reference: Mapped[str]
    subject: Mapped[str]
    school: Mapped[str]
    age: Mapped[int]
    studytime: Mapped[int]
    failures: Mapped[int]
    absences: Mapped[int]
    Medu: Mapped[int]
    Fedu: Mapped[int]
    schoolsup: Mapped[str]
    famsup: Mapped[str]
    internet: Mapped[str]
    higher: Mapped[str]
    G1: Mapped[int | None]
    G2: Mapped[int | None]


class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    predicted_class: Mapped[str]
    risk_probability: Mapped[float]
    model_name: Mapped[str]
    prediction_date: Mapped[datetime] = mapped_column(default=now)
