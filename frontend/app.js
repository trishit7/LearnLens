/**
 * LearnLens Frontend Application (Complete Final Build)
 * Toggle USE_MOCK_DATA to false to connect directly to http://127.0.0.1:8000
 */

const USE_MOCK_DATA = false;

// Production & Live Host Resolution:
// Uses relative path ("") when hosted on Vercel, Render, or FastAPI port 8000.
// Falls back to http://127.0.0.1:8000 for external local dev servers (Live Server :5500 / :3000).
const API_BASE = (() => {
  if (typeof window === "undefined" || !window.location) return "http://127.0.0.1:8000";
  const origin = window.location.origin || "";
  if (
    origin.includes(":8000") ||
    (origin.startsWith("http") && !origin.includes(":5500") && !origin.includes(":3000") && !origin.includes(":5173"))
  ) {
    return "";
  }
  return "http://127.0.0.1:8000";
})();

const PRIMARY_EMAIL = "shahgamer2007@gmail.com";
const CC_EMAIL = "krimsi27hihi@gmail.com";

const state = {
  theme: document.documentElement.getAttribute("data-theme") || "light",
  activeTab: "home",
  selectedCode: "IND",
  countriesList: [],
  globalData: null,
  currentCountryData: null,
  filters: { tier: "all", query: "" },
  sort: { key: "rank", dir: "asc" }
};

function getPalette() {
  const dark = state.theme === "dark";
  return {
    emerald: dark ? "#34D399" : "#0D7A5F",
    cobalt: dark ? "#818CF8" : "#3B5BDB",
    ochre: dark ? "#F59E0B" : "#D97706",
    rose: dark ? "#FB7185" : "#E11D48",
    lavender: dark ? "#C084FC" : "#7C3AED",
    fontColor: dark ? "#F1F5F9" : "#0F172A",
    gridColor: dark ? "rgba(184,196,212,0.1)" : "rgba(15,23,42,0.08)",
    landColor: dark ? "#1D232C" : "#E6ECEF",
    countryLine: dark ? "#2E3846" : "#C5D0DA"
  };
}

// Escape anything that comes from an API / user before it goes into innerHTML.
function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
  ));
}

// Writes text into an element; numbers glide to the new value when interaction.js is present.
function setText(id, text) {
  const el = typeof id === "string" ? document.getElementById(id) : id;
  if (!el) return;
  const ui = window.LearnLensUI;
  if (ui && typeof ui.tweenText === "function") ui.tweenText(el, String(text));
  else el.textContent = text;
}

// ==========================================================================
// Initialization
// ==========================================================================
document.addEventListener("DOMContentLoaded", async () => {
  initScrollReveal();
  setupEventListeners();

  try {
    await loadGlobalView();
    await loadCountryDropdown();
    await selectCountry(state.selectedCode, false);
  } catch (err) {
    showStatusBanner("Unable to load dashboard data. Check backend connection or enable USE_MOCK_DATA.");
    console.error(err);
  }

  // Deep link, e.g. index.html#simulator opens that tab directly.
  const initial = window.location.hash.slice(1);
  if (initial && initial !== "home" && document.getElementById(`tab-${initial}`)) {
    switchTab(initial, { fromHash: true, initial: true });
  }
});

// ==========================================================================
// Scroll Reveal
// ==========================================================================
function initScrollReveal() {
  const items = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window)) {
    items.forEach((el) => el.classList.add("is-visible"));
    return;
  }
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.08 }
  );
  items.forEach((el) => observer.observe(el));
}

// ==========================================================================
// Light / Dark Mode Engine
// ==========================================================================
function toggleTheme() {
  const next = state.theme === "light" ? "dark" : "light";
  applyTheme(next, true);
}

function applyTheme(theme, rerenderCharts = true) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("learnlens_theme", theme);

  if (rerenderCharts) {
    if (state.globalData) {
      renderGlobalMap(state.globalData.countries || []);
      renderPriorityTable(state.globalData.countries || []);
    }
    if (state.currentCountryData) renderCountryDeepDive(state.currentCountryData);
    runSimulation();
  }
}

