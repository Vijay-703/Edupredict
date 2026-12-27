"""Create EDA charts in reports/figures."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from ml.data_processing import FILES, ROOT, load

FIGURES = ROOT / "reports" / "figures"


def save(name, title):
    plt.title(title)
    plt.tight_layout()
    plt.savefig(FIGURES / f"{name}.png", dpi=150)
    plt.close()


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    df = pd.concat([load(s) for s in FILES], ignore_index=True)  # subject records, not students
    sns.histplot(df, x="G3", hue="subject", discrete=True, multiple="dodge", shrink=0.8)
    save("grade_distribution", "Final grade distribution")
    sns.countplot(df, x="subject", hue="at_risk")
    save("pass_vs_risk", "Pass (0) and At Risk (1)")
    sns.boxplot(df, x="studytime", y="G3", hue="subject")
    save("studytime_vs_grade", "Study time and final grade")
    sns.scatterplot(df, x="absences", y="G3", hue="subject", alpha=0.6)
    save("absences_vs_grade", "Absences and final grade")
    plt.figure(figsize=(9, 7))
    cols = ["age", "Medu", "Fedu", "studytime", "failures", "absences", "G1", "G2", "G3"]
    sns.heatmap(df[cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
    save("correlation_heatmap", "Correlation (both subjects)")
    print("Charts saved to", FIGURES)


if __name__ == "__main__":{"name":"Vijay","email":"vijay@example.com","password":"TestPass123"}
    main()
