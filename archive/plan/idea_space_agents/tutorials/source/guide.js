// Interactive guide. TOY holds the numbers written by transit_fee_study.py; period() and mix() repeat its formulas.
const COL = {ink: '#f3f3f1', dim: '#b4b8bf', line: '#3a3d44', blue: '#63bdff', orange: '#ffb14a', green: '#74e6a5', pink: '#ff8fc0', yellow: '#f3e36b'};
const $ = id => document.getElementById(id);
const f3 = v => v == null || !isFinite(v) ? 'undefined' : v.toFixed(3);
const signed = v => v == null || !isFinite(v) ? 'undefined' : (Math.abs(v) < .0005 ? '0.000' : (v > 0 ? '+' : '−') + Math.abs(v).toFixed(3));
const count = v => (Math.round(v * 10) / 10).toString().replace('-', '−');
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));

// ---------- formulas (same as the Python file)
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
const unit = v => { const n = Math.sqrt(dot(v, v)); return v.map(x => x / n); };
const dist = (a, b) => 1 - dot(unit(a), unit(b));
function mix(cross, same, crossD) {
  const D = [0, 1].map(b => cross[b] * crossD[b] + (1 - cross[b]) * same[b]);
  const c = (cross[0] + cross[1]) / 2, dp = cross[1] - cross[0];
  return {D, star: [0, 1].map(b => c * crossD[b] + (1 - c) * same[b]),
    mix: dp * (crossD[0] + crossD[1]) / 2 - dp * (same[0] + same[1]) / 2,
    within: c * (crossD[1] - crossD[0]) + (1 - c) * (same[1] - same[0])};
}
function period(quote, distinct, {misread = 0, abstain = 0, on = 'all', alwaysSame = false} = {}, pairs = 600) {
  const third = pairs / 3, moved = quote * misread, gone = k => on === 'all' || k === 'd' ? quote * abstain : 0;
  const ffd = third * distinct, ffs = third * (1 - distinct);
  let forY = ffd * (1 - moved - gone('d')), agY = third * distinct;
  const forE = forY + ffs * (1 - moved - gone('s')), agE = third + third * moved;
  const U = ffd * gone('d') + ffs * gone('s') + third * gone('o');
  if (alwaysSame) forY = agY = 0;
  const Y = forY + agY, E = forE + agE, rf = forE > 1e-9 ? forY / forE : null;
  return {Y, E, U, R: Y / E, forY, forE, agY, agE, rFor: rf, rAg: agY / agE, star: rf == null ? null : (rf + agY / agE) / 2, low: Y / (E + U), high: (Y + U) / (E + U)};
}

