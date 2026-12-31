"""
NASA POWER Meteorological Ingestion Script for EcoTrack.
Fetches historical daily meteorological data from NASA POWER API
for target Indian cities and saves raw JSON + processed CSV with provenance.
"""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd

NASA_PARAMS = ["T2M", "RH2M", "WS10M", "WD10M", "PRECTOTCORR", "PS"]
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"


def geocode_city(city_name: str) -> dict:
    resp = requests.get(GEOCODE_URL, params={"name": city_name, "count": 1, "language": "en", "format": "json"}, timeout=15)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        raise ValueError(f"City '{city_name}' not found.")
    p = results[0]
    return {"id": f"LOC_{p['id']}", "name": p["name"], "state": p.get("admin1", ""), "lat": float(p["latitude"]), "lon": float(p["longitude"])}


def fetch_nasa_power_daily(
    location_id: str,
    city_info: dict,
    start_date: str,
    end_date: str,
    raw_dir: Path,
) -> pd.DataFrame:
    """Fetch daily meteorological data from NASA POWER API."""
    params = {
        "parameters": ",".join(NASA_PARAMS),
        "community": "RE",
        "longitude": city_info["lon"],
        "latitude": city_info["lat"],
        "start": start_date.replace("-", ""),
        "end": end_date.replace("-", ""),
        "format": "JSON",
    }
    resp = requests.get(NASA_POWER_URL, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()

    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"nasa_power_{location_id}_{start_date}_{end_date}.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    param_data = payload.get("properties", {}).get("parameter", {})
    if not param_data or "T2M" not in param_data:
        return pd.DataFrame()

    dates = sorted(param_data["T2M"].keys())
    ingested_at = datetime.now(timezone.utc).isoformat()
    rows = []
    for d in dates:
        t2m = param_data.get("T2M", {}).get(d, -999)
        if t2m == -999:
            continue
        rows.append(
            {
                "timestamp": pd.to_datetime(d, format="%Y%m%d", utc=True),
                "location_id": location_id,
                "city": city_info["name"],
                "temperature": float(t2m),
                "humidity": float(param_data.get("RH2M", {}).get(d, 0)),
                "wind_speed": float(param_data.get("WS10M", {}).get(d, 0)),
                "wind_direction": float(param_data.get("WD10M", {}).get(d, 0)),
                "precipitation": float(param_data.get("PRECTOTCORR", {}).get(d, 0)),
                "pressure": float(param_data.get("PS", {}).get(d, 0)) * 10.0,  # kPa -> hPa
                "source": "NASA POWER",
                "dataset": "MERRA2",
                "is_model_reanalysis": True,
                "ingested_at": ingested_at,
            }
        )
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="Fetch NASA POWER daily weather for any city.")
    parser.add_argument("--city", nargs="+", required=True, help="City name(s) to fetch")
    args = parser.parse_args()

    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")

    base_dir = Path(__file__).resolve().parent.parent
    raw_dir = base_dir / "data" / "raw" / "nasa"
    processed_dir = base_dir / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    all_dfs = []
    for city_name in args.city:
        info = geocode_city(city_name)
        loc_id = info["id"]
        print(f"Fetching NASA POWER data for {info['name']} ({loc_id})...")
        df = fetch_nasa_power_daily(loc_id, info, start_date, end_date, raw_dir)
        print(f"  -> {len(df)} daily records retrieved.")
        if not df.empty:
            all_dfs.append(df)

    if all_dfs:
        combined = pd.concat(all_dfs, ignore_index=True)
        out_path = processed_dir / f"nasa_power_weather_{start_date}_{end_date}.csv"
        combined.to_csv(out_path, index=False)
        print(f"Saved combined NASA POWER dataset to {out_path} ({len(combined)} rows).")


if __name__ == "__main__":
    main()
