"""
EcoTrack FastAPI Backend.
Exposes MongoDB geo-temporal queries, summaries, anomalies, and ML predictions.
"""

import os
from pathlib import Path
from typing import Optional
import joblib
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client[MONGODB_DB]

MODEL_PATH = BASE_DIR / "ml" / "saved_models" / "pm25_xgboost.joblib"
ml_bundle = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None

app = FastAPI(title="EcoTrack API", version="1.0.0")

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
    return {"status": "ok", "database": MONGODB_DB, "model_loaded": ml_bundle is not None}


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
def get_pollution_trends(location_id: str, limit: int = Query(168, ge=1, le=1000)):
    pipeline = [
        {"$match": {"metadata.location_id": location_id, "pollutant": "pm25"}},
        {
            "$group": {
                "_id": {
                    "year": {"$year": "$timestamp"},
                    "month": {"$month": "$timestamp"},
                    "day": {"$dayOfMonth": "$timestamp"},
                    "hour": {"$hour": "$timestamp"},
                },
                "avg_pm25": {"$avg": "$value"},
                "timestamp": {"$first": "$timestamp"},
            }
        },
        {"$sort": {"timestamp": -1}},
        {"$limit": limit},
        {"$sort": {"timestamp": 1}},
        {"$project": {"_id": 0, "timestamp": 1, "avg_pm25": {"$round": ["$avg_pm25", 2]}}},
    ]
    return list(db.pollution_readings.aggregate(pipeline))


@app.get("/api/anomalies")
def get_anomalies(location_id: Optional[str] = None, limit: int = Query(50, ge=1, le=500)):
    query = {}
    if location_id:
        query["location_id"] = location_id
    docs = list(db.anomalies.find(query, {"_id": 0}).sort("timestamp", -1).limit(limit))
    return docs


@app.get("/api/models")
def get_models():
    return list(db.ml_models.find({}, {"trained_at": 0}))


@app.post("/api/predict/{location_id}")
def predict_next_hour(location_id: str):
    if ml_bundle is None:
        raise HTTPException(status_code=503, detail="ML model not loaded.")

    recent_p = list(
        db.pollution_readings.find(
            {"metadata.location_id": location_id, "pollutant": "pm25"},
            {"_id": 0, "timestamp": 1, "value": 1},
        )
        .sort("timestamp", -1)
        .limit(24)
    )
    if len(recent_p) < 6:
        raise HTTPException(status_code=404, detail="Insufficient recent PM2.5 readings for prediction.")

    recent_w = db.weather_readings.find_one(
        {"metadata.location_id": location_id},
        sort=[("timestamp", -1)],
    )
    if not recent_w:
        raise HTTPException(status_code=404, detail="No weather readings found for location.")

    vals = [r["value"] for r in recent_p]
    latest_ts = recent_p[0]["timestamp"]
    hour = latest_ts.hour
    feature_row = np.array(
        [[
            vals[0],
            vals[min(2, len(vals) - 1)],
            vals[min(5, len(vals) - 1)],
            vals[-1],
            float(np.mean(vals[:6])),
            float(np.std(vals[:6])),
            recent_w["temperature"],
            recent_w["humidity"],
            recent_w["wind_speed"],
            recent_w["wind_direction"],
            recent_w["precipitation"],
            recent_w["pressure"],
            float(np.sin(2 * np.pi * hour / 24.0)),
            float(np.cos(2 * np.pi * hour / 24.0)),
            latest_ts.weekday(),
        ]]
    )
    pred = float(ml_bundle["model"].predict(feature_row)[0])
    return {
        "location_id": location_id,
        "latest_pm25": round(vals[0], 2),
        "predicted_next_hour_pm25": round(max(0.0, pred), 2),
        "unit": "µg/m³",
        "model_id": "MODEL_PM25_XGB_V1",
    }
