"""
Advanced MongoDB Operations Demonstration for EcoTrack.
Demonstrates:
1. Geospatial $near query (2dsphere index)
2. $group + $sort pollution aggregation
3. $lookup joining stations with locations
4. $facet multi-dimensional pollution statistics
5. $bucket pollutant concentration classification
6. $setWindowFields moving average
7. $merge analytical summary into pollution_summaries
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def main():
    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]

    # 1. Geospatial $near
    near_surat = list(
        db.stations.find(
            {
                "coordinates": {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [72.8311, 21.1702]},
                        "$maxDistance": 15000,
                    }
                }
            },
            {"_id": 1, "name": 1, "location_id": 1},
        )
    )
    print(f"1. Geospatial $near (15km around Surat): {len(near_surat)} stations -> {near_surat}")

    # 2. $lookup (stations -> locations)
    joined = list(
        db.stations.aggregate(
            [
                {"$lookup": {"from": "locations", "localField": "location_id", "foreignField": "_id", "as": "city_info"}},
                {"$unwind": "$city_info"},
                {"$project": {"_id": 1, "name": 1, "city": "$city_info.name", "state": "$city_info.state"}},
                {"$limit": 5},
            ]
        )
    )
    print(f"2. $lookup (stations + locations sample): {joined}")

    # 3. $facet (overall stats + city breakdown in one pass)
    facet_res = list(
        db.pollution_readings.aggregate(
            [
                {"$match": {"pollutant": "pm25"}},
                {
                    "$facet": {
                        "overall": [
                            {"$group": {"_id": None, "avg": {"$avg": "$value"}, "max": {"$max": "$value"}, "total": {"$sum": 1}}}
                        ],
                        "by_city": [
                            {"$group": {"_id": "$metadata.location_id", "avg_pm25": {"$avg": "$value"}, "count": {"$sum": 1}}},
                            {"$sort": {"avg_pm25": -1}},
                        ],
                    }
                },
            ]
        )
    )
    print(f"3. $facet overall: {facet_res[0]['overall']}")
    print(f"   $facet by_city: {facet_res[0]['by_city']}")

    # 4. $bucket (PM2.5 concentration bands)
    buckets = list(
        db.pollution_readings.aggregate(
            [
                {"$match": {"pollutant": "pm25"}},
                {
                    "$bucket": {
                        "groupBy": "$value",
                        "boundaries": [0, 30, 60, 90, 120, 250, 2000],
                        "default": "Other",
                        "output": {"count": {"$sum": 1}, "avg_value": {"$avg": "$value"}},
                    }
                },
            ]
        )
    )
    print(f"4. $bucket PM2.5 bands: {buckets}")

    # 5. $setWindowFields (24-hour moving average for Delhi LOC003)
    window_res = list(
        db.pollution_readings.aggregate(
            [
                {"$match": {"metadata.location_id": "LOC003", "pollutant": "pm25"}},
                {"$sort": {"timestamp": 1}},
                {
                    "$setWindowFields": {
                        "partitionBy": "$metadata.station_id",
                        "sortBy": {"timestamp": 1},
                        "output": {
                            "moving_avg_24h": {
                                "$avg": "$value",
                                "window": {"range": [-24, 0], "unit": "hour"},
                            }
                        },
                    }
                },
                {"$project": {"_id": 0, "timestamp": 1, "station": "$metadata.station_id", "value": 1, "moving_avg_24h": 1}},
                {"$limit": 3},
            ]
        )
    )
    print(f"5. $setWindowFields (24h moving avg sample): {window_res}")

    # 6. $merge into pollution_summaries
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
    print(f"6. $merge completed. pollution_summaries count: {db.pollution_summaries.count_documents({})}")


if __name__ == "__main__":
    main()
