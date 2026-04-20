import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent
MODEL_PATH = ROOT / "models" / "beam_model.json"
METRICS_PATH = ROOT / "models" / "metrics.json"
CALIBRATION_PATH = ROOT / "calibration_data.json"


def load_calibration_dataset():
    if not CALIBRATION_PATH.exists():
        raise FileNotFoundError(
            "calibration_data.json is required for the calibrated force model."
        )

    data = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    frequencies = np.array(data.get("frequency_hz", []), dtype=float)
    forces = np.array(data.get("constraint_force_n", []), dtype=float)

    if frequencies.size == 0 or forces.size == 0 or frequencies.size != forces.size:
        raise ValueError(
            "calibration_data.json must contain equal-sized frequency_hz and constraint_force_n arrays."
        )

    order = np.argsort(frequencies)
    return frequencies[order], forces[order]


def build_model(frequencies: np.ndarray, forces: np.ndarray):
    if frequencies.size < 2:
        raise ValueError("Need at least two calibration points.")

    left_slope = (forces[1] - forces[0]) / (frequencies[1] - frequencies[0])
    right_slope = (forces[-1] - forces[-2]) / (frequencies[-1] - frequencies[-2])

    model = {
        "mode": "calibrated-interpolation",
        "features": ["frequency_hz"],
        "targets": ["constraint_force_n"],
        "frequency_hz": frequencies.tolist(),
        "constraint_force_n": forces.tolist(),
        "left_slope": float(left_slope),
        "right_slope": float(right_slope),
        "samples": int(frequencies.size),
        "notes": "Piecewise linear interpolation over user-provided calibration pairs.",
    }
    return model


def evaluate_self(model):
    frequencies = np.array(model["frequency_hz"], dtype=float)
    forces = np.array(model["constraint_force_n"], dtype=float)
    predicted = np.array([predict_force(model, value) for value in frequencies], dtype=float)
    absolute_error = np.abs(predicted - forces)
    mae_n = float(np.mean(absolute_error))
    max_error_n = float(np.max(absolute_error))
    return mae_n, max_error_n


def predict_force(model, frequency_hz: float) -> float:
    frequencies = np.array(model["frequency_hz"], dtype=float)
    forces = np.array(model["constraint_force_n"], dtype=float)

    if frequency_hz <= frequencies[0]:
        return float(forces[0] + (frequency_hz - frequencies[0]) * model["left_slope"])
    if frequency_hz >= frequencies[-1]:
        return float(forces[-1] + (frequency_hz - frequencies[-1]) * model["right_slope"])
    return float(np.interp(frequency_hz, frequencies, forces))


def train():
    frequencies, forces = load_calibration_dataset()
    model = build_model(frequencies, forces)
    mae_n, max_error_n = evaluate_self(model)

    metrics = {
        "mode": model["mode"],
        "samples": model["samples"],
        "features": model["features"],
        "targets": model["targets"],
        "mae_n": mae_n,
        "max_error_n": max_error_n,
        "notes": model["notes"],
        "calibration_source": CALIBRATION_PATH.name,
        "input_frequency_range_hz": [float(frequencies[0]), float(frequencies[-1])],
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.write_text(json.dumps(model, indent=2), encoding="utf-8")
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(f"Saved model to {MODEL_PATH}")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    train()
