/* AgriSahayak Open-Source Web GUI (Leaflet + Chart.js + FastAPI REST Client) */

const DEFAULT_BACKEND_URL =
  window.AGRISAHAYAK_API_URL ||
  localStorage.getItem("agrisahayak_backend_url") ||
  "http://localhost:8000";

const state = {
  backendUrl: DEFAULT_BACKEND_URL.replace(/\/+$/, ""),
  sessionId:
    localStorage.getItem("agrisahayak_session_id") ||
    `farm-${Math.random().toString(36).slice(2, 10)}`,
  language: localStorage.getItem("agrisahayak_lang") || "en",
  location: localStorage.getItem("agrisahayak_location") || "Ludhiana",
  rainProbability: 0,
  selectedFile: null,
  map: null,
  marker: null,
  tileLayer: null,
  charts: {
    dashMarket: null,
    mktTrend: null,
    yieldScenario: null,
  },
};

localStorage.setItem("agrisahayak_session_id", state.sessionId);

const BASE_I18N_STRINGS = {
  tagline: "An Agentic AI Farmer Assistant for Smart Agriculture",
  current_weather: "Current Weather",
  rain_prob: "Today's Rainfall Probability",
  tab_dashboard: "Home Dashboard",
  tab_disease: "Crop Health Overview",
  tab_fertilizer: "Recommended Fertilizers",
  tab_yield: "Yield Estimation",
  tab_market: "Market Price Graph",
  tab_chat: "AI Advisor Chat",
  tab_schemes: "Government Benefits",
  disease_detections: "Disease Detections",
  recommended_fertilizers: "Recommended Fertilizers",
  yield_estimation: "Yield Estimation",
  market_graph: "Market Price Graph",
  gov_benefits: "Government Benefits",
};

const $ = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(msg) {
  const toast = $("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), 3200);
}

async function apiFetch(path, options = {}) {
  const url = `${state.backendUrl}${path}`;
  const resp = await fetch(url, options);
  if (!resp.ok) {
    let detail = `HTTP ${resp.status}`;
    try {
      const errJson = await resp.json();
      detail = errJson.detail || detail;
    } catch (_) {
      // ignore non-json body
    }
    throw new Error(detail);
  }
  return resp;
}

/* ---------------- Health & Config ---------------- */

async function checkApiHealth() {
  const pill = $("apiStatusPill");
  try {
    const resp = await apiFetch("/");
    const data = await resp.json();
    pill.textContent = `● API Online (${data.app || "AgriSahayak"})`;
    pill.className = "status-pill status-online";
    return true;
  } catch (err) {
    pill.textContent = `● API Offline (${state.backendUrl})`;
    pill.className = "status-pill status-offline";
    return false;
  }
}

/* ---------------- Multilingual Translation ---------------- */

async function applyTranslations(targetLang) {
  const elements = document.querySelectorAll("[data-i18n]");
  if (targetLang === "en") {
    elements.forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (BASE_I18N_STRINGS[key]) el.textContent = BASE_I18N_STRINGS[key];
    });
    return;
  }

  await Promise.all(
    Array.from(elements).map(async (el) => {
      const key = el.getAttribute("data-i18n");
      const sourceText = BASE_I18N_STRINGS[key];
      if (!sourceText) return;
      try {
        const resp = await apiFetch("/translate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text: sourceText,
            target_lang: targetLang,
            source_lang: "en",
          }),
        });
        const data = await resp.json();
        if (data.translated_text) {
          el.textContent = data.translated_text;
        }
      } catch (_) {
        // Keep English fallback if backend is unreachable
      }
    })
  );
}

/* ---------------- OpenStreetMap + Leaflet ---------------- */

