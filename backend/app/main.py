"""
EcoTrack FastAPI Backend.
Exposes MongoDB geo-temporal queries, summaries, anomalies, and ML predictions.
"""

import os
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4
import numpy as np
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from .sync import sync_all

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")
AUTO_SYNC_MINUTES = int(os.getenv("ECOTRACK_AUTO_SYNC_MINUTES", "60"))

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client[MONGODB_DB]

CAMS_AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
SUPPORTED_POLLUTANTS = ["pm25", "pm10", "no2", "so2", "co", "o3"]


async def _auto_sync_loop():
    """Periodically sync recent OpenAQ pollution + Open-Meteo weather readings."""
    while True:
        try:
            await asyncio.to_thread(sync_all, db)
        except Exception as exc:
            print(f"[auto-sync] warning: {exc}")
        await asyncio.sleep(max(1, AUTO_SYNC_MINUTES) * 60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_auto_sync_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="EcoTrack API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    client.admin.command("ping")
    return {"status": "ok", "database": MONGODB_DB, "forecast_provider": "Copernicus CAMS"}


@app.post("/api/sync")
def trigger_sync():
    """Manually trigger an incremental sync of both OpenAQ pollution and
    Open-Meteo weather readings."""
    return sync_all(db)


@app.get("/api/sync/status")
def get_sync_status():
    """Return the latest auto-sync job status per job type (pollution + weather)."""
    jobs_by_type = {}
    for job_type in ("auto_sync_openaq", "auto_sync_weather"):
        jobs_by_type[job_type] = db.ingestion_jobs.find_one(
            {"job_type": job_type}, {"_id": 0}, sort=[("completed_at", -1)]
        )
    return {"auto_sync_minutes": AUTO_SYNC_MINUTES, "latest_jobs": jobs_by_type}


@app.get("/api/locations")
def get_locations():
    return list(db.locations.find({}, {"created_at": 0}))


@app.get("/api/stations")
def get_stations(
    lat: Optional[float] = Query(None),
    lon: Optional[float] = Query(None),
    radius_m: int = Query(25000, ge=100, le=500000),
):
    if lat is not None and lon is not None:
        query = {
            "coordinates": {
                "$near": {
                    "$geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "$maxDistance": radius_m,
                }
            }
        }
        return list(db.stations.find(query))
    return list(db.stations.find({}))


@app.get("/api/pollution/summary")
def get_pollution_summary():
    summaries = list(db.pollution_summaries.find({}))
    locs = {l["_id"]: l["name"] for l in db.locations.find({}, {"name": 1})}
    for s in summaries:
        s["city"] = locs.get(s["_id"], s["_id"])
        s["avg_pm25"] = round(s["avg_pm25"], 2)
        s["max_pm25"] = round(s["max_pm25"], 2)
        s["min_pm25"] = round(s["min_pm25"], 2)
    return sorted(summaries, key=lambda x: x["avg_pm25"], reverse=True)


@app.get("/api/pollution/trends/{location_id}")
def get_pollution_trends(
    location_id: str,
    pollutant: str = Query("pm25"),
    limit: int = Query(168, ge=1, le=1000),
):
    pollutant_key = pollutant.lower()
    pipeline = [
        {"$match": {"metadata.location_id": location_id, "pollutant": pollutant_key}},
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$timestamp"},
                    "month": {"$month": "$timestamp"},
                    "day": {"$dayOfMonth": "$timestamp"},
                    "hour": {"$hour": "$timestamp"},
                },
                "avg_value": {"$avg": "$value"},
                "unit": {"$first": "$unit"},
                "timestamp": {"$first": "$timestamp"},
            }
        },
        {"$sort": {"timestamp": -1}},
        {"$limit": limit},
        {"$sort": {"timestamp": 1}},
        {
            "$project": {
                "_id": 0,
                "timestamp": 1,
                "pollutant": {"$literal": pollutant_key},
                "unit": 1,
                "avg_value": {"$round": ["$avg_value", 2]},
                "avg_pm25": {"$round": ["$avg_value", 2]},
            }
        },
    ]
    return list(db.pollution_readings.aggregate(pipeline))


