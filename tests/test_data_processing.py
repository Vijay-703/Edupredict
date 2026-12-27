import pytest

from ml.data_processing import load


@pytest.mark.parametrize("subject,rows", [("maths", 395), ("portuguese", 649)])
def test_load(subject, rows):
    df = load(subject)
    assert len(df) == rows
    assert (df.at_risk == (df.G3 < 10)).all()
    assert set(df.subject) == {subject}


def test_bad_grade_rejected():
    from ml.data_processing import validate
    df = load("maths")
    df.loc[0, "G1"] = 25
    with pytest.raises(ValueError):
        validate(df)