function initOrUpdateMap(lat, lon, label, leafletCfg = {}) {
  const tileUrl =
    leafletCfg.tile_url || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
  const attribution =
    leafletCfg.attribution || "&copy; OpenStreetMap contributors";
  const maxZoom = leafletCfg.max_zoom || 19;

  if (leafletCfg.provider) {
    $("mapProviderBadge").textContent = String(leafletCfg.provider).toUpperCase();
  }

  if (!window.L) return;

  if (!state.map) {
    state.map = L.map("farmMap").setView([lat, lon], 10);
    state.tileLayer = L.tileLayer(tileUrl, {
      attribution,
      maxZoom,
    }).addTo(state.map);
    state.marker = L.marker([lat, lon]).addTo(state.map);
  } else {
    state.map.setView([lat, lon], 10);
    state.marker.setLatLng([lat, lon]);
  }

  if (label) {
    state.marker.bindPopup(`<strong>${escapeHtml(label)}</strong>`).openPopup();
  }
}

/* ---------------- Weather & Dashboard ---------------- */

async function loadWeather(locationName) {
  try {
    const resp = await apiFetch(
      `/weather?location=${encodeURIComponent(locationName)}`
    );
    const data = await resp.json();

    $("weatherTemp").textContent = `${data.temperature} °C`;
    $("weatherDesc").textContent = data.description || "Clear";
    $("weatherRain").textContent = `${data.rain_probability}%`;
    $("weatherHumidity").textContent = `${data.humidity}%`;
    $("weatherWind").textContent = `Wind Speed: ${data.wind_speed} m/s`;
    $("weatherRegion").textContent =
      data.formatted_address || data.location_name || locationName;
    $("weatherCoords").textContent = `Coords: ${Number(data.lat).toFixed(2)}, ${Number(
      data.lon
    ).toFixed(2)}`;

    state.rainProbability = Number(data.rain_probability || 0);
    const cardRain = $("cardRain");
    if (state.rainProbability > 60) {
      cardRain.classList.add("alert-border");
      $("weatherRainAdvice").textContent = "Leaching alert! Delay fertilizer";
    } else {
      cardRain.classList.remove("alert-border");
      $("weatherRainAdvice").textContent = "Good for fertilizer application";
    }

    // Sync default yield temperature slider with live local temp
    if (typeof data.temperature === "number") {
      const clamped = Math.min(45, Math.max(10, data.temperature));
      $("yieldTemp").value = clamped;
      $("yieldTempVal").textContent = `${clamped} °C`;
    }

    // Render OpenStreetMap + Leaflet marker
    initOrUpdateMap(
      data.lat,
      data.lon,
      data.formatted_address || locationName,
      data.leaflet || {}
    );

    // Render 24h forecast strip
    const strip = $("forecastStrip");
    const items = (data.forecast || []).slice(0, 8);
    strip.innerHTML = items.length
      ? items
          .map(
            (f) => `
        <div class="forecast-item">
          <div>
            <strong>${escapeHtml(f.time)}</strong>
            <div class="hint-text">${escapeHtml(f.description)}</div>
          </div>
          <div style="text-align:right">
            <strong>${escapeHtml(f.temp)} °C</strong>
            <div class="hint-text">🌧️ ${escapeHtml(f.rain_prob)}%</div>
          </div>
        </div>`
          )
          .join("")
      : `<div class="empty-state">No interval forecast available.</div>`;
  } catch (err) {
    showToast(`Weather error: ${err.message}`);
  }
}

/* ---------------- Market Charts & Table ---------------- */

function drawLineChart(canvasId, chartKey, history, commodity) {
  const ctx = $(canvasId).getContext("2d");
  if (state.charts[chartKey]) {
    state.charts[chartKey].destroy();
  }
  state.charts[chartKey] = new Chart(ctx, {
    type: "line",
    data: {
      labels: history.map((h) => h.month),
      datasets: [
        {
          label: `${commodity} Price (₹/Qtl)`,
          data: history.map((h) => h.price),
          borderColor: "#2e7d32",
          backgroundColor: "rgba(46, 125, 50, 0.14)",
          fill: true,
          tension: 0.3,
          pointRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: true } },
    },
  });
}

