const form = document.getElementById("beam-form");
const resultsBody = document.getElementById("results-body");
const historyBody = document.getElementById("history-body");
const metricsBox = document.getElementById("metrics");
const errorBox = document.getElementById("error");
const heroStats = document.getElementById("hero-stats");
const presets = document.getElementById("presets");
const freqValue = document.getElementById("freq-value");
const forceValue = document.getElementById("force-value");
const modeValue = document.getElementById("mode-value");
const rangeValue = document.getElementById("range-value");

const presetFrequencies = [8.2734, 51.788, 81.732, 144.95, 284.06, 701.78];
const searchHistory = [];

function asJson(formData) {
  return Object.fromEntries(
    Array.from(formData.entries()).map(([key, value]) => [key, Number(value)])
  );
}

function setError(message) {
  if (!message) {
    errorBox.hidden = true;
    errorBox.textContent = "";
    return;
  }
  errorBox.hidden = false;
  errorBox.textContent = message;
}

function renderResult(payload) {
  const rangeText = Array.isArray(payload.range_hz) && payload.range_hz.length === 2
    ? `${payload.range_hz[0].toFixed(3)} - ${payload.range_hz[1].toFixed(3)} Hz`
    : "-";

  freqValue.textContent = `${payload.frequency_hz.toFixed(4)} Hz`;
  forceValue.textContent = `${payload.constraint_force_n.toExponential(4)} N`;
  modeValue.textContent = payload.model_mode || "unknown";
  rangeValue.textContent = rangeText;

  resultsBody.innerHTML = `
    <tr>
      <td>Frequency</td>
      <td>${payload.frequency_hz.toFixed(4)} Hz</td>
    </tr>
    <tr>
      <td>Constraint force</td>
      <td>${payload.constraint_force_n.toExponential(6)} N</td>
    </tr>
    <tr>
      <td>Model mode</td>
      <td>${payload.model_mode || "unknown"}</td>
    </tr>
  `;

  searchHistory.unshift({
    frequency_hz: payload.frequency_hz,
    constraint_force_n: payload.constraint_force_n,
    model_mode: payload.model_mode || "unknown",
  });

  if (searchHistory.length > 5) {
    searchHistory.length = 5;
  }

  historyBody.innerHTML = searchHistory
    .map(
      (item) => `
        <tr>
          <td>${item.frequency_hz.toFixed(4)}</td>
          <td>${item.constraint_force_n.toExponential(6)} N</td>
          <td>${item.model_mode}</td>
        </tr>
      `
    )
    .join("");
}

function buildPresetButtons() {
  presets.innerHTML = presetFrequencies
    .map(
      (value) => `
        <button class="preset-chip" type="button" data-frequency="${value}">${value.toFixed(4)} Hz</button>
      `
    )
    .join("");

  presets.querySelectorAll("button[data-frequency]").forEach((button) => {
    button.addEventListener("click", () => {
      form.frequency_hz.value = button.dataset.frequency;
      form.requestSubmit();
    });
  });
}

async function loadMetrics() {
  try {
    const response = await fetch("/api/model-info");
    const payload = await response.json();

    metricsBox.textContent = JSON.stringify(payload, null, 2);
    heroStats.innerHTML = `
      <span class="stat-chip">${payload.mode || "model"}</span>
      <span class="stat-chip">${payload.samples || 0} calibration points</span>
      <span class="stat-chip">range ${Array.isArray(payload.input_frequency_range_hz) ? payload.input_frequency_range_hz.join(" - ") : "-"} Hz</span>
    `;
  } catch (error) {
    metricsBox.textContent = `Could not load model info: ${error}`;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setError("");

  const data = asJson(new FormData(form));

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });

    const payload = await response.json();

    if (!response.ok) {
      setError(payload.error || "Request failed.");
      return;
    }

    renderResult(payload);
  } catch (error) {
    setError(`Network error: ${error}`);
  }
});

buildPresetButtons();
loadMetrics();
