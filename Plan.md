# **EcoTrack – Final Project Specification**



Finalized project direction

Advanced individual project



# **EcoTrack: A Geo-Temporal Environmental Intelligence and Pollution Prediction Platform Using MongoDB and Machine Learning**

**Project domain:** NoSQL Database + Artificial Intelligence + Environmental Analytics

**Primary database:** MongoDB

**Development approach:** Real public environmental datasets only. No simulated sensor readings or fabricated environmental measurements.

I recommend developing EcoTrack as a platform that collects publicly available environmental observations, stores them efficiently in MongoDB, analyses geographical and temporal pollution patterns, and uses machine learning to predict future environmental conditions.

The central idea is:

> Transform raw environmental datasets into searchable, geographically aware, time-series information that can support pollution analysis, hotspot identification, and predictive environmental intelligence.

## **1. Final project objectives**

EcoTrack will have six major objectives:

1. **Environmental data management:** Collect and consolidate real air-quality and weather datasets from public sources.
2. **Geospatial analysis:** Identify locations with high pollution levels and visualize geographical pollution patterns.
3. **Temporal analysis:** Understand how environmental conditions change hourly, daily, monthly and seasonally.
4. **Machine learning:** Predict future air-quality indicators using historical observations and meteorological variables.
5. **Anomaly detection:** Identify unusual pollution patterns and sudden changes in environmental measurements.
6. **MongoDB optimization:** Demonstrate advanced NoSQL database modelling, indexing, aggregation and query optimization.

### **Recommended geographical scope**

Start with **Indian cities**, with Surat, Ahmedabad, Delhi, Mumbai, Bengaluru and Chennai as potential study locations, depending on public data availability.

This gives the project a meaningful Indian environmental context without making data collection excessively complicated.

