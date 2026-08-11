"""
Pre-processes and integrates the raw data sources into one tidy state-year
panel suitable for modelling:

  1. dengue_state_year_raw.csv              -- NCVBDC dengue cases & deaths, 2021-2026 (primary target)
  2. opendengue_extension_2015_2020.csv     -- OpenDengue (MOH-IND source) cases, 2015-2020 (extends history)
  3. census2011_demographics_raw.csv        -- population, density, urbanisation
  4. socioeconomic_state_ranks.csv          -- CSO/opencity cross-state indicator ranks
  5. google_mobility_state_year.csv         -- Google COVID-19 community mobility (2021-22 only)
  6. climate_state_year.csv                 -- NASA POWER rainfall/temperature/humidity, 2015-2025

The OpenDengue MOH-IND figures for 2021-2024 were cross-checked against the
NCVBDC transcription and match exactly (both trace back to the same NCVBDC
source), which is why OpenDengue is used only to backfill 2015-2020 -- years
NCVBDC's current PDF release doesn't cover -- rather than replacing the
primary source for 2021+. OpenDengue does not carry a deaths column, so
deaths are NaN for 2015-2020 (handled natively by the model, not imputed).

Output: data/processed/panel_state_year.csv
"""
import numpy as np
import pandas as pd

from config import (
    RAW_DIR, PROCESSED_DIR, ALIAS_TO_CANONICAL, FULL_YEARS,
    SOCIOECONOMIC_INDICATORS,
)


def normalize_state(s: str) -> str:
    s = s.strip()
    return ALIAS_TO_CANONICAL.get(s, s)


def load_dengue() -> pd.DataFrame:
    primary = pd.read_csv(RAW_DIR / "dengue_state_year_raw.csv")
    primary["state"] = primary["state"].map(normalize_state)
    primary["cases"] = pd.to_numeric(primary["cases"], errors="coerce")
    primary["deaths"] = pd.to_numeric(primary["deaths"], errors="coerce")
    primary = primary.dropna(subset=["cases"])
    primary["deaths"] = primary["deaths"].fillna(0)
    primary = primary[["state", "year", "cases", "deaths"]]

    ext = pd.read_csv(RAW_DIR / "opendengue_extension_2015_2020.csv")
    ext["state"] = ext["state"].map(normalize_state)
    ext["cases"] = pd.to_numeric(ext["cases"], errors="coerce")
    ext = ext.dropna(subset=["cases"])
    ext["deaths"] = np.nan  # OpenDengue's MOH extract does not carry deaths
    ext = ext[["state", "year", "cases", "deaths"]]

    df = pd.concat([ext, primary], ignore_index=True)
    df = df[df["year"].isin(FULL_YEARS)].copy()
    df = df.drop_duplicates(subset=["state", "year"], keep="last")  # primary wins on overlap
    df["cases"] = df["cases"].astype(int)
    return df.reset_index(drop=True)


def load_demographics() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "census2011_demographics_raw.csv")
    df["state"] = df["state"].map(normalize_state)
    return df


def load_socioeconomic() -> pd.DataFrame:
    raw = pd.read_csv(RAW_DIR / "socioeconomic_state_ranks.csv")
    raw["Sr. No"] = raw["Sr. No"].astype(float).astype(str).str.replace(r"\.0$", "", regex=True)
    state_cols = [c for c in raw.columns if c not in ("Sr. No", "Indicator", "Source", "Periodicity/ Latest available data")]

    rows = []
    for code, col_name in SOCIOECONOMIC_INDICATORS.items():
        match = raw[raw["Sr. No"] == code]
        if match.empty:
            continue
        row = match.iloc[0]
        for state_col in state_cols:
            val = row[state_col]
            rows.append({"state": normalize_state(state_col), "indicator": col_name, "value": val})

    long_df = pd.DataFrame(rows)
    wide = long_df.pivot_table(index="state", columns="indicator", values="value", aggfunc="first").reset_index()
    for col in SOCIOECONOMIC_INDICATORS.values():
        wide[col] = pd.to_numeric(wide[col], errors="coerce")
    return wide


def load_mobility() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "google_mobility_state_year.csv")
    df["state"] = df["state"].map(normalize_state)
    return df


def load_climate() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "climate_state_year.csv")
    df["state"] = df["state"].map(normalize_state)
    return df


def build_panel() -> pd.DataFrame:
    dengue = load_dengue()
    demo = load_demographics()
    socio = load_socioeconomic()
    mobility = load_mobility()
    climate = load_climate()

    panel = dengue.merge(demo, on="state", how="left")
    panel = panel.merge(socio, on="state", how="left")
    panel = panel.merge(mobility, on=["state", "year"], how="left")  # NaN outside 2021-22 by design
    panel = panel.merge(climate, on=["state", "year"], how="left")

    panel["cases_per_100k"] = panel["cases"] / panel["population_2011"] * 100_000
    panel = panel.sort_values(["state", "year"]).reset_index(drop=True)

    out = PROCESSED_DIR / "panel_state_year.csv"
    panel.to_csv(out, index=False)
    print(f"Wrote {out}  shape={panel.shape}")
    print(f"States: {panel['state'].nunique()}  Years: {sorted(panel['year'].unique())}")
    missing_demo = panel[panel["population_2011"].isna()]["state"].unique()
    if len(missing_demo):
        print(f"WARNING: no demographic match for: {list(missing_demo)}")
    return panel


if __name__ == "__main__":
    build_panel()