async function loadDashboardMarket() {
  const crop = $("dashCropSelect").value;
  const st = $("dashStateSelect").value;
  try {
    const resp = await apiFetch(
      `/market?commodity=${encodeURIComponent(crop)}&state=${encodeURIComponent(st)}`
    );
    const data = await resp.json();
    const first = (data.mandis || [])[0];
    if (first) {
      $("dashModalPrice").textContent = `₹ ${first.modal_price} / Qtl`;
      $("dashPriceRange").textContent = `₹ ${first.min_price} - ₹ ${first.max_price}`;
    }
    $("dashDemand").textContent = data.demand || "--";
    drawLineChart("dashMarketChart", "dashMarket", data.price_history_6m || [], data.commodity);
  } catch (err) {
    showToast(`Market snapshot error: ${err.message}`);
  }
}

async function loadMarketTab() {
  const crop = $("mktCropSelect").value;
  const st = $("mktStateSelect").value;
  try {
    const resp = await apiFetch(
      `/market?commodity=${encodeURIComponent(crop)}&state=${encodeURIComponent(st)}`
    );
    const data = await resp.json();
    $("mktAdviceBanner").innerHTML = `<strong>Best Selling Time:</strong> ${escapeHtml(
      data.best_selling_time
    )} — ${escapeHtml(data.selling_advice)}`;

    drawLineChart("mktTrendChart", "mktTrend", data.price_history_6m || [], data.commodity);

    $("mktTableBody").innerHTML = (data.mandis || [])
      .map(
        (m) => `
      <tr>
        <td>${escapeHtml(m.market_name)}</td>
        <td>${escapeHtml(m.state)}</td>
        <td>₹ ${escapeHtml(m.min_price)}</td>
        <td><strong>₹ ${escapeHtml(m.modal_price)}</strong></td>
        <td>₹ ${escapeHtml(m.max_price)}</td>
        <td>₹ ${escapeHtml(m.predicted_next_month_price)}</td>
      </tr>`
      )
      .join("");
  } catch (err) {
    showToast(`Market tab error: ${err.message}`);
  }
}

/* ---------------- Disease Detection ---------------- */

function setupDiseaseUpload() {
  const dropZone = $("dropZone");
  const input = $("diseaseImageInput");
  const previewWrap = $("imagePreviewWrap");
  const previewImg = $("diseaseImagePreview");
  const analyzeBtn = $("analyzeDiseaseBtn");

  const handleFile = (file) => {
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      showToast("File exceeds 5 MB limit.");
      return;
    }
    state.selectedFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImg.src = e.target.result;
      previewWrap.classList.remove("hidden");
      analyzeBtn.disabled = false;
    };
    reader.readAsDataURL(file);
  };

  dropZone.addEventListener("click", () => input.click());
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.style.opacity = "0.85";
  });
  dropZone.addEventListener("dragleave", () => {
    dropZone.style.opacity = "1";
  });
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.style.opacity = "1";
    if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  });
  input.addEventListener("change", () => handleFile(input.files[0]));

  analyzeBtn.addEventListener("click", async () => {
    if (!state.selectedFile) return;
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Analyzing...";
    const box = $("diseaseResultBox");

    try {
      const formData = new FormData();
      formData.append("crop", $("diseaseCropSelect").value);
      formData.append("session_id", state.sessionId);
      formData.append("image", state.selectedFile);

      const resp = await apiFetch("/predict-disease", {
        method: "POST",
        body: formData,
      });
      const diag = await resp.json();
      const confPct = Math.round((diag.confidence || 0) * 100);

      box.className = "";
      box.innerHTML = `
        <div class="info-box info-ok">
          <strong>Diagnosis:</strong> ${escapeHtml(diag.disease_name)} (${confPct}% confidence)
        </div>
        <div class="info-box info-warn">
          <strong>📖 Symptoms:</strong><br/>${escapeHtml(diag.description)}
        </div>
        <div class="info-box info-ok">
          <strong>🩺 Causes:</strong> ${escapeHtml(diag.causes)}<br/>
          <strong>🛡️ Prevention:</strong> ${escapeHtml(diag.prevention)}
        </div>
        <div class="info-box info-danger">
          <strong>💊 Treatment:</strong> ${escapeHtml(diag.treatment)}<br/>
          <strong>🧪 Pesticide Suggestion:</strong> ${escapeHtml(diag.pesticide_suggestion)}
        </div>
      `;
    } catch (err) {
      box.innerHTML = `<div class="info-box info-danger">${escapeHtml(err.message)}</div>`;
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "🧬 Analyze Crop Health";
    }
  });
}

