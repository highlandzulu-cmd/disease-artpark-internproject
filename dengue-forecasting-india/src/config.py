from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
FIG_DIR = ROOT / "outputs" / "figures"
METRICS_DIR = ROOT / "outputs" / "metrics"

for d in [PROCESSED_DIR, FIG_DIR, METRICS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Canonical state name -> aliases seen across the three raw sources, so every
# source can be joined on one consistent key.
STATE_ALIASES = {
    "Andhra Pradesh": ["Andhra Pradesh", "ANDHRA PRADESH"],
    "Arunachal Pradesh": ["Arunachal Pradesh", "ARUNACHAL PRADESH"],
    "Assam": ["Assam", "ASSAM"],
    "Bihar": ["Bihar", "BIHAR"],
    "Chhattisgarh": ["Chhattisgarh", "CHHATTISGARH"],
    "Goa": ["Goa", "GOA"],
    "Gujarat": ["Gujarat", "GUJARAT"],
    "Haryana": ["Haryana", "HARYANA"],
    "Himachal Pradesh": ["Himachal Pradesh", "HIMACHAL PRADESH"],
    "Jharkhand": ["Jharkhand", "JHARKHAND"],
    "Karnataka": ["Karnataka", "KARNATAKA"],
    "Kerala": ["Kerala", "KERALA"],
    "Madhya Pradesh": ["Madhya Pradesh", "MADHYA PRADESH"],
    "Meghalaya": ["Meghalaya", "MEGHALAYA"],
    "Maharashtra": ["Maharashtra", "MAHARASHTRA"],
    "Manipur": ["Manipur", "MANIPUR"],
    "Mizoram": ["Mizoram", "MIZORAM"],
    "Nagaland": ["Nagaland", "NAGALAND"],
    "Odisha": ["Odisha", "ODISHA", "ORISSA"],
    "Punjab": ["Punjab", "PUNJAB"],
    "Rajasthan": ["Rajasthan", "RAJASTHAN"],
    "Sikkim": ["Sikkim", "SIKKIM"],
    "Tamil Nadu": ["Tamil Nadu", "TAMIL NADU"],
    "Tripura": ["Tripura", "TRIPURA"],
    "Telangana": ["Telangana", "TELANGANA"],
    "Uttar Pradesh": ["Uttar Pradesh", "UTTAR PRADESH"],
    "Uttarakhand": ["Uttarakhand", "UTTARAKHAND", "UTTRAKHAND"],
    "West Bengal": ["West Bengal", "WEST BENGAL"],
    "A&N Islands": ["A&N Islands", "Andaman and Nicobar Islands",
                     "ANDAMAN AND NICOBAR", "A & N ISLAND"],
    "Chandigarh": ["Chandigarh", "CHANDIGARH"],
    "Delhi": ["Delhi", "DELHI"],
    "Dadra and Nagar Haveli": ["Dadra and Nagar Haveli", "Dadra & Nagar Haveli",
                               "DADRA AND NAGAR HAVELI", "D&N HAVELI"],
    "Daman and Diu": ["Daman and Diu", "Daman & Diu", "DAMAN AND DIU", "DAMAN & DIU"],
    "Jammu and Kashmir": ["Jammu and Kashmir", "J&K", "J & K"],
    "Ladakh": ["Ladakh", "LADAKH"],
    "Lakshadweep": ["Lakshadweep", "LAKSHADWEEP"],
    "Puducherry": ["Puducherry", "PUDUCHERRY"],
}

ALIAS_TO_CANONICAL = {
    alias: canon for canon, aliases in STATE_ALIASES.items() for alias in aliases
}

# States/UTs excluded from modelling: no case data ever reported as endemic (Ladakh),
# or absent from the socio-economic indicator source (small UTs not covered there).
STATES_WITHOUT_SOCIOECONOMIC_COVERAGE = [
    "A&N Islands", "Chandigarh", "Dadra and Nagar Haveli", "Daman and Diu",
    "Ladakh", "Lakshadweep", "Puducherry",
]

# A handful of indicators (out of 42 in the source) chosen as plausible dengue
# risk correlates: economic development, sanitation/water-storage practice,
# healthcare access/infrastructure. All values are cross-state RANKS (1 = best)
# as published by the source, not raw magnitudes.
SOCIOECONOMIC_INDICATORS = {
    "1": "rank_percapita_nsdp",
    "9": "rank_literacy_rate",
    "11": "rank_infant_mortality",
    "28": "rank_latrine_access",
    "29": "rank_safe_drinking_water",
    "24": "rank_unemployment",
}

FULL_YEARS = list(range(2015, 2026))  # 2026 excluded: partial year (Jan-Apr only)
