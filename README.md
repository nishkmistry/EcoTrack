# EcoTrack

**A Geo-Temporal Environmental Intelligence and Pollution Prediction Platform Using MongoDB and Machine Learning**

EcoTrack collects real public environmental observations (OpenAQ v3, Open-Meteo ERA5, and NASA POWER MERRA-2), stores them in MongoDB using time-series collections and geospatial indexing, and serves operational 1h/6h/24h PM2.5 forecasts from the Copernicus CAMS global air-quality model. Any city worldwide can be added on the fly via geocoding.

---

## Target Cities
- **Surat** (`LOC001`), **Ahmedabad** (`LOC002`), **Delhi** (`LOC003`), **Mumbai** (`LOC004`), **Bengaluru** (`LOC005`), **Chennai** (`LOC006`)

## Technology Stack
- **Database**: MongoDB 7 (Docker `ecotrack-mongo`, Time-Series Collections, `2dsphere` & Compound Indexes, JSON Schema Validation)
- **Data Ingestion & Processing**: Python, Pandas, NumPy, Requests
- **Forecasting**: Copernicus CAMS global air-quality model (via Open-Meteo Air Quality API)
- **Backend**: FastAPI, Uvicorn, PyMongo
- **Frontend**: React (Vite), Recharts, Leaflet (`react-leaflet`), Lucide Icons

---

## Project Structure
```text
EcoTrack/
├── backend/
│   ├── app/main.py              # FastAPI REST API (geo-temporal queries, anomalies, CAMS forecasts)
│   └── requirements.txt
├── database/
│   ├── setup_mongodb.py         # Collections, validators, 2dsphere & compound indexes
│   ├── load_data.py             # Bulk loader for locations, stations, pollution & weather
│   ├── advanced_queries.py      # $near, $lookup, $facet, $bucket, $setWindowFields, $merge
│   └── benchmark.py             # explain("executionStats") index performance comparison
├── frontend/
│   ├── src/App.jsx              # Interactive dashboard (Map, Trends, Anomalies, CAMS Forecast)
│   └── package.json
├── ingestion/
│   ├── openaq_audit.py          # OpenAQ v3 station & PM2.5 coverage audit
│   ├── openaq_ingestion.py      # Hourly PM2.5 ingestion
│   ├── openmeteo_ingestion.py   # Hourly ERA5 weather ingestion
│   ├── nasa_ingestion.py        # Daily NASA POWER (MERRA-2) weather ingestion
│   ├── eda_pipeline.py          # Cleaning, deduplication & UTC temporal alignment
│   └── requirements.txt
├── data/
│   ├── raw/                     # Unmodified API responses (OpenAQ, Open-Meteo, NASA POWER)
│   └── processed/               # Normalized CSVs + aligned PM2.5/weather dataset
├── docs/
│   ├── database_design.md       # Collection schemas, indexes & advanced operations
│   └── api_documentation.md     # FastAPI endpoint reference
├── tests/
│   └── test_ecotrack.py         # MongoDB, geospatial & FastAPI integration tests
├── .env.example
└── README.md
```

---

## Setup & Running Locally

### 1. Environment & Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r ingestion/requirements.txt -r backend/requirements.txt
```
Copy `.env.example` to `.env` and set your `OPENAQ_API_KEY` (get a free key at [explore.openaq.org/register](https://explore.openaq.org/register)). The Copernicus CAMS forecast and Open-Meteo/NASA POWER endpoints need no API key.

### 2. Start MongoDB (Docker)
```powershell
docker run -d --name ecotrack-mongo -p 27017:27017 -v ecotrack_mongo_data:/data/db mongo:7
```

### 3. Data Ingestion & EDA
```powershell
.\.venv\Scripts\python.exe ingestion/openmeteo_ingestion.py
.\.venv\Scripts\python.exe ingestion/nasa_ingestion.py
.\.venv\Scripts\python.exe ingestion/openaq_audit.py
.\.venv\Scripts\python.exe ingestion/openaq_ingestion.py
.\.venv\Scripts\python.exe ingestion/eda_pipeline.py
```

### 4. MongoDB Setup, Bulk Load & Benchmarking
```powershell
.\.venv\Scripts\python.exe database/setup_mongodb.py
.\.venv\Scripts\python.exe database/load_data.py
.\.venv\Scripts\python.exe database/advanced_queries.py
.\.venv\Scripts\python.exe database/benchmark.py
```

### 5. Run Backend & Frontend
- **FastAPI Backend**:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
  ```
- **React Frontend**:
  ```powershell
  cd frontend
  npm.cmd install
  npm.cmd run dev
  ```

### 6. Run Integration Tests
```powershell
.\.venv\Scripts\python.exe -m unittest tests/test_ecotrack.py -v
```

---

## API Endpoints

| Method | Endpoint                          | Description                                                        |
| ------ | --------------------------------- | ------------------------------------------------------------------ |
| GET    | `/api/health`                     | Database ping & active forecast provider                           |
| GET    | `/api/locations`                  | All monitored cities                                               |
| GET    | `/api/stations?lat=&lon=&radius_m=` | Stations (optionally within a radius via `2dsphere` `$near`)      |
| GET    | `/api/pollution/summary`          | Per-city PM2.5 mean/max/min (from `pollution_summaries`)           |
| GET    | `/api/pollution/trends/{location_id}` | Hourly PM2.5 trend series                                        |
| GET    | `/api/anomalies?location_id=`     | Isolation Forest anomalies                                         |
| GET    | `/api/hotspots`                   | DBSCAN station clusters with CPCB categories                       |
| POST   | `/api/predict/{location_id}`      | Fetch & store a Copernicus CAMS 1h/6h/24h forecast                 |
| GET    | `/api/predictions/all`            | CAMS forecast for every city                                       |
| POST   | `/api/locations/add?name=`        | Geocode any city and return its CAMS forecast                      |

---

## Data Integrity Rules
- No synthetic or fabricated environmental measurements; all values come from public sources.
- Raw source data is preserved before cleaning.
- Measurement units, provenance (source, dataset, ingestion time), and original + UTC timestamps are stored explicitly.
- Model/reanalysis-derived weather is flagged with `is_model_reanalysis: true`.
- A statistical anomaly is **not** treated as a confirmed pollution emergency.
