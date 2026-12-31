"""
OpenAQ v3 Hourly Multi-Pollutant Ingestion Script for EcoTrack.
Fetches real hourly PM2.5, PM10, NO2, SO2, CO, and O3 observations from active
Indian monitoring stations for the target date range and saves raw JSON +
normalized CSV with provenance.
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
DEFAULT_POLLUTANTS = ["pm25", "pm10", "no2", "so2", "co", "o3"]
MAX_RETRIES = 5


def _get_json_with_retry(url: str, headers: dict, params: dict | None = None) -> dict:
    """HTTP GET with bounded retries, Retry-After support, and exponential backoff."""
    delay = 2.0
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=30)
            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
                print(f"    [429 rate limit] waiting {wait:.1f}s (attempt {attempt}/{MAX_RETRIES})...")
                time.sleep(wait)
                delay = min(delay * 2, 60.0)
                continue
            if 500 <= resp.status_code < 600:
                print(f"    [HTTP {resp.status_code}] retrying in {delay:.1f}s (attempt {attempt}/{MAX_RETRIES})...")
                time.sleep(delay)
                delay = min(delay * 2, 60.0)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            if attempt == MAX_RETRIES:
                raise
            print(f"    [network error: {exc}] retrying in {delay:.1f}s (attempt {attempt}/{MAX_RETRIES})...")
            time.sleep(delay)
            delay = min(delay * 2, 60.0)
    raise RuntimeError(f"Failed to fetch {url} after {MAX_RETRIES} attempts.")


def get_target_pollutants() -> list[str]:
    raw = os.getenv("ECOTRACK_POLLUTANTS", "")
    if raw.strip():
        return [p.strip().lower() for p in raw.split(",") if p.strip()]
    return list(DEFAULT_POLLUTANTS)


def get_active_sensors(
    api_key: str,
    audit_csv: Path,
    target_pollutants: list[str],
    max_stations_per_city: int = 3,
) -> list[dict]:
    """Select active stations per city (prioritizing multi-pollutant coverage and recency)
    and resolve one sensor per target pollutant."""
    df = pd.read_csv(audit_csv)
    target_set = set(target_pollutants)

    def _coverage_score(params_str: str) -> int:
        if not isinstance(params_str, str):
            return 0
        available = {p.strip().lower() for p in params_str.split(",") if p.strip()}
        return len(available & target_set)

    df = df.copy()
    df["coverage_score"] = df["parameters"].apply(_coverage_score)
    df = df[df["coverage_score"] > 0].copy()
    df["datetime_last_dt"] = pd.to_datetime(df["datetime_last"], utc=True, errors="coerce")
    df = df.sort_values(
        ["city", "coverage_score", "datetime_last_dt"],
        ascending=[True, False, False],
    )

    headers = {"X-API-Key": api_key}
    selected = []

    for city, group in df.groupby("city"):
        station_count = 0
        for _, row in group.iterrows():
            if station_count >= max_stations_per_city:
                break
            loc_id = int(row["openaq_location_id"])
            try:
                payload = _get_json_with_retry(f"{OPENAQ_BASE}/locations/{loc_id}", headers=headers)
            except Exception as exc:
                print(f"  Skipping location {loc_id} ({city}): {exc}")
                continue

            results = payload.get("results", [])
            if not results:
                continue
            sensors = results[0].get("sensors", [])

            matched_for_station = 0
            seen_params = set()
            for sensor in sensors:
                param = sensor.get("parameter") or {}
                param_name = (param.get("name") or "").lower()
                if param_name not in target_set or param_name in seen_params:
                    continue
                seen_params.add(param_name)
                selected.append(
                    {
                        "location_id": row["location_id"],
                        "city": city,
                        "openaq_location_id": loc_id,
                        "station_name": row["station_name"],
                        "latitude": row["latitude"],
                        "longitude": row["longitude"],
                        "sensor_id": sensor["id"],
                        "pollutant": param_name,
                        "parameter_id": param.get("id"),
                        "unit": param.get("units", "µg/m³"),
                    }
                )
                matched_for_station += 1

            if matched_for_station > 0:
                station_count += 1
            time.sleep(0.2)

    return selected


def fetch_sensor_hours(
    api_key: str,
    sensor_meta: dict,
    start_iso: str,
    end_iso: str,
    raw_dir: Path,
) -> list[dict]:
    """Fetch hourly aggregated measurements for a single OpenAQ v3 sensor."""
    headers = {"X-API-Key": api_key}
    sensor_id = sensor_meta["sensor_id"]
    all_results = []
    page = 1
    limit = 1000

    while True:
        params = {
            "datetime_from": start_iso,
            "datetime_to": end_iso,
            "limit": limit,
            "page": page,
        }
        payload = _get_json_with_retry(
            f"{OPENAQ_BASE}/sensors/{sensor_id}/hours",
            headers=headers,
            params=params,
        )
        results = payload.get("results", [])
        if not results:
            break
        all_results.extend(results)
        if len(results) < limit:
            break
        page += 1
        time.sleep(0.2)

    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"openaq_sensor_{sensor_id}_{sensor_meta['pollutant']}.json"
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"meta": sensor_meta, "results": all_results}, f, indent=2)

    records = []
    ingested_at = datetime.now(timezone.utc).isoformat()
    for item in all_results:
        period = item.get("period") or {}
        dt_from = period.get("datetimeFrom") or {}
        utc_ts = dt_from.get("utc")
        local_ts = dt_from.get("local")
        val = item.get("value")
        if utc_ts is None or val is None:
            continue
        param = item.get("parameter") or {}
        coverage = item.get("coverage") or {}
        flag_info = item.get("flagInfo") or {}
        records.append(
            {
                "timestamp": utc_ts,
                "local_timestamp": local_ts,
                "location_id": sensor_meta["location_id"],
                "city": sensor_meta["city"],
                "openaq_location_id": sensor_meta["openaq_location_id"],
                "station_name": sensor_meta["station_name"],
                "latitude": sensor_meta["latitude"],
                "longitude": sensor_meta["longitude"],
                "sensor_id": sensor_id,
                "pollutant": (param.get("name") or sensor_meta["pollutant"]).lower(),
                "value": float(val),
                "unit": param.get("units") or sensor_meta["unit"],
                "coverage_percent": coverage.get("percentComplete"),
                "has_flags": bool(flag_info.get("hasFlags", False)),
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

    target_pollutants = get_target_pollutants()
    max_per_city = int(os.getenv("ECOTRACK_MAX_STATIONS_PER_CITY", "3"))
    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")
    start_iso = f"{start_date}T00:00:00Z"
    end_iso = f"{end_date}T23:59:59Z"

    print(f"Target pollutants: {', '.join(target_pollutants)}")
    print(f"Selecting up to {max_per_city} active stations per city...")
    sensors = get_active_sensors(api_key, audit_csv, target_pollutants, max_stations_per_city=max_per_city)
    print(f"Selected {len(sensors)} sensors across target cities.")

    raw_dir = BASE_DIR / "data" / "raw" / "openaq"
    all_records = []
    for idx, s in enumerate(sensors, 1):
        print(f"[{idx}/{len(sensors)}] {s['city']} - {s['station_name']} | {s['pollutant'].upper()} (sensor {s['sensor_id']})...")
        try:
            recs = fetch_sensor_hours(api_key, s, start_iso, end_iso, raw_dir)
            print(f"  -> {len(recs)} hourly {s['pollutant'].upper()} records")
            all_records.extend(recs)
        except Exception as exc:
            print(f"  ERROR fetching sensor {s['sensor_id']} ({s['pollutant']}): {exc}")
        time.sleep(0.15)

    if all_records:
        df = pd.DataFrame(all_records)
        out_path = BASE_DIR / "data" / "processed" / f"openaq_pollution_{start_date}_{end_date}.csv"
        df.to_csv(out_path, index=False)
        print(f"\nSaved {len(df)} total OpenAQ records to {out_path}")
        print("\nRecords by pollutant:")
        print(df.groupby("pollutant")["value"].agg(["count", "mean", "min", "max"]).round(2).to_string())
    else:
        print("\nWARNING: No hourly records retrieved for the selected date range.")


if __name__ == "__main__":
    main()