// ---------- drawing helpers
const tx = (x, y, s, o = {}) => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" font-size="${o.size || 15}" fill="${o.fill || COL.ink}" text-anchor="${o.anchor || 'start'}" font-weight="${o.weight || 400}" stroke="#000" stroke-width="4" paint-order="stroke">${esc(s)}</text>`;
const ln = (a, b, c, d, col, w = 1.5, dash = '') => `<line x1="${a.toFixed(1)}" y1="${b.toFixed(1)}" x2="${c.toFixed(1)}" y2="${d.toFixed(1)}" stroke="${col}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`;
function shape(x, y, kind, col, r = 7) {
  if (kind === 'circle') return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}" fill="${col}"/>`;
  if (kind === 'square') return `<rect x="${(x - r).toFixed(1)}" y="${(y - r).toFixed(1)}" width="${2 * r}" height="${2 * r}" fill="${col}"/>`;
  if (kind === 'tri') return `<path d="M${x.toFixed(1)} ${(y - r * 1.2).toFixed(1)}l${1.15 * r} ${2.1 * r}h${-2.3 * r}z" fill="${col}"/>`;
  return `<path d="M${x.toFixed(1)} ${(y - r * 1.3).toFixed(1)}l${1.3 * r} ${1.3 * r}l${-1.3 * r} ${1.3 * r}l${-1.3 * r} ${-1.3 * r}z" fill="#000" stroke="${col}" stroke-width="2"/>`;
}
function spread(items, gap) {               // nudge labels apart, keeping their order
  const s = items.slice().sort((a, b) => a.y - b.y);
  s.forEach((it, i) => { it.ly = i ? Math.max(it.y, s[i - 1].ly + gap) : it.y; });
  const over = s.length ? (s[s.length - 1].ly - s[s.length - 1].y) / 2 : 0;
  s.forEach(it => { it.ly -= over; });
  return items;
}
function slopeChart(series, lo, hi, label) {
  const W = 560, H = 300, xa = 130, xb = 350, Yy = v => 24 + (hi - v) / (hi - lo) * (H - 70);
  let b = '';
  const steps = hi - lo < .5 ? 3 : 4;
  for (let k = 0; k <= steps; k++) { const v = lo + (hi - lo) * k / steps; b += ln(56, Yy(v), xb + 14, Yy(v), COL.line, 1) + tx(48, Yy(v) + 5, v.toFixed(2), {anchor: 'end', fill: COL.dim, size: 14}); }
  b += tx(xa, H - 14, 'early', {anchor: 'middle', fill: COL.dim}) + tx(xb, H - 14, 'late', {anchor: 'middle', fill: COL.dim});
  const ends = [];
  for (const s of series) {
    const [e, l] = s.v;
    if (s.range) [0, 1].forEach(i => { const x = [xa, xb][i]; b += ln(x, Yy(s.range[i][0]), x, Yy(s.range[i][1]), s.col, 9).replace('/>', ' opacity=".35"/>'); });
    if (e == null || l == null) continue;
    b += ln(xa, Yy(e), xb, Yy(l), s.col, 3, s.dash) + shape(xa, Yy(e), s.kind, s.col, 6) + shape(xb, Yy(l), s.kind, s.col, 6);
    ends.push({y: Yy(l), s, l});
  }
  spread(ends, 20).forEach(o => { b += tx(xb + 18, o.ly + 5, `${o.s.name} ${f3(o.l)}`, {fill: o.s.col}); });
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">${b}</svg>`;
}
const windowFor = vals => vals.every(v => v == null || (v >= .3 && v <= .6)) ? [.3, .6] : [0, 1];

