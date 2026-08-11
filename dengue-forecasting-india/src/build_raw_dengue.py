"""
Transcribes the official state-wise Dengue Cases & Deaths table published by the
National Center for Vector Borne Diseases Control (NCVBDC), Ministry of Health &
Family Welfare, Government of India.

Source: https://ncvbdc.mohfw.gov.in/Doc/Dengue-Cases-deaths-2021-2026-till-April.pdf
(Retrieved 2026-08-11. 2026 figures are provisional, till 30 April 2026.)

NCVBDC publishes this table only as a formatted PDF (no CSV/API), so it is
transcribed here verbatim, once, into a raw CSV that downstream scripts treat as
the single source of truth. Re-run this script if NCVBDC publishes an updated PDF.
"""
import csv
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

YEARS = [2021, 2022, 2023, 2024, 2025, 2026]

# (state, [cases_2021, deaths_2021, cases_2022, deaths_2022, ..., cases_2026, deaths_2026], note)
# NR = Not Reported, None = Non-endemic / not applicable
ROWS = [
    ("Andhra Pradesh",       [4760,0, 6391,0, 6453,0, 5555,2, 2686,5, 770,0], ""),
    ("Arunachal Pradesh",    [7,0, 114,0, 130,0, 20,0, 170,0, 14,0], ""),
    ("Assam",                [103,0, 1826,2, 8208,7, 2271,0, 679,0, 53,0], ""),
    ("Bihar",                [633,2, 13972,32, 20224,74, 10157,16, 3902,2, 97,0], ""),
    ("Chhattisgarh",         [1086,0, 2679,10, 2412,0, 3523,2, 513,0, 30,0], ""),
    ("Goa",                  [649,0, 443,1, 512,3, 567,3, 105,0, 12,0], ""),
    ("Gujarat",              [10983,14, 6682,7, 7222,7, 7891,6, 4233,0, 339,0], ""),
    ("Haryana",              [11835,13, 8996,18, 8081,11, 6469,9, 2626,0, 27,0], ""),
    ("Himachal Pradesh",     [349,0, 3326,1, 1989,0, 3359,0, 229,0, 18,0], ""),
    ("Jharkhand",            [220,1, 290,0, 2578,4, 1528,0, 401,1, 29,0], ""),
    ("Karnataka",            [7393,7, 9889,9, 19300,11, 32886,27, 7325,0, 978,0], ""),
    ("Kerala",               [3251,27, 4432,29, 17426,153, 20674,128, 10923,65, 1403,10], ""),
    ("Madhya Pradesh",       [15592,11, 3318,2, 6979,0, 10224,6, 1941,0, 242,0], ""),
    ("Meghalaya",            [129,0, 26,0, 114,0, 74,0, 81,0, 11,0], ""),
    ("Maharashtra",          [12720,42, 8578,27, 19034,55, 19385,40, 14168,24, 1525,0], ""),
    ("Manipur",              [203,0, 503,4, 2548,0, 2463,5, 5519,1, 25,0], ""),
    ("Mizoram",              [83,0, 1868,5, 2060,2, 744,1, 1482,0, 110,0], ""),
    ("Nagaland",             [24,0, 154,0, 4943,2, 42,0, 97,0, 1,0], ""),
    ("Odisha",               [7548,0, 7063,0, 12845,1, 9892,0, 2635,0, 93,0], ""),
    ("Punjab",               [23389,55, 11030,41, 13687,39, 6260,13, 4981,8, 47,0], ""),
    ("Rajasthan",            [20749,96, 13491,10, 13924,14, 12514,5, 4348,3, 219,0], ""),
    ("Sikkim",               [243,1, 264,0, 311,0, 374,0, 169,0, 21,0], ""),
    ("Tamil Nadu",           [6039,8, 6430,8, 9121,12, 27378,13, 23407,12, 4973,2], ""),
    ("Tripura",              [349,0, 56,0, 1447,0, 1198,0, 741,0, 222,0], ""),
    ("Telangana",            [7135,0, 8972,0, 8016,1, 10077,0, 8412,0, 417,0], ""),
    ("Uttar Pradesh",        [29750,29, 19821,33, 35402,36, 15868,9, 9206,3, 206,0], ""),
    ("Uttarakhand",          [738,2, 2337,0, 4320,17, 494,0, 992,0, 0,0], ""),
    ("West Bengal",          [8264,7, 67271,30, 30683,4, 441,0, None,None, 770,0],
     "2023 figure till 13 Sep 2023 (partial year); 2024 figure till 21 Feb 2024 (partial year); 2025 not reported (NR)"),
    ("A&N Islands",          [175,0, 1014,3, 846,0, 59,0, 370,0, 63,0], ""),
    ("Chandigarh",           [1596,3, 910,1, 454,0, 349,0, 66,0, 0,0], ""),
    ("Delhi",                [13089,23, 10183,9, 16866,19, 10585,11, 4665,4, 213,0], ""),
    ("Dadra and Nagar Haveli", [547,0, 685,0, 1178,0, 403,0, 212,0, 5,0], ""),
    ("Daman and Diu",        [279,0, 228,0, 284,1, 278,0, 132,0, 53,0], ""),
    ("Jammu and Kashmir",    [1709,4, 8269,18, 6403,10, 6876,1, 3381,2, 24,0], ""),
    ("Ladakh",               [None,None, None,None, None,None, None,None, None,None, None,None], "Non-endemic (no cases reported/applicable)"),
    ("Lakshadweep",          [1,0, 67,0, 445,0, 513,0, 125,0, 49,0], ""),
    ("Puducherry",           [1625,1, 1673,3, 2790,2, 2128,0, 902,1, 277,0], ""),
]

OUT = RAW_DIR / "dengue_state_year_raw.csv"
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["state", "year", "cases", "deaths", "note"])
    for state, vals, note in ROWS:
        for i, year in enumerate(YEARS):
            cases, deaths = vals[2 * i], vals[2 * i + 1]
            w.writerow([state, year, cases if cases is not None else "", deaths if deaths is not None else "", note])

print(f"Wrote {OUT} ({len(ROWS)} states x {len(YEARS)} years)")
