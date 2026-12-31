"""
Bulk Data Loader for EcoTrack MongoDB.
Loads locations, stations, data_sources, pollution_readings (time-series),
weather_readings (time-series), and logs an ingestion_jobs record.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateOne

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")

TARGET_CITIES = {
    "LOC001": {"name": "Surat", "state": "Gujarat", "lat": 21.1702, "lon": 72.8311},
    "LOC002": {"name": "Ahmedabad", "state": "Gujarat", "lat": 23.0225, "lon": 72.5714},
    "LOC003": {"name": "Delhi", "state": "Delhi", "lat": 28.6139, "lon": 77.2090},
    "LOC004": {"name": "Mumbai", "state": "Maharashtra", "lat": 19.0760, "lon": 72.8777},
    "LOC005": {"name": "Bengaluru", "state": "Karnataka", "lat": 12.9716, "lon": 77.5946},
    "LOC006": {"name": "Chennai", "state": "Tamil Nadu", "lat": 13.0827, "lon": 80.2707},
}


def load_data_sources(db):
    now = datetime.now(timezone.utc)
    sources = [
        {
            "_id": "SRC_OPENAQ",
            "name": "OpenAQ",
            "api_version": "v3",
            "url": "https://api.openaq.org/v3",
            "role": "Primary air-quality observations",
            "updated_at": now,
        },
        {
            "_id": "SRC_OPENMETEO",
            "name": "Open-Meteo",
            "dataset": "ERA5",
            "url": "https://archive-api.open-meteo.com/v1/archive",
            "role": "Hourly meteorological reanalysis features",
            "updated_at": now,
        },
        {
            "_id": "SRC_NASA_POWER",
            "name": "NASA POWER",
            "dataset": "MERRA2",
            "url": "https://power.larc.nasa.gov/api/temporal/daily/point",
            "role": "Supplementary daily meteorological reanalysis",
            "updated_at": now,
        },
    ]
    ops = [UpdateOne({"_id": s["_id"]}, {"$set": s}, upsert=True) for s in sources]
    db.data_sources.bulk_write(ops)
    print(f"Upserted {len(sources)} data_sources.")


def load_locations(db):
    now = datetime.now(timezone.utc)
    ops = []
    for loc_id, info in TARGET_CITIES.items():
        doc = {
            "_id": loc_id,
            "name": info["name"],
            "state": info["state"],
            "country": "India",
            "coordinates": {"type": "Point", "coordinates": [info["lon"], info["lat"]]},
            "region_type": "city",
            "created_at": now,
        }
        ops.append(UpdateOne({"_id": loc_id}, {"$set": doc}, upsert=True))
    db.locations.bulk_write(ops)
    print(f"Upserted {len(ops)} locations.")


def load_stations_and_pollution(db, pollution_csv: Path) -> int:
    df = pd.read_csv(pollution_csv)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["pollutant"] = df["pollutant"].str.lower()
    df = df[df["value"].notna() & (df["value"] >= 0)].drop_duplicates(subset=["sensor_id", "timestamp"]).copy()

    # Upsert stations
    stations_df = df[
        ["openaq_location_id", "station_name", "location_id", "latitude", "longitude"]
    ].drop_duplicates(subset=["openaq_location_id"])
    station_params = (
        df.groupby("openaq_location_id")["pollutant"]
        .apply(lambda s: sorted(s.dropna().unique().tolist()))
        .to_dict()
    )

    station_ops = []
    for _, row in stations_df.iterrows():
        oaq_id = int(row["openaq_location_id"])
        sta_id = f"STA_{oaq_id}"
        doc = {
            "_id": sta_id,
            "name": str(row["station_name"]),
            "location_id": str(row["location_id"]),
            "coordinates": {
                "type": "Point",
                "coordinates": [float(row["longitude"]), float(row["latitude"])],
            },
            "source": "OpenAQ",
            "source_station_id": str(oaq_id),
            "parameters": station_params.get(oaq_id, []),
            "status": "active",
        }
        station_ops.append(UpdateOne({"_id": sta_id}, {"$set": doc}, upsert=True))

    if station_ops:
        db.stations.bulk_write(station_ops)
    print(f"Upserted {len(station_ops)} stations.")

    # Insert pollution_readings into time-series collection
    if db.pollution_readings.count_documents({}) > 0:
        db.pollution_readings.delete_many({})

    records = []
    for row in df.itertuples(index=False):
        doc = {
            "timestamp": row.timestamp.to_pydatetime(),
            "metadata": {
                "station_id": f"STA_{int(row.openaq_location_id)}",
                "location_id": str(row.location_id),
                "source": "OpenAQ",
                "sensor_id": int(row.sensor_id),
            },
            "pollutant": str(row.pollutant),
            "value": float(row.value),
            "unit": str(row.unit),
            "quality_flag": "flagged" if getattr(row, "has_flags", False) else "valid",
        }
        local_ts = getattr(row, "local_timestamp", None)
        if isinstance(local_ts, str) and local_ts:
            doc["original_timestamp"] = local_ts
        records.append(doc)

    batch_size = 5000
    for i in range(0, len(records), batch_size):
        db.pollution_readings.insert_many(records[i : i + batch_size], ordered=False)
    print(f"Inserted {len(records)} pollution_readings.")
    return len(records)


def load_weather(db, weather_csv: Path, nasa_csv: Path | None = None) -> int:
    df = pd.read_csv(weather_csv)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    if db.weather_readings.count_documents({}) > 0:
        db.weather_readings.delete_many({})

    records = []
    for row in df.itertuples(index=False):
        records.append(
            {
                "timestamp": row.timestamp.to_pydatetime(),
                "metadata": {
                    "location_id": str(row.location_id),
                    "source": "Open-Meteo",
                    "dataset": "ERA5",
                },
                "temperature": float(row.temperature),
                "humidity": float(row.humidity),
                "wind_speed": float(row.wind_speed),
                "wind_direction": float(row.wind_direction),
                "precipitation": float(row.precipitation),
                "pressure": float(row.pressure),
                "is_model_reanalysis": True,
            }
        )

    if nasa_csv is not None and nasa_csv.exists():
        df_nasa = pd.read_csv(nasa_csv)
        df_nasa["timestamp"] = pd.to_datetime(df_nasa["timestamp"], utc=True)
        for row in df_nasa.itertuples(index=False):
            records.append(
                {
                    "timestamp": row.timestamp.to_pydatetime(),
                    "metadata": {
                        "location_id": str(row.location_id),
                        "source": "NASA POWER",
                        "dataset": "MERRA2",
                    },
                    "temperature": float(row.temperature),
                    "humidity": float(row.humidity),
                    "wind_speed": float(row.wind_speed),
                    "wind_direction": float(row.wind_direction),
                    "precipitation": float(row.precipitation),
                    "pressure": float(row.pressure),
                    "is_model_reanalysis": True,
                }
            )

    batch_size = 5000
    for i in range(0, len(records), batch_size):
        db.weather_readings.insert_many(records[i : i + batch_size], ordered=False)
    print(f"Inserted {len(records)} weather_readings.")
    return len(records)


def main():
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    db = client[MONGODB_DB]

    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")
    pollution_csv = BASE_DIR / "data" / "processed" / f"openaq_pollution_{start_date}_{end_date}.csv"
    if not pollution_csv.exists():
        legacy_csv = BASE_DIR / "data" / "processed" / f"openaq_pm25_{start_date}_{end_date}.csv"
        if legacy_csv.exists():
            print(f"Using legacy PM2.5 dataset: {legacy_csv.name}")
            pollution_csv = legacy_csv
    weather_csv = BASE_DIR / "data" / "processed" / f"openmeteo_weather_{start_date}_{end_date}.csv"
    nasa_csv = BASE_DIR / "data" / "processed" / f"nasa_power_weather_{start_date}_{end_date}.csv"

    load_data_sources(db)
    load_locations(db)
    p_count = load_stations_and_pollution(db, pollution_csv)
    w_count = load_weather(db, weather_csv, nasa_csv)

    db.ingestion_jobs.insert_one(
        {
            "job_type": "initial_bulk_load",
            "status": "completed",
            "pollution_records_loaded": p_count,
            "weather_records_loaded": w_count,
            "completed_at": datetime.now(timezone.utc),
        }
    )
    print("Logged ingestion_jobs record. Bulk load complete.")


if __name__ == "__main__":
    main()
