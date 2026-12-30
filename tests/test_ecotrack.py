"""
Automated integration tests for EcoTrack (MongoDB + ML + FastAPI).
"""

import unittest
from pymongo import MongoClient
from backend.app.main import health, get_locations, get_pollution_summary, predict_next_hour


class TestEcoTrack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=5000)["ecotrack"]

    def test_mongodb_collections_populated(self):
        self.assertEqual(self.db.locations.count_documents({}), 6)
        self.assertEqual(self.db.stations.count_documents({}), 17)
        self.assertGreater(self.db.pollution_readings.count_documents({}), 18000)
        self.assertGreater(self.db.weather_readings.count_documents({}), 7000)
        self.assertGreater(self.db.anomalies.count_documents({}), 0)
        self.assertGreaterEqual(self.db.ml_models.count_documents({}), 1)

    def test_geospatial_near_query(self):
        near_surat = list(
            self.db.stations.find(
                {
                    "coordinates": {
                        "$near": {
                            "$geometry": {"type": "Point", "coordinates": [72.8311, 21.1702]},
                            "$maxDistance": 15000,
                        }
                    }
                }
            )
        )
        self.assertGreaterEqual(len(near_surat), 2)

    def test_api_handlers(self):
        h = health()
        self.assertEqual(h["status"], "ok")
        self.assertEqual(h["forecast_provider"], "Copernicus CAMS")

        locs = get_locations()
        self.assertEqual(len(locs), 6)

        summary = get_pollution_summary()
        self.assertEqual(len(summary), 6)

        pred = predict_next_hour("LOC003")
        self.assertIn("predicted_next_hour_pm25", pred)
        self.assertGreaterEqual(pred["predicted_next_hour_pm25"], 0.0)


if __name__ == "__main__":
    unittest.main()
