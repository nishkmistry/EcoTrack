"""
Feature Engineering Pipeline for EcoTrack.
Retrieves historical pollution_readings and weather_readings from MongoDB,
aligns them on (location_id, timestamp_hour), and builds lag, rolling,
and cyclical temporal features without data leakage.
"""

import os
from pathlib import Path
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")

FEATURE_COLS = [
    "pm25_lag_1h",
    "pm25_lag_3h",
    "pm25_lag_6h",
    "pm25_lag_24h",
    "pm25_roll_mean_6h",
    "pm25_roll_std_6h",
    "temperature",
    "humidity",
    "wind_speed",
    "wind_direction",
    "precipitation",
    "pressure",
    "hour_sin",
    "hour_cos",
    "dayofweek",
]


def load_ml_dataframe() -> pd.DataFrame:
    """Pull pollution and weather time-series from MongoDB and engineer ML features."""
    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]

    p_cursor = db.pollution_readings.find(
        {"pollutant": "pm25"},
        {"_id": 0, "timestamp": 1, "metadata.station_id": 1, "metadata.location_id": 1, "value": 1},
    )
    p_rows = [
        {
            "timestamp": r["timestamp"],
            "station_id": r["metadata"]["station_id"],
            "location_id": r["metadata"]["location_id"],
            "pm25": r["value"],
        }
        for r in p_cursor
    ]
    df_p = pd.DataFrame(p_rows)
    df_p["timestamp"] = pd.to_datetime(df_p["timestamp"], utc=True)
    df_p["timestamp_hour"] = df_p["timestamp"].dt.floor("h")

    w_cursor = db.weather_readings.find(
        {},
        {
            "_id": 0,
            "timestamp": 1,
            "metadata.location_id": 1,
            "temperature": 1,
            "humidity": 1,
            "wind_speed": 1,
            "wind_direction": 1,
            "precipitation": 1,
            "pressure": 1,
        },
    )
    w_rows = [
        {
            "timestamp_hour": r["timestamp"],
            "location_id": r["metadata"]["location_id"],
            "temperature": r["temperature"],
            "humidity": r["humidity"],
            "wind_speed": r["wind_speed"],
            "wind_direction": r["wind_direction"],
            "precipitation": r["precipitation"],
            "pressure": r["pressure"],
        }
        for r in w_cursor
    ]
    df_w = pd.DataFrame(w_rows)
    df_w["timestamp_hour"] = pd.to_datetime(df_w["timestamp_hour"], utc=True).dt.floor("h")

    df = pd.merge(df_p, df_w, on=["location_id", "timestamp_hour"], how="inner")
    df = df.sort_values(["station_id", "timestamp_hour"]).reset_index(drop=True)

    # Lag & rolling features per station (strictly past values, no leakage)
    grp = df.groupby("station_id")["pm25"]
    df["pm25_lag_1h"] = grp.shift(1)
    df["pm25_lag_3h"] = grp.shift(3)
    df["pm25_lag_6h"] = grp.shift(6)
    df["pm25_lag_24h"] = grp.shift(24)
    df["pm25_roll_mean_6h"] = grp.shift(1).rolling(6, min_periods=3).mean().reset_index(level=0, drop=True)
    df["pm25_roll_std_6h"] = grp.shift(1).rolling(6, min_periods=3).std().fillna(0).reset_index(level=0, drop=True)

    # Cyclical time features
    hour = df["timestamp_hour"].dt.hour
    df["hour_sin"] = np.sin(2 * np.pi * hour / 24.0)
    df["hour_cos"] = np.cos(2 * np.pi * hour / 24.0)
    df["dayofweek"] = df["timestamp_hour"].dt.dayofweek

    df = df.dropna(subset=FEATURE_COLS + ["pm25"]).reset_index(drop=True)
    return df


if __name__ == "__main__":
    df = load_ml_dataframe()
    print(f"Engineered ML dataset shape: {df.shape}")
    print(df[FEATURE_COLS + ["pm25"]].head(3).to_string())