// ---------- lab 1: geometry
const NAMES = ['A', 'B', 'C', 'F', 'G', 'K'];
const KIND = {A: ['circle', COL.blue, 'stance for'], B: ['circle', COL.blue, 'stance for'], C: ['circle', COL.blue, 'stance for'], F: ['tri', COL.orange, 'stance against'], G: ['diamond', COL.pink, 'stance unclear'], K: ['square', COL.green, 'different question']};
const HOME = {yaw: .5, pitch: .5};
const geo = {a: 'A', b: 'F', six: false, ...HOME};
function project(v, g = geo) {              // unit vector to screen; depth > 0 is nearer the viewer
  const c = Math.cos(g.yaw), s = Math.sin(g.yaw), x = c * v[0] - s * v[1], y = s * v[0] + c * v[1];
  const cp = Math.cos(g.pitch), sp = Math.sin(g.pitch);
  return {x: 230 - 178 * x, y: 210 - 178 * (cp * v[2] - sp * y), depth: y * cp + v[2] * sp};
}
function drawScene() {
  const V = TOY.geometry.vec3;
  let b = `<circle cx="230" cy="210" r="178" fill="#0a0c0f" stroke="${COL.line}"/>`;
  const ring = fn => { let d = ''; for (let i = 0; i <= 48; i++) { const p = project(fn(i / 48 * 2 * Math.PI)); d += (i ? 'L' : 'M') + p.x.toFixed(1) + ' ' + p.y.toFixed(1); } return `<path d="${d}" fill="none" stroke="#2a2e35" stroke-width="1"/>`; };
  b += ring(t => [Math.cos(t), Math.sin(t), 0]) + ring(t => [Math.cos(t), 0, Math.sin(t)]) + ring(t => [0, Math.cos(t), Math.sin(t)]);
  [['x', [1, 0, 0]], ['y', [0, 1, 0]], ['z', [0, 0, 1]]].forEach(([n, v]) => { const p = project(v), q = project(v.map(k => k * 1.12)); b += ln(230, 210, p.x, p.y, '#5b616b', 1.2, '2 4') + tx(q.x, q.y + 5, n, {fill: COL.dim, anchor: 'middle', size: 14}); });
  const u = unit(V[geo.a]), w = unit(V[geo.b]), th = Math.acos(Math.min(1, Math.max(-1, dot(u, w))));
  if (th > 1e-6) {
    let d = '';
    for (let i = 0; i <= 30; i++) { const s = i / 30, p = project(u.map((k, j) => (Math.sin((1 - s) * th) * k + Math.sin(s * th) * w[j]) / Math.sin(th))); d += (i ? 'L' : 'M') + p.x.toFixed(1) + ' ' + p.y.toFixed(1); }
    b += `<path d="${d}" fill="none" stroke="${COL.yellow}" stroke-width="4"/>`;
  }
  NAMES.map(n => ({n, p: project(unit(V[n]))})).sort((a, c) => a.p.depth - c.p.depth).forEach(({n, p}) => {
    const on = n === geo.a || n === geo.b, [k, col] = KIND[n];
    b += ln(230, 210, p.x, p.y, on ? COL.yellow : '#6a707a', on ? 2.5 : 1.3);
    b += `<g data-pick="${n}" style="cursor:pointer"><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="20" fill="transparent"/>${shape(p.x, p.y, k, col, on ? 9 : 7)}${tx(p.x + 13, p.y - 9, n, {size: 18, weight: 650, fill: on ? COL.yellow : COL.ink})}</g>`;
  });
  return b;
}
const nearest = (p, V) => NAMES.filter(n => n !== p).sort((x, y) => dist(V[p], V[x]) - dist(V[p], V[y]))[0];
function distTable(V, caption) {
  const head = NAMES.map(n => `<th class="n">${n}</th>`).join('');
  const rows = NAMES.map((r, i) => `<tr><th>${r}</th>${NAMES.map((c, j) => j <= i ? '<td class="n dim">·</td>' : `<td class="n${(r === geo.a && c === geo.b) || (r === geo.b && c === geo.a) ? ' sel' : ''}">${f3(dist(V[r], V[c]))}</td>`).join('')}</tr>`).join('');
  return `<p class="cap">${caption}</p><div class="scroll"><table class="dt"><tr><th></th>${head}</tr>${rows}</table></div>`;
}
function renderGeo() {
  const {vec3: V, vec6: S} = TOY.geometry, d = dist(V[geo.a], V[geo.b]), d6 = dist(S[geo.a], S[geo.b]);
  const deg = v => (Math.acos(Math.min(1, Math.max(-1, 1 - v))) * 180 / Math.PI).toFixed(1) + '°';
  $('scene').innerHTML = drawScene();
  $('p1').value = geo.a; $('p2').value = geo.b;
  $('six').setAttribute('aria-pressed', geo.six); $('three').setAttribute('aria-pressed', !geo.six);
  const bar = (name, v, col) => `<div class="hb"><span>${name}</span><i style="width:${(v / 1.5 * 100).toFixed(1)}%;background:${col}"></i><b>${f3(v)}</b></div>`;
  const a = V[geo.a], b = V[geo.b];
  $('georead').innerHTML = geo.six
    ? `<h4>${geo.a} and ${geo.b}, before and after projection</h4>${bar('original, 6-D', d6, COL.blue)}${bar('projected, 3-D', d, COL.orange)}
       <p>Nearest to ${geo.a}: <b>${nearest(geo.a, S)}</b> in the original space, <b>${nearest(geo.a, V)}</b> in the picture.${nearest(geo.a, S) !== nearest(geo.a, V) ? ' <span class="o">▲ The projection changed the neighbour.</span>' : ''}</p>`
    : `<h4>${geo.a} and ${geo.b}</h4><p>dot product ${dot(a, b)}, lengths ${Math.sqrt(dot(a, a)).toFixed(0)} and ${Math.sqrt(dot(b, b)).toFixed(0)}<br>cosine = ${dot(a, b)}/${(Math.sqrt(dot(a, a)) * Math.sqrt(dot(b, b))).toFixed(0)} = ${f3(1 - d)}<br>angle <b>${deg(d)}</b>, cosine distance <b class="y">${f3(d)}</b></p><p class="dim">${geo.a}: ${KIND[geo.a][2]}. ${geo.b}: ${KIND[geo.b][2]}.</p>`;
  $('geotable').innerHTML = geo.six ? distTable(S, 'Original distances, six coordinates') + distTable(V, 'Distances after projection to three') : distTable(V, 'Cosine distance between every pair');
}
function pick(n) { if (n === geo.a || n === geo.b) return; geo.a = geo.b; geo.b = n; renderGeo(); }

