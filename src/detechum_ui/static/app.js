// Detechum local interface. A view over the result of detechum.cli.analyse: every number and reason
// shown here comes from the API unchanged. Text from the API is inserted with textContent only.

import { EXAMPLES } from "./examples.js";
import { FALLBACK_VERDICT, FINDINGS_NOTE, KIND_NAMES, NOTHING_FOUND, SENTENCES_INTRO, VERDICTS } from "./copy.js";

const $ = (sel) => document.querySelector(sel);
const STORAGE_KEY = "detechum-ui-settings";
const TITLES = { check: "Check a text", result: "Result", revision: "Revision", settings: "Settings", about: "About" };

const state = { status: null, calibrations: [], settings: null, payload: null, example: 0 };

// ---------- small helpers ----------

function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}

function svg(paths, extra = {}) {
  const NS = "http://www.w3.org/2000/svg";
  const el = document.createElementNS(NS, "svg");
  for (const [k, v] of Object.entries({ viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
    "stroke-width": "1.8", "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true",
    focusable: "false", ...extra })) el.setAttribute(k, v);
  for (const [tag, attrs] of paths) {
    const p = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) p.setAttribute(k, v);
    el.append(p);
  }
  return el;
}

const ICONS = {
  human: [["circle", { cx: 12, cy: 8, r: 3.5 }], ["path", { d: "M5 20c1.2-3.6 3.8-5.5 7-5.5s5.8 1.9 7 5.5" }]],
  ai: [["rect", { x: 6, y: 6, width: 12, height: 12, rx: 2 }], ["rect", { x: 9.5, y: 9.5, width: 5, height: 5 }],
    ["path", { d: "M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3" }]],
  "cant-tell": [["path", { d: "M12 4v16M8 20h8M5 7h14" }], ["path", { d: "M5 7l-3 6a3 3 0 0 0 6 0z" }],
    ["path", { d: "M19 7l-3 6a3 3 0 0 0 6 0z" }]],
  none: [["circle", { cx: 12, cy: 12, r: 9, "stroke-dasharray": "3 3" }], ["path", { d: "M12 11v5" }],
    ["circle", { cx: 12, cy: 8, r: 0.6, fill: "currentColor" }]],
};

const fmt = (x, digits = 2) => Number(x).toFixed(digits);
const countWords = (text) => (text.trim() ? text.trim().split(/\s+/).length : 0);
const kindLabel = (kind) => (kind ? KIND_NAMES[kind] || kind : "all texts in the file");
const pct = (x) => `${Math.min(100, Math.max(0, x * 100))}%`;

async function api(path, body) {
  const opts = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body) };
  let response;
  try {
    response = await fetch(path, opts);
  } catch {
    throw new Error("The Detechum server is not answering. Check that detechum-ui is still running.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || (Array.isArray(data.detail) ? "The request was not valid."
    : `The server answered with status ${response.status}.`));
  return data;
}

// ---------- settings ----------

function calibrationByPath(path) {
  return state.calibrations.find((c) => c.path === path && !c.error);
}

function defaultSettings() {
  return { calibration: state.status.default_calibration, kind: state.status.default_kind };
}

function loadSettings() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    const cal = saved && calibrationByPath(saved.calibration);
    if (cal && (saved.kind === null || cal.kinds.includes(saved.kind))) return saved;
  } catch { /* fall back to the default */ }
  return defaultSettings();
}

function saveSettings(settings) {
  state.settings = settings;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch { /* storage blocked: the settings still apply until the page is reloaded */ }
  renderComparison();
}

function renderComparison() {
  const cal = calibrationByPath(state.settings.calibration);
  const box = $("#comparison-text");
  if (!cal) { box.textContent = "No calibration file could be read. Open Settings to choose one."; return; }
  box.replaceChildren(
    h("strong", { text: kindLabel(state.settings.kind).replace(/^./, (c) => c.toUpperCase()) }),
    ` from the calibration ${cal.name} `, h("code", { text: cal.path }));
  if (!cal.records_normalizer) {
    box.append(h("span", { class: "hint", text: " This file does not record its text normalizer, so results " +
      "will carry a warning." }));
  }
}

