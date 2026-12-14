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
    focusable: "false", ...extra })) if (v != null) el.setAttribute(k, v);
  for (const [tag, attrs] of paths) {
    const p = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) p.setAttribute(k, v);
    el.append(p);
  }
  return el;
}

// Verdict icons as 12 by 12 pixel grids, drawn in the current text colour.
const ICONS = {
  human: ["....####....", "...######...", "...######...", "...######...", "....####....", "............",
    "..########..", ".##########.", ".##########.", ".##########.", ".##########.", "............"],
  "cant-tell": [".....##.....", "############", ".#........#.", ".#........#.", "###......###", "###......###",
    ".....##.....", ".....##.....", ".....##.....", ".....##.....", "...######...", "............"],
  ai: ["...#.##.#...", "..########..", "###......###", "..#.####.#..", "###.#..#.###", "..#.#..#.#..",
    "###.####.###", "..#......#..", "..########..", "...#.##.#...", "............", "............"],
  none: ["...##..##...", ".#........#.", ".....##.....", "#..........#", "#....##....#", ".....##.....",
    "#....##....#", "#....##....#", ".....##.....", ".#........#.", "...##..##...", "............"],
};

function pixelIcon(grid, cls) {
  const rects = [];
  grid.forEach((row, y) => {
    for (let x = 0; x < row.length;) {
      if (row[x] !== "#") { x++; continue; }
      let run = 1;
      while (row[x + run] === "#") run++;
      rects.push(["rect", { x, y, width: run, height: 1 }]);
      x += run;
    }
  });
  return svg(rects, { viewBox: `0 0 ${grid[0].length} ${grid.length}`, class: cls, fill: "currentColor",
    stroke: null, "shape-rendering": "crispEdges" });
}

// Each card with a data-file name becomes a window: a title bar with the file name and, unless the
// window is fixed, a button that folds it to its title. The result window is fixed, so it cannot be hidden.
function windowize(root = document) {
  for (const card of root.querySelectorAll(".card[data-file]")) {
    if (card.querySelector(":scope > .win-bar")) continue;
    const name = card.dataset.file;
    const bar = h("div", { class: "win-bar" }, h("span", { class: "win-bar__name", "aria-hidden": "true", text: name }));
    if (!card.hasAttribute("data-fixed")) {
      const fold = h("button", { type: "button", class: "win-fold", "aria-expanded": "true", "aria-label": `Fold ${name}` });
      fold.addEventListener("click", () => {
        const folded = card.classList.toggle("is-folded");
        fold.setAttribute("aria-expanded", String(!folded));
        fold.setAttribute("aria-label", `${folded ? "Open" : "Fold"} ${name}`);
      });
      bar.append(fold);
    }
    card.prepend(bar);
    // When the window's own heading says the same as its title bar, the bar shows it once and the
    // heading stays for screen readers.
    const head = card.querySelector(":scope > h2");
    if (head && head.textContent.trim() === name) head.classList.add("visually-hidden");
  }
}

const fmt = (x, digits = 2) => Number(x).toFixed(digits);
const countWords = (text) => (text.trim() ? text.trim().split(/\s+/).length : 0);
const kindLabel = (kind) => (kind ? KIND_NAMES[kind] || kind : "all texts in the file");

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
    ["Model state", st.demo ? "Not used in demo mode" : st.scorer_state], ["Model", st.demo ? "None in demo mode" : model],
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

// The dial: a 240 degree arc from 0 at the lower left to 1 at the lower right. P(AI) is the dot, its
// interval the coloured arc and the threshold the tick across the track.
const GAUGE = { cx: 100, cy: 100, r: 80, start: 150, sweep: 240 };
const clamp01 = (x) => Math.min(1, Math.max(0, x));

function gaugeXY(t, r = GAUGE.r) {
  const a = ((GAUGE.start + GAUGE.sweep * clamp01(t)) * Math.PI) / 180;
  return [GAUGE.cx + r * Math.cos(a), GAUGE.cy + r * Math.sin(a)];
}