[Google Maps now provides hyperlocal air quality indexes (AQI) across India just in time for winter | Technology News - The Indian Express](https://images.openai.com/static-rsc-4/xYb61n4g79TryBi6QVEWZD3zlhQ1GXJ0xvp3fo5OVy1WULCv92DLeHmaZoBQnnLoL0GbizzYwy-tvjk35c5Dn8qTYZCtZtmyYhzHqTvmXxbSw_dSm6WF5o-mST1s9rZi9qInQbaQ7_hrVKFHyMJ7BynE6cQkkM20f42GIzxjoL0?purpose=inline)

[On Diwali night, Delhi, Noida and Gurugram's air quality turns ‘very poor’ | Latest News Delhi](https://images.openai.com/static-rsc-4/VuO0OhG0bs0oLdUgXp3IUdeubQtiAw0SVfGLL1nfEAQNBMkB8lJtZeriorCvNDGiDMDcCTyAdXNBCG0jJ4FtPMH0gXan5oHbyv07oUwC6UHx_h4wMwpvKRWq68UbgZurUWKGrhvb2NGnBAenOOqstoL_2sbdek8Pu3TTaZT-bmU?purpose=inline)

[Built an interactive Power BI dashboard for air quality monitoring in India | Jisha Elsa John posted on the topic | LinkedIn](https://images.openai.com/static-rsc-4/P3FIzdOE1mr6qhxLImI3zFUTe_GTCGcfuCccnKNTLZ_hpOHsyCpCxwepLXITcfIqdqiDy9MuDZuQnsZI_RXGH4MYJw6muiM2epLdyUZHWJGkiE5ulBMnwqT0zgDy0P-O_4c1SJ81_Qcv6uqSRzf7QZjuGZHuMEvmd_DftmOx_uk?purpose=inline)

[India Air Quality Alert](https://images.openai.com/static-rsc-4/VTaFax2nyjRH3SHfIFt2imFDOwXesBvrsOW6fbvFPbniXlCR0oldBUb_bC9aJLYdq20qL73_fPS1Gze_iJqBz4XW0t8Oydl8CWGF6X0FWROOVLswmyn_49XZwdD0Yo5_dx67YYAzBiUjlJDklWTQSp69Nt9vD7wh5au70LKBx5o?purpose=inline)

11

## **2. Project scope and functional modules**

| Module                | Functionality                              | Priority  |
| --------------------- | ------------------------------------------ | --------- |
| Data ingestion        | Import public environmental datasets       | Essential |
| Data preprocessing    | Clean, normalize and validate observations | Essential |
| MongoDB storage       | Store environmental and geographical data  | Essential |
| Geospatial analytics  | Identify pollution hotspots                | Essential |
| Temporal analytics    | Analyze historical pollution patterns      | Essential |
| ML prediction         | Predict PM2.5 / AQI-related values         | Essential |
| Anomaly detection     | Detect unusual pollution readings          | Advanced  |
| Interactive dashboard | Maps, charts and reports                   | Essential |
| Database benchmarking | Compare indexing and query performance     | Advanced  |

**Important distinction:** AQI is not a single pollutant measurement. It is an index calculated under a specific country's methodology. We should retain the original pollutant concentrations and the AQI methodology/version rather than treating all AQI values from different sources as directly interchangeable.

# **3. Public data sources**

Since you selected real public datasets only, data sourcing is one of the most important parts of this project.

I recommend combining environmental observations with meteorological information.

## **3.1 Recommended public datasets**

I recommend using three primary data sources and keeping the source attribution with every imported record.

[OpenAQ - Registry of Open Data on AWS](https://images.openai.com/static-rsc-4/2SOdQFPYlSr2u00KASZ6xCEEi_iwOf1OPpIIfhjmhRmBZO4HrNbJlZ_nnU4D4dN7seTLR6kMRia6e2YUAMPK8Jc7zVk66zBrt1Mc2aBlrg-E40qzxhDrlXFwnQdTHQ4hM1ig9bQveO4J2dgYKTFgJpAA3Xnx87c0Y4zK-8ZLrZQ?purpose=inline)

**A. OpenAQ**

Primary source

Air-quality observations from monitoring stations worldwide.

Data to collect:

- PM2.5
- PM10
- NO₂
- SO₂
- CO
- O₃
- Station coordinates and timestamps

Website: [OpenAQ](https://openaq.org/?utm_source=chatgpt.com) · [API documentation](https://docs.openaq.org/?utm_source=chatgpt.com)

[The POWER of Earth Science Data | NASA Earthdata](https://images.openai.com/static-rsc-4/iSmTV5AHmvZTkIObDuIxEUpSLej7nQ1wc5z0YrejFLGWYH5KILANfuDOPMG7J_ZPKbM2xj5hEAK-N8YtAgRY5ZF82Cg1OQUAioDiebXp80tQWnaLuIfyn46BChrFuone7jAB7rNEkNXfKjG-HtySoWVyZBsIGaK33yCJ-JDt354?purpose=inline)

**B. NASA POWER**

Historical meteorological data associated with geographical coordinates.

Data to collect:

- Temperature
- Relative humidity
- Wind speed
- Wind direction
- Precipitation
- Atmospheric pressure

Website: [NASA POWER Daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/?utm_source=chatgpt.com).

[Open-Meteo 🌤🌍 (@open_meteo) on X](https://images.openai.com/static-rsc-4/D26_bvoVeej80NOkyVq1CmihEnUmRnOJr4O_i5uNFcHr3Y10EitLf_BcOTGRuZ0XSk-wLXrger_bxuRijX980Bl0xzzqscmzBerHaK_UAZzinVGUcFOLX57Oojv9fVKJhZpGy6-m6qJSpfiqGkv28tiFyTIWBAoosbvGNpJVI7Q?purpose=inline)

**C. Open-Meteo**

Historical hourly weather data for geographical locations.

Data to collect:

- Hourly temperature
- Humidity
- Wind speed
- Wind direction
- Rainfall
- Atmospheric pressure

Website: [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api?utm_source=chatgpt.com).

**My recommended data strategy:**

| Dataset    | Role in EcoTrack            |
| ---------- | --------------------------- |
| OpenAQ     | Main pollution measurements |
| NASA POWER | Meteorological variables    |
| Open-Meteo | Hourly weather features     |

One important consideration: OpenAQ monitoring stations and NASA/Open-Meteo weather grids may not share identical coordinates or temporal resolution. We will need spatial and temporal matching, and must retain each source's original timestamp and location.

For the first version, I would use OpenAQ as the pollution target and Open-Meteo as the primary weather feature source. NASA POWER can provide an additional comparison or supplementary dataset.

The public datasets must be checked for station coverage, missing values, licensing and API access before we commit to a particular city or date range. Also, weather reanalysis data is model-derived rather than a direct local weather-station observation. We will label it accordingly.

## **3.2 Data ingestion strategy**

The data pipeline will work as follows:

**Public datasets**

OpenAQ · NASA POWER · Open-Meteo

**Python ingestion pipeline**

API extraction · CSV/JSON import · Pagination

**Data preprocessing**

Cleaning · Unit normalization · Missing data handling · Timestamp normalization

**MongoDB storage**

Raw records · Normalized observations · Metadata

**Analytics and ML**

Aggregation · Feature engineering · Training · Prediction

**EcoTrack dashboard**

Pollution maps · Historical trends · Predictions · Alerts

**Data integrity rules**

- Never invent or fill missing pollution measurements with artificial readings.
- Preserve raw source data before applying cleaning transformations.
- Store measurement units explicitly.
- Keep original timestamps and normalized UTC timestamps.
- Store data provenance: source, dataset identifier, import time and licence.
- Mark interpolated or estimated features separately from observed values.
- Avoid treating duplicate station measurements as independent observations.

This data provenance will be particularly important when explaining your ML results.

# **4. MongoDB database design**

Database name: `ecotrack`

I recommend a hybrid document model: time-series collections for measurements, regular collections for metadata, and separate collections for analytical outputs.

This allows us to demonstrate both MongoDB's document model and its dedicated time-series functionality.

## **4.1 Proposed collection structure**

| Collection            | Type        | Purpose                         |
| --------------------- | ----------- | ------------------------------- |
| `locations`           | Regular     | Cities and geographical regions |
| `stations`            | Regular     | Air-quality monitoring stations |
| `pollution_readings`  | Time-series | Pollutant measurements          |
| `weather_readings`    | Time-series | Meteorological measurements     |
| `data_sources`        | Regular     | Dataset and API provenance      |
| `ingestion_jobs`      | Regular     | Import tracking and errors      |
| `ml_models`           | Regular     | Model versions and parameters   |
| `predictions`         | Regular     | Predicted environmental values  |
| `anomalies`           | Regular     | Detected unusual observations   |
| `pollution_summaries` | Regular     | Precomputed analytical results  |

## **4.2 Collection relationships**

This is a logical relationship diagram, not a relational schema. MongoDB will implement these relationships through document references and selected embedded documents.

## **4.3 Detailed MongoDB document schemas**

Here are the proposed structures for the most important collections.

### **A.&#x20;**`locations`

Stores geographical information about monitored cities and regions.

```json
{
  "_id": "LOC001",
  "name": "Surat",
  "state": "Gujarat",
  "country": "India",
  "coordinates": {
    "type": "Point",
    "coordinates": [72.8311, 21.1702]
  },
  "region_type": "city",
  "created_at": "2026-12-26T00:00:00Z"
}
```

Use GeoJSON coordinates in `[longitude, latitude]` order.

### **B.&#x20;**`stations`

Stores air-quality monitoring station metadata.

```json
{
  "_id": "STA001",
  "name": "Surat Monitoring Station",
  "location_id": "LOC001",
  "coordinates": {
    "type": "Point",
    "coordinates": [72.8311, 21.1702]
  },
  "source": "OpenAQ",
  "source_station_id": "source-specific-id",
  "parameters": [
    "pm25",
    "pm10",
    "no2"
  ],
  "status": "active"
}
```

### **C.&#x20;**`pollution_readings`

This will be one of the most important collections.

Create it as a MongoDB time-series collection.

```javascript
db.createCollection("pollution_readings", {
  timeseries: {
    timeField: "timestamp",
    metaField: "metadata",
    granularity: "hours"
  }
});
```

Example document:

```json
{
  "timestamp": "2026-12-25T10:00:00Z",
  "metadata": {
    "station_id": "STA001",
    "location_id": "LOC001",
    "source": "OpenAQ"
  },
  "pollutant": "pm25",
  "value": 45.6,
  "unit": "µg/m³",
  "quality_flag": "valid"
}
```

In actual implementation, use BSON `Date` rather than storing timestamps as strings.

**Why time-series?**

Pollution measurements are inherently time-dependent. MongoDB time-series collections are optimized for storing and querying measurements with shared metadata.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.mongodb.com\&sz=32)

MongoDB Docs+1



### **D.&#x20;**`weather_readings`

```json
{
  "timestamp": "2026-12-25T10:00:00Z",
  "metadata": {
    "location_id": "LOC001",
    "source": "Open-Meteo",
    "dataset": "ERA5"
  },
  "temperature": 29.5,
  "humidity": 68,
  "wind_speed": 8.2,
  "wind_direction": 240,
  "precipitation": 0.2,
  "pressure": 1012.5
}
```

### **E.&#x20;**`ml_models`

Tracks trained machine-learning models.

```json
{
  "_id": "MODEL001",
  "name": "PM2.5 Prediction Model",
  "algorithm": "XGBoost",
  "target": "pm25",
  "features": [
    "temperature",
    "humidity",
    "wind_speed",
    "wind_direction",
    "precipitation",
    "historical_pm25"
  ],
  "version": "1.0",
  "metrics": {
    "mae": 0.0,
    "rmse": 0.0,
    "r2": 0.0
  },
  "training_period": {
    "start": "2024-01-01",
    "end": "2025-12-31"
  }
}
```

The metric values above are placeholders, not claimed model results.

### **F.&#x20;**`predictions`

Stores model-generated forecasts.

```json
{
  "_id": "PRED001",
  "location_id": "LOC001",
  "target": "pm25",
  "forecast_generated_at": "2026-12-26T10:00:00Z",
  "forecast_for": "2026-12-26T11:00:00Z",
  "predicted_value": 52.4,
  "unit": "µg/m³",
  "model_id": "MODEL001",
  "model_version": "1.0",
  "confidence_interval": {
    "lower": 45.0,
    "upper": 60.0
  }
}
```

The confidence interval should be generated by an appropriate prediction method, not arbitrarily assigned.

### **G.&#x20;**`anomalies`

```json
{
  "_id": "ANM001",
  "location_id": "LOC001",
  "station_id": "STA001",
  "pollutant": "pm25",
  "timestamp": "2026-12-26T10:00:00Z",
  "observed_value": 180.5,
  "expected_range": {
    "lower": 20,
    "upper": 100
  },
  "detection_method": "IsolationForest",
  "severity": "high",
  "status": "unreviewed"
}
```

An anomaly is a statistically unusual observation, not automatically a confirmed pollution emergency.

# **5. Advanced MongoDB operations**

This section is particularly important because the project is for your NoSQL Database subject.

I recommend implementing and demonstrating at least eight advanced database operations.

## **5.1 Geospatial indexing**

Create a 2dsphere index on the stations collection.

```javascript
db.stations.createIndex({
  coordinates: "2dsphere"
});
```

Find monitoring stations within a geographical radius:

```javascript
db.stations.find({
  coordinates: {
    $near: {
      $geometry: {
        type: "Point",
        coordinates: [72.8311, 21.1702]
      },
      $maxDistance: 10000
    }
  }
});
```

This finds stations within 10 km of the selected coordinates.

## **5.2 Pollution aggregation**

Calculate average PM2.5 concentration for each location.

```javascript
db.pollution_readings.aggregate([
  {
    $match: {
      pollutant: "pm25"
    }
  },
  {
    $group: {
      _id: "$metadata.location_id",
      avg_pm25: {
        $avg: "$value"
      },
      max_pm25: {
        $max: "$value"
      },
      total_readings: {
        $sum: 1
      }
    }
  },
  {
    $sort: {
      avg_pm25: -1
    }
  }
]);
```

## **5.3 Monthly pollution trends**

```javascript
db.pollution_readings.aggregate([
  {
    $match: {
      pollutant: "pm25"
    }
  },
  {
    $group: {
      _id: {
        year: {
          $year: "$timestamp"
        },
        month: {
          $month: "$timestamp"
        },
        location: "$metadata.location_id"
      },
      average: {
        $avg: "$value"
      }
    }
  },
  {
    $sort: {
      "_id.year": 1,
      "_id.month": 1
    }
  }
]);
```

## **5.4 Compound indexing**

For regular collections, use compound indexes for common filters.

For example:

```javascript
db.predictions.createIndex({
  location_id: 1,
  target: 1,
  forecast_for: -1
});
```

For time-series collections, indexing has special limitations and behaviour. Do not assume that every ordinary collection index strategy applies identically.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.mongodb.com\&sz=32)

MongoDB Docs+1



## **5.5 Query performance benchmarking**

Compare:

- Query execution without an additional secondary index.
- Query execution with an appropriate index.
- Documents examined.
- Keys examined.
- Execution time.

Example:

```javascript
db.stations.find({
  location_id: "LOC001"
}).explain("executionStats");
```

Record the results in a benchmark report.

## **5.6 Additional operations**

| Operation          | Demonstration                                             |
| ------------------ | --------------------------------------------------------- |
| `$lookup`          | Join station metadata with locations                      |
| `$facet`           | Generate multiple pollution statistics in one aggregation |
| `$bucket`          | Classify pollutant values into concentration ranges       |
| `$setWindowFields` | Calculate moving averages                                 |
| `$merge`           | Save analytical results into regular summary collections  |
| `$bulkWrite`       | Efficiently import batches of records                     |
| Schema validation  | Validate regular metadata and prediction collections      |

**Important architectural detail:** MongoDB time-series collections do not support Change Streams or collection-level schema validation. Therefore, validate incoming data in the Python ingestion layer or a regular staging collection, and use Change Streams on a regular collection if live dashboard notifications are needed. We should not build the architecture around unsupported time-series features.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://www.mongodb.com\&sz=32)

MongoDB Docs+1



# **6. Machine Learning architecture**

Since your primary focus is MongoDB + AI/ML, I recommend making the ML component a substantial part of the project rather than adding a basic prediction model just for appearance.

I would implement three ML components.

## **6.1 PM2.5 prediction**

Primary ML component

**Objective:** Predict PM2.5 concentration for a location over the next 1, 6 and 24 hours, where sufficient historical data exists.

Recommended algorithms:

| Algorithm         | Purpose                                  |
| ----------------- | ---------------------------------------- |
| Linear Regression | Baseline model                           |
| Random Forest     | Nonlinear relationships                  |
| XGBoost           | Main prediction model                    |
| LSTM              | Optional time-series deep learning model |

Recommended features:

- Historical PM2.5 concentrations.
- PM10 concentrations.
- Temperature.
- Relative humidity.
- Wind speed.
- Wind direction.
- Precipitation.
- Hour of day.
- Day of week.
- Previous pollutant measurements (lag features).

**Output:**

**Illustrative prediction interface**

Example only – not actual environmental data

Current PM2.5

# **45.6**

µg/m³

Next hour

# **48.2**

µg/m³

Next 6 hours

# **53.7**

µg/m³

Illustrative PM2.5 observations and forecasts, not measured values.

HistoricalPredicted

28354249566 AM7 AM8 AM9 AM10 AM11 AM12 PM1 PM2 PM

Evaluate models using:

- MAE – Mean Absolute Error.
- RMSE – Root Mean Squared Error.
- R² – Coefficient of Determination.

Use chronological train/validation/test splits instead of random splitting. Avoid data leakage by ensuring that future weather observations or future pollutant values are not used as inputs to earlier predictions.

Also compare performance against a simple persistence baseline: predicting that the next reading will equal the latest available reading.

## **6.2 Pollution anomaly detection**

**Objective:** Identify unusual environmental observations.

Recommended algorithm: Isolation Forest.

Example:

Suppose historical PM2.5 measurements for a monitoring station normally fall within a certain distribution, but one observation is exceptionally different.

The system can:

1. Extract historical measurements from MongoDB.
2. Generate features.
3. Apply Isolation Forest.
4. Assign an anomaly score.
5. Store detected anomalies in MongoDB.
6. Display the result on the dashboard.

## **6.3 Pollution hotspot identification**

**Objective:** Identify geographical regions that consistently show elevated pollution.

Approach:

- Group monitoring stations geographically.
- Calculate average PM2.5 concentrations.
- Identify persistent high-concentration regions.
- Use DBSCAN to discover geographical clusters.
- Visualize hotspot locations on a map.

This makes EcoTrack more than a simple prediction system.

## **6.4 Final ML module structure**

**MongoDB historical environmental data**

**Python feature engineering**

**XGBoost**

Prediction

**Isolation Forest**

Anomalies

**DBSCAN**

Hotspots

**Store results in MongoDB**

**EcoTrack analytics dashboard**

# **7. Complete technical architecture**

Here is the technology stack I recommend.

| Layer             | Technology            |
| ----------------- | --------------------- |
| Frontend          | React.js              |
| Styling           | Tailwind CSS          |
| Maps              | Leaflet               |
| Charts            | Recharts              |
| Backend           | Python FastAPI        |
| Database          | MongoDB               |
| Database driver   | PyMongo               |
| Data processing   | Pandas, NumPy         |
| ML                | Scikit-learn, XGBoost |
| Visualization     | Plotly                |
| Model persistence | Joblib                |
| API testing       | Postman               |
| Version control   | Git + GitHub          |

### **How the components communicate**

1. Data ingestion scripts retrieve public datasets.
2. Python preprocesses and validates the records.
3. MongoDB stores the environmental observations.
4. FastAPI exposes database and ML operations.
5. The ML engine retrieves historical data and generates predictions.
6. Prediction results and anomaly records are stored in MongoDB.
7. React displays maps, charts, trends and model results.

## **8. Recommended project folder structure**

I would organize the project like this:

```plaintext
EcoTrack/
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── charts/
│       ├── maps/
│       ├── services/
│       └── App.jsx
│
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── controllers/
│   │   ├── services/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── main.py
│   │
│   └── requirements.txt
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── external/
│
├── ingestion/
│   ├── openaq_ingestion.py
│   ├── nasa_ingestion.py
│   ├── openmeteo_ingestion.py
│   ├── preprocessing.py
│   └── data_validation.py
│
├── ml/
│   ├── preprocessing.py
│   ├── feature_engineering.py
│   ├── train_prediction.py
│   ├── anomaly_detection.py
│   ├── hotspot_detection.py
│   ├── evaluation.py
│   └── saved_models/
│
├── database/
│   ├── create_collections.js
│   ├── create_indexes.js
│   ├── validators.js
│   ├── aggregation_queries.js
│   └── benchmark.js
│
├── notebooks/
│   ├── data_exploration.ipynb
│   ├── pollution_analysis.ipynb
│   └── model_experiments.ipynb
│
├── docs/
│   ├── project_proposal.md
│   ├── database_design.md
│   ├── api_documentation.md
│   ├── ml_documentation.md
│   └── references.md
│
├── tests/
│   ├── test_ingestion.py
│   ├── test_api.py
│   └── test_database.py
│
├── .env.example
├── .gitignore
└── README.md
```

Keep downloaded datasets and credentials out of your public GitHub repository unless their licences explicitly allow redistribution.

# **9. Individual implementation roadmap**

I recommend a six-week development plan.

## **Six-week development plan**

1. **Week 1 – Research and dataset acquisition**
   - Explore OpenAQ, NASA POWER and Open-Meteo.
   - Audit geographical and temporal coverage.
   - Select the target cities and pollutants.
   - Download initial datasets.
   - Perform exploratory data analysis.

   Deliverable: Dataset inventory and EDA
2. **Week 2 – MongoDB architecture**
   - Create database and collections.
   - Implement time-series storage.
   - Implement document references.
   - Add geospatial and compound indexes.
   - Import cleaned environmental records.

   Deliverable: Working MongoDB database
3. **Week 3 – Advanced database operations**
   - Develop aggregation pipelines.
   - Implement geographical queries.
   - Develop historical trend queries.
   - Perform query benchmarking.
   - Document indexing improvements.

   Deliverable: Advanced NoSQL demonstrations
4. **Week 4 – Machine learning**
   - Build feature engineering pipeline.
   - Train baseline and XGBoost models.
   - Implement anomaly detection.
   - Implement hotspot clustering.
   - Evaluate results.

   Deliverable: Trained and evaluated ML models
5. **Week 5 – Full-stack application**
   - Build FastAPI endpoints.
   - Develop React dashboard.
   - Add maps and charts.
   - Integrate prediction results.
   - Add filters and analytical reports.

   Deliverable: Functional EcoTrack application
6. **Week 6 – Testing and documentation**
   - Test database operations.
   - Test API and ML integration.
   - Benchmark MongoDB performance.
   - Prepare project documentation.
   - Prepare demonstration and viva presentation.

   Deliverable: Final project submission

# **10. Important academic evaluation points**

To make sure the project is recognized as a NoSQL Database project, I would dedicate a substantial portion of your report and demonstration to MongoDB.

Your evaluation should include:

| Demonstration               | What it proves                  |
| --------------------------- | ------------------------------- |
| Flexible document modelling | NoSQL schema design             |
| Time-series collections     | Efficient temporal storage      |
| Geospatial indexing         | Location-based database queries |
| Aggregation pipelines       | Advanced analytical queries     |
| `$lookup` and `$facet`      | Complex document operations     |
| Index benchmarking          | Query optimization              |
| Bulk insertion              | Efficient data ingestion        |
| ML data retrieval           | Database and AI integration     |

A particularly impressive demonstration would be:

**Show how MongoDB retrieves historical pollution measurements for a selected city and time interval, aggregates the data, and supplies the resulting features to an ML model.**

This demonstrates the database's actual contribution to the application.

# **11. Final project specification**

# **EcoTrack**

Geo-Temporal Environmental Intelligence and Pollution Prediction Platform

Finalized recommendation

| Specification   | Decision                          |
| --------------- | --------------------------------- |
| Subject         | NoSQL Database                    |
| Database        | MongoDB                           |
| Project type    | Advanced, innovative              |
| Team            | Individual                        |
| Data            | Real public datasets only         |
| Backend         | Python FastAPI                    |
| Frontend        | React                             |
| ML algorithms   | XGBoost, Isolation Forest, DBSCAN |
| Main prediction | PM2.5                             |
| Geography       | Indian cities                     |
| Duration        | 6 weeks                           |

**Core project modules**

1. Public environmental data ingestion.
2. MongoDB time-series database.
3. Geospatial pollution analytics.
4. Historical environmental analysis.
5. PM2.5 prediction.
6. Pollution anomaly detection.
7. Geographical hotspot identification.
8. Interactive environmental dashboard.
9. MongoDB performance benchmarking.

## **12. Official resources to keep in your project references**

- [OpenAQ API – Overview and data policy](https://docs.openaq.org/about/about?utm_source=chatgpt.com)
- [OpenAQ API v3 endpoints](https://docs.openaq.org/api?utm_source=chatgpt.com)
- [OpenAQ station metadata](https://docs.openaq.org/resources/locations?utm_source=chatgpt.com)
- [India Open Government Data – Real-time AQI](https://data.gov.in/resource/real-time-air-quality-index-various-locations?utm_source=chatgpt.com)
- [CPCB National AQI dashboard](https://app.cpcbccr.com/AQIIndia?frmapp=yes\&utm_source=chatgpt.com)
- [Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api?utm_source=chatgpt.com)
- [NASA POWER API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/?utm_source=chatgpt.com)
- [MongoDB time-series documentation](https://www.mongodb.com/docs/manual/core/timeseries-collections/?utm_source=chatgpt.com)
- [MongoDB time-series limitations](https://www.mongodb.com/docs/manual/core/timeseries/timeseries-limitations/?utm_source=chatgpt.com)

## **13. What I recommend doing first**

Do not start building the React frontend immediately.

The most important first milestone is verifying that we can obtain enough real, compatible pollution and weather data for the ML component.

I would start with the following:

1. Retrieve Indian station metadata from OpenAQ and inspect the available parameters and historical coverage.
2. Examine CPCB's public AQI resources as an additional Indian data source.
3. Download historical weather records for matching locations.
4. Test whether the pollution and weather timestamps can be aligned reliably.
5. Choose the cities based on data completeness rather than assuming every city has adequate coverage.

OpenAQ provides raw measurements and station metadata, while CPCB provides a separate Indian monitoring network. Their coverage and reporting characteristics need to be checked before merging their records.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://docs.openaq.org\&sz=32)

OpenAQ Docs+3



**My suggested first milestone:** Build a Python data acquisition and EDA pipeline for PM2.5 and weather data, then design the MongoDB schema around the actual data we obtain.

That way, EcoTrack will be based on real evidence, and the ML predictions will have a defensible experimental foundation.