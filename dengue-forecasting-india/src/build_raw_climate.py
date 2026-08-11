"""
Fetches monthly precipitation, temperature and relative humidity for each
Indian state (2015-2025) from NASA POWER (power.larc.nasa.gov), a free,
no-key-required climate reanalysis API, using one representative lat/lon
point per state (its capital city) as a practical proxy for state-level
climate.

Rainfall, temperature and humidity are established drivers of Aedes
mosquito breeding and dengue transmission, and were entirely absent from
the first version of this pipeline.

Source: https://power.larc.nasa.gov/docs/services/api/temporal/monthly/
"""
import time
import urllib.request
import json
import csv
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# One representative point per state/UT: capital city (lat, lon).
STATE_COORDS = {
    "Andhra Pradesh": (16.5062, 80.6480),       # Amaravati/Vijayawada
    "Arunachal Pradesh": (27.0844, 93.6053),    # Itanagar
    "Assam": (26.1445, 91.7362),                # Guwahati
    "Bihar": (25.5941, 85.1376),                # Patna
    "Chhattisgarh": (21.2514, 81.6296),         # Raipur
    "Goa": (15.4909, 73.8278),                  # Panaji
    "Gujarat": (23.2156, 72.6369),              # Gandhinagar
    "Haryana": (30.7333, 76.7794),              # Chandigarh (shared)
    "Himachal Pradesh": (31.1048, 77.1734),     # Shimla
    "Jharkhand": (23.3441, 85.3096),            # Ranchi
    "Karnataka": (12.9716, 77.5946),            # Bengaluru
    "Kerala": (8.5241, 76.9366),                # Thiruvananthapuram
    "Madhya Pradesh": (23.2599, 77.4126),       # Bhopal
    "Meghalaya": (25.5788, 91.8933),            # Shillong
    "Maharashtra": (19.0760, 72.8777),          # Mumbai
    "Manipur": (24.8170, 93.9368),              # Imphal
    "Mizoram": (23.7271, 92.7176),              # Aizawl
    "Nagaland": (25.6751, 94.1086),             # Kohima
    "Odisha": (20.2961, 85.8245),               # Bhubaneswar
    "Punjab": (30.7333, 76.7794),               # Chandigarh (shared)
    "Rajasthan": (26.9124, 75.7873),            # Jaipur
    "Sikkim": (27.3389, 88.6065),               # Gangtok
    "Tamil Nadu": (13.0827, 80.2707),           # Chennai
    "Tripura": (23.8315, 91.2868),              # Agartala
    "Telangana": (17.3850, 78.4867),            # Hyderabad
    "Uttar Pradesh": (26.8467, 80.9462),        # Lucknow
    "Uttarakhand": (30.3165, 78.0322),          # Dehradun
    "West Bengal": (22.5726, 88.3639),          # Kolkata
    "A&N Islands": (11.6234, 92.7265),          # Port Blair
    "Chandigarh": (30.7333, 76.7794),
    "Delhi": (28.6139, 77.2090),
    "Dadra and Nagar Haveli": (20.1809, 73.0169),  # Silvassa
    "Daman and Diu": (20.3974, 72.8328),
    "Jammu and Kashmir": (34.0837, 74.7973),    # Srinagar
    "Ladakh": (34.1526, 77.5771),               # Leh
    "Lakshadweep": (10.5667, 72.6417),          # Kavaratti
    "Puducherry": (11.9416, 79.8083),
}

MONSOON_MONTHS = {"06", "07", "08", "09"}


def fetch_state(state, lat, lon, start_year, end_year, retries=3):
    url = (
        "https://power.larc.nasa.gov/api/temporal/monthly/point"
        f"?parameters=PRECTOTCORR,T2M,RH2M&community=AG"
        f"&longitude={lon}&latitude={lat}&start={start_year}&end={end_year}&format=JSON"
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.loads(resp.read())
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(2)


def build_climate(start_year=2015, end_year=2025):
    rows = []
    for i, (state, (lat, lon)) in enumerate(STATE_COORDS.items()):
        print(f"[{i+1}/{len(STATE_COORDS)}] Fetching {state} ({lat},{lon})...")
        data = fetch_state(state, lat, lon, start_year, end_year)
        params = data["properties"]["parameter"]
        precip, temp, rh = params["PRECTOTCORR"], params["T2M"], params["RH2M"]

        by_year = {}
        for key in precip:
            if key.endswith("13"):  # annual summary rows, skip (use monthly only)
                continue
            year, month = int(key[:4]), key[4:6]
            by_year.setdefault(year, {"months": [], "precip": [], "temp": [], "rh": [],
                                        "monsoon_precip": [], "monsoon_temp": []})
            p, t, h = precip[key], temp[key], rh[key]
            by_year[year]["precip"].append(p)
            by_year[year]["temp"].append(t)
            by_year[year]["rh"].append(h)
            if month in MONSOON_MONTHS:
                by_year[year]["monsoon_precip"].append(p)
                by_year[year]["monsoon_temp"].append(t)

        for year, v in by_year.items():
            if year < start_year or year > end_year:
                continue
            rows.append({
                "state": state,
                "year": year,
                "annual_rainfall_mm": sum(v["precip"]) * 30.44,  # mm/day avg -> approx monthly total
                "annual_avg_temp_c": sum(v["temp"]) / len(v["temp"]) if v["temp"] else None,
                "annual_avg_humidity_pct": sum(v["rh"]) / len(v["rh"]) if v["rh"] else None,
                "monsoon_rainfall_mm": sum(v["monsoon_precip"]) * 30.44 if v["monsoon_precip"] else None,
                "monsoon_avg_temp_c": sum(v["monsoon_temp"]) / len(v["monsoon_temp"]) if v["monsoon_temp"] else None,
            })
        time.sleep(0.3)  # be polite to the API

    out = RAW_DIR / "climate_state_year.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "state", "year", "annual_rainfall_mm", "annual_avg_temp_c",
            "annual_avg_humidity_pct", "monsoon_rainfall_mm", "monsoon_avg_temp_c",
        ])
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    build_climate()
