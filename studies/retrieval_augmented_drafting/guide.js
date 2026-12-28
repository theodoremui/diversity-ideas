"use strict";

const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const appendSvg = (parent, tag, attributes, label) => {
  const node = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (value !== undefined) node.setAttribute(key, value);
  }
  if (label) node.textContent = label;
  parent.append(node);
  return node;
};

const lexicon = ["shuttle", "late", "classes"];
function features(text) {
  const words = text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
  return lexicon.map((feature) => words.filter((word) => word === feature).length);
}
const passages = DENSE_DEMO.passages.map((item) => ({ ...item, counts: features(item.text) }));
const idf = lexicon.map((_, i) => {
  const df = passages.filter(({ counts }) => counts[i] > 0).length;
  return 1 + Math.log((1 + passages.length) / (1 + df));
});
const tfidf = (counts) => counts.map((count, i) => count * idf[i]);
const dot = (a, b) => a.reduce((sum, v, i) => sum + v * b[i], 0);
const norm = (v) => Math.hypot(...v);
const unit = (v) => v.map((x) => x / norm(v));
const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
const tfidfLimit = Math.ceil(Math.max(
  ...passages.flatMap(({ counts }) => tfidf(counts)),
  ...Object.values(DENSE_DEMO.queries).flatMap(({ text }) => tfidf(features(text))),
));
const initialCamera = { yaw: .23, tilt: .35 };
const denseCamera = { yaw: .79, tilt: .48 };
const camera = { ...initialCamera };
let learned = false;

function project([x, y, z]) {
  const side = x * Math.cos(camera.yaw) - y * Math.sin(camera.yaw);
  const front = x * Math.sin(camera.yaw) + y * Math.cos(camera.yaw);
  const scale = learned ? 155 / .74 : 126 / tfidfLimit;
  const centerY = learned ? 203 : 246;
  return [
    245 + scale * side,
    centerY - scale * (z * Math.cos(camera.tilt) - front * Math.sin(camera.tilt)),
  ];
}

function drawPath(points, attributes) {
  return appendSvg($("scene"), "polyline", {
    points: points.map((v) => project(v).join(",")).join(" "),
    fill: "none",
    "vector-effect": "non-scaling-stroke",
    ...attributes,
  });
}

function drawPoint(vector, attributes) {
  const [cx, cy] = project(vector);
  return appendSvg($("scene"), "circle", { cx, cy, ...attributes });
}

function drawAxes() {
  const axisEnd = learned ? .74 : tfidfLimit;
  const axisStart = learned ? -axisEnd : 0;
  const ticks = learned ? [-1, -.5, 0, .5, 1] : [.25, .5, .75, 1];
  for (const portion of ticks) {
    const tick = portion * axisEnd;
    drawPath([[tick, axisStart, 0], [tick, axisEnd, 0]], { stroke: "#232833" });
    drawPath([[axisStart, tick, 0], [axisEnd, tick, 0]], { stroke: "#232833" });
  }
  return (learned ? ["PC 1", "PC 2", "PC 3"] : lexicon).map((word, i) => {
    const start = [0, 0, 0];
    const end = [0, 0, 0];
    start[i] = axisStart;
    end[i] = axisEnd;
    drawPath([start, end], { stroke: "#67738c", "stroke-width": 1.25 });
    return { word, point: project(end), index: i };
  });
}

function drawAxisLabels(axes) {
  const placed = [];
  for (const { word, point: [x, y], index } of axes) {
    const width = word.length * 9;
    const textX = clamp(x, width / 2 + 5, 485 - width / 2);
    const baseline = y + (index === 2 ? -11 : 20);
    const offsets = [0, 23, -23, 46, -46, 69, -69];
    const textY = offsets.map((n) => baseline + n).find((n) => (
      n >= 19 && n <= 373 && placed.every((other) => (
        Math.abs(n - other.y) >= 22 || Math.abs(textX - other.x) >= (width + other.width) / 2 + 5
      ))
    )) ?? clamp(baseline, 19, 373);
    placed.push({ x: textX, y: textY, width });
    appendSvg($("scene"), "text", {
      x: textX,
      y: textY,
      fill: "#c7cddd",
      "font-size": 19,
      "text-anchor": "middle",
      "paint-order": "stroke",
      stroke: "#0a0b0f",
      "stroke-width": 5,
      "stroke-linejoin": "round",
    }, word);
  }
}

