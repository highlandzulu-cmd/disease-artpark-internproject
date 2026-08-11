"""
Transcribes 2011 Census of India population, population density, and urban
population share by state/UT.

Source: Census of India 2011, as tabulated on
https://en.wikipedia.org/wiki/List_of_states_and_union_territories_of_India_by_population
(Retrieved 2026-08-11.)

Used as the demographic layer for the dengue forecasting panel: population
density and urbanisation are established structural risk factors for Aedes
mosquito breeding and dengue transmission.
"""
import csv
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# state, population_2011, density_per_sqkm, urban_pct
ROWS = [
    ("Uttar Pradesh", 199812341, 828, 22.27),
    ("Bihar", 104099452, 1102, 11.29),
    ("Maharashtra", 112374333, 365, 45.22),
    ("West Bengal", 91276115, 1029, 31.87),
    ("Madhya Pradesh", 72626809, 236, 27.63),
    ("Rajasthan", 68548437, 201, 24.87),
    ("Tamil Nadu", 72147030, 555, 48.40),
    ("Karnataka", 61095297, 319, 38.67),
    ("Gujarat", 60439692, 308, 42.60),
    ("Andhra Pradesh", 49577103, 303, 29.47),
    ("Odisha", 41974219, 269, 16.69),
    ("Telangana", 35003674, 312, 38.88),
    ("Kerala", 33406061, 859, 47.70),
    ("Jharkhand", 32988134, 414, 24.05),
    ("Assam", 31205576, 398, 14.10),
    ("Punjab", 27743338, 551, 37.48),
    ("Chhattisgarh", 25545198, 189, 23.24),
    ("Haryana", 25351462, 573, 34.88),
    ("Delhi", 16787941, 11297, 97.50),
    ("Jammu and Kashmir", 12267032, 297, 26.11),
    ("Uttarakhand", 10086292, 189, 30.23),
    ("Himachal Pradesh", 6864602, 123, 10.03),
    ("Tripura", 3673917, 350, 26.17),
    ("Meghalaya", 2966889, 132, 20.07),
    ("Manipur", 2570390, 122, 30.21),
    ("Nagaland", 1978502, 119, 28.86),
    ("Goa", 1458545, 394, 62.17),
    ("Arunachal Pradesh", 1383727, 17, 22.94),
    ("Puducherry", 1247953, 2598, 68.33),
    ("Mizoram", 1097206, 52, 52.11),
    ("Chandigarh", 1055450, 9252, 97.25),
    ("Sikkim", 610577, 86, 25.15),
    ("Dadra and Nagar Haveli", 343709, 698, 46.62),
    ("Daman and Diu", 242911, 2169, 75.16),
    ("A&N Islands", 380581, 46, 37.70),
    ("Ladakh", 274000, 3, 84.00),
    ("Lakshadweep", 64473, 2013, 78.07),
]

OUT = RAW_DIR / "census2011_demographics_raw.csv"
with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["state", "population_2011", "density_per_sqkm_2011", "urban_pct_2011"])
    for row in ROWS:
        w.writerow(row)

print(f"Wrote {OUT} ({len(ROWS)} states/UTs)")