/* ---------------- Fertilizer Recommendation ---------------- */

async function calculateFertilizer() {
  const payload = {
    crop: $("fertCropSelect").value,
    soil_type: $("fertSoilSelect").value,
    n: Number($("fertN").value),
    p: Number($("fertP").value),
    k: Number($("fertK").value),
    moisture: Number($("fertMoisture").value),
    weather_rain_prob: state.rainProbability,
  };

  const box = $("fertilizerResultBox");
  try {
    const resp = await apiFetch("/fertilizer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const res = await resp.json();
    const timingClass = res.rain_warning_active ? "info-danger" : "info-ok";

    box.innerHTML = `
      <h3>🧪 Fertilizer Plan (${escapeHtml(res.crop)})</h3>
      <div class="cards-grid-3">
        <div class="kpi-mini"><span>N Deficit</span><strong>${escapeHtml(res.n_deficit)} mg/kg</strong></div>
        <div class="kpi-mini"><span>P Deficit</span><strong>${escapeHtml(res.p_deficit)} mg/kg</strong></div>
        <div class="kpi-mini"><span>K Deficit</span><strong>${escapeHtml(res.k_deficit)} mg/kg</strong></div>
      </div>
      <p><strong>Standard Dosage:</strong> <code>${escapeHtml(res.standard_dosage)}</code></p>
      <p><strong>Chemical Inputs:</strong></p>
      <ul>${(res.recommended_fertilizers || []).map((c) => `<li>${escapeHtml(c)}</li>`).join("")}</ul>
      <p><strong>Organic Alternatives:</strong></p>
      <ul>${(res.organic_alternatives || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("")}</ul>
      <div class="info-box ${timingClass}">
        <strong>⏰ Application Timing:</strong> ${escapeHtml(res.application_timing)}
      </div>
      <div class="info-box info-ok">
        <strong>💧 Moisture Status:</strong> ${escapeHtml(res.moisture_status)}
      </div>
    `;
  } catch (err) {
    box.innerHTML = `<div class="info-box info-danger">${escapeHtml(err.message)}</div>`;
  }
}

/* ---------------- Yield Prediction ---------------- */

async function calculateYield() {
  const payload = {
    crop: $("yieldCropSelect").value,
    area: Number($("yieldAreaInput").value),
    temperature: Number($("yieldTemp").value),
    rainfall: Number($("yieldRain").value),
    soil_type: $("yieldSoilSelect").value,
  };

  try {
    const resp = await apiFetch("/yield", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const res = await resp.json();

    $("yieldTotalVal").textContent = `${res.total_predicted_production} MT`;
    $("yieldPerHaVal").textContent = `${res.yield_per_hectare} MT/Ha`;
    const pct = Math.round((res.confidence_score || 0) * 100);
    $("yieldConfVal").textContent = `${pct}%`;
    $("yieldConfBar").style.width = `${pct}%`;

    const ctx = $("yieldScenarioChart").getContext("2d");
    if (state.charts.yieldScenario) state.charts.yieldScenario.destroy();
    const scenarios = res.scenarios || [];
    state.charts.yieldScenario = new Chart(ctx, {
      type: "bar",
      data: {
        labels: scenarios.map((s) => s.name),
        datasets: [
          {
            label: "Estimated Production (MT)",
            data: scenarios.map((s) => s.production),
            backgroundColor: ["#a5d6a7", "#2e7d32", "#43a047", "#81c784"],
            borderRadius: 8,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
      },
    });
  } catch (err) {
    showToast(`Yield calculation error: ${err.message}`);
  }
}

/* ---------------- AI Advisor Chat ---------------- */

function appendChatBubble(role, text, metaLabel) {
  const list = $("chatMessages");
  const div = document.createElement("div");
  div.className = `chat-bubble ${role}`;
  div.innerHTML = `<div class="bubble-meta">${escapeHtml(metaLabel)}</div><p>${escapeHtml(
    text
  )}</p>`;
  list.appendChild(div);
  list.scrollTop = list.scrollHeight;
}

async function sendChatMessage(query) {
  if (!query.trim()) return;
  appendChatBubble("user", query, "🧑‍🌾 Farmer");
  const sendBtn = $("chatSendBtn");
  sendBtn.disabled = true;
  sendBtn.textContent = "Thinking...";

  try {
    const resp = await apiFetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        session_id: state.sessionId,
        language: state.language,
      }),
    });
    const data = await resp.json();
    const agentsTag = (data.agents_run || []).length
      ? `🤖 AgriSahayak AI • Agents: ${data.agents_run.join(", ")}`
      : "🤖 AgriSahayak AI";
    appendChatBubble("assistant", data.response || "No response.", agentsTag);
  } catch (err) {
    appendChatBubble("assistant", `Error: ${err.message}`, "🤖 AgriSahayak AI");
  } finally {
    sendBtn.disabled = false;
    sendBtn.textContent = "Send";
  }
}

