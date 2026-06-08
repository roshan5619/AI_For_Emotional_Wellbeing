// Aura dashboard — talks to the FastAPI backend and renders the well-being view.
const $ = (id) => document.getElementById(id);
const api = (path, opts) => fetch(path, opts).then((r) => r.json());

let charts = {};

const WEATHER = {
  high: { icon: "⛈️", text: "Stormy. This stretch has been heavy — be gentle with yourself." },
  elevated: { icon: "🌧️", text: "Overcast with rain. Pressure is building up." },
  watch: { icon: "🌥️", text: "Cloudy. A few rough patches to keep an eye on." },
  calm: { icon: "☀️", text: "Clear skies. You're in a good place right now." },
};

const EMOJI = {
  joy: "😊", sadness: "😔", anger: "😠", fear: "😟",
  disgust: "😣", surprise: "😲", neutral: "😐",
};

async function loadHealth() {
  const h = await api("/api/health");
  const badge = $("llm-badge");
  if (h.llm_enabled) {
    badge.textContent = "Claude nudges on";
    badge.classList.add("live");
  } else {
    badge.textContent = "offline mode";
    badge.classList.remove("live");
  }
}

function drawGauge(score, band) {
  const ctx = $("gauge").getContext("2d");
  if (charts.gauge) charts.gauge.destroy();
  const colors = { calm: "#4caf50", watch: "#ffd54f", elevated: "#ff9800", high: "#ef5350" };
  charts.gauge = new Chart(ctx, {
    type: "doughnut",
    data: {
      datasets: [{
        data: [score, 100 - score],
        backgroundColor: [colors[band] || "#8b7bf0", "#2c2d55"],
        borderWidth: 0,
        circumference: 180,
        rotation: 270,
        cutout: "72%",
      }],
    },
    options: { plugins: { legend: { display: false }, tooltip: { enabled: false } },
      responsive: false },
  });
  $("burnout-score").textContent = Math.round(score);
  const bandEl = $("burnout-band");
  bandEl.textContent = band;
  bandEl.className = "band " + band;
}

function drawTrend(trend) {
  const ctx = $("trend").getContext("2d");
  if (charts.trend) charts.trend.destroy();
  charts.trend = new Chart(ctx, {
    type: "line",
    data: {
      labels: trend.map((t) => t.date.slice(5)),
      datasets: [
        {
          label: "Burnout risk",
          data: trend.map((t) => t.burnout),
          borderColor: "#ef5350",
          backgroundColor: "rgba(239,83,80,.12)",
          fill: true, tension: 0.35, yAxisID: "y",
        },
        {
          label: "Avg sentiment",
          data: trend.map((t) => t.avg_sentiment),
          borderColor: "#5ed1c4",
          tension: 0.35, yAxisID: "y1",
        },
      ],
    },
    options: {
      scales: {
        y: { position: "left", min: 0, max: 100, grid: { color: "#26284d" },
             ticks: { color: "#9a9ab8" } },
        y1: { position: "right", min: -1, max: 1, grid: { display: false },
              ticks: { color: "#9a9ab8" } },
        x: { grid: { color: "#26284d" }, ticks: { color: "#9a9ab8" } },
      },
      plugins: { legend: { labels: { color: "#e9e9f5" } } },
    },
  });
}

function drawMix(mix) {
  const ctx = $("mix").getContext("2d");
  if (charts.mix) charts.mix.destroy();
  const labels = Object.keys(mix);
  charts.mix = new Chart(ctx, {
    type: "polarArea",
    data: {
      labels: labels.map((l) => `${EMOJI[l] || ""} ${l}`),
      datasets: [{
        data: labels.map((l) => mix[l]),
        backgroundColor: ["#8b7bf0", "#5ed1c4", "#ef5350", "#ff9800",
                          "#ffd54f", "#4caf50", "#7986cb"],
      }],
    },
    options: { plugins: { legend: { labels: { color: "#e9e9f5" } } } },
  });
}

function drawSources(bySource) {
  const ctx = $("sources").getContext("2d");
  if (charts.sources) charts.sources.destroy();
  charts.sources = new Chart(ctx, {
    type: "bar",
    data: {
      labels: Object.keys(bySource),
      datasets: [{ data: Object.values(bySource), backgroundColor: "#8b7bf0" }],
    },
    options: {
      indexAxis: "y",
      plugins: { legend: { display: false } },
      scales: { x: { grid: { color: "#26284d" }, ticks: { color: "#9a9ab8" } },
                y: { grid: { display: false }, ticks: { color: "#e9e9f5" } } },
    },
  });
}

function renderNudges(nudges) {
  const ul = $("nudges");
  ul.innerHTML = "";
  if (!nudges.length) {
    ul.innerHTML = '<li class="n-body">No nudges yet. Click “Get a nudge”.</li>';
    return;
  }
  for (const n of nudges) {
    const li = document.createElement("li");
    li.innerHTML = `<div class="n-title">${n.title}</div>
      <div class="n-body">${n.body}</div>
      <span class="n-tag">${n.kind} · via ${n.source}</span>`;
    ul.appendChild(li);
  }
}

function renderWeather(band) {
  const w = WEATHER[band] || WEATHER.watch;
  $("weather-icon").textContent = w.icon;
  $("weather-text").textContent = w.text;
}

async function loadDashboard() {
  const d = await api("/api/dashboard");
  drawGauge(d.burnout.score, d.burnout.band);
  renderWeather(d.burnout.band);
  drawTrend(d.trend);
  drawMix(d.emotion_mix);
  drawSources(d.by_source);
  renderNudges(d.recent_nudges);
  const ul = $("drivers");
  ul.innerHTML = "";
  for (const dr of d.burnout.drivers) {
    const li = document.createElement("li");
    li.textContent = dr;
    ul.appendChild(li);
  }
}

// --- Actions ---
$("refresh-btn").onclick = loadDashboard;

$("seed-btn").onclick = async () => {
  $("seed-btn").textContent = "Loading…";
  await api("/api/demo/seed", { method: "POST" });
  await loadDashboard();
  $("seed-btn").textContent = "Load Maya's week";
};

$("checkin-btn").onclick = async () => {
  const text = $("checkin-input").value.trim();
  if (!text) return;
  const r = await api("/api/analyze", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  $("checkin-result").textContent =
    `${EMOJI[r.label] || ""} Detected: ${r.label} (sentiment ${r.sentiment.toFixed(2)})`;
  $("checkin-input").value = "";
  loadDashboard();
};

$("nudge-btn").onclick = async () => {
  await api("/api/nudge", { method: "POST" });
  loadDashboard();
};

$("tone-btn").onclick = async () => {
  const body = $("tone-input").value.trim();
  if (!body) return;
  const r = await api("/integrations/email/check-draft", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ subject: "", body }),
  });
  let html = `<div class="tone-box">
    <div class="label">Tone: ${r.tone} · sentiment ${r.sentiment}</div>
    <div class="verdict ${r.verdict}">${r.message}</div>`;
  if (r.suggestion) {
    html += `<div class="label" style="margin-top:10px">Suggested rewrite (via ${r.suggestion.source}):</div>
      <div>${r.suggestion.rewrite}</div>`;
  }
  html += "</div>";
  $("tone-result").innerHTML = html;
};

// --- Init ---
loadHealth();
loadDashboard();