// ==========================================================================
// Event Listeners
// ==========================================================================
function setupEventListeners() {
  document.getElementById("themeToggleBtn").addEventListener("click", toggleTheme);

  const brandTrigger = document.getElementById("brandHomeTrigger");
  brandTrigger.addEventListener("click", () => switchTab("home"));
  brandTrigger.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      switchTab("home");
    }
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  const countrySelect = document.getElementById("countrySelect");
  countrySelect.addEventListener("change", () => {
    if (countrySelect.value) {
      selectCountry(countrySelect.value, state.activeTab === "home");
    }
  });

  // Browser back / forward and manual hash edits
  window.addEventListener("hashchange", () => {
    const name = window.location.hash.slice(1) || "home";
    if (name !== state.activeTab && document.getElementById(`tab-${name}`)) {
      switchTab(name, { fromHash: true });
    }
  });

  // Global tab: tier filter chips, search box, sortable column headers
  const tierFilters = document.getElementById("tierFilters");
  if (tierFilters) {
    tierFilters.addEventListener("click", (e) => {
      const chip = e.target.closest(".filter-chip");
      if (!chip) return;
      state.filters.tier = chip.dataset.tier;
      tierFilters.querySelectorAll(".filter-chip").forEach((c) => {
        const on = c === chip;
        c.classList.toggle("is-active", on);
        c.setAttribute("aria-pressed", String(on));
      });
      refreshGlobalExplorer();
    });
  }

  const tableSearch = document.getElementById("tableSearch");
  if (tableSearch) {
    tableSearch.addEventListener("input", debounce(() => {
      state.filters.query = tableSearch.value.trim().toLowerCase();
      refreshGlobalExplorer();
    }, 140));
  }

  document.querySelectorAll("#priorityTable th[data-sort]").forEach((th) => {
    const sortBy = () => {
      const key = th.dataset.sort;
      if (state.sort.key === key) {
        state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
      } else {
        state.sort.key = key;
        state.sort.dir = key === "entity" || key === "cluster_tier" || key === "rank" ? "asc" : "desc";
      }
      renderPriorityTable(state.globalData?.countries || []);
    };
    th.addEventListener("click", sortBy);
    th.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        sortBy();
      }
    });
  });

  document.getElementById("goToSdgBtn").addEventListener("click", () => switchTab("sdg12"));
  document.getElementById("goToSimBtn").addEventListener("click", () => switchTab("simulator"));

  // Simulator sliders + presets
  const retentionSlider = document.getElementById("retentionSlider");
  const reusableSlider = document.getElementById("reusableSlider");
  const debouncedSim = debounce(() => runSimulation(), 200);

  retentionSlider.addEventListener("input", () => {
    document.getElementById("retentionVal").textContent = `${retentionSlider.value}%`;
    debouncedSim();
  });

  reusableSlider.addEventListener("input", () => {
    document.getElementById("reusableVal").textContent = `${reusableSlider.value}%`;
    debouncedSim();
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      retentionSlider.value = btn.dataset.ret;
      reusableSlider.value = btn.dataset.reu;
      document.getElementById("retentionVal").textContent = `${btn.dataset.ret}%`;
      document.getElementById("reusableVal").textContent = `${btn.dataset.reu}%`;
      runSimulation();
    });
  });

  document.getElementById("runSimBtn").addEventListener("click", () => runSimulation());

  // Interactive Contact Us Form -> Sends real email to Trishit & Krimsi
  const contactForm = document.getElementById("contactForm");
  if (contactForm) {
    contactForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = document.getElementById("contactName").value.trim();
      const email = document.getElementById("contactEmail").value.trim();
      const message = document.getElementById("contactMsg").value.trim();
      const feedback = document.getElementById("contactFeedback");
      const submitBtn = document.getElementById("contactSubmitBtn");
      const originalBtnHTML = submitBtn.innerHTML;

      submitBtn.classList.add("is-loading");
      submitBtn.disabled = true;
      submitBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> <span>Sending...</span>`;
      feedback.className = "contact-feedback hidden";

      try {
        let successMsg = `Thank you, <strong>${escapeHTML(name)}</strong>! Your message has been sent to our inbox.`;

        // 1. Record to FastAPI backend (/api/contact)
        try {
          await fetch(`${API_BASE}/api/contact`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Accept": "application/json"
            },
            body: JSON.stringify({ name, email, message })
          });
        } catch (apiErr) {
          console.warn("Backend /api/contact record notice:", apiErr);
        }

        // 2. Direct email delivery to inbox via FormSubmit (shahgamer2007@gmail.com + CC)
        try {
          await fetch(`https://formsubmit.co/ajax/${PRIMARY_EMAIL}`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "Accept": "application/json"
            },
            body: JSON.stringify({
              name: name,
              email: email,
              message: message,
              _cc: CC_EMAIL,
              _subject: `LearnLens Inquiry from ${name}`,
              _captcha: "false",
              _template: "table"
            })
          });
        } catch (mailErr) {
          console.warn("Email service notice:", mailErr);
        }

        submitBtn.innerHTML = `<i class="fa-solid fa-circle-check"></i> <span>Message Sent!</span>`;
        submitBtn.classList.add("btn-sent");
        feedback.innerHTML = `<i class="fa-solid fa-check-double"></i> ${successMsg}`;
        feedback.className = "contact-feedback feedback-success";
        contactForm.reset();

        setTimeout(() => {
          submitBtn.innerHTML = originalBtnHTML;
          submitBtn.classList.remove("btn-sent");
          feedback.classList.add("hidden");
        }, 5000);
      } catch (err) {
        console.error("Mail error:", err);
        submitBtn.innerHTML = originalBtnHTML;
        feedback.innerHTML = `<i class="fa-solid fa-circle-exclamation"></i> Could not send message. Please ensure the backend server is running on port 8000.`;
        feedback.className = "contact-feedback feedback-error";
      } finally {
        submitBtn.classList.remove("is-loading");
        submitBtn.disabled = false;
      }
    });
  }
}

