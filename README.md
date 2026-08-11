# Dengue Forecasting in India — State-Year Panel

ARTPARK @ IISc — Data Science Intern Technical Assignment.

Develops an end-to-end, reproducible workflow that integrates official dengue
surveillance data with demographic, socio-economic and mobility data for
India's states/UTs, and forecasts next-year dengue case counts per state.

## Data sources (all public)

| Dataset | Source | Granularity | Coverage |
|---|---|---|---|
| Dengue cases & deaths (primary) | [NCVBDC, Ministry of Health & Family Welfare](https://ncvbdc.mohfw.gov.in/Doc/Dengue-Cases-deaths-2021-2026-till-April.pdf) | State x year | 2021–2026 (2026 partial, excluded from modelling) |
| Dengue cases (history backfill) | [OpenDengue](https://opendengue.org/) V1.3, MOH-IND source | State x year | 2015–2020 (cases only, no deaths) |
| Demographics (population, density, urbanisation) | [Census of India 2011](https://en.wikipedia.org/wiki/List_of_states_and_union_territories_of_India_by_population) | State (static) | 2011 |
| Socio-economic indicator ranks | [data.opencity.in / CSO](https://data.opencity.in/dataset/statewise-socio-economic-indicators) | State (static) | ~2012–14 |
| Mobility | [Google COVID-19 Community Mobility Reports](https://www.google.com/covid19/mobility/) | State x year | 2021–2022 only (Google discontinued the reports in Oct 2022) |
| Climate (rainfall, temperature, humidity) | [NASA POWER](https://power.larc.nasa.gov/) | State x year (one representative point per state) | 2015–2025 |

NCVBDC publishes the dengue table only as a formatted PDF with no API/CSV, so
it is **transcribed once, verbatim**, in [`src/build_raw_dengue.py`](src/build_raw_dengue.py)
into `data/raw/dengue_state_year_raw.csv`, which all downstream code treats as
the primary source of truth for 2021+. The PDF is included for reference
nowhere in this repo (it's ~76KB and re-derivable from the URL above);
re-run the script if NCVBDC publishes a revised table.

**OpenDengue backfill (2015–2020).** [OpenDengue](https://opendengue.org/) is
an academic, harmonised global dengue database (Nature *Scientific Data*,
2024) compiled from ministry-of-health sources. Its India state-level
extract for 2021–2024 was cross-checked against the NCVBDC transcription and
matches **exactly** (both trace to the same NCVBDC releases), which is why
it's trusted to backfill 2015–2020 — years NCVBDC's current rolling PDF
doesn't cover — via `data/raw/opendengue_extension_2015_2020.csv`. This
roughly doubles the panel's time depth (5 → 11 years), the single biggest
lever on model quality identified after the first version of this analysis
(see `report/report.md` §7 in the earlier revision). OpenDengue carries no
deaths column, so deaths are NaN for 2015–2020 (handled by the model, not
imputed). The full OpenDengue release (~500MB) is not committed; the ~200-row
India extract is pre-filtered and static.

**Climate.** `src/build_raw_climate.py` pulls monthly precipitation,
temperature and humidity per state from NASA POWER (free, no API key) using
each state capital as a representative point, then aggregates to annual and
monsoon-season (Jun–Sep) summaries. Rainfall and temperature are established
drivers of *Aedes* mosquito breeding and were entirely absent from the first
version of this analysis. Only **lag-1** climate is used as a model feature
(last year's monsoon), not the same year's, since at forecast time (start of
year Y) year Y's climate isn't known yet — using it would leak future
information into what's meant to be a genuine forecast.

The Google Mobility raw daily national files (~20MB each) are not committed;
`data/raw/google_mobility_state_year.csv` is the state-year aggregate already
derived from them (see "Reproducing raw mobility data" below).

## Project structure

```
data/
  raw/                  # untouched (or minimally aggregated) source data + provenance
  processed/             panel_state_year.csv, features_state_year.csv
src/
  config.py             paths, state-name alias map, indicator selection
  build_raw_dengue.py   transcribes the NCVBDC PDF table -> raw CSV (2021-2026)
  build_raw_demographics.py  transcribes Census 2011 figures -> raw CSV
  build_raw_climate.py  fetches NASA POWER climate data -> raw CSV (2015-2025)
  data_prep.py          loads all 6 raw sources, harmonises state names, merges -> panel
  features.py           lag/trend/climate feature engineering -> model-ready table
  model.py              walk-forward validation (9 folds), HistGradientBoostingRegressor + baselines
  evaluate.py            generates all figures
  run_pipeline.py        single entry point, runs the full pipeline
outputs/
  figures/               PNGs referenced in the report
  metrics/                per-fold and overall metric CSVs, predictions, feature importance
report/
  report.md              2-page analysis writeup
```

## How to run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd src && python3 run_pipeline.py
```

This regenerates everything in `data/raw/`, `data/processed/`, `outputs/figures/`
and `outputs/metrics/` from scratch. Each script is also independently runnable
(`python3 data_prep.py`, `python3 model.py`, etc.) for step-by-step inspection.

### Reproducing raw mobility data (optional)

```bash
for y in 2021 2022; do
  curl -sLO "https://www.gstatic.com/covid19/mobility/${y}_IN_Region_Mobility_Report.csv"
done
```
then filter to `sub_region_2` empty (state-level rows) and average by
`(sub_region_1, year)` — see the aggregation logic described in `data_prep.py`'s
docstring. The already-aggregated output is committed at
`data/raw/google_mobility_state_year.csv` so this step isn't required to run
the pipeline.

## Methodology summary

- **Spatio-temporal scale: state x year.** This is the finest resolution at
  which dengue case counts are available as a structured, consistent
  multi-year time series (monthly/district bulletins exist but only as
  scattered, non-uniform PDFs unsuitable for automated integration within
  this assignment's scope — see report's Limitations). Combining NCVBDC
  (2021-2026) with OpenDengue's backfill (2015-2020) extends this to 11
  years, 393 state-year rows.
- **Target:** total annual dengue cases per state, modelled on the log1p
  scale (skewed count data spanning ~1 to ~67,000).
- **Features:** lag-1/lag-2 case counts, trailing 2-year average, YoY growth,
  lag-1 deaths, 2011 population/density/urbanisation, 6 socio-economic
  indicator ranks, Google Mobility category averages (2021-22 only), and
  lag-1 climate (last year's rainfall/temperature/humidity, annual and
  monsoon-season).
- **Model:** `HistGradientBoostingRegressor` (handles missing
  mobility/climate/death values natively — several covariates only exist for
  part of the timeline; copes with a small, nonlinear tabular panel better
  than a per-state ARIMA would with only ~10 points per series). Feature
  columns that are entirely missing within a given training fold (e.g.
  mobility in folds that only see pre-2021 data) are dropped for that fold
  only, so the usable feature set grows as more history becomes available.
- **Validation:** expanding-window walk-forward — train on all years before
  Y, test on year Y, for every Y from 2017 to 2025 (9 folds). Compared
  against two naive baselines (last-year persistence, 2-year trailing
  average).
- **Result:** see `report/report.md` — with the extended history and climate
  features, the model now beats both naive baselines on mean MAE and RMSE
  across the 9 folds (a genuine improvement, not the result of tuning against
  the test folds — the same model configuration was kept from the earlier,
  5-year-only version). It does not beat them on sMAPE, which the report
  discusses.

## Limitations & assumptions

See `report/report.md` for the full discussion; briefly: annual granularity
still hides intra-year (monsoon-driven) seasonality — the biggest remaining
lever; climate is a single representative point per state (capital city),
not a state-wide average; socio-economic indicators are ~2012–14 vintage
ranks (ordinal, not raw values); mobility coverage is 2021–2022 only;
deaths are unavailable for 2015–2020 (OpenDengue backfill has cases only);
district-level spatial resolution was out of reach given the PDF-only
nature of NCVBDC's finer-grained releases.
