"""
Exploratory Data Analysis & Temporal Alignment Verification for EcoTrack.
Aligns real OpenAQ hourly PM2.5 observations with Open-Meteo hourly weather
on (location_id, timestamp) in UTC without fabricating missing values.
"""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def main():
    pm25_path = PROCESSED_DIR / "openaq_pm25_2026-11-01_2026-12-25.csv"
    weather_path = PROCESSED_DIR / "openmeteo_weather_2026-11-01_2026-12-25.csv"

    pm25 = pd.read_csv(pm25_path)
    weather = pd.read_csv(weather_path)

    pm25["timestamp"] = pd.to_datetime(pm25["timestamp"], utc=True)
    weather["timestamp"] = pd.to_datetime(weather["timestamp"], utc=True)

    print("=== OpenAQ PM2.5 EDA ===")
    print(f"Total raw rows: {len(pm25)}")
    print(f"Negative/invalid PM2.5 values (<= 0): {(pm25['value'] <= 0).sum()}")
    dups = pm25.duplicated(subset=["sensor_id", "timestamp"]).sum()
    print(f"Duplicate (sensor_id, timestamp) rows: {dups}")

    # Clean: keep strictly positive, non-null, deduplicated observations
    pm25_clean = pm25[pm25["value"] > 0].drop_duplicates(subset=["sensor_id", "timestamp"]).copy()
    pm25_clean["openaq_timestamp"] = pm25_clean["timestamp"]
    pm25_clean["timestamp_hour"] = pm25_clean["timestamp"].dt.floor("h")
    weather["timestamp_hour"] = weather["timestamp"].dt.floor("h")
    print(f"Clean PM2.5 rows: {len(pm25_clean)}")

    city_stats = pm25_clean.groupby("city")["value"].agg(["count", "mean", "median", "std", "min", "max"]).round(2)
    print("\nPM2.5 (µg/m³) Summary by City:")
    print(city_stats.to_string())

    print("\n=== Temporal Alignment (OpenAQ + Open-Meteo) ===")
    aligned = pd.merge(
        pm25_clean,
        weather[["location_id", "timestamp_hour", "temperature", "humidity", "wind_speed", "wind_direction", "precipitation", "pressure"]],
        on=["location_id", "timestamp_hour"],
        how="inner",
    )
    alignment_rate = len(aligned) / len(pm25_clean) * 100 if len(pm25_clean) else 0
    print(f"Aligned rows: {len(aligned)} / {len(pm25_clean)} ({alignment_rate:.2f}%)")

    out_path = PROCESSED_DIR / "aligned_pm25_weather_2026-11-01_2026-12-25.csv"
    aligned.to_csv(out_path, index=False)
    print(f"Saved aligned dataset to {out_path}")


if __name__ == "__main__":
    main()
