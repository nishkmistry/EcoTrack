# EcoTrack

**Geo-Temporal Environmental Intelligence and Pollution Prediction Platform Using MongoDB and Machine Learning**

## Overview
EcoTrack collects real public environmental observations (OpenAQ, Open-Meteo, NASA POWER), stores them in MongoDB (using time-series collections, 2dsphere geospatial indexing, and aggregation pipelines), and applies machine learning (XGBoost, Isolation Forest, DBSCAN) to predict PM2.5 concentrations, detect anomalies, and identify pollution hotspots across Indian cities.

## Project Structure
- `ingestion/`: Public dataset acquisition, validation, and preprocessing scripts
- `database/`: MongoDB collection setup, indexes, schema validators, aggregation queries, and benchmarks
- `ml/`: Feature engineering, PM2.5 prediction, anomaly detection, and hotspot clustering
- `backend/`: FastAPI application
- `frontend/`: React + Tailwind + Leaflet + Recharts dashboard
- `data/`: Local raw/processed/external data (gitignored)
- `tests/`: Automated tests

## Setup
1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   pip install -r ingestion/requirements.txt
   ```
2. Copy `.env.example` to `.env` and configure your `OPENAQ_API_KEY` and `MONGODB_URI`.