function renderSettings() {
  const select = $("#calibration");
  select.replaceChildren(...state.calibrations.map((c) => h("option", {
    value: c.path, disabled: Boolean(c.error), selected: c.path === state.settings.calibration,
    text: c.error ? `${c.path} (cannot be read)` : `${c.name} (${c.path})`,
  })));
  renderKindOptions(state.settings.kind);
  const st = state.status;
  const model = st.model ? `${st.model.repo} at revision ${st.model.revision.slice(0, 12)}` : "Not loaded yet";
  $("#detector").replaceChildren(...[
    ["Mode", st.demo ? "Demo: stand in scores, no model" : "Detector model"],
    ["Models folder", st.models], ["Device", st.device || "Chosen automatically"],
    ["Model state", st.scorer_state], ["Model", st.demo ? "None in demo mode" : model],
  ].flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })]));
}

function renderKindOptions(selectedKind) {
  const cal = calibrationByPath($("#calibration").value);
  const kinds = cal ? cal.kinds : [];
  $("#kind").replaceChildren(
    ...kinds.map((k) => h("option", { value: k, text: `Only ${kindLabel(k)}`, selected: k === selectedKind })),
    h("option", { value: "", text: "All texts in the file", selected: !selectedKind || !kinds.includes(selectedKind) }));
  const about = $("#calibration-about");
  if (!cal) { about.replaceChildren(); return; }
  const kind = $("#kind").value;
  about.replaceChildren(
    h("p", { text: (kind && cal.kind_descriptions[kind]) || cal.description }),
    h("p", { class: "hint", text: `Scorer ${cal.scorer}. Kinds: ${cal.kinds.length ? cal.kinds.join(", ") : "none"}.` }),
    cal.records_normalizer
      ? h("p", { class: "hint", text: `Records the text normalizer ${cal.normalizer}.` })
      : h("div", { class: "notice notice--warning" }, h("p", { text: "This file does not record the text " +
        "normalizer its scores were taken with. Every result from it will carry the tool's warning." })));
}

// ---------- check form ----------

function updateCount() {
  const n = countWords($("#text").value);
  const min = state.status ? state.status.min_words_for_verdict : 150;
  const word = n === 1 ? "word" : "words";
  $("#count").textContent = n >= min
    ? `${n} ${word}. Counted again after cleanup, so the final number may differ slightly.`
    : `${n} ${word}. A verdict needs at least ${min}; shorter texts get a probability but no verdict.`;
}

function announce(message) {
  $("#file-status").textContent = message;
}

async function submitCheck(event) {
  event.preventDefault();
  const text = $("#text").value;
  const error = $("#form-error");
  error.textContent = "";
  if (!text.trim()) {
    error.textContent = "Paste or open a text first.";
    $("#text").focus();
    return;
  }
  const button = $("#submit");
  const working = $("#working");
  button.disabled = true;
  const explain = $("#explain").checked;
  working.replaceChildren(explain ? "Checking the text. Sentence analysis scores it once per sentence, so this " +
    "can take a minute." : "Checking the text.");
  const timer = h("span", { "aria-hidden": "true", class: "hint" });
  working.append(" ", timer);
  const started = Date.now();
  const tick = setInterval(() => { timer.textContent = `${Math.round((Date.now() - started) / 1000)} s`; }, 1000);
  try {
    const body = { text, calibration: state.settings.calibration, kind: state.settings.kind || null, explain };
    if (state.status.demo) body.demo_score = state.status.demo_presets[$("#demo-score").value];
    state.payload = await api("/api/score", body);
    working.textContent = "";
    if (location.hash === "#/result") route();  // no hashchange event when the hash stays the same
    else location.hash = "#/result";
  } catch (exc) {
    working.textContent = "";
    error.textContent = exc.message;
  } finally {
    clearInterval(tick);
    button.disabled = false;
  }
}

async function openFile(event) {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  $("#form-error").textContent = "";
  if (file.size > 2_000_000) {
    $("#form-error").textContent = `${file.name} is larger than 2 MB. Open a plain text file of one document.`;
    return;
  }
  const text = await file.text();
  if (text.includes("\u0000")) {
    $("#form-error").textContent = `${file.name} does not look like plain text. Save it as a .txt file first.`;
    return;
  }
  $("#text").value = text;
  updateCount();
  announce(`Opened ${file.name}.`);
  $("#text").focus();
}

