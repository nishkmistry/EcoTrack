"""
Incremental Auto-Sync Service for EcoTrack.
Automatically fetches recent OpenAQ v3 multi-pollutant observations (pm25, pm10,
no2, so2, co, o3) and updates MongoDB time-series collections + summaries
without duplicating existing records.
"""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAQ_BASE = "https://api.openaq.org/v3"
SUPPORTED_POLLUTANTS = {"pm25", "pm10", "no2", "so2", "co", "o3"}

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "wind_direction_10m",
    "precipitation",
    "surface_pressure",
]


def _get_latest_station_timestamps(db) -> dict[tuple[str, str], datetime]:
    """Return latest stored timestamp per (station_id, pollutant)."""
    pipeline = [
        {"$group": {"_id": {"station_id": "$metadata.station_id", "pollutant": "$pollutant"}, "max_ts": {"$max": "$timestamp"}}}
    ]
    latest = {}
    for doc in db.pollution_readings.aggregate(pipeline):
        key = (doc["_id"]["station_id"], doc["_id"]["pollutant"])
        ts = doc["max_ts"]
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        latest[key] = ts
    return latest


def sync_openaq_recent(db, lookback_hours: int = 48) -> dict:
    """Fetch recent hourly OpenAQ v3 readings for all active stations in MongoDB."""
    api_key = os.getenv("OPENAQ_API_KEY", "").strip()
    if not api_key or api_key == "your_openaq_api_key_here":
        return {"status": "skipped", "reason": "OPENAQ_API_KEY not configured", "inserted": 0}

    now = datetime.now(timezone.utc)
    default_from = now - timedelta(hours=lookback_hours)
    headers = {"X-API-Key": api_key}

    stations = list(db.stations.find({"source": "OpenAQ"}))
    if not stations:
        return {"status": "skipped", "reason": "No OpenAQ stations in MongoDB", "inserted": 0}

    latest_map = _get_latest_station_timestamps(db)
    new_docs = []
    station_param_updates = []

    for st in stations:
        oaq_id = st.get("source_station_id")
        if not oaq_id:
            continue
        try:
            resp = requests.get(f"{OPENAQ_BASE}/locations/{oaq_id}", headers=headers, timeout=20)
            if resp.status_code != 200:
                continue
            results = resp.json().get("results", [])
            if not results:
                continue
            sensors = results[0].get("sensors", [])
        except Exception:
            continue

        found_params = set(st.get("parameters", []))
        for sensor in sensors:
            param = sensor.get("parameter") or {}
            p_name = (param.get("name") or "").lower()
            if p_name not in SUPPORTED_POLLUTANTS:
                continue
            found_params.add(p_name)

            last_ts = latest_map.get((st["_id"], p_name), default_from)
            dt_from = (last_ts + timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
            dt_to = now.strftime("%Y-%m-%dT%H:%M:%SZ")

            try:
                h_resp = requests.get(
                    f"{OPENAQ_BASE}/sensors/{sensor['id']}/hours",
                    headers=headers,
                    params={"datetime_from": dt_from, "datetime_to": dt_to, "limit": 1000, "page": 1},
                    timeout=20,
                )
                if h_resp.status_code != 200:
                    continue
                items = h_resp.json().get("results", [])
            except Exception:
                continue

            for item in items:
                val = item.get("value")
                utc_str = ((item.get("period") or {}).get("datetimeFrom") or {}).get("utc")
                if val is None or val < 0 or not utc_str:
                    continue
                ts = datetime.fromisoformat(utc_str.replace("Z", "+00:00"))
                if ts <= last_ts:
                    continue
                new_docs.append(
                    {
                        "timestamp": ts,
                        "metadata": {
                            "station_id": st["_id"],
                            "location_id": st["location_id"],
                            "source": "OpenAQ",
                            "sensor_id": int(sensor["id"]),
                        },
                        "pollutant": p_name,
                        "value": float(val),
                        "unit": param.get("units", "µg/m³"),
                        "quality_flag": "flagged" if (item.get("flagInfo") or {}).get("hasFlags") else "valid",
                    }
                )

        if found_params != set(st.get("parameters", [])):
            station_param_updates.append(
                UpdateOne({"_id": st["_id"]}, {"$set": {"parameters": sorted(found_params)}})
            )

    if station_param_updates:
        db.stations.bulk_write(station_param_updates)

    if new_docs:
        db.pollution_readings.insert_many(new_docs, ordered=False)
        # Refresh pollution_summaries via $merge
        db.pollution_readings.aggregate(
            [
                {"$match": {"pollutant": "pm25"}},
                {
                    "$group": {
                        "_id": "$metadata.location_id",
                        "avg_pm25": {"$avg": "$value"},
                        "max_pm25": {"$max": "$value"},
                        "min_pm25": {"$min": "$value"},
                        "total_readings": {"$sum": 1},
                    }
                },
                {"$merge": {"into": "pollution_summaries", "on": "_id", "whenMatched": "replace", "whenNotMatched": "insert"}},
            ]
        )

    db.ingestion_jobs.insert_one(
        {
            "job_type": "auto_sync_openaq",
            "status": "completed",
            "pollution_records_loaded": len(new_docs),
            "completed_at": now,
        }
    )
    return {"status": "ok", "inserted": len(new_docs), "synced_at": now.isoformat()}


def _get_latest_weather_timestamps(db) -> dict[tuple[str, str], datetime]:
    """Return latest stored weather timestamp per (location_id, source)."""
    pipeline = [
        {
            "$group": {
                "_id": {"location_id": "$metadata.location_id", "source": "$metadata.source"},
                "max_ts": {"$max": "$timestamp"},
            }
        }
    ]
    latest = {}
    for doc in db.weather_readings.aggregate(pipeline):
        key = (doc["_id"]["location_id"], doc["_id"]["source"])
        ts = doc["max_ts"]
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        latest[key] = ts
    return latest


def sync_weather_recent(db, past_days: int = 3) -> dict:
    """Fetch recent hourly weather for every tracked location via Open-Meteo's
    forecast API (which also serves the last few days of actual observations via
    `past_days`, unlike the ERA5 archive endpoint which lags ~5 days). No API key
    required. Skips records already stored for a given (location_id, source, hour)."""
    now = datetime.now(timezone.utc)
    locations = list(db.locations.find({}, {"name": 1, "coordinates": 1}))
    if not locations:
        return {"status": "skipped", "reason": "No locations in MongoDB", "inserted": 0}

    latest_map = _get_latest_weather_timestamps(db)
    source = "Open-Meteo"
    new_docs = []
    failures = []

    for loc in locations:
        loc_id = loc["_id"]
        try:
            lon, lat = loc["coordinates"]["coordinates"]
        except (KeyError, TypeError, ValueError):
            continue

        last_ts = latest_map.get((loc_id, source), now - timedelta(days=past_days))

        try:
            resp = requests.get(
                OPEN_METEO_FORECAST_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "hourly": ",".join(WEATHER_HOURLY_VARS),
                    "past_days": past_days,
                    "forecast_days": 1,
                    "timezone": "UTC",
                },
                timeout=20,
            )
            if resp.status_code != 200:
                failures.append({"location_id": loc_id, "error": f"HTTP {resp.status_code}"})
                continue
            hourly = resp.json().get("hourly", {})
        except Exception as exc:
            failures.append({"location_id": loc_id, "error": str(exc)})
            continue

        times = hourly.get("time", [])
        for i, t in enumerate(times):
            ts = datetime.fromisoformat(t).replace(tzinfo=timezone.utc)
            if ts <= last_ts:
                continue

            def _val(var):
                vals = hourly.get(var, [])
                return vals[i] if i < len(vals) else None

            temp = _val("temperature_2m")
            if temp is None:
                continue
            new_docs.append(
                {
                    "timestamp": ts,
                    "metadata": {"location_id": loc_id, "source": source, "dataset": "forecast_api"},
                    "temperature": float(temp),
                    "humidity": float(_val("relative_humidity_2m") or 0),
                    "wind_speed": float(_val("wind_speed_10m") or 0),
                    "wind_direction": float(_val("wind_direction_10m") or 0),
                    "precipitation": float(_val("precipitation") or 0),
                    "pressure": float(_val("surface_pressure") or 0),
                    "is_model_reanalysis": False,
                }
            )

    if new_docs:
        db.weather_readings.insert_many(new_docs, ordered=False)

    db.ingestion_jobs.insert_one(
        {
            "job_type": "auto_sync_weather",
            "status": "completed" if not failures else "completed_with_errors",
            "weather_records_loaded": len(new_docs),
            "failures": failures,
            "completed_at": now,
        }
    )
    return {"status": "ok", "inserted": len(new_docs), "failures": failures, "synced_at": now.isoformat()}


def sync_all(db) -> dict:
    """Run both pollution and weather incremental syncs and return a combined report."""
    pollution_result = sync_openaq_recent(db)
    weather_result = sync_weather_recent(db)
    return {"pollution": pollution_result, "weather": weather_result}
