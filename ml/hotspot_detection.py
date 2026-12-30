"""
Geographical Pollution Hotspot Identification for EcoTrack.
Uses DBSCAN clustering on monitoring station coordinates and average PM2.5
concentrations, and stores hotspot clusters in MongoDB 'pollution_summaries'.
"""

import os
from pathlib import Path
import numpy as np
from dotenv import load_dotenv
from pymongo import MongoClient
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def main():
    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]

    # Aggregate average PM2.5 per station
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
                        "readings": {"$sum": 1},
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
        rows.append(
            {
                "station_id": st["_id"],
                "name": meta["name"],
                "location_id": st["location_id"],
                "lat": lat,
                "lon": lon,
                "avg_pm25": round(st["avg_pm25"], 2),
                "max_pm25": round(st["max_pm25"], 2),
            }
        )

    X = np.array([[r["lat"], r["lon"], r["avg_pm25"]] for r in rows])
    X_scaled = StandardScaler().fit_transform(X)
    labels = DBSCAN(eps=0.8, min_samples=2).fit_predict(X_scaled)

    for r, lbl in zip(rows, labels):
        r["cluster_id"] = int(lbl)

    print("=== DBSCAN Pollution Hotspot Clusters ===")
    for r in sorted(rows, key=lambda x: x["avg_pm25"], reverse=True):
        print(f"  Cluster {r['cluster_id']:2d} | {r['location_id']} | avg={r['avg_pm25']:6.2f} µg/m³ | {r['name']}")


if __name__ == "__main__":
    main()
