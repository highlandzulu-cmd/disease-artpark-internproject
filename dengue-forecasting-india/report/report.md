% Forecasting Dengue Cases Across Indian States: A State-Year Panel Approach
% Data Science Intern Technical Assignment — ARTPARK @ IISc
% 2026-08-12 (v2: extended history + climate data)

## 1. Objective

Integrate official dengue surveillance data with demographic, socio-economic,
mobility and climate data for India's states/UTs, and forecast next-year
dengue case counts per state. Full code and reproduction steps are in the
repository (`README.md`).

## 2. Data and Integration

Six public sources were combined into a **state x year panel** (36
states/UTs x 2015–2025, 393 rows):

- **Dengue cases & deaths (primary, 2021-2026)** — NCVBDC (Ministry of
  Health & Family Welfare), published only as a PDF table; transcribed once
  into a raw CSV treated as ground truth.
- **Dengue cases (history backfill, 2015-2020)** — OpenDengue, an academic
  harmonised global database (*Scientific Data*, 2024). Its India 2021-2024
  figures **match the NCVBDC transcription exactly** (both trace to the same
  releases), which is why it's trusted to backfill the 6 years NCVBDC's
  current PDF doesn't cover — nearly doubling the panel's time depth. No
  deaths column.
- **Demographics** — Census of India 2011 (population, density, urban %).
- **Socio-economic indicators** — CSO-sourced cross-state *ranks* (1=best)
  for 6 dengue-plausible indicators; ordinal, not raw; missing for 7 small
  UTs not in the source.
- **Google Mobility Reports** — state-level mobility deltas, averaged to
  state-year; discontinued Oct 2022, so covers only 2021-2022 (2 of 11
  years) — optional, not load-bearing.
- **NASA POWER climate** (new) — monthly rainfall, temperature, humidity per
  state (state-capital point), 2015-2025. An established *Aedes* mosquito
  breeding driver, entirely absent from the first version.

State names were harmonised via an explicit alias map. Rows with no
reported case count (Ladakh — non-endemic; West Bengal 2025 — not reported)
were dropped, not imputed.

## 3. Spatio-Temporal Scale

**State x year** remains the finest resolution at which a *consistent,
multi-year* dengue series is available. Monthly/district bulletins exist
only as scattered PDFs with no unified schema, and OpenDengue's own India
monthly records are national-level only — reliably automating finer-grained
extraction was out of scope here. This remains the analysis's main
limitation (§7).

## 4. Feature Engineering

For each (state, year) with ≥1 prior year available (2016-2025, 357 rows):
lag-1/lag-2 case counts, lag-1 deaths, 2-year trailing average, YoY growth,
cases-per-100k, and **lag-1 climate** (last year's rainfall/temperature/
humidity, annual and monsoon). Climate is lagged, not contemporaneous: at
forecast time (start of year Y) year Y's rainfall isn't known yet, so using
it would leak future information. Target modelled as `log1p(cases)` (right
skew, 0 to ~67,000). Covariates that only exist for part of the timeline
(deaths from 2021, mobility 2021-22 only) are dropped per-fold when entirely
missing in that fold's training window, rather than imputed.

## 5. Model and Validation

**Model:** `HistGradientBoostingRegressor` (scikit-learn), shallow and
regularised (`max_depth=2, max_iter=40, min_samples_leaf=8,
l2_regularization=1.0`) — unchanged from the first version, so any
improvement below is attributable to the added data, not re-tuning.

**Validation:** expanding-window walk-forward — train on all years before
Y, predict Y, for every Y from 2017 to **2025 (9 folds**, up from 3 in the
5-year-only version) — against two naive baselines (last-year persistence;
2-year trailing average).

**Metrics:** MAE, RMSE (cases), sMAPE (robust to near-zero counts), and
Spearman rank correlation (relevant since public-health prioritisation
often cares about *ranking* states, not exact counts).

## 6. Results

| Method | MAE | RMSE | sMAPE | Spearman ρ |
|---|---:|---:|---:|---:|
| HistGradientBoosting | **3,222** | **5,944** | 87.4% | 0.842 |
| Naive: 2-year trailing average | 3,273 | 6,360 | 78.5% | 0.842 |
| Naive: last-year persistence | 3,566 | 6,949 | 83.1% | **0.845** |

*(mean across 9 walk-forward folds, 2017-2025; per-fold breakdown in
`outputs/metrics/fold_metrics.csv`, figures in `outputs/figures/`)*

**With the extended history and climate features, the model now beats both
naive baselines on mean MAE and RMSE** — a genuine result, not an artifact
of tuning: the model configuration was held fixed from the first (5-year)
version, so the improvement is attributable to the added data (6 more years,
climate covariates), not to fitting the evaluation folds. This flips the
first version's finding, where naive persistence won outright on a 3-fold,
5-year panel.

The result is not unambiguous: **sMAPE still favours the naive 2-year
average** (78.5% vs 87.4%) — the model's *relative* errors on small-outbreak
states are larger even as its *absolute* errors (dominated by big states)
are smaller. Spearman rank correlation is essentially tied (~0.84) across
all three methods — for pure state-ranking use cases, the extra model
complexity buys little.

By permutation importance, `lag1_cases` and `population_2011` remain
dominant, but `lag1_monsoon_rainfall_mm` now enters the top 5 — the first
sign that a covariate beyond "state size and last year's count" is
contributing real signal, consistent with dengue's rainfall-driven
transmission dynamics.

## 7. Limitations and Assumptions

- **Time depth improved but still short.** 11 years (9 folds) beats 5 (3
  folds) but is still thin for a nonlinear model; volatility like West
  Bengal's 8,264 → 67,271 cases (2021→2022) is hard to anticipate from
  lagged counts alone.
- **Annual granularity still hides seasonality** — the biggest remaining
  lever; monthly/district data would let climate be used at the resolution
  where it actually drives transmission.
- **Climate is one point per state** (capital-city coordinates), not a
  state-wide average — coarse for large, climatically diverse states.
- **Deaths unavailable for 2015-2020** (OpenDengue has cases only), handled
  via the model's native missing-value support, not imputed.
- **Socio-economic data is ranked, not raw, and dated** (~2012-14); demographics
  fixed at 2011 Census. **Mobility covers 2021-2022 only** (2 of 11 years).
- **2026 excluded** (provisional, Jan-Apr only). West Bengal's 2023/2024
  figures are partial-year per NCVBDC, and 2025 is "not reported" — used as
  published, uncorrected.

## 8. Recommendation

With real data added — not re-tuning — the model now outperforms naive
persistence on absolute error (MAE/RMSE), reversing the first version's
verdict: that result was a symptom of data starvation, not a ceiling on
state-year modelling. But rank-correlation and sMAPE are still a wash, so
the case for it over a 2-year average is strong for case-count estimation,
not yet for severity-ranking. The highest-value next step remains finer
temporal resolution: a state-month panel would let seasonality and
in-season climate be used directly, where dengue's real predictability lives.
