"""
Exploratory Data Analysis & Temporal Alignment Verification for EcoTrack.
Aligns real OpenAQ hourly multi-pollutant observations (PM2.5, PM10, NO2, SO2, CO, O3)
with Open-Meteo hourly weather on (location_id, timestamp) in UTC without fabricating
missing values.
"""

import os
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def main():
    start_date = os.getenv("ECOTRACK_START_DATE", "2026-11-01")
    end_date = os.getenv("ECOTRACK_END_DATE", "2026-12-25")

    pollution_path = PROCESSED_DIR / f"openaq_pollution_{start_date}_{end_date}.csv"
    legacy_path = PROCESSED_DIR / f"openaq_pm25_{start_date}_{end_date}.csv"
    if not pollution_path.exists() and legacy_path.exists():
        print(f"Using legacy PM2.5 dataset: {legacy_path.name}")
        pollution_path = legacy_path

    weather_path = PROCESSED_DIR / f"openmeteo_weather_{start_date}_{end_date}.csv"

    df_p = pd.read_csv(pollution_path)
    weather = pd.read_csv(weather_path)

    df_p["timestamp"] = pd.to_datetime(df_p["timestamp"], utc=True)
    weather["timestamp"] = pd.to_datetime(weather["timestamp"], utc=True)

    print("=== OpenAQ Multi-Pollutant EDA ===")
    print(f"Total raw rows: {len(df_p)}")
    print(f"Negative/invalid values (< 0): {(df_p['value'] < 0).sum()}")
    dups = df_p.duplicated(subset=["sensor_id", "timestamp"]).sum()
    print(f"Duplicate (sensor_id, timestamp) rows: {dups}")

    # Clean: keep non-negative, non-null, deduplicated observations
    clean = df_p[df_p["value"].notna() & (df_p["value"] >= 0)].drop_duplicates(subset=["sensor_id", "timestamp"]).copy()
    clean["pollutant"] = clean["pollutant"].str.lower()
    clean["openaq_timestamp"] = clean["timestamp"]
    clean["timestamp_hour"] = clean["timestamp"].dt.floor("h")
    weather["timestamp_hour"] = weather["timestamp"].dt.floor("h")
    print(f"Clean pollution rows: {len(clean)}")

    summary = (
        clean.groupby(["pollutant", "city"])["value"]
        .agg(["count", "mean", "median", "std", "min", "max"])
        .round(2)
    )
    print("\nPollutant Summary by Pollutant & City:")
    print(summary.to_string())

    print("\n=== Temporal Alignment (OpenAQ + Open-Meteo) ===")
    aligned = pd.merge(
        clean,
        weather[["location_id", "timestamp_hour", "temperature", "humidity", "wind_speed", "wind_direction", "precipitation", "pressure"]],
        on=["location_id", "timestamp_hour"],
        how="inner",
    )
    alignment_rate = len(aligned) / len(clean) * 100 if len(clean) else 0
    print(f"Aligned rows: {len(aligned)} / {len(clean)} ({alignment_rate:.2f}%)")

    out_path = PROCESSED_DIR / f"aligned_pollution_weather_{start_date}_{end_date}.csv"
    aligned.to_csv(out_path, index=False)
    print(f"Saved aligned dataset to {out_path}")


if __name__ == "__main__":
    main()