// ---------- result ----------

function verdictSection(result, meta) {
  const info = VERDICTS[result.verdict] || FALLBACK_VERDICT;
  return h("section", { class: `verdict verdict--${info.key}`, "aria-labelledby": "verdict-name" },
    svg(ICONS[info.key], { class: "verdict__icon" }),
    h("p", { class: "verdict__eyebrow", text: "Verdict" }),
    h("h2", { id: "verdict-name", text: result.verdict }),
    info.summary ? h("p", { class: "verdict__summary", text: info.summary }) : null,
    h("p", { class: "verdict__caveat", text: state.status.copy.caveat }));
}

function scale(low, p, high, tau) {
  const tauLabel = tau == null ? null : h("span", { class: "scale__tau-label", style: null, text: `threshold ${fmt(tau)}` });
  const parts = [
    h("div", { class: "scale__track" }),
    h("div", { class: "scale__band" }),
    h("div", { class: "scale__point" }),
    tau == null ? null : h("div", { class: "scale__tau" }, tauLabel),
    h("div", { class: "scale__ticks" }, h("span", { text: "0" }), h("span", { text: "0.5" }), h("span", { text: "1" })),
  ];
  const el = h("div", { class: "scale", "aria-hidden": "true" }, parts);
  // Positions are set through the CSSOM, which the content security policy allows; style attributes are not.
  el.querySelector(".scale__band").style.cssText = `left:${pct(low)};width:${pct(high - low)}`;
  el.querySelector(".scale__point").style.left = pct(p);
  if (tau != null) el.querySelector(".scale__tau").style.left = pct(tau);
  return el;
}

function paiSection(result) {
  const level = Math.round(state.status.interval_level * 100);
  const card = h("section", { class: "card", "aria-labelledby": "pai-title" },
    h("h2", { id: "pai-title", text: "P(AI generated)" }));
  if (result.p_ai == null) {
    card.append(h("p", { class: "pai__value", text: "Not available" }),
      h("p", { class: "hint", text: "Without a calibration the raw score cannot be turned into a probability." }));
    return card;
  }
  const [low, high] = result.interval;
  const tau = result.tau;
  card.append(
    h("p", { class: "pai__value", text: fmt(result.p_ai) }),
    h("p", { class: "pai__interval", text: `${level}% interval ${fmt(low)} to ${fmt(high)}` }),
    scale(low, result.p_ai, high, tau),
    h("p", { class: "visually-hidden", text: `P(AI) ${fmt(result.p_ai)}. The ${level}% interval runs from ` +
      `${fmt(low)} to ${fmt(high)}.` + (tau != null ? ` The threshold is ${fmt(tau)}.` : "") }),
    h("ul", { class: "legend", "aria-hidden": "true" },
      h("li", {}, h("span", { class: "legend__swatch legend__swatch--point" }), "P(AI)"),
      h("li", {}, h("span", { class: "legend__swatch legend__swatch--band" }), `${level}% interval`),
      tau != null ? h("li", {}, h("span", { class: "legend__swatch legend__swatch--tau" }), "threshold") : null),
    h("p", { class: "hint", text: "A calibrated probability for the whole document: the share of AI texts among " +
      "calibration texts that scored like this one. A label needs the whole interval on one side of the threshold." }));
  return card;
}

