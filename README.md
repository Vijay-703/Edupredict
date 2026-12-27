# EduPredict
Student performance prediction and academic analytics. **Status: Phase 1 (EDA and cleaning).**

## Run
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m ml.data_processing
    python -m ml.eda
    python -m pytest

## Data
UCI Student Performance (P. Cortez), https://archive.ics.uci.edu/dataset/320/student+performance, CC BY 4.0.
Each row is a subject record. Some students appear in both files.
`at_risk` is 1 when G3 < 10. Rows with G3 = 0 are flagged in `g3_zero` and kept.
