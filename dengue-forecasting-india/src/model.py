"""
Trains a state-year dengue case forecasting model and evaluates it with
walk-forward (expanding window) validation, the appropriate scheme for a
short-ish annual panel that is wide in space (36 states).

For each test year Y (every modelable year after the first):
  - train on all modelable rows with year < Y (i.e. an expanding window)
  - predict year Y for every state
  - compare against two naive baselines: last-year persistence, and the
    2-year trailing average

With dengue history extended back to 2015 (NCVBDC 2021-2026 + OpenDengue's
MOH-sourced 2015-2020 backfill), this now gives 9 walk-forward folds
(2017-2025) instead of the original 3 (2023-2025) -- directly addressing the
"too little time depth" limitation identified when only 2021-2025 was
available.

Model: HistGradientBoostingRegressor on log1p(cases). Chosen because it
(a) handles the missing mobility/climate values natively (mobility only
exists for 2021-22; climate lags are undefined for the first modelable year)
without ad-hoc imputation, and (b) copes well with a small, tabular,
nonlinear panel dataset -- a better fit here than a classical ARIMA-per-state
model, which needs far more than the ~10 points per series available.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor

from config import PROCESSED_DIR, METRICS_DIR
from features import build_features


def smape(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    denom = (np.abs(y_true) + np.abs(y_pred))
    denom[denom == 0] = 1.0
    return float(np.mean(2 * np.abs(y_pred - y_true) / denom) * 100)


def evaluate(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    sm = smape(y_true, y_pred)
    rho = spearmanr(y_true, y_pred).correlation if len(y_true) > 1 else np.nan
    return {"MAE": mae, "RMSE": rmse, "sMAPE": sm, "SpearmanRho": rho}


def run():
    df, feature_cols = build_features()
    df = df.reset_index(drop=True)

    modelable_years = sorted(df["year"].unique())
    test_years = modelable_years[1:]  # first modelable year is train-only

    all_preds = []
    all_metrics = []

    for test_year in test_years:
        train = df[df["year"] < test_year]
        test = df[df["year"] == test_year]
        if train.empty or test.empty:
            continue

        # Some covariates only exist for part of the timeline (deaths from
        # 2021, mobility from 2021-22 only), so an early fold's training
        # window can have a feature that is entirely missing -- drop it for
        # that fold only rather than imputing a fake value. The feature set
        # therefore grows as more history becomes available in later folds.
        usable_cols = [c for c in feature_cols if train[c].notna().any()]
        X_train, y_train = train[usable_cols], train["log1p_cases"]
        X_test, y_test = test[usable_cols], test["log1p_cases"]

        # Shallow / heavily regularised: with only 1-3 years of training data per
        # fold, a deep or high-iteration booster overfits badly (verified during
        # model selection -- see report). These settings were the best-performing
        # among several tried, though still not reliably better than the naive
        # persistence baseline; see report for discussion.
        model = HistGradientBoostingRegressor(
            max_depth=2, max_iter=40, learning_rate=0.1,
            min_samples_leaf=8, l2_regularization=1.0, random_state=42,
        )
        model.fit(X_train, y_train)
        pred_log = model.predict(X_test)
        pred_cases = np.expm1(pred_log)
        pred_cases = np.clip(pred_cases, 0, None)

        naive_persist = test["lag1_cases"].values
        naive_avg = test["trailing_avg_cases"].values

        fold = pd.DataFrame({
            "state": test["state"].values,
            "year": test_year,
            "actual_cases": test["cases"].values,
            "pred_model": pred_cases,
            "pred_naive_persistence": naive_persist,
            "pred_naive_2yr_avg": naive_avg,
        })
        all_preds.append(fold)

        for method, col in [("HistGradientBoosting", "pred_model"),
                             ("Naive: last-year persistence", "pred_naive_persistence"),
                             ("Naive: 2-year trailing avg", "pred_naive_2yr_avg")]:
            m = evaluate(fold["actual_cases"], fold[col])
            m.update({"test_year": test_year, "method": method, "n_states": len(fold)})
            all_metrics.append(m)

    preds_df = pd.concat(all_preds, ignore_index=True)
    metrics_df = pd.DataFrame(all_metrics)[
        ["test_year", "method", "n_states", "MAE", "RMSE", "sMAPE", "SpearmanRho"]
    ]

    preds_df.to_csv(METRICS_DIR / "predictions_by_fold.csv", index=False)
    metrics_df.to_csv(METRICS_DIR / "fold_metrics.csv", index=False)

    overall = (
        metrics_df.groupby("method")[["MAE", "RMSE", "sMAPE", "SpearmanRho"]]
        .mean().reset_index().sort_values("MAE")
    )
    overall.to_csv(METRICS_DIR / "overall_metrics.csv", index=False)

    print("\n=== Per-fold metrics ===")
    print(metrics_df.to_string(index=False))
    print("\n=== Overall (mean across folds) ===")
    print(overall.to_string(index=False))

    # Fit final model on all available years (2022-2025) for feature importances
    # and to show what a deployed model would look like.
    final_model = HistGradientBoostingRegressor(
        max_depth=2, max_iter=40, learning_rate=0.1,
        min_samples_leaf=8, l2_regularization=1.0, random_state=42,
    )
    final_model.fit(df[feature_cols], df["log1p_cases"])

    try:
        from sklearn.inspection import permutation_importance
        r = permutation_importance(final_model, df[feature_cols], df["log1p_cases"],
                                    n_repeats=20, random_state=42, scoring="neg_mean_absolute_error")
        importance = pd.DataFrame({
            "feature": feature_cols,
            "importance_mean": r.importances_mean,
            "importance_std": r.importances_std,
        }).sort_values("importance_mean", ascending=False)
        importance.to_csv(METRICS_DIR / "feature_importance.csv", index=False)
        print("\n=== Permutation feature importance (top 8) ===")
        print(importance.head(8).to_string(index=False))
    except Exception as e:
        print(f"Feature importance skipped: {e}")

    return preds_df, metrics_df, overall


if __name__ == "__main__":
    run()
