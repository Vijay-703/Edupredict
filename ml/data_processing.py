"""Load, validate and clean the UCI Student Performance files."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
FILES = {"maths": "student-mat.csv", "portuguese": "student-por.csv"}
COLUMNS = ("school sex age address famsize Pstatus Medu Fedu Mjob Fjob reason guardian "
           "traveltime studytime failures schoolsup famsup paid activities nursery higher "
           "internet romantic famrel freetime goout Dalc Walc health absences G1 G2 G3").split()
RANGES = {"age": (15, 22), "Medu": (0, 4), "Fedu": (0, 4), "studytime": (1, 4),
          "failures": (0, 4), "absences": (0, 93), "G1": (0, 20), "G2": (0, 20), "G3": (0, 20)}
MATCH_KEYS = ("school sex age address famsize Pstatus Medu Fedu Mjob Fjob "
              "reason nursery internet").split()


def validate(df):
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if df[COLUMNS].isnull().any().any():
        raise ValueError("Missing values found")
    for col, (low, high) in RANGES.items():
        if not df[col].between(low, high).all():
            raise ValueError(f"{col} has values outside {low}-{high}")


def clean(df, subject):
    df = df.copy()
    df.columns = df.columns.str.strip()
    validate(df)
    for col in df.select_dtypes(exclude="number"):
        df[col] = df[col].str.strip()
    df = df.drop_duplicates().reset_index(drop=True)
    df["subject"] = subject
    df["at_risk"] = (df["G3"] < 10).astype(int)   # 1 = At Risk
    df["g3_zero"] = (df["G3"] == 0).astype(int)   # flagged, not removed
    return df


def load(subject):
    return clean(pd.read_csv(RAW / FILES[subject], sep=";"), subject)


def summarise(df):
    zero = df[df.g3_zero == 1]
    return {"records": len(df), "at_risk": int(df.at_risk.sum()),
            "at_risk_percent": round(float(df.at_risk.mean()) * 100, 1),
            "average_G3": round(float(df.G3.mean()), 2),
            "G3_zero": len(zero), "G3_zero_with_0_absences": int((zero.absences == 0).sum())}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {name: load(name) for name in FILES}
    for name, df in data.items():
        df.to_csv(OUT / f"{name}_clean.csv", index=False)
        df.describe().round(2).to_csv(OUT / f"{name}_statistics.csv")
    summary = {name: summarise(df) for name, df in data.items()}
    pairs = data["maths"].merge(data["portuguese"], on=MATCH_KEYS)
    summary["likely_shared_student_matches"] = len(pairs)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