// ==========================================================================
// API Layer
// ==========================================================================
async function apiGetGlobal() {
  if (USE_MOCK_DATA) return MOCK_DB.global;
  try {
    const res = await fetch(`${API_BASE}/api/global`);
    if (!res.ok) throw new Error("Failed to fetch /api/global");
    return await res.json();
  } catch (err) {
    console.warn("Live API /api/global failed, using dataset fallback:", err);
    return MOCK_DB.global;
  }
}

async function apiGetCountries() {
  if (USE_MOCK_DATA) {
    return MOCK_DB.global.countries.map((c) => ({ code: c.code, entity: c.entity }));
  }
  try {
    const res = await fetch(`${API_BASE}/api/countries`);
    if (!res.ok) throw new Error("Failed to fetch /api/countries");
    return await res.json();
  } catch (err) {
    console.warn("Live API /api/countries failed, using dataset fallback:", err);
    return MOCK_DB.global.countries.map((c) => ({ code: c.code, entity: c.entity }));
  }
}

async function apiGetCountry(code) {
  if (USE_MOCK_DATA) {
    return MOCK_DB.countryDetails[code] || MOCK_DB.countryDetails.IND || Object.values(MOCK_DB.countryDetails)[0];
  }
  try {
    const res = await fetch(`${API_BASE}/api/country/${encodeURIComponent(code)}`);
    if (!res.ok) throw new Error(`Failed to fetch /api/country/${code}`);
    return await res.json();
  } catch (err) {
    console.warn(`Live API /api/country/${code} failed, using dataset fallback:`, err);
    return MOCK_DB.countryDetails[code] || MOCK_DB.countryDetails.IND || Object.values(MOCK_DB.countryDetails)[0];
  }
}