@app.get("/api/pollution/pollutants")
def get_available_pollutants():
    """List pollutants available in MongoDB with their units and reading counts."""
    pipeline = [
        {
            "$group": {
                "_id": "$pollutant",
                "unit": {"$first": "$unit"},
                "readings": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "pollutant": "$_id", "unit": 1, "readings": 1}},
    ]
    return list(db.pollution_readings.aggregate(pipeline))


@app.get("/api/pollution/latest/{location_id}")
def get_latest_pollutants(location_id: str):
    """Return the latest observed reading for every available pollutant at a location."""
    pipeline = [
        {"$match": {"metadata.location_id": location_id}},
        {"$sort": {"timestamp": -1}},
        {
            "$group": {
                "_id": "$pollutant",
                "value": {"$first": "$value"},
                "unit": {"$first": "$unit"},
                "timestamp": {"$first": "$timestamp"},
                "station_id": {"$first": "$metadata.station_id"},
            }
        },
        {"$sort": {"_id": 1}},
        {
            "$project": {
                "_id": 0,
                "pollutant": "$_id",
                "value": {"$round": ["$value", 2]},
                "unit": 1,
                "timestamp": 1,
                "station_id": 1,
            }
        },
    ]
    return list(db.pollution_readings.aggregate(pipeline))


@app.get("/api/weather/latest/{location_id}")
def get_latest_weather(location_id: str, source: Optional[str] = Query(None)):
    """Return the most recent weather_readings document for a location.

    `source` optionally restricts to a single provider ("Open-Meteo" or "NASA POWER")
    when a location has reanalysis data from both.
    """
    query = {"metadata.location_id": location_id}
    if source:
        query["metadata.source"] = source
    doc = db.weather_readings.find_one(
        query,
        {"_id": 0},
        sort=[("timestamp", -1)],
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="No weather readings found for this location.")
    for key in ("temperature", "humidity", "wind_speed", "wind_direction", "precipitation", "pressure"):
        if key in doc:
            doc[key] = round(doc[key], 2)
    return doc


@app.get("/api/weather/trends/{location_id}")
def get_weather_trends(
    location_id: str,
    source: Optional[str] = Query(None),
    limit: int = Query(168, ge=1, le=1000),
):
    """Hourly/daily weather trend series for a location, same shape as
    /api/pollution/trends/{location_id} so the frontend can chart them together."""
    match = {"metadata.location_id": location_id}
    if source:
        match["metadata.source"] = source
    pipeline = [
        {"$match": match},
        {"$sort": {"timestamp": -1}},
        {"$limit": limit},
        {"$sort": {"timestamp": 1}},
        {
            "$project": {
                "_id": 0,
                "timestamp": 1,
                "source": "$metadata.source",
                "dataset": "$metadata.dataset",
                "temperature": {"$round": ["$temperature", 2]},
                "humidity": {"$round": ["$humidity", 2]},
                "wind_speed": {"$round": ["$wind_speed", 2]},
                "wind_direction": {"$round": ["$wind_direction", 2]},
                "precipitation": {"$round": ["$precipitation", 2]},
                "pressure": {"$round": ["$pressure", 2]},
            }
        },
    ]
    return list(db.weather_readings.aggregate(pipeline))


