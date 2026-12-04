document.addEventListener("DOMContentLoaded", () => {
  // Initialize Mermaid with custom editorial palette
  if (window.mermaid) {
    mermaid.initialize({
      startOnLoad: true,
      theme: "base",
      themeVariables: {
        fontFamily: "IBM Plex Sans, sans-serif",
        fontSize: "13px",
        primaryColor: "#FFFFFF",
        primaryTextColor: "#14171A",
        primaryBorderColor: "#D4D4CE",
        lineColor: "#5A626A",
        secondaryColor: "#EEF5F1",
        tertiaryColor: "#F8F8F6",
      },
    });
  }

  // Application State
  const state = {
    scenarios: [],
    selectedScenarioId: null,
    enablePiiMasking: true,
    strictGrounding: true,
    activeTab: "triage",
    lastResult: null,
  };

  // DOM References
  const scenarioListEl = document.getElementById("scenarioList");
  const rawTextInputEl = document.getElementById("rawTextInput");
  const channelBadgeEl = document.getElementById("channelBadge");
  const togglePiiBtn = document.getElementById("togglePii");
  const toggleGroundingBtn = document.getElementById("toggleGrounding");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const analyzeBtnLabel = document.getElementById("analyzeBtnLabel");
  const analyzeSpinner = document.getElementById("analyzeSpinner");
  const quickStartBtn = document.getElementById("quickStartBtn");
  const errorBannerEl = document.getElementById("errorBanner");

  // Formatters
  const eurFormatter = new Intl.NumberFormat("de-DE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 2,
  });

  const eurWholeFormatter = new Intl.NumberFormat("de-DE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  });

  const intFormatter = new Intl.NumberFormat("de-DE");

  // ---------------------------------------------------------------------------
  // 1. Load Scenarios & Knowledge Base
  // ---------------------------------------------------------------------------
  async function loadScenarios() {
    try {
      const res = await fetch("/api/scenarios");
      if (!res.ok) throw new Error("Szenarien konnten nicht geladen werden.");
      const data = await res.json();

      state.scenarios = [
        ...data.scenarios,
        {
          id: "custom_input",
          title: "04 · Eigener Freitext / Testfall",
          segment: "Individuelle Prüfung",
          channel: "Freitext",
          highlight: "Beliebige Schadenmeldung testen",
          raw_text: "",
        },
      ];

      const avbDisplay = document.getElementById("avbKnowledgeDisplay");
      if (avbDisplay && data.avb_knowledge_base) {
        avbDisplay.textContent = data.avb_knowledge_base;
      }

      renderScenarioList();
      if (state.scenarios.length > 0) {
        selectScenario(state.scenarios[0].id);
      }
    } catch (err) {
      scenarioListEl.innerHTML = `<div class="text-xs text-[#991B1B]">${err.message}</div>`;
    }
  }

  function renderScenarioList() {
    scenarioListEl.innerHTML = "";
    state.scenarios.forEach((sc, idx) => {
      const isSelected = sc.id === state.selectedScenarioId;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = [
        "w-full text-left p-3 rounded-sm border transition-all cursor-pointer",
        isSelected
          ? "border-[#E4E4E0] border-l-4 border-l-[#0B5D3B] bg-[#F8F8F6]"
          : "border-[#E4E4E0] bg-white hover:bg-[#F8F8F6]",
      ].join(" ");

      const cleanTitle = sc.title.replace(/^\d+\.\s*/, "");
      const numPrefix = String(idx + 1).padStart(2, "0");

      btn.innerHTML = `
        <div class="flex items-center justify-between text-[11px] text-[#5A626A]">
          <span class="font-mono-tabular">${numPrefix} · ${sc.segment}</span>
        </div>
        <div class="mt-0.5 text-xs sm:text-[13px] font-semibold text-[#14171A]">${cleanTitle}</div>
        <div class="mt-0.5 text-[11px] text-[#5A626A]">${sc.highlight}</div>
      `;

      btn.addEventListener("click", () => selectScenario(sc.id));
      scenarioListEl.appendChild(btn);
    });
  }

  function selectScenario(id) {
    state.selectedScenarioId = id;
    const sc = state.scenarios.find((s) => s.id === id);
    if (!sc) return;

    channelBadgeEl.textContent = sc.channel;
    if (sc.id !== "custom_input") {
      rawTextInputEl.value = sc.raw_text;
    } else if (!rawTextInputEl.value.trim()) {
      rawTextInputEl.value = "";
      rawTextInputEl.focus();
    }
    renderScenarioList();
  }

  // ---------------------------------------------------------------------------
  // 2. Toggle Switches
  // ---------------------------------------------------------------------------
  function updateSwitchUI(btn, enabled) {
    btn.setAttribute("aria-checked", String(enabled));
    const knob = btn.querySelector("span");
    if (enabled) {
      btn.classList.remove("bg-[#D4D4CE]");
      btn.classList.add("bg-[#0B5D3B]");
      knob.classList.remove("translate-x-0");
      knob.classList.add("translate-x-4");
    } else {
      btn.classList.remove("bg-[#0B5D3B]");
      btn.classList.add("bg-[#D4D4CE]");
      knob.classList.remove("translate-x-4");
      knob.classList.add("translate-x-0");
    }
  }

  togglePiiBtn.addEventListener("click", () => {
    state.enablePiiMasking = !state.enablePiiMasking;
    updateSwitchUI(togglePiiBtn, state.enablePiiMasking);
  });

  toggleGroundingBtn.addEventListener("click", () => {
    state.strictGrounding = !state.strictGrounding;
    updateSwitchUI(toggleGroundingBtn, state.strictGrounding);
  });

  // ---------------------------------------------------------------------------
  // 3. Tab Navigation
  // ---------------------------------------------------------------------------
  function switchTab(tabName) {
    state.activeTab = tabName;

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      const isTarget = btn.dataset.tab === tabName;
      if (isTarget) {
        btn.classList.add("border-[#0B5D3B]", "text-[#14171A]", "font-semibold");
        btn.classList.remove("border-transparent", "text-[#5A626A]", "font-medium");
      } else {
        btn.classList.remove("border-[#0B5D3B]", "text-[#14171A]", "font-semibold");
        btn.classList.add("border-transparent", "text-[#5A626A]", "font-medium");
      }
    });

    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.add("hidden");
    });
    const activePanel = document.getElementById(`panel-${tabName}`);
    if (activePanel) {
      activePanel.classList.remove("hidden");
    }
  }

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // ---------------------------------------------------------------------------
  // 4. Analyze Claim API Call & Rendering
  // ---------------------------------------------------------------------------
  async function analyzeClaim() {
    const rawText = rawTextInputEl.value.trim();
    errorBannerEl.classList.add("hidden");

    if (rawText.length < 15) {
      errorBannerEl.textContent = "Bitte geben Sie eine aussagekräftige Schadenmeldung (mind. 15 Zeichen) ein.";
      errorBannerEl.classList.remove("hidden");
      return;
    }

    // Loading state
    analyzeBtn.disabled = true;
    analyzeBtnLabel.textContent = "Analyse läuft...";
    analyzeSpinner.classList.remove("hidden");

    try {
      const response = await fetch("/api/analyze-claim", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: state.selectedScenarioId,
          raw_text: rawText,
          enable_pii_masking: state.enablePiiMasking,
          strict_grounding: state.strictGrounding,
        }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || "Die Analyse konnte nicht abgeschlossen werden.");
      }

      const data = await response.json();
      state.lastResult = data;

      renderTriageResult(data);
      renderGovernanceResult(data);
      switchTab("triage");
    } catch (err) {
      errorBannerEl.textContent = err.message;
      errorBannerEl.classList.remove("hidden");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtnLabel.textContent = "Fall analysieren & bewerten";
      analyzeSpinner.classList.add("hidden");
    }
  }

  function renderTriageResult(data) {
    document.getElementById("triageEmptyState").classList.add("hidden");
    document.getElementById("triageResultState").classList.remove("hidden");

    const ext = data.extraction;
    const banner = document.getElementById("decisionBanner");
    const eyebrow = document.getElementById("decisionEyebrow");
    const hitlBadge = document.getElementById("hitlBadge");

    // Reset accent styles
    banner.className = "border-l-4 p-4 sm:p-5 bg-[#F8F8F6]";
    if (data.routing_badge_color === "green") {
      banner.classList.add("border-[#0B5D3B]");
      eyebrow.className = "text-[11px] font-semibold uppercase tracking-wider text-[#0B5D3B]";
      hitlBadge.className = "text-[11px] font-medium px-2.5 py-0.5 rounded-sm border border-[#B7D7C8] bg-[#EEF5F1] text-[#0B5D3B]";
      hitlBadge.textContent = "Dunkelverarbeitung freigegeben";
    } else if (data.routing_badge_color === "red") {
      banner.classList.add("border-[#991B1B]");
      eyebrow.className = "text-[11px] font-semibold uppercase tracking-wider text-[#991B1B]";
      hitlBadge.className = "text-[11px] font-medium px-2.5 py-0.5 rounded-sm border border-[#FECACA] bg-[#FEF2F2] text-[#991B1B]";
      hitlBadge.textContent = "Human-in-the-Loop · Priorität";
    } else {
      banner.classList.add("border-[#9A6B26]");
      eyebrow.className = "text-[11px] font-semibold uppercase tracking-wider text-[#9A6B26]";
      hitlBadge.className = "text-[11px] font-medium px-2.5 py-0.5 rounded-sm border border-[#E5D3B3] bg-[#FAF8F4] text-[#9A6B26]";
      hitlBadge.textContent = "Fachprüfung erforderlich";
    }

    document.getElementById("decisionTitle").textContent = data.routing_decision;
    document.getElementById("decisionReason").textContent = data.routing_reason;

    // Structured Dossier
    document.getElementById("fieldSparte").textContent = ext.sparte;
    document.getElementById("fieldPolice").textContent = ext.policen_nummer;

    document.getElementById("fieldAmount").textContent =
      ext.geschaetzte_schadenhoehe_eur > 0
        ? eurFormatter.format(ext.geschaetzte_schadenhoehe_eur)
        : "Nicht beziffert";
    document.getElementById("fieldDateLoc").textContent = ext.schaden_datum_ort;

    const injuryStatusEl = document.getElementById("fieldInjuryStatus");
    if (ext.personenschaden_indikator) {
      injuryStatusEl.textContent = "Indikator erkannt";
      injuryStatusEl.className = "mt-1 text-sm font-semibold text-[#991B1B]";
    } else {
      injuryStatusEl.textContent = "Unauffällig";
      injuryStatusEl.className = "mt-1 text-sm font-medium text-[#0B5D3B]";
    }
    document.getElementById("fieldInjuryDetail").textContent = ext.personenschaden_details;

    document.getElementById("fieldCause").textContent = ext.schaden_ursache;

    const partiesEl = document.getElementById("fieldParties");
    partiesEl.innerHTML = "";
    (ext.beteiligte.length ? ext.beteiligte : ["Keine weiteren Beteiligten"]).forEach((p) => {
      const li = document.createElement("li");
      li.textContent = `· ${p}`;
      partiesEl.appendChild(li);
    });

    // AVB Grounding
    document.getElementById("coverageTag").textContent = ext.deckungs_einschaetzung;
    document.getElementById("avbParagraph").textContent = ext.avb_referenz_paragraph;
    document.getElementById("avbQuote").textContent = `„${ext.avb_zitat_beleg}“`;
    document.getElementById("coverageRationale").textContent = ext.fachliche_begruendung;

    // Plausibility Notes
    const plausList = document.getElementById("plausibilityList");
    plausList.innerHTML = "";
    const notes =
      ext.plausibilitaets_hinweise && ext.plausibilitaets_hinweise.length > 0
        ? ext.plausibilitaets_hinweise
        : ["Keine formalen Widersprüche in der Schadenmeldung festgestellt."];

    notes.forEach((note) => {
      const li = document.createElement("li");
      li.className = "flex items-start gap-2";
      li.innerHTML = `<span class="text-[#0B5D3B] font-bold">—</span><span>${note}</span>`;
      plausList.appendChild(li);
    });
  }

  function renderGovernanceResult(data) {
    const tel = data.telemetry;

    // Privacy summary
    const piiBadge = document.getElementById("piiStatusBadge");
    const piiSummary = document.getElementById("piiSummaryText");
    const previewWrapper = document.getElementById("maskedPreviewWrapper");
    const previewBox = document.getElementById("maskedTextPreview");

    if (state.enablePiiMasking) {
      piiBadge.textContent = `${tel.pii_masked_count} Merkmale geschützt`;
      piiBadge.className = "text-[11px] font-medium text-[#0B5D3B]";
      piiSummary.textContent =
        tel.pii_masked_count > 0
          ? `Vor der Übergabe an das Sprachmodell wurden ${tel.pii_masked_count} personenbezogene Merkmale (z. B. Namen, Kennzeichen, IBAN) pseudonymisiert.`
          : "Filter aktiv – im vorliegenden Text wurden keine direkten Personenkennungen erkannt.";
      previewWrapper.classList.remove("hidden");
      previewBox.textContent = tel.masked_text_preview;
    } else {
      piiBadge.textContent = "Deaktiviert";
      piiBadge.className = "text-[11px] font-medium text-[#9A6B26]";
      piiSummary.textContent =
        "PII-Filter deaktiviert: Im Produktivbetrieb erfordert dieses Setup einen Auftragsverarbeitungsvertrag (AVV) mit Zero-Data-Retention.";
      previewWrapper.classList.add("hidden");
    }

    // EU AI Act & Governance Notes
    document.getElementById("aiActLevelText").textContent = tel.eu_ai_act_risk_level;

    const govList = document.getElementById("governanceNotesList");
    govList.innerHTML = "";

    // Strip internal rule codes like "REGEL-01 (AKB § 15): " for clean executive presentation
    const cleanRules = (data.applied_business_rules || []).map((r) =>
      r.replace(/^REGEL-\d+\s*\([^)]+\):\s*/, "")
    );
    const combinedNotes = [...cleanRules, ...(tel.governance_notes || [])];

    combinedNotes.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = `• ${item}`;
      govList.appendChild(li);
    });

    // Optional collapsed telemetry for IT architects
    const telDetails = document.getElementById("telemetryDetails");
    const telContent = document.getElementById("telemetryContent");
    telDetails.classList.remove("hidden");
    telContent.innerHTML = `
      <div><span class="text-[#14171A] font-medium">Verarbeitungszeit:</span> <span class="font-mono-tabular">${tel.latency_ms} ms</span></div>
      <div><span class="text-[#14171A] font-medium">Schema-Validierung:</span> Strukturierter JSON-Contract erfüllt</div>
      <div><span class="text-[#14171A] font-medium">Routing-Modus:</span> ${
        tel.human_in_the_loop_required ? "Human-in-the-Loop erzwungen" : "Straight-Through Processing"
      }</div>
    `;
  }

  analyzeBtn.addEventListener("click", analyzeClaim);
  if (quickStartBtn) {
    quickStartBtn.addEventListener("click", analyzeClaim);
  }

  // ---------------------------------------------------------------------------
  // 5. Interactive Business Case & ROI Simulator
  // ---------------------------------------------------------------------------
  const sliderVolume = document.getElementById("sliderVolume");
  const sliderMinutes = document.getElementById("sliderMinutes");
  const sliderAutoRate = document.getElementById("sliderAutoRate");
  const sliderHourlyRate = document.getElementById("sliderHourlyRate");

  function recalculateROI() {
    const volume = Number(sliderVolume.value);
    const minutes = Number(sliderMinutes.value);
    const autoRatePct = Number(sliderAutoRate.value);
    const hourlyRate = Number(sliderHourlyRate.value);

    // Update slider readouts
    document.getElementById("valVolume").textContent = intFormatter.format(volume);
    document.getElementById("valMinutes").textContent = `${minutes} Min.`;
    document.getElementById("valAutoRate").textContent = `${autoRatePct} %`;
    document.getElementById("valHourlyRate").textContent = `${hourlyRate} €`;

    const autoRate = autoRatePct / 100;
    const autoCases = Math.round(volume * autoRate);
    const manualCases = volume - autoCases;

    // Assumptions:
    // - Straight-through cases save 85% of manual handling time (15% remains for audit/exception handling)
    // - Remaining manual cases still benefit from pre-structured intake (15% time reduction)
    const hoursSavedAuto = autoCases * (minutes / 60) * 0.85;
    const hoursSavedAssisted = manualCases * (minutes / 60) * 0.15;
    const totalHoursSaved = hoursSavedAuto + hoursSavedAssisted;

    const grossSavingsEur = totalHoursSaved * hourlyRate;

    // Platform, API & maintenance run-rate (~0.08 EUR/case + 36.000 EUR/year platform ops)
    const annualRunCostEur = volume * 0.08 + 36000;
    const netSavingsEur = Math.max(0, grossSavingsEur - annualRunCostEur);

    // 1 FTE = 1.650 productive working hours/year
    const fteSaved = totalHoursSaved / 1650;

    // Initial implementation & integration investment assumption: 180.000 EUR
    const initialCapex = 180000;
    const paybackMonths =
      netSavingsEur > 0 ? Math.max(1, Math.round((initialCapex / netSavingsEur) * 12)) : 0;

    // Update KPI Cards
    document.getElementById("kpiNetSavings").textContent = eurWholeFormatter.format(netSavingsEur);
    document.getElementById("kpiFte").textContent = fteSaved.toFixed(1).replace(".", ",");
    document.getElementById("kpiAutoCases").textContent = intFormatter.format(autoCases);
    document.getElementById("kpiPayback").textContent =
      paybackMonths > 0 ? `${paybackMonths} Mon.` : "> 36 Mon.";

    // Update Capacity Bar
    document.getElementById("capacityBarFill").style.width = `${autoRatePct}%`;
    document.getElementById(
      "capacityBarLabel"
    ).textContent = `${autoRatePct} % Dunkelverarbeitung · ${100 - autoRatePct} % Spezialisten-Fokus`;

    // Dynamic "Architectural Challenge" Advisory Note
    const challengeEl = document.getElementById("challengeCommentary");
    if (volume < 40000) {
      challengeEl.textContent =
        "Bei einem Fallvolumen unter 40.000 Meldungen pro Jahr amortisiert sich eine tief integrierte Multi-Agenten-Architektur nur langsam. Empfehlung: Start mit einem schlanken MVP (strukturierte E-Mail-/Sprach-Vorbereitung für Sachbearbeiter) ohne teure Echtzeit-Kernbank-/Kernsystem-Schreibschnittstelle.";
    } else if (autoRatePct >= 55) {
      challengeEl.textContent =
        "Eine Dunkelverarbeitungsquote von über 55 % erhöht das Risiko von Falschauszahlungen (Claims Leakage) bei verdeckten Deckungsausschlüssen. Empfehlung: Gestufter Rollout über einen 8-wöchigen Shadow-Mode und konsequente Begrenzung der Freigabe auf standardisierte Kleinschäden (< 2.500 €).";
    } else {
      challengeEl.textContent =
        "In diesem Zielkorridor liegt der größte wirtschaftliche Hebel nicht allein in der Kostenreduktion, sondern in der Kapazitätsverschiebung: Routineschäden laufen im Fast-Track durch, während erfahrene Regulierer mehr Zeit für komplexe Personenschäden und Großschäden gewinnen – dort entscheidet sich die Schadenquote.";
    }
  }

  [sliderVolume, sliderMinutes, sliderAutoRate, sliderHourlyRate].forEach((slider) => {
    slider.addEventListener("input", recalculateROI);
  });

  // Boot
  loadScenarios();
  recalculateROI();
});