function sentencesSection(sentences) {
  const card = h("section", { class: "card", "aria-labelledby": "sentences-title" },
    h("h2", { id: "sentences-title", text: "Sentences that raise the score most" }),
    h("p", { class: "card__intro", text: SENTENCES_INTRO }));
  if (sentences == null) {
    card.append(h("p", { text: "Sentence analysis was turned off for this check." }));
    return card;
  }
  if (sentences.analysed === 0) {
    card.append(h("p", { text: "The text has fewer than two sentences, so sentence effects cannot be measured." }));
    return card;
  }
  if (!sentences.strongest.length) {
    card.append(h("p", { text: `No single sentence changes the raw score by ${sentences.min_contribution} or more. ` +
      "The score rests on the text as a whole." }));
  } else {
    const max = Math.max(...sentences.strongest.map((s) => s.contribution));
    const list = h("ol", { class: "signals" });
    for (const s of sentences.strongest) {
      let without = `Without it: raw score ${fmt(s.score_without)}`;
      if (s.p_ai_without != null) without += `, P(AI) ${fmt(s.p_ai_without)}`;
      const bar = h("div", { class: "signal__bar", "aria-hidden": "true" }, h("span"));
      bar.firstChild.style.width = pct(s.contribution / max);
      list.append(h("li", { class: "signal" },
        h("div", { class: "signal__head" },
          h("span", { class: "signal__index", text: `Sentence ${s.index}` }),
          h("span", { class: "signal__effect", text: `raises the raw score by ${fmt(s.contribution)}` })),
        bar,
        h("p", { class: "signal__quote", text: `“${s.text}”` }),
        h("p", { class: "signal__without", text: without })));
    }
    card.append(list);
  }
  if (sentences.analysed < sentences.count) {
    card.append(h("p", { class: "hint", text: `Only the first ${sentences.analysed} of ${sentences.count} ` +
      "sentences were analysed." }));
  }
  card.append(h("p", { class: "caveat-line", text: state.status.copy.sentence_caveat }));
  return card;
}

function whySection(result, meta) {
  const reasons = result.reasons.filter((r) => !meta.warnings.includes(r));
  return h("section", { class: "card", "aria-labelledby": "why-title" },
    h("h2", { id: "why-title", text: "Why" }),
    meta.warnings.map((w) => h("div", { class: "notice notice--warning" },
      h("p", { class: "notice__title", text: "Calibration warning" }), h("p", { text: w }))),
    reasons.length
      ? h("ul", { class: "plain-list reasons" }, reasons.map((r) => h("li", { text: r })))
      : h("p", { text: "The tool gave no further reasons." }));
}

function findingsSection(result) {
  const card = h("section", { class: "card", "aria-labelledby": "findings-title" },
    h("h2", { id: "findings-title", text: "Found in the input" }));
  if (!result.normalization.length) {
    card.append(h("p", { text: NOTHING_FOUND }));
    return card;
  }
  if (result.evasion_suspected) {
    card.append(h("div", { class: "notice notice--finding" },
      h("p", { class: "notice__title", text: "Finding: characters that change how a detector reads the text" }),
      h("p", { text: FINDINGS_NOTE })));
  }
  card.append(h("ul", { class: "plain-list" }, result.normalization.map((item) => h("li", { text: item }))));
  return card;
}

function detailsSection(result, meta) {
  const cal = result.calibration;
  const conf = result.conformal;
  const rows = [
    ["Words", `${result.n_words}, counted after cleanup`],
    ["Raw score", `${fmt(result.raw_score, 3)} (${meta.demo ? "stand in score, demo mode" : result.scorer})`],
    ["Threshold", result.tau == null ? "None" : fmt(result.tau)],
    ["Model", result.model ? `${result.model.repo} at revision ${result.model.revision.slice(0, 12)}, files ` +
      "verified by SHA 256" : meta.demo ? "None: demo mode uses a stand in score" : "Not recorded"],
  ];
  if (cal) {
    rows.push(
      ["Calibration", `${cal.name}: ${cal.description}`],
      ["Calibration file", meta.calibration_path],
      ["Fitted on", `${cal.n_human} human and ${cal.n_ai} AI texts` + (cal.kind ? ` of the kind ${cal.kind}` : "")],
      ["Text normalizer", cal.normalizer || "Not recorded in the calibration file"]);
  }
  if (conf) {
    const [lo, hi] = conf.band_words;
    rows.push(["Length band", `${hi == null ? `${lo} or more` : `${lo} to ${hi - 1}`} words: ` +
      `${conf.human_at_or_above} of ${conf.n_human} human texts score this high or higher, ` +
      `${conf.ai_at_or_below} of ${conf.n_ai} AI texts score this low or lower`]);
  }
  rows.push(["Sentence analysis", meta.explain ? "On" : "Off"], ["Time taken", `${meta.elapsed_seconds} s`]);
  // A demo file says so in its name and content, so it cannot pass for a real result when shared.
  const exported = meta.demo
    ? { demo: true, notice: "Demo result from a stand in score. It says nothing about the text.", result }
    : result;
  const download = h("button", { type: "button", class: "button button--quiet", onclick: () => {
    const blob = new Blob([JSON.stringify(exported, null, 1)], { type: "application/json" });
    const a = h("a", { href: URL.createObjectURL(blob),
      download: meta.demo ? "detechum-demo-result.json" : "detechum-result.json" });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  } }, "Download the result as JSON");
  return h("details", { class: "card" },
    h("summary", { text: "Details" }),
    h("dl", { class: "facts" }, rows.flatMap(([k, v]) => [h("dt", { text: k }), h("dd", { text: v })])),
    download,
    h("p", { class: "hint", text: meta.demo ? "Marked as a demo in the file name and content."
      : "The same JSON as detechum score --json." }));
}

