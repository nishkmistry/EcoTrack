"""
OpenAQ v3 Hourly Pollution Ingestion Script for EcoTrack.
Fetches real hourly PM2.5 observations from active Indian monitoring stations
for the target date range and saves raw JSON + normalized CSV with provenance.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAQ_BASE = "https://api.openaq.org/v3"


def get_active_pm25_sensors(api_key: str, audit_csv: Path, max_per_city: int = 3) -> list[dict]:
    """Select active PM2.5 stations from the audit CSV and resolve their PM2.5 sensor IDs."""
    df = pd.read_csv(audit_csv)
    df = df[df["has_pm25"] == True].copy()
    df["datetime_last_dt"] = pd.to_datetime(df["datetime_last"], utc=True, errors="coerce")
    # Prefer stations with the most recent data
    df = df.sort_values(["city", "datetime_last_dt"], ascending=[True, False])

    headers = {"X-API-Key": api_key}
    selected = []

    for city, group in df.groupby("city"):
        count = 0
        for _, row in group.iterrows():
            if count >= max_per_city:
                break
            loc_id = int(row["openaq_location_id"])
            resp = requests.get(f"{OPENAQ_BASE}/locations/{loc_id}", headers=headers, timeout=30)
            if resp.status_code != 200:
                continue
            results = resp.json().get("results", [])
            if not results:
                continue
            sensors = results[0].get("sensors", [])
            pm25_sensors = [s for s in sensors if (s.get("parameter") or {}).get("name") == "pm25"]
            if not pm25_sensors:
                continue

            sensor = pm25_sensors[0]
            selected.append(
                {
                    "location_id": row["location_id"],
                    "city": city,
                    "openaq_location_id": loc_id,
                    "station_name": row["station_name"],
                    "latitude": row["latitude"],
                    "longitude": row["longitude"],
                    "sensor_id": sensor["id"],
                    "unit": (sensor.get("parameter") or {}).get("units", "µg/m³"),
                }
            )
            count += 1
            time.sleep(0.2)

    return selected


def fetch_sensor_hours(
    api_key: str,
    sensor_meta: dict,
    start_iso: str,
    end_iso: str,
    raw_dir: Path,
) -> list[dict]:
    """Fetch hourly aggregated PM2.5 measurements for a single sensor."""
    headers = {"X-API-Key": api_key}
    sensor_id = sensor_meta["sensor_id"]
    all_results = []
    page = 1

    while True:
        params = {
            "datetime_from": start_iso,
            "datetime_to": end_iso,
            "limit": 1000,
            "page": page,
        }
        resp = requests.get(f"{OPENAQ_BASE}/sensors/{sensor_id}/hours", headers=headers, params=params, timeout=30)
        if resp.status_code == 429:
            time.sleep(2)
            continue
        resp.raise_for_status()
        payload = resp.json()
        results = payload.get("results", [])
        if not results:
            break
        all_results.extend(results)
        if len(results) < 1000:
            break
        page += 1
        time.sleep(0.2)

    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"openaq_sensor_{sensor_id}.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"meta": sensor_meta, "results": all_results}, f, indent=2)

    records = []
    ingested_at = datetime.now(timezone.utc).isoformat()
    for item in all_results:
        period = item.get("period") or {}
        dt_from = (period.get("datetimeFrom") or {}).get("utc")
        val = item.get("value")
        if dt_from is None or val is None:
            continue
        records.append(
            {
                "timestamp": dt_from,
                "location_id": sensor_meta["location_id"],
                "city": sensor_meta["city"],
                "openaq_location_id": sensor_meta["openaq_location_id"],
                "station_name": sensor_meta["station_name"],
                "latitude": sensor_meta["latitude"],
                "longitude": sensor_meta["longitude"],
                "sensor_id": sensor_id,
                "pollutant": "pm25",
                "value": float(val),
                "unit": sensor_meta["unit"],
                "source": "OpenAQ",
                "ingested_at": ingested_at,
            }
        )
    return records


def main():
    api_key = os.getenv("OPENAQ_API_KEY", "").strip()
    if not api_key:
        print("ERROR: OPENAQ_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    audit_csv = BASE_DIR / "data" / "processed" / "openaq_station_audit.csv"
    if not audit_csv.exists():
        print("ERROR: Run openaq_audit.py first.", file=sys.stderr)
        sys.exit(1)

    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")
    start_iso = f"{start_date}T00:00:00Z"
    end_iso = f"{end_date}T23:59:59Z"

    print("Selecting active PM2.5 sensors per city...")
    sensors = get_active_pm25_sensors(api_key, audit_csv, max_per_city=3)
    print(f"Selected {len(sensors)} sensors across target cities.")

    raw_dir = BASE_DIR / "data" / "raw" / "openaq"
    all_records = []
    for s in sensors:
        print(f"Fetching {s['city']} - {s['station_name']} (sensor {s['sensor_id']})...")
        recs = fetch_sensor_hours(api_key, s, start_iso, end_iso, raw_dir)
        print(f"  -> {len(recs)} hourly PM2.5 records")
        all_records.extend(recs)

    if all_records:
        df = pd.DataFrame(all_records)
        out_path = BASE_DIR / "data" / "processed" / f"openaq_pm25_{start_date}_{end_date}.csv"
        df.to_csv(out_path, index=False)
        print(f"\nSaved {len(df)} total OpenAQ PM2.5 records to {out_path}")
    else:
        print("\nWARNING: No hourly PM2.5 records retrieved for the selected date range.")


if __name__ == "__main__":
    main()
