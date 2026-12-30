"""
MongoDB Database Setup Script for EcoTrack.
Creates the 'ecotrack' database, regular & time-series collections,
JSON Schema validators (on regular collections), and geospatial/compound indexes.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING, GEOSPHERE
from pymongo.errors import CollectionInvalid

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def create_collections(db):
    existing = set(db.list_collection_names())

    # 1. Time-series collections (do not support collection-level schema validation)
    ts_configs = {
        "pollution_readings": {
            "timeField": "timestamp",
            "metaField": "metadata",
            "granularity": "hours",
        },
        "weather_readings": {
            "timeField": "timestamp",
            "metaField": "metadata",
            "granularity": "hours",
        },
    }
    for name, ts_opts in ts_configs.items():
        if name not in existing:
            db.create_collection(name, timeseries=ts_opts)
            print(f"Created time-series collection: {name}")
        else:
            print(f"Time-series collection already exists: {name}")

    # 2. Regular collections with JSON Schema validation
    validators = {
        "locations": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["_id", "name", "country", "coordinates"],
                "properties": {
                    "_id": {"bsonType": "string"},
                    "name": {"bsonType": "string"},
                    "state": {"bsonType": "string"},
                    "country": {"bsonType": "string"},
                    "coordinates": {
                        "bsonType": "object",
                        "required": ["type", "coordinates"],
                        "properties": {
                            "type": {"enum": ["Point"]},
                            "coordinates": {"bsonType": "array", "minItems": 2, "maxItems": 2},
                        },
                    },
                },
            }
        },
        "stations": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["_id", "name", "location_id", "coordinates", "source"],
                "properties": {
                    "_id": {"bsonType": "string"},
                    "name": {"bsonType": "string"},
                    "location_id": {"bsonType": "string"},
                    "source": {"bsonType": "string"},
                    "coordinates": {
                        "bsonType": "object",
                        "required": ["type", "coordinates"],
                        "properties": {
                            "type": {"enum": ["Point"]},
                            "coordinates": {"bsonType": "array", "minItems": 2, "maxItems": 2},
                        },
                    },
                },
            }
        },
        "predictions": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["location_id", "target", "forecast_for", "predicted_value", "model", "source"],
                "properties": {
                    "location_id": {"bsonType": "string"},
                    "target": {"bsonType": "string"},
                    "predicted_value": {"bsonType": ["double", "int"]},
                    "unit": {"bsonType": "string"},
                    "model": {
                        "bsonType": "object",
                        "required": ["name", "provider", "resolution", "forecast_type"],
                    },
                    "source": {
                        "bsonType": "object",
                        "required": ["dataset", "retrieval_timestamp"],
                    },
                },
            }
        },
        "anomalies": {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["location_id", "station_id", "pollutant", "timestamp", "observed_value"],
                "properties": {
                    "location_id": {"bsonType": "string"},
                    "station_id": {"bsonType": "string"},
                    "pollutant": {"bsonType": "string"},
                    "observed_value": {"bsonType": ["double", "int"]},
                },
            }
        },
    }

    regular_collections = [
        "locations",
        "stations",
        "data_sources",
        "ingestion_jobs",
        "ml_models",
        "predictions",
        "anomalies",
        "pollution_summaries",
    ]

    for name in regular_collections:
        if name not in existing:
            opts = {}
            if name in validators:
                opts["validator"] = validators[name]
            db.create_collection(name, **opts)
            print(f"Created regular collection: {name}")
        else:
            print(f"Regular collection already exists: {name}")


def create_indexes(db):
    # Geospatial 2dsphere indexes
    db.locations.create_index([("coordinates", GEOSPHERE)], name="idx_locations_2dsphere")
    db.stations.create_index([("coordinates", GEOSPHERE)], name="idx_stations_2dsphere")

    # Lookup & query indexes
    db.stations.create_index([("location_id", ASCENDING)], name="idx_stations_location_id")
    db.predictions.create_index(
        [("location_id", ASCENDING), ("target", ASCENDING), ("forecast_for", DESCENDING)],
        name="idx_predictions_loc_target_forecast",
    )
    db.anomalies.create_index(
        [("location_id", ASCENDING), ("pollutant", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_anomalies_loc_pollutant_ts",
    )
    db.pollution_readings.create_index(
        [("metadata.location_id", ASCENDING), ("pollutant", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_pollution_loc_pollutant_ts",
    )
    db.weather_readings.create_index(
        [("metadata.location_id", ASCENDING), ("timestamp", DESCENDING)],
        name="idx_weather_loc_ts",
    )
    print("All indexes created successfully.")


def main():
    client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    print(f"Connected to MongoDB at {MONGODB_URI}")
    db = client[MONGODB_DB]
    create_collections(db)
    create_indexes(db)


if __name__ == "__main__":
    main()