// ---------- lab 2: evidence
const ev = {ver: 'A', pass: '1', reader: 'S', reveal: false};
const CASES = {'A': 'as written', 'A-early': 'answer comes first', 'A-missing': 'answer unavailable'};
const armName = (r, p) => r + p, armLabel = (r, p) => r + (p === '0' ? '₀' : '₁');
const NOTE = {S: 'Single agent with private revision. The agent that produced the provisional record reads the packet again and finalizes the record.',
  T: 'Independent verification. A second agent receives the same packet and the list of missing fields, without the provisional record. The lead reader checks its evidence and decides.',
  V: 'Independent replay. Three independent draws read the same packet. The output is the majority vote, or an abstention without a majority.'};
const say = r => r.stance === '+' ? 'for' : r.stance === '-' ? 'against' : 'unresolved';
function packetHTML(kind) {
  const text = TOY.texts['A versions'][ev.ver], p = TOY.packets[ev.ver], extra = p[kind], active = (kind === 'fixed') === (ev.pass === '0');
  const answer = Object.keys(text).map(Number).find(i => TOY.texts.speaker[`${ev.ver}|${i}`] === 'writer');
  const rows = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => {
    const who = TOY.texts.speaker[`${ev.ver}|${i}`], seen = p.first.includes(i) || extra.includes(i);
    if (!text[i]) return `<li class="miss"><b>¶${i}</b> <span>unavailable to every reader</span></li>`;
    if (!seen && !(ev.reveal && i === answer)) return `<li class="off"><b>¶${i}</b> <span>not in this packet</span></li>`;
    const tag = who === 'senator' ? '<em class="o">▲ speaker: senator</em>' : who === 'writer' ? '<em class="a">● speaker: author</em>' : '';
    return `<li class="${who || ''}${seen ? '' : ' peek'}"><b>¶${i}</b> <span>${esc(text[i])} ${tag}${seen ? (extra.includes(i) ? ' <small>added</small>' : '') : ' <small>shown to you, still not in this packet</small>'}</span></li>`;
  }).join('');
  return `<div class="pk${active ? ' act' : ''}"><h4>${kind === 'fixed' ? 'Packet, fixed retrieval' : 'Packet, adaptive retrieval'}${active ? ' <small>in use</small>' : ''}</h4><ul>${rows}</ul></div>`;
}
function renderEv() {
  const arm = armName(ev.reader, ev.pass), key = `${ev.ver}|${arm}`, pro = TOY.trace.provisional, fin = TOY.trace.final[key], pair = TOY.trace.pair[key], votes = TOY.votes[key];
  const target = ev.ver === 'A-missing' ? 'unresolved' : 'same stance, different reasons', ok = pair === target;
  for (const k of Object.keys(CASES)) $('case-' + k).setAttribute('aria-pressed', ev.ver === k);
  ['0', '1'].forEach(k => $('pass-' + k).setAttribute('aria-pressed', ev.pass === k));
  ['S', 'T', 'V'].forEach(k => $('read-' + k).setAttribute('aria-pressed', ev.reader === k));
  $('reveal').setAttribute('aria-pressed', ev.reveal);
  $('reveal').textContent = ev.reveal ? 'Hide the author’s response' : 'Reveal the author’s response';
  $('packs').innerHTML = packetHTML('fixed') + packetHTML('adaptive');
  $('evlog').innerHTML = (ev.pass === '1' ? 'Retrieval log: ' + TOY.packets[ev.ver].log.map(esc).join('; ') + '.' : 'Query: the original question. Added: the neighboring paragraph and the next-best paragraph by reciprocal rank fusion.')
    + (ev.reveal && ev.ver === 'A-missing' ? ' <span class="o">There is no response to reveal in this version.</span>' : '');
  const row = (n, a, b) => `<tr><td>${n}</td><td>${esc(a)}</td><td>${esc(b)}</td><td>${a === b ? 'no' : '<span class="o">▲ yes</span>'}</td></tr>`;
  $('record').innerHTML = `<tr><th>Article A</th><th>Provisional</th><th>Final</th><th>Changed</th></tr>` + row('stance', say(pro), say(fin)) + row('first reason', pro.reason || 'none', fin.reason || 'none') + row('speaker of the stated position', pro.speaker, fin.speaker) + row('author’s adoption span', pro['adoption span'] || 'none', fin['adoption span'] || 'none') + row('status', pro.status, fin.status);
  $('evread').innerHTML = `<h4>${armLabel(ev.reader, ev.pass)}</h4><p>${NOTE[ev.reader]}</p>`
    + (ev.reader === 'V' ? `<p>Votes: ${votes.map(say).join(', ')}.</p>` : '')
    + `<p>Article B: stance <b>for</b>, reason congestion (B¶3).<br>Pair label: <b class="${ok ? 'g' : 'o'}">${pair}</b>. ${ok ? '✓ Correct.' : '✗ Correct label: “' + target + '”.'}</p>`;
  const cell = (r, p) => { const k = `${ev.ver}|${armName(r, p)}`, res = TOY.trace.pair[k], good = res === target; return `<td class="${r === ev.reader && p === ev.pass ? 'sel' : ''}">${good ? '✓' : res === 'unresolved' ? '◇' : '✗'} ${res === 'unresolved' ? 'abstention' : good ? 'correct' : 'misattribution'}</td>`; };
  $('evgrid').innerHTML = `<tr><th></th><th>Fixed retrieval</th><th>Adaptive retrieval</th></tr>` + [['S', 'S, private revision'], ['T', 'T, lead + verifier'], ['V', 'V, majority vote']].map(([r, n]) => `<tr><td>${n}</td>${cell(r, '0')}${cell(r, '1')}</tr>`).join('');
  const lesson = {'A': 'With adaptive retrieval S₁, T₁ and V₁ are all correct. With fixed retrieval none is. The difference is caused by retrieval. Changing the second reader with the passages held fixed has no effect here.',
    'A-early': 'S₁, T₁ and V₁ read the same passages. S₁ is incorrect. T₁ and V₁ are correct. The case supports T₁ > S₁ and does not support T₁ > V₁.',
    'A-missing': 'The author’s response is unavailable, so the stance cannot be determined and abstention is correct. V₀ outputs an incorrect stance by a 2–1 majority.'};
  $('lesson').textContent = lesson[ev.ver];
}

