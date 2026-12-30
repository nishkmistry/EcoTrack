# EcoTrack

**A Geo-Temporal Environmental Intelligence and Pollution Prediction Platform Using MongoDB and Machine Learning**

EcoTrack collects real public environmental observations (OpenAQ v3 and Open-Meteo ERA5), stores them in MongoDB using time-series collections and geospatial indexing, and applies machine learning (XGBoost, Random Forest, Isolation Forest, DBSCAN) to predict PM2.5 concentrations, detect anomalies, and identify pollution hotspots across Indian cities.

---

## Target Cities
- **Surat** (`LOC001`), **Ahmedabad** (`LOC002`), **Delhi** (`LOC003`), **Mumbai** (`LOC004`), **Bengaluru** (`LOC005`), **Chennai** (`LOC006`)

## Technology Stack
- **Database**: MongoDB 7 (Docker `ecotrack-mongo`, Time-Series Collections, `2dsphere` & Compound Indexes, JSON Schema Validation)
- **Data Ingestion & Processing**: Python, Pandas, NumPy, Requests
- **Machine Learning**: Scikit-learn (Random Forest, Isolation Forest, DBSCAN), XGBoost, Joblib
- **Backend**: FastAPI, Uvicorn, PyMongo
- **Frontend**: React (Vite), Recharts, Leaflet (`react-leaflet`), Lucide Icons

---

## Project Structure
```text
EcoTrack/
├── backend/
│   ├── app/main.py              # FastAPI REST API
│   └── requirements.txt
├── database/
│   ├── setup_mongodb.py         # Collections, validators, 2dsphere & compound indexes
│   ├── load_data.py             # Bulk loader for locations, stations, pollution & weather
│   ├── advanced_queries.py      # $near, $lookup, $facet, $bucket, $setWindowFields, $merge
│   └── benchmark.py             # explain("executionStats") index performance comparison
├── frontend/
│   ├── src/App.jsx              # Interactive dashboard (Map, Trends, Anomalies, Forecast)
│   └── package.json
├── ingestion/
│   ├── openaq_audit.py          # OpenAQ v3 station & PM2.5 coverage audit
│   ├── openaq_ingestion.py      # Hourly PM2.5 ingestion
│   ├── openmeteo_ingestion.py   # Hourly ERA5 weather ingestion
│   ├── eda_pipeline.py          # Cleaning, deduplication & UTC temporal alignment
│   └── requirements.txt
├── ml/
│   ├── feature_engineering.py   # Lag, rolling & cyclical features from MongoDB
│   ├── train_prediction.py      # Chronological evaluation & XGBoost model registration
│   ├── anomaly_detection.py     # Isolation Forest anomaly detection
│   ├── hotspot_detection.py     # DBSCAN geographical clustering
│   └── requirements.txt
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
.\.venv\Scripts\python.exe -m pip install -r ingestion/requirements.txt -r ml/requirements.txt -r backend/requirements.txt
```
Copy `.env.example` to `.env` and set your `OPENAQ_API_KEY` (get a free key at [explore.openaq.org/register](https://explore.openaq.org/register)).

### 2. Start MongoDB (Docker)
```powershell
docker run -d --name ecotrack-mongo -p 27017:27017 -v ecotrack_mongo_data:/data/db mongo:7
```

### 3. Data Ingestion & EDA
```powershell
.\.venv\Scripts\python.exe ingestion/openmeteo_ingestion.py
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

### 5. Machine Learning Pipeline
```powershell
.\.venv\Scripts\python.exe ml/train_prediction.py
.\.venv\Scripts\python.exe ml/anomaly_detection.py
.\.venv\Scripts\python.exe ml/hotspot_detection.py
```

### 6. Run Backend & Frontend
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

### 7. Run Integration Tests
```powershell
.\.venv\Scripts\python.exe -m unittest tests/test_ecotrack.py -v
```
