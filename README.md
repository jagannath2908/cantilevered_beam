# Cantilever Force Lab

A small Flask web app for looking up constraint force from vibration frequency for a cantilever beam. The app is calibrated from the measured frequency-force points you provided, so the output is optimized for those values instead of a generic physics-only estimate.

## What It Does

- Input: excitation frequency in Hz
- Output: constraint force in N
- Model: fast piecewise linear interpolation over the calibration points
- UI: a simple one-field form, quick presets, live output, and a recent-search history panel

## Project Structure

```
yasha/
├── app.py                 # Flask server and prediction API
├── train_model.py         # Builds the calibrated interpolation model
├── calibration_data.json   # Measured frequency-force pairs
├── models/
│   ├── beam_model.json    # Saved calibrated model
│   └── metrics.json       # Model snapshot shown in the UI
├── templates/
│   └── index.html         # Main UI
├── static/
│   ├── style.css          # Responsive styling
│   └── app.js             # UI logic, presets, and history
└── requirements.txt       # Python dependencies
```

## Setup

### 1. Create or activate the virtual environment

```bash
cd d:\yasha
python -m venv .venv
.\.venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Train the calibrated model

```bash
python train_model.py
```

This writes:

- `models/beam_model.json`
- `models/metrics.json`

### 4. Run the web app

```bash
python app.py
```

Open:

http://127.0.0.1:5000

## API

### GET /api/model-info

Returns the model snapshot used by the UI.

Example response:

```json
{
  "mode": "calibrated-interpolation",
  "samples": 10,
  "features": ["frequency_hz"],
  "targets": ["constraint_force_n"],
  "mae_n": 0.0,
  "max_error_n": 0.0,
  "calibration_source": "calibration_data.json",
  "input_frequency_range_hz": [8.2734, 701.78]
}
```

### POST /api/predict

Request body:

```json
{
  "frequency_hz": 144.95
}
```

Response:

```json
{
  "frequency_hz": 144.95,
  "constraint_force_n": 148000.0,
  "model_mode": "calibrated-interpolation",
  "range_hz": [8.2734, 701.78]
}
```

## UI Behavior

- The input panel accepts one frequency at a time.
- Preset buttons let you fill common test frequencies fast.
- The output panel updates on every search.
- A recent-search table keeps the last 5 predictions visible.
- The model snapshot panel shows calibration metadata only; it is not the live result panel.

## Calibration Data

The model is calibrated from these measured points:

| Frequency (Hz) | Constraint Force (N) |
|---|---:|
| 8.2734 | 6290 |
| 51.788 | 46300 |
| 81.732 | 1700000 |
| 144.95 | 148000 |
| 148.89 | 223000 |
| 284.06 | 327000 |
| 448.52 | 679000 |
| 469.69 | 625000 |
| 490.32 | 9840000 |
| 701.78 | 1080000 |

For those exact frequencies, the app returns the same values.

## Model Notes

- Training is intentionally lightweight.
- The model uses direct interpolation rather than a larger ML estimator.
- That keeps training fast, inference fast, and behavior predictable on your measured data.

## Verification

The repository includes `test_integration.py`, which checks:

- the saved model files exist
- the API returns the expected calibrated outputs
- the calibration points match exactly

## Dependencies

- Flask
- NumPy
- requests

## Next Improvements

If you want, the next useful additions are:

1. CSV import for batch frequency testing.
2. A line chart showing force response across frequency.
3. Export of prediction history to CSV or JSON.
