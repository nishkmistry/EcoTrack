# EcoTrack — API Documentation

FastAPI backend (`backend/app/main.py`), served by Uvicorn on port 8000.
CORS is enabled for all origins. The forecast provider is Copernicus CAMS
(global air-quality model, ~0.4° resolution) via the Open-Meteo Air Quality API.

**Base URL:** `http://localhost:8000/api`

---

## Endpoints

### `GET /api/health`
Liveness + database ping.
```json
{ "status": "ok", "database": "ecotrack", "forecast_provider": "Copernicus CAMS" }
```

### `GET /api/locations`
Returns all monitored cities (GeoJSON `coordinates`, `name`, `state`, `country`).

### `GET /api/stations`
Returns all stations, or only those within a radius when `lat` & `lon` are given.

| Query param | Type   | Default | Constraints         |
| ----------- | ------ | ------- | ------------------- |
| `lat`       | float  | —       | optional            |
| `lon`       | float  | —       | optional            |
| `radius_m`  | int    | 25000   | 100 … 500000        |

Uses a `2dsphere` `$near` query when coordinates are supplied.

### `GET /api/pollution/summary`
Per-city PM2.5 statistics from `pollution_summaries` (populated by `$merge`).
Returns rows sorted by mean PM2.5 descending, with `avg_pm25`, `max_pm25`, `min_pm25`.

### `GET /api/pollution/trends/{location_id}`
Hourly PM2.5 trend series for a location.

| Query param | Type | Default | Constraints |
| ----------- | ---- | ------- | ----------- |
| `limit`     | int  | 168     | 1 … 1000    |

### `GET /api/anomalies`
Isolation Forest anomalies, newest first.

| Query param   | Type   | Default |
| ------------- | ------ | ------- |
| `location_id` | string | —       |
| `limit`       | int    | 50      |

### `GET /api/hotspots`
DBSCAN clustering of stations on `[lat, lon, avg_pm25]` (standardized,
`eps=0.8`, `min_samples=2`). Each station includes its CPCB PM2.5 category/color
and `cluster_id`.

### `POST /api/predict/{location_id}`
Fetches the Copernicus CAMS PM2.5 forecast for a city, stores it in `predictions`,
and returns 1h/6h/24h values plus the latest observed PM2.5 and its CPCB category.
```json
{
  "location_id": "LOC003",
  "latest_pm25": 145.2,
  "latest_category": { "category": "Poor", "color": "#f97316" },
  "predicted_next_hour_pm25": 148.1,
  "forecasts": { "1h": 148.1, "6h": 152.7, "24h": 139.4 },
  "unit": "µg/m³",
  "model": { "name": "CAMS", "provider": "Copernicus", "version": "operational-cams-global" }
}
```

### `GET /api/predictions/all`
Returns the CAMS forecast for every city. Any per-city failure is captured as an
`error` field on that city's entry rather than failing the whole request.

### `POST /api/locations/add?name={city}`
Geocodes any city via the Open-Meteo Geocoding API, upserts it into `locations`,
and returns its CAMS forecast.
```json
{
  "location": { "_id": "LOC_...", "name": "Pune", "state": "...", "coordinates": {...} },
  "forecast": { "...": "..." }
}
```

---

## Error handling
- `404` — unknown location, or city name that cannot be geocoded.
- `502` — Copernicus CAMS forecast unavailable.
- `503`/connection error — MongoDB is not running (surfaced as a failed `/health` ping).

## CPCB PM2.5 sub-index categories (`get_cpcb_pm25_category`)
| PM2.5 (µg/m³) | Category    | Color    |
| ------------- | ----------- | -------- |
| ≤ 30          | Good        | `#22c55e`|
| 31–60         | Satisfactory| `#84cc16`|
| 61–90         | Moderate    | `#eab308`|
| 91–120        | Poor        | `#f97316`|
| 121–250       | Very Poor   | `#ef4444`|
| > 250         | Severe      | `#991b1b`|
