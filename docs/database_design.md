# EcoTrack — MongoDB Database Design

**Database:** `ecotrack` (MongoDB 7, run via Docker `ecotrack-mongo`).

## Design approach
EcoTrack uses a **hybrid document model**:

- **Time-series collections** for high-volume measurement data (pollution & weather).
- **Regular collections** for reference/metadata and analytical outputs.
- **GeoJSON `Point`** documents with `2dsphere` indexes for geospatial queries.
- **Document references** (`location_id`, `station_id`) rather than a relational schema.

All timestamps are stored as BSON `Date` in UTC. Weather reanalysis is flagged with
`is_model_reanalysis: true`; every measurement carries its unit and provenance.

---

## Collection catalogue

| Collection            | Type        | Purpose                                                        |
| --------------------- | ----------- | -------------------------------------------------------------- |
| `locations`           | Regular     | Cities / regions (GeoJSON point, `_id = LOCxxx`)               |
| `stations`            | Regular     | Air-quality monitoring stations (GeoJSON point)                |
| `pollution_readings`  | Time-series | Hourly PM2.5 observations (OpenAQ)                             |
| `weather_readings`    | Time-series | Hourly ERA5 + daily MERRA-2 meteorology                        |
| `data_sources`        | Regular     | API provenance (`SRC_OPENAQ`, `SRC_OPENMETEO`, `SRC_NASA_POWER`) |
| `ingestion_jobs`      | Regular     | Import tracking & error logging                                |
| `predictions`         | Regular     | Copernicus CAMS forecasts                                      |
| `anomalies`           | Regular     | Isolation Forest anomalies                                     |
| `pollution_summaries` | Regular     | Precomputed per-city aggregates (populated via `$merge`)       |

---

## Time-series collections

Created with `metaField`/`timeField`/`granularity` (see `database/setup_mongodb.py`):

```javascript
db.createCollection("pollution_readings", {
  timeseries: { timeField: "timestamp", metaField: "metadata", granularity: "hours" }
});
db.createCollection("weather_readings", {
  timeseries: { timeField: "timestamp", metaField: "metadata", granularity: "hours" }
});
```

Example pollution document:

```json
{
  "timestamp": "2026-12-25T10:00:00Z",
  "metadata": { "station_id": "STA6937", "location_id": "LOC002", "source": "OpenAQ" },
  "pollutant": "pm25",
  "value": 45.6,
  "unit": "µg/m³",
  "quality_flag": "valid"
}
```

Example weather document:

```json
{
  "timestamp": "2026-12-25T10:00:00Z",
  "metadata": { "location_id": "LOC001", "source": "Open-Meteo", "dataset": "ERA5" },
  "temperature": 29.5, "humidity": 68, "wind_speed": 8.2,
  "wind_direction": 240, "precipitation": 0.2, "pressure": 1012.5,
  "is_model_reanalysis": true
}
```

> **Note:** time-series collections do **not** support change streams or
> collection-level schema validation, so validation is performed in the Python
> ingestion layer, and JSON Schema validators are applied only to regular collections.

---

## JSON Schema validation (regular collections)

Validators are applied to `locations`, `stations`, `predictions`, and `anomalies`
(see `setup_mongodb.py`). For example, `locations` requires a string `_id`, `name`,
`country`, and a GeoJSON `Point` `coordinates` array of exactly two elements.

---

## Indexes

| Index                                    | Collection          | Purpose                              |
| ---------------------------------------- | ------------------- | ------------------------------------ |
| `{ coordinates: "2dsphere" }`            | `locations`, `stations` | Geospatial `$near`/`$geoWithin`  |
| `{ location_id: 1 }`                     | `stations`          | `$lookup` joins & filters            |
| `{ location_id, target, forecast_for: -1 }` | `predictions`    | Forecast lookup compound index       |
| `{ location_id, pollutant, timestamp: -1 }` | `anomalies`      | Anomaly filtering                    |
| `{ metadata.location_id, pollutant, timestamp: -1 }` | `pollution_readings` | Trend queries          |
| `{ metadata.location_id, timestamp: -1 }` | `weather_readings` | Weather alignment                    |

---

## Advanced operations demonstrated (`database/advanced_queries.py`)

1. **Geospatial `$near`** — stations within 15 km of Surat (`2dsphere`).
2. **`$lookup`** — join `stations` → `locations` to resolve city/state.
3. **`$facet`** — overall stats and per-city breakdown in a single aggregation.
4. **`$bucket`** — classify PM2.5 into concentration bands `[0,30,60,90,120,250,2000]`.
5. **`$setWindowFields`** — 24-hour moving average partitioned by station.
6. **`$merge`** — materialize per-city aggregates into `pollution_summaries`.
7. **`$bulkWrite`** — upsert batches (used by `load_data.py` for metadata).

### Query benchmarking (`database/benchmark.py`)
Compares `executionTimeMillis`, `totalDocsExamined`, and `totalKeysExamined` with
and without secondary indexes using `explain("executionStats")`, hinting `$natural`
to force a collection scan.