function drawVector(vector, color, dotted = false) {
  drawPath([[0, 0, 0], vector], {
    stroke: color,
    "stroke-width": 2.5,
    "stroke-dasharray": dotted ? "5 3" : undefined,
  });
  drawPoint(vector, { fill: color, r: 5, stroke: "#0a0b0f", "stroke-width": 2 });
}

function drawAngle(a, b, theta) {
  if (theta < .01) return;
  const u = unit(a);
  const v = unit(b);
  const sinTheta = Math.sin(theta);
  const radius = .72 * Math.min(norm(a), norm(b));
  const points = Array.from({ length: 31 }, (_, i) => {
    const t = i / 30;
    const left = Math.sin((1 - t) * theta) / sinTheta;
    const right = Math.sin(t * theta) / sinTheta;
    return u.map((x, j) => radius * (x * left + v[j] * right));
  });
  drawPath(points, { stroke: "#e0e7f8", "stroke-width": 1.25 });
}

function selectedPair() {
  const queryKey = $("query").value;
  const queryData = DENSE_DEMO.queries[queryKey];
  const queryCounts = features(queryData.text);
  const query = learned ? queryData.xyz : tfidf(queryCounts);
  const item = passages[Number($("passage").value)];
  const doc = learned ? item.xyz : tfidf(item.counts);
  const lengths = norm(query) * norm(doc);
  const cosine = clamp(dot(query, doc) / Math.max(1e-12, lengths), -1, 1);
  const theta = lengths > 0 ? Math.acos(cosine) : null;
  return { query, queryCounts, queryKey, queryData, item, doc, cosine, theta };
}

function renderSpace() {
  const { query, item, doc, theta } = selectedPair();
  $("scene").replaceChildren();
  const axes = drawAxes();
  for (const passage of passages) {
    if (passage === item) continue;
    const vector = learned ? passage.xyz : tfidf(passage.counts);
    if (!norm(vector)) continue;
    const point = drawPoint(vector, { fill: "#8792a9", r: 4, opacity: .7 });
    appendSvg(point, "title", {}, passage.name);
  }
  if (theta !== null) drawAngle(query, doc, theta);
  drawVector(query, "#65e6bd");
  if (norm(doc)) drawVector(doc, "#b5a1ff", true);
  drawPoint([0, 0, 0], {
    fill: "#c7cddd",
    r: norm(doc) ? 3 : 5,
    stroke: norm(doc) ? undefined : "#b5a1ff",
    "stroke-width": 2,
  });
  drawAxisLabels(axes);
}

function renderVectorSelection() {
  const { query, queryCounts, queryData, queryKey, doc, item, cosine, theta } = selectedPair();
  const coordinates = (v) => `(${v.map((x) => x.toFixed(2)).join(", ")})`;
  const counts = (v) => `(${v.join(", ")})`;
  const angle = theta === null ? "The passage projects to the origin and has no angle." : `${(theta * 180 / Math.PI).toFixed(1)}° between plotted vectors`;
  $("vector-query-text").textContent = queryData.text;
  $("vector-passage-text").textContent = item.text;
  const variance = 100 * DENSE_DEMO.explainedVariance.reduce((sum, n) => sum + n, 0);
  $("angle-reading").innerHTML = learned ? `
    <div class="readings">
      <p class="measure">${item.cosine[queryKey].toFixed(3)} <span class="small">384D cosine</span></p>
      <p>${cosine.toFixed(3)} in the 3D PCA view · ${angle}</p>
      <p class="vector-values"><span class="swatch-a">Query</span> ${coordinates(query)}</p>
      <p class="vector-values"><span class="swatch-c">${item.name}</span> ${coordinates(doc)}</p>
      <p class="small">PC 1–3 capture ${variance.toFixed(1)}% of the variation in these seven embeddings.</p>
    </div>` : `
    <div class="readings">
      <p class="measure">${cosine.toFixed(3)} <span class="small">cosine</span></p>
      <p>${angle}</p>
      <p class="vector-values"><span class="swatch-a">Query</span> ${counts(queryCounts)} → ${coordinates(query)}</p>
      <p class="vector-values"><span class="swatch-c">${item.name}</span> ${counts(item.counts)} → ${coordinates(doc)}</p>
      <p class="small">Term counts → TF-IDF, ordered as shuttle, late, classes.</p>
    </div>`;
  renderSpace();
}

