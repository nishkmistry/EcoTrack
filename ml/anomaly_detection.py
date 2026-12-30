"""
Pollution Anomaly Detection Script for EcoTrack.
Applies Isolation Forest per city on PM2.5 and meteorological features
and stores detected anomalies in MongoDB 'anomalies' collection.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from sklearn.ensemble import IsolationForest

from feature_engineering import load_ml_dataframe

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def main():
    df = load_ml_dataframe()
    features = ["pm25", "temperature", "humidity", "wind_speed"]

    anomaly_docs = []
    for loc_id, grp in df.groupby("location_id"):
        if len(grp) < 50:
            continue
        iso = IsolationForest(contamination=0.02, random_state=42)
        preds = iso.fit_predict(grp[features])
        scores = iso.decision_function(grp[features])

        q_low = float(grp["pm25"].quantile(0.05))
        q_high = float(grp["pm25"].quantile(0.95))

        flagged = grp[preds == -1].copy()
        flagged["score"] = scores[preds == -1]

        for row in flagged.itertuples(index=False):
            severity = "high" if row.pm25 > q_high * 1.5 else "medium"
            anomaly_docs.append(
                {
                    "location_id": str(loc_id),
                    "station_id": str(row.station_id),
                    "pollutant": "pm25",
                    "timestamp": row.timestamp_hour.to_pydatetime(),
                    "observed_value": float(row.pm25),
                    "expected_range": {"lower": round(q_low, 2), "upper": round(q_high, 2)},
                    "anomaly_score": round(float(row.score), 4),
                    "detection_method": "IsolationForest",
                    "severity": severity,
                    "status": "unreviewed",
                    "detected_at": datetime.now(timezone.utc),
                }
            )

    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]
    db.anomalies.delete_many({})
    if anomaly_docs:
        db.anomalies.insert_many(anomaly_docs)
    print(f"Detected and stored {len(anomaly_docs)} anomalies in MongoDB.")


if __name__ == "__main__":
    main()