function arcPath(t0, t1) {
  const [x0, y0] = gaugeXY(t0);
  const [x1, y1] = gaugeXY(Math.max(t1, t0 + 0.002));
  const large = (t1 - t0) * GAUGE.sweep > 180 ? 1 : 0;
  return `M${x0.toFixed(2)} ${y0.toFixed(2)} A${GAUGE.r} ${GAUGE.r} 0 ${large} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}

function gauge(result) {
  const marks = [["path", { class: "gauge__track", d: arcPath(0, 1) }],
    ["text", { class: "gauge__end", x: 12, y: 152, "text-anchor": "middle" }],
    ["text", { class: "gauge__end", x: 188, y: 152, "text-anchor": "middle" }]];
  if (result.p_ai != null) {
    const [low, high] = result.interval;
    // A degenerate interval (for example 1.00 to 1.00) still gets a short visible arc around the marker.
    const mid = (low + high) / 2;
    const half = Math.max((high - low) / 2, 0.02);
    const b0 = clamp01(mid - half), b1 = clamp01(mid + half);
    marks.push(["path", { class: "gauge__band", d: arcPath(Math.min(b0, 1 - 2 * half), Math.max(b1, 2 * half)) }]);
    if (result.tau != null) {
      const [x0, y0] = gaugeXY(result.tau, GAUGE.r - 15);
      const [x1, y1] = gaugeXY(result.tau, GAUGE.r + 15);
      marks.push(["line", { class: "gauge__tau", x1: x0.toFixed(2), y1: y0.toFixed(2), x2: x1.toFixed(2), y2: y1.toFixed(2) }]);
      const [lx, ly] = gaugeXY(result.tau, GAUGE.r + 26);
      const anchor = Math.abs(lx - GAUGE.cx) < 12 ? "middle" : lx < GAUGE.cx ? "end" : "start";
      marks.push(["text", { class: "gauge__tau-label", x: lx.toFixed(2), y: (ly + 4).toFixed(2), "text-anchor": anchor }]);
    }
    const [px, py] = gaugeXY(result.p_ai);
    marks.push(["circle", { class: "gauge__point", cx: px.toFixed(2), cy: py.toFixed(2), r: 8 }]);
  }
  const el = svg(marks, { viewBox: "0 0 200 160", class: "gauge__svg", fill: null, stroke: null });
  const ends = el.querySelectorAll(".gauge__end");
  ends[0].textContent = "0";
  ends[1].textContent = "1";
  const tauLabel = el.querySelector(".gauge__tau-label");
  if (tauLabel) tauLabel.textContent = fmt(result.tau);
  return h("div", { class: "gauge", "aria-hidden": "true" }, el,
    h("div", { class: "gauge__center" }, result.p_ai == null
      ? h("span", { class: "gauge__value gauge__value--idle", text: "Not available" })
      : [h("span", { class: "gauge__value", text: fmt(result.p_ai) }),
        h("span", { class: "gauge__interval" },
          h("span", { text: `${Math.round(state.status.interval_level * 100)}% interval` }),
          h("span", { text: `${fmt(result.interval[0])} to ${fmt(result.interval[1])}` }))]));
}

function scoreCard(result) {
  const info = VERDICTS[result.verdict] || FALLBACK_VERDICT;
  const level = Math.round(state.status.interval_level * 100);
  const pai = h("div", { class: "pai", role: "group", "aria-labelledby": "pai-title" },
    h("h3", { id: "pai-title", class: "card__title", text: "P(AI generated)" }), gauge(result));
  if (result.p_ai == null) {
    pai.append(h("p", { class: "hint", text: "Without a calibration the raw score cannot be turned into a probability." }));
  } else {
    const [low, high] = result.interval;
    const tau = result.tau;
    pai.append(
      h("p", { class: "visually-hidden", text: `P(AI) ${fmt(result.p_ai)}. The ${level}% interval runs from ` +
        `${fmt(low)} to ${fmt(high)}.` + (tau != null ? ` The threshold is ${fmt(tau)}.` : "") }),
      h("ul", { class: "legend", "aria-hidden": "true" },
        h("li", {}, h("span", { class: "legend__swatch legend__swatch--point" }), `P(AI) ${fmt(result.p_ai)}`),
        h("li", {}, h("span", { class: "legend__swatch legend__swatch--band" }), `${level}% interval`),
        tau != null ? h("li", {}, h("span", { class: "legend__swatch legend__swatch--tau" }), `threshold ${fmt(tau)}`) : null),
      h("p", { class: "hint", text: "A calibrated probability for the whole document: the share of AI texts among " +
        "calibration texts that scored like this one. A label needs the whole interval on one side of the threshold." }));
  }
  return h("section", { class: `card score score--${info.key}`, "data-file": "Result", "data-fixed": true,
    "data-active": true, "aria-labelledby": "verdict-name" },
    h("div", { class: "score__head" },
      pixelIcon(ICONS[info.key], "score__icon"),
      h("div", {},
        h("h2", { id: "verdict-name", class: "score__verdict", text: result.verdict }),
        info.summary ? h("p", { class: "score__summary", text: info.summary }) : null,
        h("p", { class: "score__caveat", text: state.status.copy.caveat }))),
    pai);
}

function sentencesSection(sentences) {
  const card = h("section", { class: "card", "data-file": "Sentences that raise the score most", "aria-labelledby": "sentences-title" },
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
      // Twenty blocks, filled in proportion to the strongest sentence.
      const filled = Math.max(1, Math.round((s.contribution / max) * 20));
      const bar = h("div", { class: "blocks", "aria-hidden": "true" },
        Array.from({ length: 20 }, (_, i) => h("span", { class: i < filled ? "on" : null })));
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
  return h("section", { class: "card", "data-file": "Why", "aria-labelledby": "why-title" },
    h("h2", { id: "why-title", text: "Why" }),
    meta.warnings.map((w) => h("div", { class: "notice notice--warning" },
      h("p", { class: "notice__title", text: "Calibration warning" }), h("p", { text: w }))),
    reasons.length
      ? h("ul", { class: "plain-list reasons" }, reasons.map((r) => h("li", { text: r })))
      : h("p", { text: "The tool gave no further reasons." }));
}

function findingsSection(result) {
  const card = h("section", { class: "card", "data-file": "Found in the input", "aria-labelledby": "findings-title" },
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
  // replaceChildren prints null as text, so the demo tag is added only when there is one.
  const demoTag = meta.demo
    ? [h("p", { class: "demo-tag", text: "Demo result from a stand in score. It says nothing about this text." })] : [];
  $("#result").replaceChildren(
    ...demoTag,
    h("div", { class: "layout layout--result" },
      h("div", { class: "side" }, scoreCard(result)),
      h("div", { class: "main-col" },
        whySection(result, meta),
        sentencesSection(result.sentences),
        findingsSection(result),
        detailsSection(result, meta))));
  windowize($("#result"));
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
  windowize();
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