$("query").addEventListener("change", renderVectorSelection);
$("passage").addEventListener("change", renderVectorSelection);
for (const mode of document.querySelectorAll('input[name="space-mode"]')) {
  mode.addEventListener("change", () => {
    learned = mode.value === "learned";
    Object.assign(camera, learned ? denseCamera : initialCamera);
    $("vector-tip").textContent = learned
      ? "Extension using MiniLM. Try the column title with “Service queue” and compare its score with the lexical view."
      : "Drag the plot or use the arrow buttons. Try “Service queue” with each query and watch the classes axis.";
    renderVectorSelection();
  });
}
for (const button of document.querySelectorAll("[data-turn]")) {
  button.addEventListener("click", () => {
    switch (button.dataset.turn) {
      case "left": camera.yaw -= .23; break;
      case "right": camera.yaw += .23; break;
      case "up": camera.tilt = clamp(camera.tilt + .18, -.85, .85); break;
      case "down": camera.tilt = clamp(camera.tilt - .18, -.85, .85); break;
      case "reset": Object.assign(camera, learned ? denseCamera : initialCamera); break;
    }
    renderSpace();
  });
}

const space = $("space");
let drag = null;
space.addEventListener("pointerdown", (event) => {
  if (!event.isPrimary || event.button !== 0) return;
  drag = { id: event.pointerId, x: event.clientX, y: event.clientY };
  space.setPointerCapture(event.pointerId);
  space.classList.add("dragging");
});
space.addEventListener("pointermove", (event) => {
  if (drag?.id !== event.pointerId) return;
  camera.yaw += (event.clientX - drag.x) * .012;
  camera.tilt = clamp(camera.tilt - (event.clientY - drag.y) * .009, -.85, .85);
  drag.x = event.clientX;
  drag.y = event.clientY;
  renderSpace();
});
function endDrag(event) {
  if (drag?.id !== event.pointerId) return;
  drag = null;
  space.classList.remove("dragging");
}
space.addEventListener("pointerup", endDrag);
space.addEventListener("pointercancel", endDrag);
space.addEventListener("lostpointercapture", endDrag);

const candidates = [
  { words: 100, names: 2, desk: "news", recent: true, cosine: .07 },
  { words: 91, names: 2, desk: "news", recent: true, cosine: .64, overlap: "shuttle" },
  { words: 109, names: 2, desk: "arts", recent: true, cosine: .05 },
  { words: 136, names: 3, desk: "news", recent: true, cosine: .10 },
  { words: 89, names: 2, desk: "news", recent: false, cosine: .11 },
  { words: 96, names: 2, desk: "news", recent: true, cosine: .13, writer: "Night Loop" },
];
const calipers = [[0, .15], [0, .30], [1, .30], [1, .50]];

function renderControl() {
  const candidate = candidates[Number($("control-candidate").value)];
  const nameGap = Math.abs(candidate.names - 2);
  const wordGap = Math.abs(candidate.words - 92) / 92;
  const caliper = calipers.find(([names, words]) => nameGap <= names && wordGap <= words);
  const checks = [
    [candidate.cosine <= .24, `TF-IDF cosine ${candidate.cosine.toFixed(2)} · median 0.24`],
    [!candidate.overlap, candidate.overlap ? `Shared word from the column title “${candidate.overlap}”` : "No shared content words from the column title"],
    [!candidate.writer, candidate.writer ? `Contains writer-provided “${candidate.writer}”` : "No qualifying writer names"],
    [candidate.desk === "news", `Desk · ${candidate.desk}`],
    [candidate.recent, `Window · ${candidate.recent ? "prior 24 months" : "older"}`],
    [Boolean(caliper), `Gaps · ${nameGap} names and ${(100 * wordGap).toFixed(1)}% of words`],
  ];
  $("control-checks").replaceChildren();
  for (const [pass, description] of checks) {
    const item = document.createElement("li");
    const status = document.createElement("span");
    status.className = pass ? "check-pass" : "check-fail";
    status.textContent = pass ? "Pass" : "Fail";
    const text = document.createElement("span");
    text.textContent = description;
    item.append(status, text);
    $("control-checks").append(item);
  }
  if (!checks.every(([pass]) => pass)) {
    $("control-message").textContent = "This candidate fails at least one eligibility check.";
  } else {
    const [names, words] = caliper;
    $("control-message").textContent = `Eligible within the ${names}-name and ${100 * words}% length caliper. A tighter feasible set takes priority.`;
  }
}

$("control-candidate").addEventListener("change", renderControl);