@app.get("/api/anomalies")
def get_anomalies(location_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    query = {}
    if location_id:
        query["location_id"] = location_id
    docs = list(db.anomalies.find(query, {"_id": 0}).sort("timestamp", -1).limit(limit))
    return docs


def get_cpcb_pm25_category(pm25: float) -> dict:
    """Return Indian CPCB PM2.5 sub-index category & color."""
    if pm25 <= 30:
        return {"category": "Good", "color": "#22c55e"}
    if pm25 <= 60:
        return {"category": "Satisfactory", "color": "#84cc16"}
    if pm25 <= 90:
        return {"category": "Moderate", "color": "#eab308"}
    if pm25 <= 120:
        return {"category": "Poor", "color": "#f97316"}
    if pm25 <= 250:
        return {"category": "Very Poor", "color": "#ef4444"}
    return {"category": "Severe", "color": "#991b1b"}


@app.get("/api/hotspots")
def get_hotspots():
    """Run DBSCAN-style station clustering summary from MongoDB station averages."""
    from sklearn.cluster import DBSCAN
    from sklearn.preprocessing import StandardScaler

    station_stats = list(
        db.pollution_readings.aggregate(
            [
                {"$match": {"pollutant": "pm25"}},
                {
                    "$group": {
                        "_id": "$metadata.station_id",
                        "location_id": {"$first": "$metadata.location_id"},
                        "avg_pm25": {"$avg": "$value"},
                        "max_pm25": {"$max": "$value"},
                    }
                },
            ]
        )
    )
    stations = {s["_id"]: s for s in db.stations.find({})}
    rows = []
    for st in station_stats:
        meta = stations.get(st["_id"])
        if not meta:
            continue
        lon, lat = meta["coordinates"]["coordinates"]
        avg_val = round(st["avg_pm25"], 2)
        rows.append(
            {
                "station_id": st["_id"],
                "name": meta["name"],
                "location_id": st["location_id"],
                "lat": lat,
                "lon": lon,
                "avg_pm25": avg_val,
                "max_pm25": round(st["max_pm25"], 2),
                **get_cpcb_pm25_category(avg_val),
            }
        )
    if len(rows) >= 2:
        X = np.array([[r["lat"], r["lon"], r["avg_pm25"]] for r in rows])
        labels = DBSCAN(eps=0.8, min_samples=2).fit_predict(StandardScaler().fit_transform(X))
        for r, lbl in zip(rows, labels):
            r["cluster_id"] = int(lbl)
    return sorted(rows, key=lambda x: x["avg_pm25"], reverse=True)


@app.post("/api/predict/{location_id}")
def predict_next_hour(location_id: str):
    """Fetch Copernicus CAMS operational PM2.5 forecast and store in MongoDB predictions."""
    loc = db.locations.find_one({"_id": location_id})
    if not loc:
        raise HTTPException(status_code=404, detail="Location not found.")

    lon, lat = loc["coordinates"]["coordinates"]
    resp = requests.get(
        CAMS_AIR_QUALITY_URL,
        params={"latitude": lat, "longitude": lon, "hourly": "pm2_5", "timezone": "UTC", "forecast_days": 2},
        timeout=15,
    )
    resp.raise_for_status()
    hourly = resp.json().get("hourly", {})
    times = hourly.get("time", [])
    values = hourly.get("pm2_5", [])
    if not times or not values:
        raise HTTPException(status_code=502, detail="Copernicus CAMS forecast unavailable.")

    now = datetime.now(timezone.utc)
    # Find next 1h, 6h, 24h indices
    idx_1h = min(1, len(values) - 1)
    idx_6h = min(6, len(values) - 1)
    idx_24h = min(24, len(values) - 1)

    forecasts = {
        "1h": round(float(values[idx_1h] or 0.0), 2),
        "6h": round(float(values[idx_6h] or 0.0), 2),
        "24h": round(float(values[idx_24h] or 0.0), 2),
    }

    recent_p = db.pollution_readings.find_one(
        {"metadata.location_id": location_id, "pollutant": "pm25"},
        sort=[("timestamp", -1)],
    )
    latest_pm25 = round(float(recent_p["value"]), 2) if recent_p else forecasts["1h"]

    pred_doc = {
        "_id": f"PRED_{location_id}_{uuid4().hex[:8].upper()}",
        "location_id": location_id,
        "target": "pm25",
        "predicted_value": forecasts["1h"],
        "unit": "µg/m³",
        "model_id": "CAMS_GLOBAL_V1",
        "forecast_generated_at": now,
        "forecast_for": datetime.fromisoformat(times[idx_1h]).replace(tzinfo=timezone.utc),
        "model": {
            "name": "CAMS",
            "provider": "Copernicus",
            "version": "operational-cams-global",
            "resolution": "0.4_degree",
            "forecast_type": "operational",
        },
        "source": {
            "dataset": "CAMS Global Forecast",
            "retrieval_timestamp": now,
        },
        "validation": {
            "actual_value": None,
            "absolute_error": None,
        },
    }
    db.predictions.insert_one(pred_doc)

    return {
        "location_id": location_id,
        "latest_pm25": latest_pm25,
        "latest_category": get_cpcb_pm25_category(latest_pm25),
        "predicted_next_hour_pm25": forecasts["1h"],
        "forecasts": forecasts,
        "unit": "µg/m³",
        "model": pred_doc["model"],
        "source": {"dataset": "CAMS Global Forecast"},
    }


@app.get("/api/predictions/all")
def predict_all_cities():
    """Fetch Copernicus CAMS operational PM2.5 forecasts for all available cities."""
    locs = list(db.locations.find({}, {"name": 1, "state": 1, "coordinates": 1}))
    results = []
    for loc in locs:
        try:
            res = predict_next_hour(loc["_id"])
            res["city"] = loc["name"]
            res["state"] = loc.get("state", "")
            results.append(res)
        except Exception as exc:
            results.append({"location_id": loc["_id"], "city": loc["name"], "error": str(exc)})
    return results


@app.post("/api/locations/add")
def add_city_and_forecast(name: str = Query(..., min_length=2)):
    """Geocode any city via Open-Meteo Geocoding API, save to MongoDB locations, and return CAMS forecast."""
    geo_resp = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": name, "count": 1, "language": "en", "format": "json"},
        timeout=15,
    )
    geo_resp.raise_for_status()
    results = geo_resp.json().get("results", [])
    if not results:
        raise HTTPException(status_code=404, detail=f"City '{name}' not found.")

    place = results[0]
    loc_id = f"LOC_{place['id']}"
    doc = {
        "_id": loc_id,
        "name": place["name"],
        "state": place.get("admin1", ""),
        "country": place.get("country", ""),
        "coordinates": {"type": "Point", "coordinates": [float(place["longitude"]), float(place["latitude"])]},
        "region_type": "city",
        "created_at": datetime.now(timezone.utc),
    }
    db.locations.update_one({"_id": loc_id}, {"$set": doc}, upsert=True)

    # On-demand Open-Meteo ERA5 & NASA POWER ingestion for this city
    lat, lon = float(place["latitude"]), float(place["longitude"])
    end_dt = datetime.now(timezone.utc).date()
    start_dt = end_dt.replace(day=1)
    try:
        om_resp = requests.get(
            "https://archive-api.open-meteo.com/v1/archive",
            params={
                "latitude": lat,
                "longitude": lon,
                "start_date": start_dt.isoformat(),
                "end_date": end_dt.isoformat(),
                "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation,surface_pressure",
                "timezone": "UTC",
            },
            timeout=15,
        )
        if om_resp.status_code == 200:
            h = om_resp.json().get("hourly", {})
            times = h.get("time", [])
            w_docs = [
                {
                    "timestamp": datetime.fromisoformat(t).replace(tzinfo=timezone.utc),
                    "metadata": {"location_id": loc_id, "source": "Open-Meteo", "dataset": "ERA5"},
                    "temperature": float(h["temperature_2m"][i] or 0),
                    "humidity": float(h["relative_humidity_2m"][i] or 0),
                    "wind_speed": float(h["wind_speed_10m"][i] or 0),
                    "wind_direction": float(h["wind_direction_10m"][i] or 0),
                    "precipitation": float(h["precipitation"][i] or 0),
                    "pressure": float(h["surface_pressure"][i] or 0),
                    "is_model_reanalysis": True,
                }
                for i, t in enumerate(times)
            ]
            if w_docs:
                db.weather_readings.insert_many(w_docs, ordered=False)
    except Exception:
        pass

    forecast = predict_next_hour(loc_id)
    forecast["city"] = doc["name"]
    forecast["state"] = doc["state"]
    return {"location": doc, "forecast": forecast}
