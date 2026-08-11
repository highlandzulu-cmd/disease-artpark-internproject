"""
Builds model-ready features on top of the state-year panel:
  - lag1 / lag2 case counts and incidence (autoregressive signal)
  - year-over-year growth rate
  - 2-year trailing average
  - static demographic / socio-economic / mobility covariates (already in panel)

A row is "modelable" once at least lag1 exists, i.e. year >= 2022 given data
starts in 2021. Output: data/processed/features_state_year.csv
"""
import numpy as np
import pandas as pd

from config import PROCESSED_DIR

STATIC_COLS = [
    "population_2011", "density_per_sqkm_2011", "urban_pct_2011",
    "rank_infant_mortality", "rank_latrine_access", "rank_literacy_rate",
    "rank_percapita_nsdp", "rank_safe_drinking_water", "rank_unemployment",
]
MOBILITY_COLS = [
    "retail_and_recreation_mobility_pct", "grocery_and_pharmacy_mobility_pct",
    "parks_mobility_pct", "transit_stations_mobility_pct",
    "workplaces_mobility_pct", "residential_mobility_pct",
]
CLIMATE_COLS = [
    "annual_rainfall_mm", "annual_avg_temp_c", "annual_avg_humidity_pct",
    "monsoon_rainfall_mm", "monsoon_avg_temp_c",
]


def build_features() -> pd.DataFrame:
    panel = pd.read_csv(PROCESSED_DIR / "panel_state_year.csv")
    panel = panel.sort_values(["state", "year"]).reset_index(drop=True)

    g = panel.groupby("state")
    panel["lag1_cases"] = g["cases"].shift(1)
    panel["lag2_cases"] = g["cases"].shift(2)
    panel["lag1_cases_per_100k"] = g["cases_per_100k"].shift(1)
    panel["lag1_deaths"] = g["deaths"].shift(1)

    # Climate is lagged by 1 year, not used contemporaneously: at forecast time
    # (start of year Y) this year's rainfall/temperature isn't known yet, so
    # using it would leak future information into a walk-forward "forecast".
    # Last year's monsoon strength is used instead, as a serially-correlated proxy.
    lag_climate_cols = []
    for col in CLIMATE_COLS:
        lag_col = f"lag1_{col}"
        panel[lag_col] = g[col].shift(1)
        lag_climate_cols.append(lag_col)

    panel["trailing_avg_cases"] = panel[["lag1_cases", "lag2_cases"]].mean(axis=1)
    yoy = (panel["lag1_cases"] - panel["lag2_cases"]) / panel["lag2_cases"].replace(0, np.nan)
    # 2022 rows have no lag2 (data starts 2021) -> growth undefined; treat as flat (0)
    # rather than leaving a column that is entirely NaN within the first training fold.
    panel["yoy_growth"] = yoy.fillna(0.0)
    # Same reasoning: impute the missing 2022 lag2 with lag1 (assume no prior trend)
    # so no engineered feature is ever entirely NaN within a single training fold.
    panel["lag2_cases"] = panel["lag2_cases"].fillna(panel["lag1_cases"])

    feature_cols = (
        ["lag1_cases", "lag2_cases", "lag1_cases_per_100k", "lag1_deaths",
         "trailing_avg_cases", "yoy_growth"]
        + STATIC_COLS + MOBILITY_COLS + lag_climate_cols
    )

    modelable = panel[panel["lag1_cases"].notna()].copy()  # year >= 2022
    modelable["log1p_cases"] = np.log1p(modelable["cases"])

    out = PROCESSED_DIR / "features_state_year.csv"
    modelable[["state", "year", "cases", "log1p_cases"] + feature_cols].to_csv(out, index=False)
    print(f"Wrote {out}  shape={modelable.shape}  years={sorted(modelable['year'].unique())}")
    return modelable, feature_cols


if __name__ == "__main__":
    build_features()