/* ---------------- Government Schemes & Reports ---------------- */

async function loadSchemes(query = "") {
  const container = $("schemesList");
  try {
    const resp = await apiFetch(`/schemes?query=${encodeURIComponent(query)}`);
    const schemes = await resp.json();
    container.innerHTML = schemes.length
      ? schemes
          .map(
            (s) => `
        <details class="scheme-item">
          <summary>${escapeHtml(s.name)}</summary>
          <p><strong>🎁 Benefits:</strong> ${escapeHtml(s.benefits)}</p>
          <p><strong>👥 Eligibility:</strong> ${escapeHtml(s.eligibility)}</p>
          <p><strong>📂 Required Documents:</strong></p>
          <ul>${(s.documents || []).map((d) => `<li>${escapeHtml(d)}</li>`).join("")}</ul>
          <p><strong>📝 Application Process:</strong> ${escapeHtml(s.application_process)}</p>
        </details>`
          )
          .join("")
      : `<div class="empty-state">No matching schemes found.</div>`;
  } catch (err) {
    container.innerHTML = `<div class="info-box info-danger">${escapeHtml(err.message)}</div>`;
  }
}

async function exportReport(format) {
  try {
    const resp = await apiFetch(
      `/report/${encodeURIComponent(state.sessionId)}?format=${encodeURIComponent(format)}`
    );
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `AgriSahayak_Report_${state.sessionId}.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    showToast(`Export failed: ${err.message}`);
  }
}

/* ---------------- Init & Event Wiring ---------------- */

function setupNavigation() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-tab");
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $(`tab-${target}`).classList.add("active");

      if (target === "dashboard" && state.map) {
        setTimeout(() => state.map.invalidateSize(), 150);
      }
      if (target === "market") loadMarketTab();
      if (target === "fertilizer") calculateFertilizer();
      if (target === "yield") calculateYield();
      if (target === "schemes") loadSchemes($("schemeSearchInput").value);
    });
  });

  // Mobile drawer
  const sidebar = $("sidebar");
  const backdrop = $("sidebarBackdrop");
  const closeMenu = () => {
    sidebar.classList.remove("open");
    backdrop.classList.remove("open");
  };
  $("mobileMenuBtn").addEventListener("click", () => {
    sidebar.classList.toggle("open");
    backdrop.classList.toggle("open");
  });
  backdrop.addEventListener("click", closeMenu);
}

function bindSliderReadouts() {
  [
    ["fertN", "fertNVal", " mg/kg"],
    ["fertP", "fertPVal", " mg/kg"],
    ["fertK", "fertKVal", " mg/kg"],
    ["fertMoisture", "fertMoistureVal", "%"],
    ["yieldTemp", "yieldTempVal", " °C"],
    ["yieldRain", "yieldRainVal", " mm"],
  ].forEach(([inputId, labelId, suffix]) => {
    $(inputId).addEventListener("input", () => {
      $(labelId).textContent = `${$(inputId).value}${suffix}`;
    });
  });
}

async function bootstrap() {
  $("sessionInput").value = state.sessionId;
  $("languageSelect").value = state.language;
  $("locationInput").value = state.location;
  $("backendUrlInput").value = state.backendUrl;

  // Theme restore
  const savedTheme = localStorage.getItem("agrisahayak_theme") || "light";
  document.documentElement.setAttribute("data-theme", savedTheme);
  $("darkModeToggle").checked = savedTheme === "dark";

  $("darkModeToggle").addEventListener("change", (e) => {
    const theme = e.target.checked ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("agrisahayak_theme", theme);
  });

  setupNavigation();
  setupDiseaseUpload();
  bindSliderReadouts();

  $("languageSelect").addEventListener("change", (e) => {
    state.language = e.target.value;
    localStorage.setItem("agrisahayak_lang", state.language);
    applyTranslations(state.language);
  });

  $("applyLocationBtn").addEventListener("click", () => {
    state.location = $("locationInput").value.trim() || "Ludhiana";
    localStorage.setItem("agrisahayak_location", state.location);
    loadWeather(state.location);
  });

  $("saveBackendBtn").addEventListener("click", async () => {
    const val = $("backendUrlInput").value.trim().replace(/\/+$/, "");
    if (!val) return;
    state.backendUrl = val;
    localStorage.setItem("agrisahayak_backend_url", val);
    await checkApiHealth();
    loadWeather(state.location);
    loadDashboardMarket();
    showToast(`Connected to ${val}`);
  });

  $("refreshDashboardBtn").addEventListener("click", () => {
    loadWeather(state.location);
    loadDashboardMarket();
  });

  $("dashCropSelect").addEventListener("change", loadDashboardMarket);
  $("dashStateSelect").addEventListener("change", loadDashboardMarket);
  $("mktCropSelect").addEventListener("change", loadMarketTab);
  $("mktStateSelect").addEventListener("change", loadMarketTab);
  $("calcFertilizerBtn").addEventListener("click", calculateFertilizer);
  $("calcYieldBtn").addEventListener("click", calculateYield);
  $("schemeSearchBtn").addEventListener("click", () =>
    loadSchemes($("schemeSearchInput").value)
  );

  document.querySelectorAll("[data-export]").forEach((btn) => {
    btn.addEventListener("click", () => exportReport(btn.getAttribute("data-export")));
  });

  document.querySelectorAll(".chip-btn").forEach((chip) => {
    chip.addEventListener("click", () => {
      const prompt = chip.getAttribute("data-prompt");
      $("chatInput").value = prompt;
      sendChatMessage(prompt);
      $("chatInput").value = "";
    });
  });

  $("chatForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const q = $("chatInput").value;
    $("chatInput").value = "";
    sendChatMessage(q);
  });

  await checkApiHealth();
  await Promise.all([
    loadWeather(state.location),
    loadDashboardMarket(),
    applyTranslations(state.language),
  ]);
}

document.addEventListener("DOMContentLoaded", bootstrap);
