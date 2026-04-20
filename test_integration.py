#!/usr/bin/env python3
"""
Integration test: Verify the complete ML pipeline works end-to-end.
"""

import json
import subprocess
import time
import requests


def test_model_training():
    """Verify the model file was created and metrics exist."""
    import os
    from pathlib import Path

    models_dir = Path("models")
    model_file = models_dir / "beam_model.joblib"
    metrics_file = models_dir / "metrics.json"

    assert (
        model_file.exists()
    ), f"Model file not found at {model_file}. Run train_model.py first."
    assert (
        metrics_file.exists()
    ), f"Metrics file not found at {metrics_file}. Run train_model.py first."

    metrics = json.loads(metrics_file.read_text(encoding="utf-8"))
    assert metrics["samples"] >= 10, "Expected at least 10 training samples"
    assert metrics["targets"] == ["constraint_force_n"], "Expected force target"
    assert metrics["r2"] > 0.90, "Expected R² > 0.90"

    print("[PASS] Model training artifacts verified")
    return metrics


def test_api_endpoints():
    """Test prediction and model-info endpoints."""
    print("[INFO] Testing API endpoints...")

    # Test model-info endpoint
    try:
        response = requests.get("http://127.0.0.1:5000/api/model-info", timeout=5)
        assert response.status_code == 200, f"Got status {response.status_code}"
        info = response.json()
        assert "mae_n" in info, "Missing mae_n in response"
        print("[PASS] GET /api/model-info")
    except Exception as e:
        print(f"[FAIL] GET /api/model-info: {e}")
        raise

    # Test prediction endpoint
    try:
        payload = {"frequency_hz": 8.2734}
        response = requests.post(
            "http://127.0.0.1:5000/api/predict", json=payload, timeout=5
        )
        assert response.status_code == 200, f"Got status {response.status_code}"
        result = response.json()
        assert "constraint_force_n" in result, "Missing constraint_force_n"
        assert "model_mode" in result, "Missing model_mode"
        assert result["constraint_force_n"] > 0, "Expected positive force prediction"

        print("[PASS] POST /api/predict")
        print(f"       Frequency:    {result['frequency_hz']} Hz")
        print(f"       Force:        {result['constraint_force_n']} N")
        print(f"       Model mode:   {result['model_mode']}")
    except Exception as e:
        print(f"[FAIL] POST /api/predict: {e}")
        raise

    return True


def main():
    import json
    from pathlib import Path

    import requests

    ROOT = Path(__file__).parent
    MODEL_PATH = ROOT / "models" / "beam_model.json"
    METRICS_PATH = ROOT / "models" / "metrics.json"


    EXPECTED_POINTS = [
        (8.2734, 6290.0),
        (51.788, 46300.0),
        (81.732, 1700000.0),
        (144.95, 148000.0),
        (148.89, 223000.0),
        (284.06, 327000.0),
        (448.52, 679000.0),
        (469.69, 625000.0),
        (490.32, 9840000.0),
        (701.78, 1080000.0),
    ]


    def test_model_artifacts():
        assert MODEL_PATH.exists(), f"Missing model file: {MODEL_PATH}"
        assert METRICS_PATH.exists(), f"Missing metrics file: {METRICS_PATH}"

        metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        assert metrics["mode"] == "calibrated-interpolation"
        assert metrics["samples"] == 10
        return metrics


    def test_api_endpoints():
        response = requests.get("http://127.0.0.1:5000/api/model-info", timeout=5)
        assert response.status_code == 200
        info = response.json()
        assert info["mode"] == "calibrated-interpolation"

        for frequency_hz, expected_force in EXPECTED_POINTS:
            response = requests.post(
                "http://127.0.0.1:5000/api/predict",
                json={"frequency_hz": frequency_hz},
                timeout=5,
            )
            assert response.status_code == 200
            result = response.json()
            assert abs(result["constraint_force_n"] - expected_force) < 1e-6
            assert result["model_mode"] == "calibrated-interpolation"


    if __name__ == "__main__":
        test_model_artifacts()
        test_api_endpoints()
        print("All tests passed.")
