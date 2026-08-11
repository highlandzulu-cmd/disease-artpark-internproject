"""
Generates the figures used in the report:
  1. National + top-state dengue case trends, 2021-2025
  2. Actual vs predicted (model) scatter, all test folds pooled
  3. Model vs baselines MAE by test year
  4. Permutation feature importance (top 10)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import PROCESSED_DIR, METRICS_DIR, FIG_DIR


def plot_trends():
    panel = pd.read_csv(PROCESSED_DIR / "panel_state_year.csv")
    national = panel.groupby("year")["cases"].sum()
    year_range = f"{panel['year'].min()}-{panel['year'].max()}"

    top_states = (
        panel.groupby("state")["cases"].sum().sort_values(ascending=False).head(5).index.tolist()
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    axes[0].plot(national.index, national.values, marker="o", color="#1f77b4")
    axes[0].set_title(f"India: Total Reported Dengue Cases, {year_range}")
    axes[0].set_xlabel("Year")
    axes[0].set_ylabel("Cases")
    axes[0].grid(alpha=0.3)

    for s in top_states:
        sub = panel[panel["state"] == s]
        axes[1].plot(sub["year"], sub["cases"], marker="o", label=s)
    axes[1].set_title("Top 5 States by Cumulative Cases")
    axes[1].set_xlabel("Year")
    axes[1].set_ylabel("Cases")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "trends.png", dpi=150)
    plt.close(fig)


def plot_predictions():
    preds = pd.read_csv(METRICS_DIR / "predictions_by_fold.csv")
    years = sorted(preds["year"].unique())
    cmap = plt.get_cmap("viridis", len(years))

    fig, ax = plt.subplots(figsize=(6, 6))
    max_val = max(preds["actual_cases"].max(), preds["pred_model"].max())
    ax.plot([0, max_val], [0, max_val], "--", color="gray", label="Perfect prediction")
    for i, year in enumerate(years):
        sub = preds[preds["year"] == year]
        ax.scatter(sub["actual_cases"], sub["pred_model"], label=f"{year}",
                   alpha=0.75, color=cmap(i), s=35)
    ax.set_xlabel("Actual cases")
    ax.set_ylabel("Predicted cases")
    ax.set_title(f"Model: Actual vs Predicted ({len(years)} walk-forward test folds)")
    ax.legend(fontsize=7, ncol=2, title="Test year")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "actual_vs_predicted.png", dpi=150)
    plt.close(fig)


def plot_metrics():
    metrics = pd.read_csv(METRICS_DIR / "fold_metrics.csv")
    pivot = metrics.pivot(index="test_year", columns="method", values="MAE")

    fig, ax = plt.subplots(figsize=(7, 4.5))
    pivot.plot(kind="bar", ax=ax)
    ax.set_ylabel("MAE (cases)")
    ax.set_title("Forecast Error by Test Year: Model vs Naive Baselines")
    ax.legend(fontsize=7, loc="upper right")
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "mae_by_year.png", dpi=150)
    plt.close(fig)


def plot_importance():
    imp = pd.read_csv(METRICS_DIR / "feature_importance.csv").head(10).sort_values("importance_mean")

    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.barh(imp["feature"], imp["importance_mean"], xerr=imp["importance_std"], color="#2ca02c")
    ax.set_xlabel("Permutation importance (Δ MAE on log1p scale)")
    ax.set_title("Top 10 Feature Importances (final model)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "feature_importance.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot_trends()
    plot_predictions()
    plot_metrics()
    plot_importance()
    print(f"Figures written to {FIG_DIR}")