// ---------- lab 3: trends
const MIX = {'plan': [.6, .3, .5, .5, .8, .8], 'within': [.45, .45, .5, .4, .8, .8], 'both': [.6, .3, .5, .4, .8, .8], 'hidden': [.3, .475, .5, .4, .8, .8]};
const MIXID = ['m-c0', 'm-c1', 'm-s0', 'm-s1', 'm-x0', 'm-x1'];
const setMix = k => { MIXID.forEach((id, i) => { $(id).value = MIX[k][i]; }); renderMix(k); };
function renderMix(active) {
  const [c0, c1, s0, s1, x0, x1] = MIXID.map(id => +$(id).value), r = mix([c0, c1], [s0, s1], [x0, x1]);
  MIXID.forEach(id => { $(id + '-o').textContent = (+$(id).value).toFixed(3); });
  Object.keys(MIX).forEach(k => $('mix-' + k).setAttribute('aria-pressed', k === active));
  const lohi = r.D.concat(r.star).every(v => v >= .45 && v <= .75) ? [.45, .75] : [0, 1];
  $('mixchart').innerHTML = slopeChart([{name: 'raw D', v: r.D, col: COL.orange, kind: 'square', dash: ''}, {name: 'fixed-mix D*', v: r.star, col: COL.blue, kind: 'circle', dash: '9 6'}], lohi[0], lohi[1], `Raw distance ${f3(r.D[0])} to ${f3(r.D[1])}, fixed mix ${f3(r.star[0])} to ${f3(r.star[1])}`);
  const comp = (lab, c) => `<div class="comp"><span>${lab}</span><div><i style="width:${(100 * (1 - c)).toFixed(1)}%" class="same">${c < .8 ? 'same issue ' + (1 - c).toFixed(3) : ''}</i><i style="width:${(100 * c).toFixed(1)}%" class="cross">${c > .2 ? 'cross ' + c.toFixed(3) : ''}</i></div></div>`;
  $('mixcomp').innerHTML = comp('early', c0) + comp('late', c1);
  $('mixtab').innerHTML = `<tr><th></th><th class="n">Early</th><th class="n">Late</th><th class="n">Change</th></tr>
    <tr><td>same-issue pairs: p × m</td><td class="n">${f3((1 - c0) * s0)}</td><td class="n">${f3((1 - c1) * s1)}</td><td class="n">${signed((1 - c1) * s1 - (1 - c0) * s0)}</td></tr>
    <tr><td>cross-issue pairs: p × m</td><td class="n">${f3(c0 * x0)}</td><td class="n">${f3(c1 * x1)}</td><td class="n">${signed(c1 * x1 - c0 * x0)}</td></tr>
    <tr><td>sum of p (denominator)</td><td class="n">1.000</td><td class="n">1.000</td><td class="n">0.000</td></tr>
    <tr><td><b>■ raw distance D</b></td><td class="n">${f3(r.D[0])}</td><td class="n">${f3(r.D[1])}</td><td class="n"><b>${signed(r.D[1] - r.D[0])}</b></td></tr>
    <tr><td><b>● fixed-mix distance D*</b></td><td class="n">${f3(r.star[0])}</td><td class="n">${f3(r.star[1])}</td><td class="n"><b>${signed(r.star[1] - r.star[0])}</b></td></tr>`;
  $('mixread').innerHTML = `ΔD = ${signed(r.D[1] - r.D[0])} = composition effect <b>${signed(r.mix)}</b> + rate effect <b>${signed(r.within)}</b>`;
}
const QID = ['q-0', 'q-1', 'q-m', 'q-a', 'q-d0', 'q-d1'];
const QP = {'rise': [.2, .8, .5, 0, .5, .5, 'all', false], 'perfect': [.2, .8, 0, 0, .5, .5, 'all', false], 'converge': [.5, .5, .5, 0, .5, .4, 'all', false],
  'same': [.5, .5, 0, 0, .5, .4, 'all', true], 'abstain': [.2, .8, 0, .5, .5, .5, 'd', false]};
