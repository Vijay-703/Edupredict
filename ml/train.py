"""Train and compare models for each subject, with and without G1/G2."""
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, fbeta_score,
                             make_scorer, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.class_weight import compute_sample_weight

from ml.data_processing import FILES, ROOT, load

# Only fields the prediction form collects. Gender is deliberately left out.
NUMERIC = ["age", "studytime", "failures", "absences", "Medu", "Fedu"]
TEXT = ["school", "schoolsup", "famsup", "internet", "higher"]
SCENARIOS = {"without_grades": [], "with_grades": ["G1", "G2"]}


def models():
    w, s = "balanced", 42
    return {"logistic_regression": LogisticRegression(class_weight=w, max_iter=1000),
            "decision_tree": DecisionTreeClassifier(max_depth=4, class_weight=w, random_state=s),
            "random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=5,
                                                    class_weight=w, random_state=s),
            "gradient_boosting": GradientBoostingClassifier(n_estimators=100, max_depth=2,
                                                            random_state=s)}


def pipeline(model, numeric):
    prep = ColumnTransformer([("num", StandardScaler(), numeric),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), TEXT)])
    return Pipeline([("prep", prep), ("model", model)])


def main():
    (ROOT / "models").mkdir(exist_ok=True)
    rows = []
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    f2 = make_scorer(fbeta_score, beta=2)  # favours recall
    for subject in FILES:
        df = load(subject)
        for scenario, grades in SCENARIOS.items():
            numeric = NUMERIC + grades
            x_train, x_test, y_train, y_test = train_test_split(
                df[numeric + TEXT], df.at_risk, test_size=0.2, stratify=df.at_risk, random_state=42)
            fitted = {}
            for name, model in models().items():
                pipe = pipeline(model, numeric)
                params = ({"model__sample_weight": compute_sample_weight("balanced", y_train)}
                          if name == "gradient_boosting" else {})
                cv_f2 = cross_val_score(pipe, x_train, y_train, cv=cv, scoring=f2, params=params).mean()
                pipe.fit(x_train, y_train, **params)
                pred, prob = pipe.predict(x_test), pipe.predict_proba(x_test)[:, 1]
                tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
                fitted[name] = (cv_f2, pipe)
                rows.append({"subject": subject, "scenario": scenario, "model": name, "cv_f2": cv_f2,
                             "accuracy": accuracy_score(y_test, pred),
                             "precision": precision_score(y_test, pred, zero_division=0),
                             "recall": recall_score(y_test, pred), "f1": f1_score(y_test, pred),
                             "roc_auc": roc_auc_score(y_test, prob),
                             "tn": tn, "fp": fp, "fn": fn, "tp": tp})
            best = max(fitted, key=lambda n: fitted[n][0])  # chosen on training data only
            joblib.dump(fitted[best][1], ROOT / "models" / f"{subject}_{scenario}.joblib")
            for row in rows[-4:]:
                row["selected"] = row["model"] == best
    out = pd.DataFrame(rows).round(3)
    out.to_csv(ROOT / "reports" / "model_metrics.csv", index=False)
    cols = ["subject", "scenario", "model", "accuracy", "precision", "recall", "f1", "roc_auc", "tp", "fn", "fp"]
    print(out[out.selected][cols].to_string(index=False))


if __name__ == "__main__":
    main()
