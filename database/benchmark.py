"""
MongoDB Query Performance Benchmarking Script for EcoTrack.
Compares executionStats (executionTimeMillis, totalDocsExamined, totalKeysExamined)
with and without secondary indexes.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def run_explain(collection, query: dict, hint=None) -> dict:
    cursor = collection.find(query)
    if hint is not None:
        cursor = cursor.hint(hint)
    res = cursor.explain()
    if "executionStats" in res:
        stats = res["executionStats"]
    else:
        stats = res["stages"][0]["$cursor"]["executionStats"]
    return {
        "executionTimeMillis": stats.get("executionTimeMillis"),
        "nReturned": stats.get("nReturned"),
        "totalDocsExamined": stats.get("totalDocsExamined"),
        "totalKeysExamined": stats.get("totalKeysExamined"),
    }


def main():
    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]

    print("=== Benchmark 1: stations.find({location_id: 'LOC003'}) ===")
    no_idx = run_explain(db.stations, {"location_id": "LOC003"}, hint={"$natural": 1})
    with_idx = run_explain(db.stations, {"location_id": "LOC003"}, hint=[("location_id", ASCENDING)])
    print(f"  Without index (COLLSCAN): {no_idx}")
    print(f"  With index    (IXSCAN)  : {with_idx}")

    print("\n=== Benchmark 2: pollution_readings.find({'metadata.location_id': 'LOC003', 'pollutant': 'pm25'}) ===")
    p_no_idx = run_explain(
        db.pollution_readings,
        {"metadata.location_id": "LOC003", "pollutant": "pm25"},
        hint={"$natural": 1},
    )
    p_with_idx = run_explain(
        db.pollution_readings,
        {"metadata.location_id": "LOC003", "pollutant": "pm25"},
    )
    print(f"  Without secondary index : {p_no_idx}")
    print(f"  With compound index     : {p_with_idx}")


if __name__ == "__main__":
    main()