let alwaysSame = false;
const setQ = k => { QID.forEach((id, i) => { $(id).value = QP[k][i]; }); $('q-on').value = QP[k][6]; alwaysSame = QP[k][7]; renderQ(k); };
function renderQ(active, moved) {
  if (+$('q-m').value + +$('q-a').value > 1) $(moved === 'q-a' ? 'q-m' : 'q-a').value = 1 - $(moved === 'q-a' ? 'q-a' : 'q-m').value;
  const [q0, q1, m, a, d0, d1] = QID.map(id => +$(id).value), kw = {misread: m, abstain: a, on: $('q-on').value, alwaysSame};
  QID.forEach(id => { $(id + '-o').textContent = (+$(id).value).toFixed(2); });
  Object.keys(QP).forEach(k => $('q-' + k).setAttribute('aria-pressed', k === active));
  const e = period(q0, d0, kw), l = period(q1, d1, kw), has = e.U + l.U > .01, [lo, hi] = windowFor([e.R, l.R, e.star, l.star, d0, d1, ...(has ? [e.low, e.high, l.low, l.high] : [])]);
  $('qchart').innerHTML = slopeChart([{name: 'true R', v: [d0, d1], col: COL.green, kind: 'circle', dash: ''}, {name: 'pooled R', v: [e.R, l.R], col: COL.orange, kind: 'square', dash: '9 6', range: has ? [[e.low, e.high], [l.low, l.high]] : null},
    {name: 'standard. R*', v: [e.star, l.star], col: COL.blue, kind: 'tri', dash: '2 5'}], lo, hi, `Truth ${f3(d0)} to ${f3(d1)}, raw ${f3(e.R)} to ${f3(l.R)}, standardized ${f3(e.star)} to ${f3(l.star)}`);
  const r = (n, x, y, c = '') => `<tr><td>${n}</td><td class="n">${x}</td><td class="n">${y}</td><td class="n">${c}</td></tr>`;
  $('qtab').innerHTML = `<tr><th>Expected pairs, of 600</th><th class="n">Early</th><th class="n">Late</th><th class="n">Change</th></tr>`
    + r('for–for cell: distinct / eligible', `${count(e.forY)}/${count(e.forE)}`, `${count(l.forY)}/${count(l.forE)}`) + r('against–against cell: distinct / eligible', `${count(e.agY)}/${count(e.agE)}`, `${count(l.agY)}/${count(l.agE)}`)
    + r('<b>numerator</b> (E=1, Y=1)', count(e.Y), count(l.Y), count(l.Y - e.Y)) + r('<b>eligible denominator</b> (E=1)', count(e.E), count(l.E), count(l.E - e.E)) + r('<b>unresolved pairs</b> U', count(e.U), count(l.U), count(l.U - e.U))
    + r('<b>■ pooled</b> R', f3(e.R), f3(l.R), `<b>${signed(l.R - e.R)}</b>`) + r('<b>▲ standardized</b> R*', f3(e.star), f3(l.star), `<b>${e.star == null || l.star == null ? 'undefined' : signed(l.star - e.star)}</b>`) + r('<b>● true</b> R', f3(d0), f3(d1), `<b>${signed(d1 - d0)}</b>`)
    + (has ? r('worst-case bounds, pooled R', `${f3(e.low)} to ${f3(e.high)}`, `${f3(l.low)} to ${f3(l.high)}`, `${signed(l.low - e.high)} to ${signed(l.high - e.low)}`) : '');
  const err = l.R - e.R - (d1 - d0), stayed = Math.abs(l.E - e.E) < .5, n = l.agE - 200 - (e.agE - 200);
  $('qread').innerHTML = `Estimated ΔR = ${signed(l.R - e.R)}, true ΔR = ${signed(d1 - d0)}, absolute trend error = <b class="${Math.abs(err) < .0005 ? 'g' : 'o'}">${f3(Math.abs(err))}</b>.`
    + (alwaysSame ? ' This reader always outputs “same reason”. Its error is 0 when the true change is 0, and it cannot detect any change.' : '')
    + (stayed && Math.abs(n) >= 1 && !has ? ` The eligible denominator is ${count(l.E)} in both periods, but in the late period it contains ${count(Math.abs(n))} ${n > 0 ? 'more' : 'fewer'} misclassified opposite-stance pairs.` : '')
    + (has ? ` Worst-case bounds for ΔR, given the unresolved pairs: ${signed(l.low - e.high)} to ${signed(l.high - e.low)}.` : '')
    + (e.star == null || l.star == null ? ' One cell has no eligible pairs, so R* is undefined.' : '');
}

