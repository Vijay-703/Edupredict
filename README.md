# EduPredict
Student performance prediction app: FastAPI, SQLite, scikit-learn and React.

## Features
Login with JWT, student add/edit/search, risk prediction, watchlist, history,
model metrics, CSV export and printable student reports.

## Run locally (Windows)
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m ml.train
    .venv\Scripts\python -m uvicorn app.main:app --reload

Second terminal:

    cd frontend
    npm install
    npm run dev

## Tests
    .venv\Scripts\python -m pytest

## Model notes
Without earlier grades the models miss about 4 in 10 at-risk students (test recall about 0.6).
With G1 and G2, recall is about 0.85. Predictions are estimates. Gender is not used.
See reports/model_metrics.csv.

## Data
UCI Student Performance (P. Cortez), CC BY 4.0:
https://archive.ics.uci.edu/dataset/320/student+performance
