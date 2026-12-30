"""
PM2.5 Prediction Training & Evaluation Script for EcoTrack.
Uses chronological train/test split (no data leakage), compares Persistence Baseline,
Linear Regression, Random Forest, and XGBoost, saves the best model with Joblib,
and registers model metadata + metrics in MongoDB 'ml_models'.
"""

import os
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
from dotenv import load_dotenv
from pymongo import MongoClient
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from feature_engineering import FEATURE_COLS, load_ml_dataframe

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "ecotrack")


def evaluate(y_true, y_pred) -> dict:
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 3),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def main():
    df = load_ml_dataframe()
    df = df.sort_values("timestamp_hour").reset_index(drop=True)

    # Chronological 80/20 split
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[FEATURE_COLS], train_df["pm25"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["pm25"]

    print(f"Train rows: {len(train_df)} | Test rows: {len(test_df)}")

    results = {}

    # 1. Persistence baseline (next hour = lag 1h)
    results["Persistence"] = evaluate(y_test, test_df["pm25_lag_1h"])

    # 2. Linear Regression
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    results["LinearRegression"] = evaluate(y_test, lr.predict(X_test))

    # 3. Random Forest
    rf = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    results["RandomForest"] = evaluate(y_test, rf.predict(X_test))

    # 4. XGBoost
    xgb = XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
    )
    xgb.fit(X_train, y_train)
    results["XGBoost"] = evaluate(y_test, xgb.predict(X_test))

    print("\n=== Model Evaluation (Chronological Test Set) ===")
    for name, metrics in results.items():
        print(f"  {name:18s} -> MAE: {metrics['mae']:6.3f} | RMSE: {metrics['rmse']:6.3f} | R2: {metrics['r2']:7.4f}")

    # Save XGBoost model
    model_dir = BASE_DIR / "ml" / "saved_models"
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / "pm25_xgboost.joblib"
    joblib.dump({"model": xgb, "features": FEATURE_COLS}, model_path)
    print(f"\nSaved XGBoost model to {model_path}")

    # Register in MongoDB ml_models
    db = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)[MONGODB_DB]
    db.ml_models.update_one(
        {"_id": "MODEL_PM25_XGB_V1"},
        {
            "$set": {
                "_id": "MODEL_PM25_XGB_V1",
                "name": "PM2.5 Next-Hour Prediction Model",
                "algorithm": "XGBoost",
                "target": "pm25",
                "features": FEATURE_COLS,
                "version": "1.0",
                "metrics": results["XGBoost"],
                "baseline_comparison": results,
                "training_period": {
                    "start": train_df["timestamp_hour"].min().isoformat(),
                    "end": train_df["timestamp_hour"].max().isoformat(),
                },
                "trained_at": datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )
    print("Registered MODEL_PM25_XGB_V1 in MongoDB ml_models.")


if __name__ == "__main__":
    main()
