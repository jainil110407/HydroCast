import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_model import config
from ai_model.models.flood_predictor import predict
from ai_model.models.risk_classifier import classify_risk
from ai_model.preprocessing.data_loader import load_inputs
from ai_model.preprocessing.feature_engineering import build_features


class AIModelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        root = Path(self.temp_dir.name)

        self.paths = {
            "elevation": root / "elevation.geojson",
            "areas": root / "flood_prone_areas.geojson",
            "rainfall": root / "rainfall.json",
            "runoff": root / "runoff.json",
            "drainage": root / "drainage.json",
            "accumulation": root / "water_accumulation.json",
        }

        path_patcher = patch.multiple(
            config,
            ELEVATION_FILE=self.paths["elevation"],
            FLOOD_PRONE_AREAS_FILE=self.paths["areas"],
            RAINFALL_FILE=self.paths["rainfall"],
            RUNOFF_FILE=self.paths["runoff"],
            DRAINAGE_FILE=self.paths["drainage"],
            WATER_ACCUMULATION_FILE=self.paths["accumulation"],
        )
        path_patcher.start()
        self.addCleanup(path_patcher.stop)

    def write_json(self, path: Path, value: object) -> None:
        path.write_text(json.dumps(value), encoding="utf-8")

    def valid_inputs(self) -> dict:
        timestamp = "2026-12-22T19:30:00+05:30"
        return {
            "issues": [],
            "elevation_features": [
                {"cell_id": "CELL_r0000_c0001", "elevation_m": 35.0}
            ],
            "flood_prone_areas": [
                {
                    "area_id": "AREA_0001",
                    "cell_ids": ["CELL_r0000_c0001"],
                    "mean_elevation_m": 34.0,
                    "method": "relative_elevation_only",
                    "status": "potential_low_lying_unverified",
                }
            ],
            "rainfall_records": [
                {
                    "location_id": "VAD_ASA_DEMO",
                    "timestamp": timestamp,
                    "precipitation_mm": 15.0,
                    "interval_hours": 1.0,
                    "rainfall_intensity_mm_per_hour": 15.0,
                    "data_type": "HISTORICAL",
                }
            ],
            "runoff_records": [
                {
                    "location_id": "VAD_ASA_DEMO",
                    "timestamp": timestamp,
                    "runoff_m3_per_second": 3.0,
                }
            ],
            "drainage_records": [
                {
                    "location_id": "VAD_ASA_DEMO",
                    "timestamp": timestamp,
                    "drainage_outflow_m3_per_second": 1.0,
                    "network_capacity_m3_per_second": 2.5,
                }
            ],
            "water_accumulation_records": [
                {
                    "location_id": "VAD_ASA_DEMO",
                    "timestamp": timestamp,
                    "estimated_accumulation_m3": 1000.0,
                }
            ],
        }

    def test_loader_reads_geojson_and_nested_records(self) -> None:
        self.write_json(
            self.paths["elevation"],
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {
                            "cell_id": "CELL_r0000_c0001",
                            "elevation_m": 35.0,
                        },
                        "geometry": None,
                    }
                ],
            },
        )
        self.write_json(
            self.paths["areas"],
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {
                            "area_id": "AREA_0001",
                            "cell_ids": ["CELL_r0000_c0001"],
                            "mean_elevation_m": 34.0,
                            "method": "relative_elevation_only",
                            "status": "potential_low_lying_unverified",
                        },
                        "geometry": None,
                    }
                ],
            },
        )
        self.write_json(
            self.paths["rainfall"],
            {
                "metadata": {"location_id": "VAD_ASA_DEMO"},
                "records": [
                    {
                        "timestamp": "2026-12-22T19:30:00+05:30",
                        "precipitation_mm": 1.0,
                    }
                ],
            },
        )
        self.write_json(
            self.paths["runoff"],
            [
                {
                    "timestamp": "2026-12-22T19:30:00+05:30",
                    "runoff_m3_per_second": None,
                }
            ],
        )

        inputs = load_inputs()

        self.assertEqual(len(inputs["elevation_features"]), 1)
        self.assertEqual(len(inputs["flood_prone_areas"]), 1)
        self.assertEqual(len(inputs["rainfall_records"]), 1)
        self.assertIsNone(inputs["runoff_records"][0]["runoff_m3_per_second"])
        self.assertIn("missing_file: drainage.json", inputs["issues"])

    def test_loader_reports_missing_files(self) -> None:
        inputs = load_inputs()

        self.assertEqual(inputs["elevation_features"], [])
        self.assertEqual(inputs["rainfall_records"], [])
        self.assertEqual(len(inputs["issues"]), 6)

    def test_loader_raises_for_malformed_json(self) -> None:
        self.paths["rainfall"].write_text("{not valid json", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Invalid JSON"):
            load_inputs()

    def test_feature_engineering_records_invalid_values_and_timestamps(self) -> None:
        inputs = self.valid_inputs()
        inputs["elevation_features"][0]["elevation_m"] = "not-a-number"
        inputs["rainfall_records"][0]["rainfall_intensity_mm_per_hour"] = "heavy"
        inputs["rainfall_records"].append(
            {
                "timestamp": "not-a-timestamp",
                "precipitation_mm": 1.0,
            }
        )

        result = build_features(inputs)

        self.assertEqual(len(result["features"]), 1)
        feature = result["features"][0]
        self.assertIsNone(feature["elevation_m"])
        self.assertIsNone(feature["rainfall_intensity_mm_per_hour"])
        self.assertTrue(any("invalid_timestamp" in issue for issue in result["issues"]))
        self.assertTrue(any("invalid_number" in issue for issue in result["issues"]))

    def test_feature_engineering_preserves_null_hydrology_values(self) -> None:
        inputs = self.valid_inputs()
        inputs["runoff_records"][0]["runoff_m3_per_second"] = None
        inputs["drainage_records"][0]["drainage_outflow_m3_per_second"] = None
        inputs["water_accumulation_records"][0]["estimated_accumulation_m3"] = None

        feature = build_features(inputs)["features"][0]

        self.assertIsNone(feature["runoff_m3_per_second"])
        self.assertIsNone(feature["drainage_outflow_m3_per_second"])
        self.assertIsNone(feature["estimated_accumulation_m3"])

    def test_classifier_scores_inputs_and_marks_incomplete_data(self) -> None:
        inputs = self.valid_inputs()
        feature = build_features(inputs)["features"][0]

        result = classify_risk(feature)

        self.assertEqual(result["risk_score"], 100)
        self.assertEqual(result["risk_category"], "SEVERE")
        self.assertEqual(result["data_quality"], "complete")

        feature["runoff_m3_per_second"] = None
        result_with_missing_input = classify_risk(feature)
        self.assertEqual(result_with_missing_input["data_quality"], "incomplete")

    def test_predict_returns_backend_response_and_real_ids(self) -> None:
        response = predict(self.valid_inputs())

        self.assertEqual(response["status"], "available")
        self.assertEqual(response["model_status"], "ready")
        self.assertEqual(response["prediction_method"], "rule_based_screening")
        self.assertEqual(len(response["predictions"]), 1)

        prediction = response["predictions"][0]
        self.assertEqual(prediction["cell_id"], "CELL_r0000_c0001")
        self.assertEqual(prediction["area_id"], "AREA_0001")
        self.assertEqual(prediction["location_id"], "VAD_ASA_DEMO")
        self.assertIn("risk_score", prediction)
        self.assertIn("risk_category", prediction)
        self.assertIn("contributing_factors", prediction)
        self.assertIn("data_quality", prediction)
        self.assertIn("source_data_types", prediction)

    def test_predict_reports_unavailable_when_there_are_no_records(self) -> None:
        response = predict(
            {
                "issues": [],
                "elevation_features": [],
                "flood_prone_areas": [],
                "rainfall_records": [],
                "runoff_records": [],
                "drainage_records": [],
                "water_accumulation_records": [],
            }
        )

        self.assertEqual(response["status"], "unavailable")
        self.assertEqual(response["model_status"], "pending")
        self.assertEqual(response["predictions"], [])


if __name__ == "__main__":
    unittest.main()