// ---------- wiring
function start() {
  const opts = NAMES.map(n => `<option value="${n}">${n}, ${KIND[n][2]}</option>`).join('');
  $('p1').innerHTML = opts; $('p2').innerHTML = opts;
  $('p1').addEventListener('change', e => { if (e.target.value === geo.b) geo.b = geo.a; geo.a = e.target.value; renderGeo(); });
  $('p2').addEventListener('change', e => { if (e.target.value === geo.a) geo.a = geo.b; geo.b = e.target.value; renderGeo(); });
  $('three').addEventListener('click', () => { geo.six = false; renderGeo(); });
  $('six').addEventListener('click', () => { geo.six = true; renderGeo(); });
  $('flip').addEventListener('click', () => { Object.assign(geo, {a: 'A', b: 'B', six: true}, HOME); renderGeo(); });
  $('georeset').addEventListener('click', () => { Object.assign(geo, {a: 'A', b: 'F', six: false}, HOME); renderGeo(); });
  const turn = (dy, dp) => { geo.yaw += dy; geo.pitch = Math.max(-1.5, Math.min(1.5, geo.pitch + dp)); $('scene').innerHTML = drawScene(); };
  $('left').addEventListener('click', () => turn(-.25, 0)); $('right').addEventListener('click', () => turn(.25, 0));
  $('up').addEventListener('click', () => turn(0, .2)); $('down').addEventListener('click', () => turn(0, -.2));
  const sc = $('scene');
  let drag = null;
  sc.addEventListener('pointerdown', e => { drag = {x: e.clientX, y: e.clientY, far: 0, n: e.target.closest && e.target.closest('[data-pick]')}; if (sc.setPointerCapture) sc.setPointerCapture(e.pointerId); });
  sc.addEventListener('pointermove', e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.far += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; if (drag.far > 4) turn(dx * .008, dy * .008); });
  sc.addEventListener('pointerup', () => { if (drag && drag.far <= 4 && drag.n) pick(drag.n.getAttribute('data-pick')); drag = null; });
  sc.addEventListener('pointercancel', () => { drag = null; });
  sc.addEventListener('keydown', e => { const k = {ArrowLeft: [-.15, 0], ArrowRight: [.15, 0], ArrowUp: [0, .15], ArrowDown: [0, -.15]}[e.key]; if (k) { e.preventDefault(); turn(...k); } else if ('abcfgk'.includes(e.key.toLowerCase()) && e.key.length === 1) pick(e.key.toUpperCase()); });

  Object.keys(CASES).forEach(k => $('case-' + k).addEventListener('click', () => { ev.ver = k; renderEv(); }));
  ['0', '1'].forEach(k => $('pass-' + k).addEventListener('click', () => { ev.pass = k; renderEv(); }));
  ['S', 'T', 'V'].forEach(k => $('read-' + k).addEventListener('click', () => { ev.reader = k; renderEv(); }));
  $('reveal').addEventListener('click', () => { ev.reveal = !ev.reveal; renderEv(); });
  $('evreset').addEventListener('click', () => { Object.assign(ev, {ver: 'A', pass: '1', reader: 'S', reveal: false}); renderEv(); });

  MIXID.forEach(id => $(id).addEventListener('input', () => renderMix()));
  Object.keys(MIX).forEach(k => $('mix-' + k).addEventListener('click', () => setMix(k)));
  $('mixreset').addEventListener('click', () => setMix('plan'));
  QID.forEach(id => $(id).addEventListener('input', () => { alwaysSame = false; renderQ(null, id); }));
  $('q-on').addEventListener('change', () => { alwaysSame = false; renderQ(); });
  Object.keys(QP).forEach(k => $('q-' + k).addEventListener('click', () => setQ(k)));
  $('qreset').addEventListener('click', () => setQ('rise'));
  renderGeo(); renderEv(); setMix('plan'); setQ('rise');
}
start();