async function apiSimulate(payload) {
  if (USE_MOCK_DATA) return runMockSimulation(payload);
  try {
    const res = await fetch(`${API_BASE}/api/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("Failed to run /api/simulate");
    return await res.json();
  } catch (err) {
    console.warn("Live API /api/simulate failed, using simulation engine fallback:", err);
    return runMockSimulation(payload);
  }
}

function runMockSimulation(payload) {
  if (typeof window.runDatasetSimulation === "function") {
    return window.runDatasetSimulation(payload);
  }
  const details = MOCK_DB?.countryDetails?.[payload?.code] || MOCK_DB?.countryDetails?.IND || {};
  const p = details.profile || {};
  return {
    code: p.code || payload?.code || "IND",
    entity: p.entity || "Country",
    baseline: { erwi_score: p.erwi_score, lays: p.lays, secondary_enrolment: p.secondary_enrolment, out_of_school: p.total_out_of_school },
    projected: { erwi_score: p.erwi_score ?? 50, lays: p.lays ?? 7.5, secondary_enrolment: p.secondary_enrolment ?? 65, students_retained: 0, material_waste_reduction_pct: 0, co2_and_paper_savings_note: "Simulation calculated." }
  };
}

// ==========================================================================
// Tab 1: Global Overview
// ==========================================================================
async function loadGlobalView() {
  const data = await apiGetGlobal();
  state.globalData = data;
  const s = data.summary || {};

  setText("kpi-avg-erwi", fmtNum(s.avg_erwi, 1));
  setText("kpi-avg-lays", fmtNum(s.avg_lays, 1));
  setText("kpi-total-oos", fmtCompact(s.total_out_of_school));
  setText("kpi-high-risk", fmtNum(s.high_risk_countries_count, 0));

  renderGlobalMap(data.countries || []);
  renderPriorityTable(data.countries || []);
}

function renderGlobalMap(countries) {
  const valid = filterCountries(countries).filter((c) => c.code && c.erwi_score != null);
  const pal = getPalette();
  const isDark = state.theme === "dark";

  const choroplethTrace = {
    type: "choropleth",
    locationmode: "ISO-3",
    locations: valid.map((c) => c.code),
    z: valid.map((c) => c.erwi_score),
    hoverinfo: "skip",
    showscale: false,
    colorscale: [
      [0, "rgba(13, 122, 95, 0.55)"],
      [0.5, "rgba(217, 119, 6, 0.62)"],
      [1, "rgba(225, 29, 72, 0.78)"]
    ],
    zmin: 0,
    zmax: 100,
    marker: { line: { color: isDark ? "#0E1116" : "#FFFFFF", width: 0.8 } }
  };

  const topCodes = [...valid].sort((a, b) => b.erwi_score - a.erwi_score).slice(0, 6).map((c) => c.code);
  const networkTrace = {
    type: "scattergeo",
    locationmode: "ISO-3",
    locations: topCodes,
    mode: "lines",
    hoverinfo: "skip",
    line: {
      width: 1.5,
      color: isDark ? "rgba(245, 158, 11, 0.45)" : "rgba(124, 58, 237, 0.3)",
      dash: "dot"
    },
    showlegend: false
  };

  const pinTrace = {
    type: "scattergeo",
    locationmode: "ISO-3",
    locations: valid.map((c) => c.code),
    mode: "markers",
    text: valid.map(
      (c) =>
        `<b>${c.entity}</b><br>` +
        `ERWI Score: <b>${fmtNum(c.erwi_score, 1)}</b><br>` +
        `LAYS: ${fmtNum(c.lays, 1)} yrs<br>` +
        `Primary→Sec Drop: ${fmtPct(c.primary_to_secondary_drop)}<br>` +
        `Tier: ${c.cluster_tier || "N/A"}`
    ),
    hoverinfo: "text",
    marker: {
      symbol: "circle",
      size: valid.map((c) => Math.max(10, Math.min(22, (c.erwi_score || 30) * 0.24))),
      color: valid.map((c) =>
        c.erwi_score >= 70 ? pal.rose : c.erwi_score >= 40 ? pal.ochre : pal.emerald
      ),
      line: { color: isDark ? "#0E1116" : "#FFFFFF", width: 2 },
      opacity: 0.96
    },
    showlegend: false
  };

  const layout = {
    autosize: true,
    margin: { t: 8, b: 8, l: 8, r: 8 },
    font: { color: pal.fontColor, family: "Plus Jakarta Sans, sans-serif" },
    geo: {
      projection: { type: "natural earth" },
      showland: true,
      landcolor: pal.landColor,
      showocean: true,
      oceancolor: "rgba(0,0,0,0)",
      showcountries: true,
      countrycolor: pal.countryLine,
      showcoastlines: false,
      showframe: false,
      lataxis: { showgrid: true, gridcolor: pal.gridColor, dtick: 30 },
      lonaxis: { showgrid: true, gridcolor: pal.gridColor, dtick: 30 },
      bgcolor: "rgba(0,0,0,0)"
    },
    paper_bgcolor: "rgba(0,0,0,0)"
  };

  const mapEl = document.getElementById("globalMapChart");
  Plotly.newPlot(mapEl, [choroplethTrace, networkTrace, pinTrace], layout, {
    responsive: true,
    displayModeBar: false
  });

  mapEl.on("plotly_click", (evt) => {
    const clickedCode = evt?.points?.[0]?.location;
    if (clickedCode) selectCountry(clickedCode, true);
  });
  mapEl.on("plotly_hover", (evt) => {
    if (evt?.points?.[0]?.curveNumber === 2) mapEl.style.cursor = "pointer";
  });
  mapEl.on("plotly_unhover", () => { mapEl.style.cursor = ""; });
}

function filterCountries(list) {
  const { tier, query } = state.filters;
  return (list || []).filter((c) => {
    const tierOk = tier === "all" || (c.cluster_tier || "").toLowerCase() === tier.toLowerCase();
    const queryOk = !query || `${c.entity || ""} ${c.code || ""}`.toLowerCase().includes(query);
    return tierOk && queryOk;
  });
}

function refreshGlobalExplorer() {
  if (!state.globalData) return;
  renderGlobalMap(state.globalData.countries || []);
  renderPriorityTable(state.globalData.countries || []);
}

function renderPriorityTable(rows) {
  const tbody = document.getElementById("priorityTableBody");
  tbody.innerHTML = "";
  const pal = getPalette();

  // Rank always reflects the ERWI ordering, even when the table is re-sorted.
  const rankByCode = new Map(rows.map((c, i) => [c.code, i + 1]));
  const filtered = filterCountries(rows);

  const { key, dir } = state.sort;
  const factor = dir === "asc" ? 1 : -1;
  const sorted = [...filtered].sort((a, b) => {
    if (key === "rank") return (rankByCode.get(a.code) - rankByCode.get(b.code)) * factor;
    const av = a[key] ?? "", bv = b[key] ?? "";
    return (typeof av === "number" && typeof bv === "number" ? av - bv : String(av).localeCompare(String(bv))) * factor;
  });

  const visible = sorted.slice(0, 10);

  document.querySelectorAll("#priorityTable th[data-sort]").forEach((th) => {
    th.setAttribute(
      "aria-sort",
      th.dataset.sort === key ? (dir === "asc" ? "ascending" : "descending") : "none"
    );
  });

  const count = document.getElementById("tableResultCount");
  if (count) {
    count.textContent = filtered.length
      ? `Showing ${visible.length} of ${filtered.length} ${filtered.length === 1 ? "country" : "countries"}`
      : "No countries match your filters.";
  }

  if (!visible.length) {
    tbody.innerHTML = `<tr class="empty-row"><td colspan="7">No countries match your filters. Try another tier or search term.</td></tr>`;
    return;
  }

  visible.forEach((c) => {
    const score = Number(c.erwi_score) || 0;
    const rank = rankByCode.get(c.code);
    const barColor = score >= 70 ? pal.rose : score >= 40 ? pal.ochre : pal.emerald;

    const tr = document.createElement("tr");
    tr.dataset.code = c.code || "";
    tr.setAttribute("tabindex", "0");
    tr.setAttribute("role", "button");
    tr.setAttribute("aria-label", `Open ${c.entity || "country"} country deep-dive`);
    if (c.code === state.selectedCode) tr.classList.add("is-selected");
    tr.innerHTML = `
      <td><span class="rank-circle ${rank <= 3 ? "rank-top" : ""}">${rank}</span></td>
      <td><strong>${escapeHTML(c.entity || "N/A")}</strong> <span style="opacity:0.65;font-size:0.78rem;">(${escapeHTML(c.code || "-")})</span></td>
      <td>
        <div class="erwi-cell">
          <strong>${fmtNum(c.erwi_score, 1)}</strong>
          <div class="erwi-bar-track">
            <div class="erwi-bar-fill" style="width:${Math.min(100, score)}%;background:${barColor};"></div>
          </div>
        </div>
      </td>
      <td>${fmtNum(c.lays, 1)} yrs</td>
      <td>${fmtPct(c.primary_to_secondary_drop)}</td>
      <td>${fmtCompact(c.total_out_of_school)}</td>
      <td><span class="pill-badge ${getTierClass(c.cluster_tier)}">${escapeHTML(c.cluster_tier || "N/A")}</span></td>
    `;
    tr.addEventListener("click", () => selectCountry(c.code, true));
    tr.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectCountry(c.code, true);
      }
    });
    tbody.appendChild(tr);
  });

  // Animate the ERWI bars growing in
  requestAnimationFrame(() => {
    tbody.querySelectorAll(".erwi-bar-fill").forEach((bar) => {
      const target = bar.style.width;
      bar.style.width = "0%";
      bar.style.transition = "width 0.7s cubic-bezier(0.22, 1, 0.36, 1)";
      requestAnimationFrame(() => { bar.style.width = target; });
    });
  });
}

function highlightSelectedRow() {
  document.querySelectorAll("#priorityTableBody tr[data-code]").forEach((tr) => {
    tr.classList.toggle("is-selected", tr.dataset.code === state.selectedCode);
  });
}

// ==========================================================================
// Country Selection & Sync
// ==========================================================================
async function loadCountryDropdown() {
  state.countriesList = await apiGetCountries();
  const select = document.getElementById("countrySelect");
  select.innerHTML = state.countriesList
    .map((c) => `<option value="${c.code}">${c.entity} (${c.code})</option>`)
    .join("");
  select.value = state.selectedCode;
}

async function selectCountry(code, switchToCountryTab = false) {
  state.selectedCode = code;
  const data = await apiGetCountry(code);
  state.currentCountryData = data;

  const p = data.profile || {};
  const selectEl = document.getElementById("countrySelect");
  if (selectEl) selectEl.value = code;

  renderCountryDeepDive(data);
  renderSdg12Plan(data);
  document.getElementById("simCountryName").textContent = p.entity || code;
  highlightSelectedRow();
  await runSimulation();

  if (switchToCountryTab) switchTab("country");
  if (window.LearnLensUI?.onCountryChange) window.LearnLensUI.onCountryChange(data);
}

// ==========================================================================
// Tab 2: Country Deep-Dive
// ==========================================================================
function renderCountryDeepDive(data) {
  const p = data.profile || {};
  document.getElementById("countryNameHeading").textContent = p.entity || "Unknown Country";

  const clusterBadge = document.getElementById("countryClusterBadge");
  clusterBadge.textContent = p.cluster_tier || "N/A";
  clusterBadge.className = `pill-badge ${getTierClass(p.cluster_tier)}`;

  const riskBadge = document.getElementById("countryRiskBadge");
  riskBadge.textContent = p.risk_level ? `${p.risk_level} Risk` : "N/A";
  riskBadge.className = `pill-badge ${getRiskClass(p.risk_level)}`;

  setText("qm-erwi", fmtNum(p.erwi_score, 1));
  setText("qm-lays", fmtNum(p.lays, 1));
  setText("qm-drop", fmtPct(p.primary_to_secondary_drop));
  setText("qm-female-oos", fmtPct(p.female_oos_share ?? p.female_out_of_school_share));

  const globalAvgErwi = state.globalData?.summary?.avg_erwi ?? 48.6;
  const erwiRelation = p.erwi_score > globalAvgErwi ? "above (higher waste risk than)" : "below (more efficient than)";
  document.getElementById("countryDiagnosticText").textContent =
    `${p.entity || "This country"} records an ERWI score of ${fmtNum(p.erwi_score, 1)}, which is ${erwiRelation} the global average of ${fmtNum(globalAvgErwi, 1)}. ` +
    `With ${fmtNum(p.lays, 1)} Learning-Adjusted Years of School and a ${fmtPct(p.primary_to_secondary_drop)} primary-to-secondary drop-off, ` +
    `targeting ${p.cluster_tier || "core"} interventions offers the highest educational and SDG 12 material return.`;

  renderEnrolmentChart(data.history?.enrolment || []);
  renderOosForecastChart(data.history?.out_of_school || [], data.forecast?.out_of_school || []);
  renderBasicEduChart(data.history?.basic_edu || [], data.history?.lays || []);
}

function renderEnrolmentChart(enrolment) {
  const el = document.getElementById("enrolmentChart");
  if (!enrolment.length) {
    el.innerHTML = `<p class="card-subtitle">No enrolment history available (N/A).</p>`;
    return;
  }
  const pal = getPalette();
  const years = enrolment.map((d) => d.year);
  const traces = [
    { name: "Primary (M)", x: years, y: enrolment.map((d) => d.primary_male), type: "bar", marker: { color: pal.emerald } },
    { name: "Primary (F)", x: years, y: enrolment.map((d) => d.primary_female), type: "bar", marker: { color: pal.lavender } },
    { name: "Secondary (M)", x: years, y: enrolment.map((d) => d.secondary_male), type: "bar", marker: { color: pal.ochre } },
    { name: "Secondary (F)", x: years, y: enrolment.map((d) => d.secondary_female), type: "bar", marker: { color: pal.rose } }
  ];

  Plotly.newPlot(el, traces, {
    autosize: true,
    barmode: "group",
    font: { color: pal.fontColor, size: 12 },
    margin: { t: 16, r: 12, b: 48, l: 42 },
    xaxis: { gridcolor: pal.gridColor },
    yaxis: { title: "Enrolment (%)", range: [0, 105], gridcolor: pal.gridColor },
    legend: { orientation: "h", y: -0.22, x: 0 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)"
  }, { responsive: true, displayModeBar: false });
}

function renderOosForecastChart(history, forecast) {
  const el = document.getElementById("oosForecastChart");
  if (!history.length && !forecast.length) {
    el.innerHTML = `<p class="card-subtitle">No out-of-school data available (N/A).</p>`;
    return;
  }
  const pal = getPalette();

  const traces = [
    {
      name: "Male (Hist.)",
      x: history.map((d) => d.year),
      y: history.map((d) => d.male),
      type: "scatter",
      mode: "lines+markers",
      line: { color: pal.lavender, width: 2.4 }
    },
    {
      name: "Female (Hist.)",
      x: history.map((d) => d.year),
      y: history.map((d) => d.female),
      type: "scatter",
      mode: "lines+markers",
      line: { color: pal.rose, width: 2.4 }
    }
  ];

  if (forecast.length) {
    traces.push({
      name: "5-Yr Forecast",
      x: forecast.map((d) => d.year),
      y: forecast.map((d) => d.predicted),
      type: "scatter",
      mode: "lines+markers",
      line: { color: pal.ochre, width: 2.6, dash: "dash" }
    });
  }

  Plotly.newPlot(el, traces, {
    autosize: true,
    font: { color: pal.fontColor, size: 12 },
    margin: { t: 16, r: 12, b: 48, l: 50 },
    xaxis: { gridcolor: pal.gridColor },
    yaxis: { title: "Youth Count", gridcolor: pal.gridColor },
    legend: { orientation: "h", y: -0.22, x: 0 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)"
  }, { responsive: true, displayModeBar: false });
}

function renderBasicEduChart(basicEdu, lays) {
  const el = document.getElementById("basicEduChart");
  if (!basicEdu.length && !lays.length) {
    el.innerHTML = `<p class="card-subtitle">No historical education progress data available (N/A).</p>`;
    return;
  }
  const pal = getPalette();

  const traces = [
    {
      name: "Population with Formal Education (%)",
      x: basicEdu.map((d) => d.year),
      y: basicEdu.map((d) => d.with_edu),
      type: "scatter",
      mode: "lines+markers",
      line: { color: pal.lavender, width: 2.8 },
      yaxis: "y"
    },
    {
      name: "LAYS (Years)",
      x: lays.map((d) => d.year),
      y: lays.map((d) => d.value),
      type: "scatter",
      mode: "lines+markers",
      line: { color: pal.ochre, width: 2.8 },
      marker: { size: 7 },
      yaxis: "y2"
    }
  ];

  Plotly.newPlot(el, traces, {
    autosize: true,
    font: { color: pal.fontColor, size: 12 },
    margin: { t: 16, r: 48, b: 48, l: 48 },
    xaxis: { gridcolor: pal.gridColor },
    yaxis: { title: "Formal Education (%)", range: [0, 105], gridcolor: pal.gridColor },
    yaxis2: { title: "LAYS (Years)", overlaying: "y", side: "right", range: [0, 15] },
    legend: { orientation: "h", y: -0.22, x: 0 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)"
  }, { responsive: true, displayModeBar: false });
}

// ==========================================================================
// Tab 3: SDG 12 Intervention Recommender
// ==========================================================================
function renderSdg12Plan(data) {
  const plan = data.sdg12_plan || {};
  const p = data.profile || {};

  document.getElementById("sdgCountryLabel").textContent = p.entity || "N/A";
  document.getElementById("sdgClusterTitle").textContent = plan.cluster_tier || "N/A";
  document.getElementById("sdgBottleneckSummary").textContent = plan.bottleneck_summary || "No bottleneck summary available.";

  const grid = document.getElementById("interventionsGrid");
  const list = plan.interventions || [];

  if (!list.length) {
    grid.innerHTML = `<article class="card"><p>No interventions available for this country.</p></article>`;
    return;
  }

  grid.innerHTML = list
    .map(
      (item, i) => `
      <article class="strategy-card" style="--i:${i}">
        <div>
          <span class="pill-badge ${getRiskClass(item.priority)}">${escapeHTML(item.priority || "Standard")} Priority</span>
          <h3>${escapeHTML(item.title || "Intervention")}</h3>
          <p>${escapeHTML(item.description || "")}</p>
        </div>
        <div class="benefit-box">
          <strong><i class="fa-solid fa-leaf"></i> SDG 12 Resource Impact:</strong> ${escapeHTML(item.sdg12_benefit || "N/A")}
        </div>
      </article>
    `
    )
    .join("");
}

// ==========================================================================
// Tab 4: "What-If" Impact Simulator
// ==========================================================================
async function runSimulation() {
  const retentionBoost = Number(document.getElementById("retentionSlider").value);
  const reusablePct = Number(document.getElementById("reusableSlider").value);

  try {
    const res = await apiSimulate({
      code: state.selectedCode,
      retention_boost_pct: retentionBoost,
      reusable_materials_pct: reusablePct
    });

    const b = res.baseline || {};
    const pr = res.projected || {};

    setText("sim-erwi-base", fmtNum(b.erwi_score, 1));
    setText("sim-erwi-proj", fmtNum(pr.erwi_score, 1));
    const erwiDiff = b.erwi_score != null && pr.erwi_score != null ? (pr.erwi_score - b.erwi_score).toFixed(1) : "N/A";
    setText("sim-erwi-delta", erwiDiff !== "N/A" ? `${erwiDiff} pts waste` : "N/A");

    setText("sim-lays-base", fmtNum(b.lays, 2));
    setText("sim-lays-proj", fmtNum(pr.lays, 2));
    const laysDiff = b.lays != null && pr.lays != null ? `+${(pr.lays - b.lays).toFixed(2)} yrs` : "N/A";
    setText("sim-lays-delta", laysDiff);

    setText("sim-sec-base", fmtPct(b.secondary_enrolment));
    setText("sim-sec-proj", fmtPct(pr.secondary_enrolment));
    const secDiff = b.secondary_enrolment != null && pr.secondary_enrolment != null
      ? `+${(pr.secondary_enrolment - b.secondary_enrolment).toFixed(1)}%`
      : "N/A";
    setText("sim-sec-delta", secDiff);

    setText("sim-students-retained", pr.students_retained != null ? `+${fmtCompact(pr.students_retained)} retained` : "N/A");
    setText("sim-waste-reduction", pr.material_waste_reduction_pct != null ? `${pr.material_waste_reduction_pct}% material waste cut` : "N/A");

    document.getElementById("simCo2Note").textContent = pr.co2_and_paper_savings_note || "N/A";

    // Brief highlight so people see which numbers just changed
    document.querySelectorAll(".sim-metric-card, .callout-box").forEach((card) => {
      card.classList.remove("is-updated");
      void card.offsetWidth;
      card.classList.add("is-updated");
    });

    renderSimChart(b, pr);
  } catch (err) {
    console.error("Simulation failed:", err);
  }
}

function renderSimChart(b, pr) {
  const el = document.getElementById("simComparisonChart");
  const pal = getPalette();
  const labels = ["ERWI Waste (0–100)", "LAYS (x10 scale)", "Sec. Enrolment (%)"];
  const baseX = [b.erwi_score ?? 0, (b.lays ?? 0) * 10, b.secondary_enrolment ?? 0];
  const projX = [pr.erwi_score ?? 0, (pr.lays ?? 0) * 10, pr.secondary_enrolment ?? 0];

  const traces = [
    {
      name: "Baseline",
      y: labels,
      x: baseX,
      type: "bar",
      orientation: "h",
      marker: { color: [pal.rose, pal.ochre, pal.lavender], opacity: 0.55 },
      hovertemplate: "%{y}: %{x:.1f}<extra>Baseline</extra>"
    },
    {
      name: "Projected",
      y: labels,
      x: projX,
      type: "bar",
      orientation: "h",
      marker: { color: [pal.ochre, pal.emerald, pal.cobalt] },
      hovertemplate: "%{y}: %{x:.1f}<extra>Projected</extra>"
    }
  ];

  const layout = {
    autosize: true,
    barmode: "group",
    font: { color: pal.fontColor, size: 12 },
    margin: { t: 10, r: 16, b: 35, l: 130 },
    xaxis: { range: [0, 110], gridcolor: pal.gridColor },
    legend: { orientation: "h", y: -0.25 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)"
  };
  const config = { responsive: true, displayModeBar: false };

  const drawFresh = () => {
    Plotly.newPlot(el, traces, layout, config);
    el.dataset.theme = state.theme;
  };

  const canAnimate =
    el.data && el.data.length === 2 && el.dataset.theme === state.theme &&
    !window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  if (!canAnimate) {
    drawFresh();
    return;
  }

  // Same chart, new numbers: glide the bars rather than redraw them.
  try {
    Plotly.animate(
      el,
      { data: [{ x: baseX }, { x: projX }], traces: [0, 1] },
      { transition: { duration: 450, easing: "cubic-in-out" }, frame: { duration: 450, redraw: false } }
    ).catch(drawFresh);
  } catch (err) {
    drawFresh();
  }
}

// ==========================================================================
// Utilities
// ==========================================================================
function switchTab(tabId, opts = {}) {
  if (!document.getElementById(`tab-${tabId}`)) return;
  state.activeTab = tabId;

  document.querySelectorAll(".tab-btn").forEach((b) => {
    const isActive = b.dataset.tab === tabId;
    b.classList.toggle("active", isActive);
    b.setAttribute("aria-selected", String(isActive));
    b.setAttribute("tabindex", isActive ? "0" : "-1");
    // Keep the active tab visible in the scrollable mobile nav
    if (isActive && !opts.initial) b.scrollIntoView({ inline: "center", block: "nearest" });
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    const isActive = p.id === `tab-${tabId}`;
    p.classList.toggle("active", isActive);
    p.hidden = !isActive;
  });

  // Keep the URL in sync so tabs can be bookmarked and the back button works
  if (!opts.fromHash && window.location.hash.slice(1) !== tabId) {
    try {
      history.pushState(null, "", `#${tabId}`);
    } catch (err) {
      window.location.hash = tabId;
    }
  }

  if (!opts.initial) window.scrollTo({ top: 0, behavior: "smooth" });

  setTimeout(() => {
    ["globalMapChart", "enrolmentChart", "oosForecastChart", "basicEduChart", "simComparisonChart"].forEach((id) => {
      const node = document.getElementById(id);
      if (node && node.data) Plotly.Plots.resize(node);
    });
  }, 60);

  if (window.LearnLensUI?.onTabChange) window.LearnLensUI.onTabChange(tabId);
}

function fmtNum(val, decimals = 1) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "N/A";
  return Number(val).toFixed(decimals);
}

function fmtPct(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "N/A";
  return `${Number(val).toFixed(1)}%`;
}

function fmtCompact(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "N/A";
  const n = Number(val);
  if (n >= 1e9) return `${(n / 1e9).toFixed(1)}B`;
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}K`;
  return n.toLocaleString();
}

function getTierClass(tier = "") {
  const t = tier.toLowerCase();
  if (t.includes("access")) return "tier-access";
  if (t.includes("retention")) return "tier-retention";
  if (t.includes("quality")) return "tier-quality";
  return "tier-benchmark";
}

function getRiskClass(level = "") {
  const l = level.toLowerCase();
  if (l === "high") return "risk-high";
  if (l === "medium") return "risk-medium";
  return "risk-low";
}

function showStatusBanner(msg) {
  const el = document.getElementById("statusBanner");
  el.textContent = msg;
  el.classList.remove("hidden");
}

function debounce(fn, delay) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}
