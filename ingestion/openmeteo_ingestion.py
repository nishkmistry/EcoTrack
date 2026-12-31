"""
Open-Meteo Historical Weather Ingestion Script for EcoTrack.
Fetches hourly meteorological data (ERA5 reanalysis) for target Indian cities
and saves raw JSON/CSV with provenance metadata.
"""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd

HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "precipitation",
    "surface_pressure",
]

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_openmeteo_hourly(
    location_id: str,
    city_info: dict,
    start_date: str,
    end_date: str,
    raw_dir: Path,
) -> pd.DataFrame:
    """Fetch hourly weather data from Open-Meteo Archive API and return a DataFrame."""
    params = {
        "latitude": city_info["lat"],
        "longitude": city_info["lon"],
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ",".join(HOURLY_VARS),
        "timezone": "UTC",
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()

    # Preserve raw source data
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"openmeteo_{location_id}_{start_date}_{end_date}.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    hourly = payload.get("hourly", {})
    df = pd.DataFrame(hourly)
    if df.empty:
        return df

    df.rename(
        columns={
            "time": "timestamp",
            "temperature_2m": "temperature",
            "relative_humidity_2m": "humidity",
            "wind_speed_10m": "wind_speed",
            "wind_direction_10m": "wind_direction",
            "surface_pressure": "pressure",
        },
        inplace=True,
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["location_id"] = location_id
    df["city"] = city_info["name"]
    df["source"] = "Open-Meteo"
    df["dataset"] = "ERA5"
    df["is_model_reanalysis"] = True
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()
    return df


def main():
    parser = argparse.ArgumentParser(description="Fetch Open-Meteo hourly weather for any city.")
    parser.add_argument("--city", nargs="+", required=True, help="City name(s) to fetch")
    args = parser.parse_args()

    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")

    base_dir = Path(__file__).resolve().parent.parent
    raw_dir = base_dir / "data" / "raw" / "openmeteo"
    processed_dir = base_dir / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    all_dfs = []
    for city_name in args.city:
        geo = requests.get("https://geocoding-api.open-meteo.com/v1/search", params={"name": city_name, "count": 1, "language": "en", "format": "json"}, timeout=15).json().get("results", [])
        if not geo:
            print(f"City '{city_name}' not found, skipping.")
            continue
        p = geo[0]
        loc_id = f"LOC_{p['id']}"
        info = {"name": p["name"], "state": p.get("admin1", ""), "lat": float(p["latitude"]), "lon": float(p["longitude"])}
        print(f"Fetching Open-Meteo data for {info['name']} ({loc_id})...")
        df = fetch_openmeteo_hourly(loc_id, info, start_date, end_date, raw_dir)
        print(f"  -> {len(df)} hourly records retrieved.")
        if not df.empty:
            all_dfs.append(df)

    if all_dfs:
        combined = pd.concat(all_dfs, ignore_index=True)
        out_path = processed_dir / f"openmeteo_weather_{start_date}_{end_date}.csv"
        combined.to_csv(out_path, index=False)
        print(f"Saved combined weather dataset to {out_path} ({len(combined)} rows).")


if __name__ == "__main__":
    main()