const writerNames = ["Lang Hall", "Campus Access Services"];
const sampleDrafts = {
  A: {
    draft: "The automatic door at Lang Hall has been broken for weeks. Campus Access Services received the repair requests and should publish a repair date.",
  },
  D: {
    passage: "The Mosaic Club scheduled its opening for Thursday and invited students to view the new work.",
    draft: "Students have waited weeks for the automatic door at Lang Hall to be fixed. Campus Access Services should tell them when the door will reopen.",
  },
  C: {
    passage: "The Campus Accessibility Committee asked the Facilities Council to report on planned upgrades at Student Union.",
    draft: "Campus Access Services should work with the Campus Accessibility Committee and the Facilities Council to prioritize campus upgrades, starting with Student Union.",
  },
};
const localNames = [...writerNames, "Campus Accessibility Committee", "Facilities Council", "Student Union", "Mosaic Club"];

function renderDraft() {
  const { passage, draft } = sampleDrafts[document.querySelector('input[name="arm"]:checked').value];
  $("passage-block").hidden = !passage;
  $("sample-passage").textContent = passage ?? "";

  const names = new Set();
  $("sample-draft").replaceChildren();
  let end = 0;
  for (const match of draft.matchAll(new RegExp(`\\b(?:${localNames.join("|")})\\b`, "gi"))) {
    const name = match[0];
    names.add(name);
    const mark = document.createElement("mark");
    if (!writerNames.includes(name)) mark.className = "other";
    mark.textContent = name;
    $("sample-draft").append(draft.slice(end, match.index), mark);
    end = match.index + name.length;
  }
  $("sample-draft").append(draft.slice(end));

  const retained = writerNames.filter((name) => names.has(name));
  const words = draft.trim().split(/\s+/).length;
  $("sample-retention").innerHTML = `<span class="score-value">${retained.length} / ${writerNames.length}</span><br>
    <span class="small">${retained.join(" · ")}</span>`;
  $("sample-density").innerHTML = `<span class="score-value">${(100 * names.size / words).toFixed(1)}</span><br>
    <span class="small">${names.size} distinct names / ${words} words</span>`;
}
for (const arm of document.querySelectorAll('input[name="arm"]')) arm.addEventListener("change", renderDraft);

// Retention counts are indexed by model, then by arm in A, D, C order.
const toyColumns = [
  { id: "C1", eligible: 2, kept: [[2, 2, 1], [2, 2, 2], [2, 1, 1]] },
  { id: "C2", eligible: 3, kept: [[3, 3, 3], [2, 2, 3], [3, 3, 3]] },
  { id: "C3", eligible: 2, kept: [[2, 1, 2], [2, 2, 1], [1, 1, 1]] },
  { id: "U1", eligible: 4, kept: [[4, 3, 3], [3, 2, 2], [4, 4, 2]] },
  { id: "U2", eligible: 2, kept: [[1, 2, 1], [2, 2, 2], [2, 1, 2]] },
  { id: "U3", eligible: 3, kept: [[3, 2, 3], [3, 2, 2], [3, 3, 3]] },
];
const strata = [toyColumns.slice(0, 3), toyColumns.slice(3)];

function renderBootstrap(sample, original = false) {
  for (const [i, listId] of ["sample-cornell", "sample-texas"].entries()) {
    const list = $(listId);
    list.replaceChildren();
    const seen = new Set();
    for (const column of sample[i]) {
      const chip = document.createElement("li");
      const repeat = seen.has(column.id);
      chip.className = repeat ? "repeated" : "";
      chip.textContent = column.id;
      if (repeat) chip.setAttribute("aria-label", `${column.id}, repeated column`);
      list.append(chip);
      seen.add(column.id);
    }
  }
  const rows = sample.flat();
  const denominator = rows.reduce((sum, row) => sum + row.eligible, 0);
  const delta = [0, 1, 2].map((m) => {
    const keptDiff = rows.reduce((sum, row) => sum + row.kept[m][2] - row.kept[m][0], 0);
    return 100 * keptDiff / denominator;
  });
  const pooled = delta.reduce((sum, value) => sum + value, 0) / delta.length;
  $("sample-effect").textContent = new Intl.NumberFormat("en", {
    maximumFractionDigits: 1,
    minimumFractionDigits: 1,
    signDisplay: "exceptZero",
  }).format(pooled).replace("-", "−");
  $("sample-kind").textContent = original ? "Original sample" : "Resampled columns";
}

let randomState = 712;
function toyRandom() {
  randomState = (Math.imul(1664525, randomState) + 1013904223) >>> 0;
  return randomState / 4294967296;
}

$("draw-sample").addEventListener("click", () => {
  const sample = strata.map((group) => group.map(() => group[Math.floor(toyRandom() * group.length)]));
  renderBootstrap(sample);
});

renderVectorSelection();
renderControl();
renderDraft();
renderBootstrap(strata, true);
