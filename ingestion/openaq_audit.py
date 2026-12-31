"""
OpenAQ v3 Station & Multi-Pollutant Coverage Audit Script for EcoTrack.
Requires OPENAQ_API_KEY in .env or environment variables.
Inspects Indian monitoring stations, available parameters (pm25, pm10, no2, so2, co, o3),
and temporal coverage for target cities.
"""

import os
import sys
from pathlib import Path
import requests
import pandas as pd
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

OPENAQ_BASE = "https://api.openaq.org/v3"

TARGET_POLLUTANTS = ["pm25", "pm10", "no2", "so2", "co", "o3"]

TARGET_CITIES = {
    "LOC001": {"name": "Surat", "lat": 21.1702, "lon": 72.8311},
    "LOC002": {"name": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
    "LOC003": {"name": "Delhi", "lat": 28.6139, "lon": 77.2090},
    "LOC004": {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "LOC005": {"name": "Bengaluru", "lat": 12.9716, "lon": 77.5946},
    "LOC006": {"name": "Chennai", "lat": 13.0827, "lon": 80.2707},
}


def audit_city_stations(api_key: str, radius_m: int = 25000) -> pd.DataFrame:
    """Query OpenAQ v3 /locations around each target city."""
    headers = {"X-API-Key": api_key}
    rows = []

    for loc_id, info in TARGET_CITIES.items():
        params = {
            "coordinates": f"{info['lat']},{info['lon']}",
            "radius": radius_m,
            "limit": 100,
        }
        resp = requests.get(f"{OPENAQ_BASE}/locations", headers=headers, params=params, timeout=30)
        resp.raise_for_status()
        results = resp.json().get("results", [])

        for st in results:
            sensors = st.get("sensors", [])
            param_names = sorted({(s.get("parameter") or {}).get("name") for s in sensors if s.get("parameter")})
            param_set = set(param_names)
            coords = st.get("coordinates") or {}
            row = {
                "location_id": loc_id,
                "city": info["name"],
                "openaq_location_id": st.get("id"),
                "station_name": st.get("name"),
                "latitude": coords.get("latitude"),
                "longitude": coords.get("longitude"),
                "parameters": ",".join(param_names),
                "pollutant_count": sum(1 for p in TARGET_POLLUTANTS if p in param_set),
                "datetime_first": (st.get("datetimeFirst") or {}).get("utc"),
                "datetime_last": (st.get("datetimeLast") or {}).get("utc"),
            }
            for p in TARGET_POLLUTANTS:
                row[f"has_{p}"] = p in param_set
            rows.append(row)

    return pd.DataFrame(rows)


def main():
    api_key = os.getenv("OPENAQ_API_KEY", "").strip()
    if not api_key or api_key == "your_openaq_api_key_here":
        print("ERROR: OPENAQ_API_KEY is not set in .env or environment.", file=sys.stderr)
        print("Get a free API key at https://explore.openaq.org/register and add it to .env", file=sys.stderr)
        sys.exit(1)

    df = audit_city_stations(api_key)
    out_dir = BASE_DIR / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "openaq_station_audit.csv"
    df.to_csv(out_path, index=False)

    print(f"Total stations found: {len(df)}")
    if not df.empty:
        agg_spec = {"total_stations": ("openaq_location_id", "count")}
        for p in TARGET_POLLUTANTS:
            agg_spec[f"{p}_stations"] = (f"has_{p}", "sum")
        summary = df.groupby("city").agg(**agg_spec)
        print("\nMulti-pollutant station coverage by city:")
        print(summary.to_string())
        print(f"\nDetailed audit saved to {out_path}")


if __name__ == "__main__":
    main()
