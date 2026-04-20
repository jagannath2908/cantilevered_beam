import json
from pathlib import Path

import numpy as np
from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "beam_model.json"
METRICS_PATH = ROOT / "models" / "metrics.json"

app = Flask(__name__)


class ModelNotReadyError(RuntimeError):
    pass


def load_model():
    if not MODEL_PATH.exists():
        raise ModelNotReadyError(
            "Model not found. Run train_model.py before starting predictions."
        )
    return json.loads(MODEL_PATH.read_text(encoding="utf-8"))


def load_metrics():
    if not METRICS_PATH.exists():
        return {
            "status": "missing",
            "message": "No metrics file found yet. Train model first.",
        }
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def predict_force(model, frequency_hz: float) -> float:
    frequencies = np.array(model["frequency_hz"], dtype=float)
    forces = np.array(model["constraint_force_n"], dtype=float)

    if frequency_hz <= frequencies[0]:
        return float(forces[0] + (frequency_hz - frequencies[0]) * model["left_slope"])
    if frequency_hz >= frequencies[-1]:
        return float(forces[-1] + (frequency_hz - frequencies[-1]) * model["right_slope"])
    return float(np.interp(frequency_hz, frequencies, forces))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/model-info", methods=["GET"])
def model_info():
    return jsonify(load_metrics())


@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        payload = request.get_json(force=True)
        frequency_hz = float(payload["frequency_hz"])
        model = load_model()
        metrics = load_metrics()
        force_n = predict_force(model, frequency_hz)

        return jsonify(
            {
                "frequency_hz": frequency_hz,
                "constraint_force_n": force_n,
                "model_mode": metrics.get("mode", "unknown"),
                "range_hz": metrics.get("input_frequency_range_hz", []),
            }
        )
    except ModelNotReadyError as ex:
        return jsonify({"error": str(ex)}), 503
    except (KeyError, TypeError, ValueError) as ex:
        return jsonify({"error": f"Invalid input: {ex}"}), 400
    except Exception as ex:  # pragma: no cover
        return jsonify({"error": f"Prediction failed: {ex}"}), 500


if __name__ == "__main__":
    app.run(debug=True)