function renderResult() {
  const { result, meta } = state.payload;
  $("#result").replaceChildren(
    meta.demo ? h("p", { class: "demo-tag", text: "Demo result from a stand in score. It says nothing about this text." }) : null,
    verdictSection(result, meta),
    paiSection(result),
    sentencesSection(result.sentences),
    whySection(result, meta),
    findingsSection(result),
    detailsSection(result, meta));
}

// ---------- routing ----------

function route(focus = true) {
  let name = (location.hash.match(/^#\/(\w+)/) || [])[1] || "check";
  if (!TITLES[name] || (name === "result" && !state.payload)) name = "check";
  for (const key of Object.keys(TITLES)) $(`#view-${key}`).hidden = key !== name;
  const navKey = name === "result" ? "check" : name;
  for (const a of document.querySelectorAll(".nav a")) {
    if (a.dataset.route === navKey) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  document.title = `${TITLES[name]} · Detechum`;
  if (name === "result") renderResult();
  if (name === "settings" && state.status) {
    renderSettings();
    api("/api/status").then((status) => { state.status = status; renderSettings(); }).catch(() => {});
  }
  if (focus) $(`#view-${name} h1`).focus();
}

// ---------- start ----------

async function start() {
  route(false);
  // The skip link moves focus itself: following "#main" would replace the route held in the hash.
  $(".skip-link").addEventListener("click", (event) => { event.preventDefault(); $("#main").focus(); });
  $("#text").addEventListener("input", updateCount);
  $("#file").addEventListener("change", openFile);
  $("#check-form").addEventListener("submit", submitCheck);
  $("#clear").addEventListener("click", () => { $("#text").value = ""; updateCount(); $("#text").focus(); });
  $("#new-text").addEventListener("click", () => {
    state.payload = null; $("#text").value = ""; updateCount(); location.hash = "#/check";
  });
  $("#calibration").addEventListener("change", () => renderKindOptions(state.status.default_kind));
  $("#kind").addEventListener("change", () => renderKindOptions($("#kind").value || null));
  $("#settings-form").addEventListener("submit", (event) => {
    event.preventDefault();
    saveSettings({ calibration: $("#calibration").value, kind: $("#kind").value || null });
    const cal = calibrationByPath(state.settings.calibration);
    $("#settings-saved").textContent = `Saved. New checks compare with ${kindLabel(state.settings.kind)} from ${cal.name}.`;
  });
  $("#settings-reset").addEventListener("click", () => {
    saveSettings(defaultSettings());
    renderSettings();
    $("#settings-saved").textContent = "Back to the default calibration.";
  });
  window.addEventListener("hashchange", () => route(true));

  try {
    [state.status, state.calibrations] = await Promise.all([api("/api/status"), api("/api/calibrations")]);
  } catch (exc) {
    $("#form-error").textContent = exc.message;
    $("#submit").disabled = true;
    return;
  }
  state.settings = loadSettings();
  renderComparison();
  updateCount();
  if (state.status.demo) {
    $("#demo-banner").hidden = false;
    $("#demo-example").addEventListener("click", () => {
      const example = EXAMPLES[state.example++ % EXAMPLES.length];
      $("#text").value = example.text;
      updateCount();
      location.hash = "#/check";
      announce(`Loaded the example: ${example.name}.`);
    });
  }
  route(false);
}

start();
