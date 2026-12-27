from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

YesNo = Literal["yes", "no"]


class StudentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_reference: str = Field(min_length=1, max_length=50)
    subject: Literal["maths", "portuguese"]
    school: Literal["GP", "MS"]
    age: int = Field(ge=15, le=22)
    studytime: int = Field(ge=1, le=4)
    failures: int = Field(ge=0, le=4)
    absences: int = Field(ge=0, le=93)
    Medu: int = Field(ge=0, le=4)
    Fedu: int = Field(ge=0, le=4)
    schoolsup: YesNo
    famsup: YesNo
    internet: YesNo
    higher: YesNo
    G1: int | None = Field(default=None, ge=0, le=20)
    G2: int | None = Field(default=None, ge=0, le=20)

    @model_validator(mode="after")
    def both_grades_or_neither(self):
        if (self.G1 is None) != (self.G2 is None):
            raise ValueError("Enter both G1 and G2, or neither")
        return self


class StudentOut(StudentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)  # no "role" field
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
