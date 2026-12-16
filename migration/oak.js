// The oak in full bloom and its storm sky, as drawn on the Mother tree tab since 9 December 2026 (PR 42 and 43),
// lifted out of viewer_template.html unchanged so the platform page can draw it for either framework and at any size.
// The crown is a bed of leaf clumps. Each bough (an RHDR subpillar, or an SDG) owns a patch sized by its share across
// all countries, so the all-country tree is in full bloom; in a narrower view a bough keeps the part of its patch that
// its share of the view earns against the all-country share. The sky is built the same way: one bank of cloud puffs, a
// patch a storm.
//
//   const oak = makeOak(svgElement, { mini: false });
//   const L = oak.layout(groups, keys, T);   groups: [{k, name, sub, col}]  keys: [{k, g, name}]  T: {key: weight}
//   oak.draw(L, n, { part, partName, sel, dim, onPick });
//   oak.sky([{k, name, n}], { sel, onPick });
const OAK_NS = "http://www.w3.org/2000/svg";
const OAK_C = { x: 700, y: 405, rx: 610, ry: 380, s: 17 }, OAK_CX = 700, SKY_T = -292, SKY_B = 338;
function oakRnd(seed) { let sd = seed; return () => ((sd = (sd * 16807) % 2147483647) - 1) / 2147483646; }
function oakBez(P4, t) {
  const s = 1 - t, k = [s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t];
  const d = [-3 * s * s, 3 * s * s - 6 * s * t, 6 * s * t - 3 * t * t, 3 * t * t];
  const pt = [0, 1].map(j => P4.reduce((a, p, i) => a + k[i] * p[j], 0));
  const tg = [0, 1].map(j => P4.reduce((a, p, i) => a + d[i] * p[j], 0));
  const L = Math.hypot(tg[0], tg[1]) || 1;
  return { x: pt[0], y: pt[1], nx: -tg[1] / L, ny: tg[0] / L };
}
// an oak leaf, lobed, from its stalk at the origin along +x, 2·rx long
function oakLeaf(rx) {
  const n = 30, A = [], B = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, w = rx * 0.6 * Math.sin(Math.PI * Math.pow(t, 0.85)) * (1 + 0.16 * Math.cos(t * Math.PI * 6)), x = 2 * rx * t;
    A.push(`${x.toFixed(1)},${(-w).toFixed(1)}`); B.push(`${x.toFixed(1)},${w.toFixed(1)}`);
  }
  return `M${A.join("L")}L${B.reverse().join("L")}Z`;
}
const OAK_LEAF1 = oakLeaf(1);
// the leaf clumps of the crown: a jittered field inside the crown outline, grouped into puffs and lit from the upper left
const OAKP = (() => {
  const OC = OAK_C, s = OC.s, pts = [], puffs = [], rnd = oakRnd(7);
  for (let j = 0, y = OC.y - OC.ry * 1.15; y < OC.y + OC.ry * 1.15; y += 62, j++)
    for (let x = OC.x - OC.rx * 1.15 + (j % 2 ? 36 : 0); x < OC.x + OC.rx * 1.15; x += 72) puffs.push([x + (rnd() - 0.5) * 40, y + (rnd() - 0.5) * 34]);
  for (let j = 0, y = OC.y - OC.ry * 1.15; y < OC.y + OC.ry * 1.15; y += s * 0.866, j++)
    for (let x = OC.x - OC.rx * 1.15 + (j % 2 ? s / 2 : 0); x < OC.x + OC.rx * 1.15; x += s) {
      const px = x + (rnd() - 0.5) * s * 0.55, py = y + (rnd() - 0.5) * s * 0.55, r = s * (0.62 + 0.26 * rnd()), j2 = rnd(), rot = rnd(), nz = rnd();
      const dx = (px - OC.x) / OC.rx, dy = (py - OC.y) / OC.ry, a = Math.atan2(dy, dx);
      const rim = 1 + 0.055 * Math.sin(a * 5 + 0.6) + 0.04 * Math.sin(a * 11 + 2) + 0.02 * Math.sin(a * 23);
      // the crown opens over the trunk, so the fork and the limbs show, and hangs lower at the sides
      const t = Math.min(1, Math.max(0, (Math.abs(px - OC.x) - 70) / 330)), yb = 588 + 150 * t * t * (3 - 2 * t) + 14 * Math.sin(px / 37);
      if (dx * dx + dy * dy > rim * rim || py > yb) continue;
      let qi = 0, bd = 1e9; puffs.forEach((q, i) => { const d = (q[0] - px) ** 2 + (q[1] - py) ** 2; if (d < bd) { bd = d; qi = i; } });
      const l = ((puffs[qi][0] - px) * 0.45 + (puffs[qi][1] - py) * 0.9) / 40 + 0.45 * (OC.y - py) / OC.ry + 0.2 * (OC.x - px) / OC.rx;
      pts.push({ x: px, y: py, r, rot, nz, q: qi, qx: puffs[qi][0], qy: puffs[qi][1], t: Math.max(0, Math.min(4, Math.round(1.9 + 1.4 * l + (j2 - 0.5) * 1.4))) });
    }
  return pts;
})();
// the cloud puffs of the sky: a jittered field over the open sky above the crown
const SKYP = (() => {
  const OC = OAK_C, s = 26, pts = [], puffs = [], rnd = oakRnd(31);
  const low = x => { const u = (x - OC.x) / (OC.rx + 18), gap = 30 + 9 * Math.sin(x * 0.021) + 7 * Math.sin(x * 0.047 + 1.3);
    return Math.min(SKY_B, Math.abs(u) < 1 ? OC.y - (OC.ry + 18) * Math.sqrt(1 - u * u) - gap : SKY_B); };
  for (let y = SKY_T; y < SKY_B; y += 74) for (let x = -40; x < 1460; x += 96) puffs.push([x + (rnd() - 0.5) * 52, y + (rnd() - 0.5) * 40]);
  for (let j = 0, y = SKY_T; y < SKY_B; y += s * 0.84, j++)
    for (let x = -30 + (j % 2 ? s / 2 : 0); x < 1450; x += s) {
      const px = x + (rnd() - 0.5) * s * 0.5, py = y + (rnd() - 0.5) * s * 0.5, j2 = rnd();
      if (py > low(px)) continue;
      let qi = 0, bd = 1e9; puffs.forEach((q, i) => { const d = (q[0] - px) ** 2 + (q[1] - py) ** 2 * 1.6; if (d < bd) { bd = d; qi = i; } });
      pts.push({ x: px, y: py, r: s * (0.78 + 0.3 * j2), j: j2, q: qi, qx: puffs[qi][0], qy: puffs[qi][1] });
    }
  return pts;
})();
// patches: a power diagram over the clumps, its weights tuned until each patch holds its share of them, each anchor
// moved towards the middle of its patch; the last passes roughen the edges puff by puff
function oakLayout(groups, keys, T) {
  const OC = OAK_C, tot = keys.reduce((a, k) => a + (T[k.k] || 0), 0) || 1, P = OAKP, n = keys.length, G = groups.length;
  const A = keys.map(k => {
    const pi = groups.findIndex(g => g.k === k.g), sib = keys.filter(x => x.g === k.g && !x.std), j = sib.indexOf(k), m = sib.length;
    if (k.std) { const u = G > 1 ? (pi - (G - 1) / 2) / ((G - 1) / 2) : 0; return { x: OC.x + u * 310, y: Math.abs(u) < 0.01 ? 500 : 600, w: 0 }; }   // standard branches stay low, by the fork
    const c = 180 - (pi + 0.5) * 180 / G, ang = (c + (m > 1 ? 44 * 3 / G * (0.5 - j / (m - 1)) : 0)) * Math.PI / 180, rho = j % 2 ? 0.42 : 0.74;
    return { x: OC.x + OC.rx * rho * Math.cos(ang), y: OC.y - OC.ry * rho * Math.sin(ang), w: 0 };
  });
  const tg = keys.map(k => P.length * (T[k.k] || 0) / tot), own = new Int16Array(P.length), eta = OC.s * OC.s * 0.9;
  for (let it = 0; it < 140; it++) {
    const cnt = new Array(n).fill(0), sx = new Array(n).fill(0), sy = new Array(n).fill(0);
    P.forEach((p, i) => { let b = -1, bd = 1e18;
      for (let k = 0; k < n; k++) { if (!tg[k]) continue;
        const d = (p.x - A[k].x) ** 2 + (p.y - A[k].y) ** 2 - A[k].w + (it >= 100 ? (((p.q * 0.6180339 + k * 0.381966) % 1) - 0.5) * 11000 : 0);
        if (d < bd) { bd = d; b = k; } }
      own[i] = b; if (b >= 0) { cnt[b]++; sx[b] += p.x; sy[b] += p.y; } });
    for (let k = 0; k < n; k++) { A[k].w += eta * (tg[k] - cnt[k]) / Math.sqrt(it / 12 + 1);
      if (it < 100 && it % 6 === 5 && cnt[k] && !keys[k].std) { A[k].x += 0.6 * (sx[k] / cnt[k] - A[k].x); A[k].y += 0.6 * (sy[k] / cnt[k] - A[k].y); } }
  }
  // the seam: clumps that touch another bough's patch stay in shade (both sides between groups, one side within one)
  const edge = new Uint8Array(P.length), lim = (OC.s * 1.3) ** 2, lim2 = (OC.s * 1.12) ** 2;
  for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
    if (own[i] === own[j] || own[i] < 0 || own[j] < 0) continue;
    const dy = P[i].y - P[j].y; if (dy > 23 || dy < -23) continue;
    const d2 = (P[i].x - P[j].x) ** 2 + dy * dy; if (d2 > lim) continue;
    if (keys[own[i]].g !== keys[own[j]].g) { if (d2 <= lim2) edge[i] = edge[j] = 2; } else edge[own[i] > own[j] ? i : j] |= 1;
  }
  const cells = {};
  keys.forEach((k, i) => {
    const ps = []; P.forEach((p, j) => { if (own[j] === i) ps.push({ ...p, e: edge[j] }); }); if (!ps.length) return;
    const cx = ps.reduce((a, p) => a + p.x, 0) / ps.length, cy = ps.reduce((a, p) => a + p.y, 0) / ps.length;
    // leaves come puff by puff from the middle of the patch, so a thin bough is a lumpy clump, not a disc
    ps.forEach(p => { p.d = Math.hypot(p.qx - cx, (p.qy - cy) * 1.15) + 0.3 * Math.hypot(p.x - cx, p.y - cy); }); ps.sort((a, b) => a.d - b.d);
    cells[k.k] = { ...k, pts: ps, cx, cy, R: Math.max(...ps.map(p => Math.hypot(p.x - cx, p.y - cy))) || 1, T: T[k.k] || 0 };
  });
  return { cells, tot, groups };
}
// patches over the sky field, one a storm, each holding its share of the puffs; the heaviest sit high and in the middle
function skyLayout(W) {
  const P = SKYP, n = W.length, ord = W.map((w, i) => [w, i]).sort((a, b) => b[0] - a[0]).map(x => x[1]);
  const A = W.map(() => ({ x: OAK_CX, y: (SKY_T + SKY_B) / 2, w: 0 }));
  ord.forEach((k, rank) => { const side = rank % 2 ? 1 : -1, step = Math.ceil(rank / 2);
    A[k].x = OAK_CX + side * step * 1340 / Math.max(2, n); A[k].y = SKY_T + 90 + rank * (SKY_B - SKY_T - 150) / Math.max(1, n - 1); });
  const tg = W.map(w => P.length * w / W.reduce((a, v) => a + v, 0)), own = new Int16Array(P.length), eta = 26 * 26 * 0.9;
  for (let it = 0; it < 120; it++) {
    const cnt = new Array(n).fill(0), sx = new Array(n).fill(0), sy = new Array(n).fill(0);
    P.forEach((p, i) => { let b = -1, bd = 1e18;
      for (let k = 0; k < n; k++) { const d = (p.x - A[k].x) ** 2 + (p.y - A[k].y) ** 2 * 2.2 - A[k].w + (it >= 90 ? (((p.q * 0.6180339 + k * 0.381966) % 1) - 0.5) * 9000 : 0);
        if (d < bd) { bd = d; b = k; } }
      own[i] = b; if (b >= 0) { cnt[b]++; sx[b] += p.x; sy[b] += p.y; } });
    for (let k = 0; k < n; k++) { A[k].w += eta * (tg[k] - cnt[k]) / Math.sqrt(it / 12 + 1);
      if (it < 85 && it % 6 === 5 && cnt[k]) { A[k].x += 0.5 * (sx[k] / cnt[k] - A[k].x); A[k].y += 0.5 * (sy[k] / cnt[k] - A[k].y); } }
  }
  // a puff that touches another storm's patch is the seam between them
  const out = W.map(() => []), edge = new Uint8Array(P.length), lim = 34 * 34;
  for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
    if (own[i] === own[j] || own[i] < 0 || own[j] < 0) continue;
    if ((P[i].x - P[j].x) ** 2 + (P[i].y - P[j].y) ** 2 <= lim) edge[i] = edge[j] = 1;
  }
  P.forEach((p, i) => { if (own[i] >= 0) out[own[i]].push({ ...p, e: edge[i] }); });
  return out;
}
function oakWrap(s, w) { const out = [""]; s.split(" ").forEach(x => { const l = out[out.length - 1]; if (l && (l + " " + x).length > w) out.push(x); else out[out.length - 1] = (l + " " + x).trim(); }); return out; }

function makeOak(svg, opt = {}) {
  const mini = !!opt.mini, CX = OAK_CX, uid = "o" + Math.random().toString(36).slice(2, 8);
  svg.setAttribute("viewBox", mini ? "40 -10 1320 1010" : opt.sky === false ? "-70 -20 1540 1070" : "-70 -300 1540 1350");
  const el = (tag, attrs, parent) => { const e = document.createElementNS(OAK_NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); (parent || svg).appendChild(e); return e; };
  function limbBand(P, w0, w1, f0, f1, attrs, parent, ease) {
    const A = [], B = [];
    for (let i = 0; i <= 24; i++) { const t = i / 24, b = oakBez(P, t), w = w0 + (w1 - w0) * Math.pow(t, 0.75);
      if (ease) { const u = Math.max(0, Math.min(1, (t - ease) / 0.2)), k = u * u * (3 - 2 * u), fm = (f0 + f1) / 2, a0 = fm + (f0 - fm) * k, a1 = fm + (f1 - fm) * k;   // the band comes in gradually
        A.push(`${(b.x + b.nx * w * a0).toFixed(1)},${(b.y + b.ny * w * a0).toFixed(1)}`); B.push(`${(b.x + b.nx * w * a1).toFixed(1)},${(b.y + b.ny * w * a1).toFixed(1)}`); continue; }
      A.push(`${(b.x + b.nx * w * f0).toFixed(1)},${(b.y + b.ny * w * f0).toFixed(1)}`); B.push(`${(b.x + b.nx * w * f1).toFixed(1)},${(b.y + b.ny * w * f1).toFixed(1)}`); }
    return el("path", { d: `M${A.join("L")}L${B.reverse().join("L")}Z`, ...attrs }, parent);
  }
  // a limb with its bark: the wood, shade on the side away from the light (upper left), a lit edge and two furrows
  function limbP(P, w0, w1, fill, parent, ease) {
    const e = limbBand(P, w0, w1, -0.5, 0.5, { fill }, parent), m = oakBez(P, 0.6), sg = (m.nx * -0.5 + m.ny * -0.85) > 0 ? 1 : -1;
    limbBand(P, w0, w1, -0.5 * sg, -0.08 * sg, { class: "bk-sh" }, parent, ease);
    limbBand(P, w0, w1, 0.5 * sg, 0.3 * sg, { class: "bk-hi" }, parent, ease);
    if (w0 > 16) [-0.2, 0.14].forEach(f => limbBand(P, w0, w1, f, f + 0.035, { class: "bk-fl" }, parent, ease));
    return e;
  }
  const gSky = el("g", { class: "sky" });
  el("ellipse", { cx: CX, cy: 966, rx: 430, ry: 20, fill: "var(--bark)", opacity: 0.1 });
  el("path", { d: `M${CX - 420},966 Q${CX},950 ${CX + 420},966`, fill: "none", stroke: "var(--line)", "stroke-width": 2 });
  const gOakL = el("g", { class: "oak" });
  // the trunk: stout, widening to the fork, its roots over a grass mound, bark in light and shade
  { const g = el("g", { class: "oak trunk" }), X = CX, rnd = oakRnd(23);
    el("ellipse", { cx: X, cy: 971, rx: 520, ry: 14, class: "mound" }, g);
    el("ellipse", { cx: X - 30, cy: 968, rx: 400, ry: 7, class: "mound hi" }, g);
    [[-1, 190, 972, 54], [1, 182, 974, 52], [-1, 132, 980, 42], [1, 126, 981, 42], [-1, 236, 968, 30], [1, 226, 969, 30]].forEach(([d, r, y, w]) =>
      limbBand([[X + d * 38, 905], [X + d * 70, 955], [X + d * r * 0.55, y - 16], [X + d * r, y]], w, 3, -0.5, 0.5, { fill: "var(--bark)" }, g));
    const d = `M${X - 90},968 C${X - 74},932 ${X - 64},890 ${X - 61},850 C${X - 59},820 ${X - 58},796 ${X - 57},776 Q${X},748 ${X + 57},776 C${X + 58},796 ${X + 60},820 ${X + 63},850 C${X + 66},890 ${X + 76},932 ${X + 92},968 Z`;
    el("path", { d, fill: "var(--bark)" }, g);
    svg.appendChild(gOakL);   // the limbs sit on the wood and under its bark, so they grow out of the trunk
    const g2 = el("g", { class: "oak trunk" });
    el("path", { d }, el("clipPath", { id: uid + "clip" }, g2));
    // the bark fades out towards the fork, where the limbs' own light and shade take over
    { const lg = el("linearGradient", { id: uid + "fade", x1: 0, y1: 772, x2: 0, y2: 832, gradientUnits: "userSpaceOnUse" }, g2);
      el("stop", { offset: 0, "stop-color": "#000" }, lg); el("stop", { offset: 1, "stop-color": "#fff" }, lg);
      el("rect", { x: X - 200, y: 700, width: 400, height: 300, fill: `url(#${uid}fade)` }, el("mask", { id: uid + "mask", maskUnits: "userSpaceOnUse", x: X - 200, y: 700, width: 400, height: 300 }, g2)); }
    const c = el("g", { "clip-path": `url(#${uid}clip)`, "pointer-events": "none" }, el("g", { mask: `url(#${uid}mask)` }, g2));
    el("path", { d: `M${X + 18},700 C${X + 6},800 ${X + 22},900 ${X + 36},985 L${X + 160},985 L${X + 160},700 Z`, class: "bk-sh" }, c);
    el("path", { d: `M${X + 46},700 C${X + 38},800 ${X + 48},900 ${X + 64},985 L${X + 160},985 L${X + 160},700 Z`, class: "bk-sh" }, c);
    el("path", { d: `M${X - 110},700 L${X - 44},700 C${X - 52},800 ${X - 46},900 ${X - 62},985 L${X - 110},985 Z`, class: "bk-hi" }, c);
    // furrows: long wavy ridges of bark, a lit edge beside each
    [-58, -45, -33, -20, -8, 5, 17, 30, 42, 54, 64].forEach(dx => {
      const w = 5 + rnd() * 7, x0 = X + dx * 1.34, x1 = X + dx, x2 = X + dx * 0.98, y1 = 770 + rnd() * 26;
      const pd = `M${x0},${966 - rnd() * 10} C${x0 - dx * 0.2 + w},920 ${x1 - w},890 ${x1 + w * 0.4},845 S${x1 + w},790 ${x2},${y1}`;
      el("path", { d: pd, class: "bk-f", "stroke-width": 1.6 + rnd() * 1.8 }, c);
      el("path", { d: pd, class: "bk-l", transform: "translate(-2.6 0)" }, c);
    });
    for (let i = 0; i < 34; i++) { const x = X - 58 + rnd() * 118, y = 790 + rnd() * 160, l = 10 + rnd() * 22, k = (x - X) * 0.05;
      el("path", { d: `M${x.toFixed(1)},${y.toFixed(1)} q${(k + rnd() * 3 - 1.5).toFixed(1)},${(l / 2).toFixed(1)} ${(k * 1.4).toFixed(1)},${l.toFixed(1)}`, class: "bk-f", "stroke-width": 1 + rnd() }, c); }
    // a knot
    [[13, 18, 0.16], [9, 13, 0.2], [5, 8, 0.3]].forEach(([rx, ry, o]) => el("ellipse", { cx: X + 20, cy: 858, rx, ry, fill: "none", stroke: "#000", "stroke-opacity": o, "stroke-width": 1.6, transform: `rotate(-8 ${X + 20} 858)` }, c));
    el("ellipse", { cx: X + 20, cy: 858, rx: 3, ry: 5, fill: "#000", "fill-opacity": 0.35 }, c);
    // grass at the foot
    for (let i = 0; i < 46; i++) { const x = X - 500 + rnd() * 1000, y = 966 + rnd() * 12 - Math.abs(x - X) * 0.004, hgt = 6 + rnd() * 9, lean = rnd() * 6 - 3;
      el("path", { d: `M${x.toFixed(1)},${y.toFixed(1)} q${(lean - 2).toFixed(1)},${(-hgt * 0.6).toFixed(1)} ${(lean - 3).toFixed(1)},${(-hgt).toFixed(1)} M${x.toFixed(1)},${y.toFixed(1)} q${(lean + 2).toFixed(1)},${(-hgt * 0.5).toFixed(1)} ${(lean + 4).toFixed(1)},${(-hgt * 0.85).toFixed(1)}`, class: "tuft" }, g2); }
  }
  const gPil = el("g", {}), gFol = el("g", { class: "oak fol" }), gFolT = el("g", { class: "oak" });
  let pick = null, pickStorm = null;
  const fire = (e, f) => { const g = e.target.closest("[data-k]"); if (g && f) f(g.dataset.k); };
  gFol.addEventListener("click", e => fire(e, pick));
  gFol.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fire(e, pick); } });
  gPil.addEventListener("click", e => fire(e, pick));
  gSky.addEventListener("click", e => fire(e, pickStorm));
  gSky.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fire(e, pickStorm); } });

  // n: weight in view by bough. o.part: the part of each bough that carries the storm picked (lit), o.dim: boughs set
  // back, o.sel: the bough picked, o.tint: a colour a bough in place of its group's, o.diff: the number written
  // on a bough in place of its share, as a difference; o.onPick(key): a click on a bough or a group name
  function draw(L, n, o = {}) {
    gOakL.innerHTML = ""; gFol.innerHTML = ""; gFolT.innerHTML = ""; gPil.innerHTML = ""; pick = o.onPick || null;
    const cells = Object.values(L.cells), nt = cells.reduce((a, c) => a + (n[c.k] || 0), 0) || 1, G = L.groups.length;
    // limbs: the trunk forks into one limb a group, each limb into its boughs
    L.groups.forEach((gr, gi) => {
      const cs = cells.filter(c => c.g === gr.k); if (!cs.length) return;
      const u = G > 1 ? (gi - (G - 1) / 2) / ((G - 1) / 2) : 0, t0 = [CX + 24 * u, 846 - 10 * Math.abs(u)];
      const w = cs.reduce((a, c) => a + c.T, 0) || 1, px = cs.reduce((a, c) => a + c.cx * c.T, 0) / w, py = cs.reduce((a, c) => a + c.cy * c.T, 0) / w;
      const hub = [t0[0] + (px - t0[0]) * 0.5, Math.min(600, t0[1] + (py - t0[1]) * 0.55)], wP = (30 + 60 * w / L.tot) * (G > 3 ? 0.8 : 1);
      limbP([t0, [t0[0] + (hub[0] - t0[0]) * 0.08, t0[1] - (t0[1] - hub[1]) * 0.55], [hub[0] - (hub[0] - t0[0]) * 0.45, hub[1] + (t0[1] - hub[1]) * 0.3], hub], wP * 1.25, wP * 0.7, "var(--bark)", gOakL, 0.12);
      cs.forEach(c => {
        const dx = c.cx - hub[0], wS = c.std ? 7 : 8 + 38 * Math.sqrt(c.T / L.tot);
        limbP([hub, [hub[0] + (hub[0] - t0[0]) * 0.3 + dx * 0.12, hub[1] + (hub[1] - t0[1]) * 0.3], [c.cx - dx * 0.4, c.cy + Math.abs(dx) * 0.14 + 16], [c.cx, c.cy]], Math.min(wP * 0.7, wS * 1.25), 3, "var(--bark)", gOakL);
      });
      if (mini) return;
      // the group's name at the foot of the tree, with its share of the view
      const lx = G > 1 ? CX + u * (G > 3 ? 560 : 310) : CX, m = cs.reduce((a, c) => a + (n[c.k] || 0), 0);
      const pg = el("g", { class: "pil", tabindex: 0, role: "button", "data-k": gr.k }, gPil);
      el("text", { x: lx, y: 1012, "text-anchor": "middle", class: "plbl", fill: gr.col }, pg).textContent = gr.name;
      el("text", { x: lx, y: 1030, "text-anchor": "middle", class: "plsub" }, pg).textContent = (gr.sub ? gr.sub + " · " : "") + Math.round(100 * m / nt) + "%";
    });
    const f1 = v => v.toFixed(1), col = Object.fromEntries(L.groups.map(g => [g.k, g.col]));
    cells.forEach(c => {
      const nk = n[c.k] || 0, sh = nk / nt, all = c.T / L.tot, k = nk ? Math.max(1, Math.round(c.pts.length * Math.min(1, sh / all))) : 0;
      const np = o.part ? (o.part[c.k] || 0) : nk, lit = o.part ? Math.round(k * Math.min(1, np / (nk || 1))) : k, dim = o.dim && o.dim.has(c.k);
      const g = el("g", { class: `bough${c.std ? " std" : ""}${dim ? " back" : ""}`, style: `--pc:${o.tint && o.tint[c.k] ? o.tint[c.k] : c.std ? `color-mix(in oklab, ${col[c.g]} 42%, var(--muted))` : col[c.g]}`, tabindex: mini ? -1 : 0, role: "button", "data-k": c.k, "aria-label": c.name }, gFol);
      el("title", {}, g).textContent = `${c.name}: ${Math.round(100 * sh)}% of responses in view (all countries ${Math.round(100 * all)}%)`
        + (o.part ? `. ${Math.round(100 * np / (nk || 1))}% of them answer ${o.partName}.` : sh < all * 0.995 ? ". Thinner than the all-country tree." : "");
      let h = "";
      c.pts.slice(k).forEach(p => { h += `<circle class="bare" cx="${f1(p.x)}" cy="${f1(p.y)}" r="1.7"/>`; });
      // dark clumps first, lit ones last, so the lit leaves sit in front; set back (no match, or another bough is
      // picked) the leaves stay solid but pale, so no limb shows through
      const pale = dim ? "o" : o.sel && o.sel !== c.k ? "s" : "o";
      // each bough is lit as one mass too (upper left in the light, lower right in shade), which sets it off from the next
      const tone = p => Math.max(0, Math.min(4, p.t + Math.round(1.1 * ((c.cx - p.x) * 0.5 + (c.cy - p.y) * 0.85) / c.R)));
      c.pts.slice(0, k).map((p, i) => ({ p, t: tone(p), on: i < lit && !dim && !(o.sel && o.sel !== c.k) })).sort((a, b) => (b.p.e ? 1 : 0) - (a.p.e ? 1 : 0) || a.t - b.t || a.p.y - b.p.y).forEach(({ p, t, on }) => {
        const rr = p.r * 1.1, a = p.rot * 6.2832;
        const leaf = cls => mini ? "" : `<path class="${cls}" d="${OAK_LEAF1}" transform="translate(${f1(p.x - rr * Math.cos(a))} ${f1(p.y - rr * Math.sin(a))}) rotate(${Math.round(p.rot * 360)}) scale(${f1(rr)})"/>`;
        if (p.e) { const ce = on ? (p.e > 1 ? "e" : "e1") : pale + "e";   // the seam: one band of shade, deeper between groups
          h += `<circle class="${ce}" cx="${f1(p.x)}" cy="${f1(p.y)}" r="${f1(p.r * (mini ? 1.15 : 0.95))}"/>` + leaf(ce); return; }
        h += `<circle class="${on ? "t" + (mini ? t : Math.max(0, t - 1)) : pale + Math.min(2, t >> 1)}" cx="${f1(p.x)}" cy="${f1(p.y + 1.5)}" r="${f1(p.r * (mini ? 1.15 : 0.92))}"/>`
          + leaf(on ? "t" + t : pale + Math.min(2, (t + 1) >> 1));
      });
      g.insertAdjacentHTML("beforeend", h);
      if (mini) return;
      const small = c.pts.length < 60, ls = oakWrap(c.short && small ? c.short : c.name, 16);
      const t = el("text", { x: c.cx, y: c.cy - (ls.length - 1) * 9 - 5, class: "blab" + (small ? " sm" : "") + (o.sel === c.k ? " sel" : "") + (dim ? " back" : "") }, gFolT);
      ls.forEach((l, i) => { el("tspan", { x: c.cx, dy: i ? (small ? 14 : 18) : 0 }, t).textContent = l; });
      el("tspan", { x: c.cx, dy: small ? 16 : 22, class: "pc" }, t).textContent = o.diff ? ptsf(o.diff[c.k] || 0) : Math.round(100 * (o.part ? np / (nk || 1) : sh)) + "%";
    });
    // names that run into each other are moved apart, each by half the overlap, the shorter way
    const tx = [...gFolT.children].map(t => { const b = t.getBBox(); return { t, b, x: 0, y: 0 }; });
    for (let it = 0, hit = true; hit && it < 40; it++) { hit = false;
      for (let i = 0; i < tx.length; i++) for (let j = i + 1; j < tx.length; j++) { const a = tx[i], b = tx[j];
        const ox = Math.min(a.b.x + a.x + a.b.width, b.b.x + b.x + b.b.width) - Math.max(a.b.x + a.x, b.b.x + b.x) + 4, oy = Math.min(a.b.y + a.y + a.b.height, b.b.y + b.y + b.b.height) - Math.max(a.b.y + a.y, b.b.y + b.y) + 1;
        if (ox <= 0 || oy <= 0) continue; hit = true;
        if (ox < oy) { const d = (a.b.x + a.x + a.b.width / 2 < b.b.x + b.x + b.b.width / 2 ? 1 : -1) * ox / 2; a.x -= d; b.x += d; } else { const d = (a.b.y + a.y + a.b.height / 2 < b.b.y + b.y + b.b.height / 2 ? 1 : -1) * oy / 2; a.y -= d; b.y += d; } } }
    tx.forEach(o => { if (o.x || o.y) o.t.setAttribute("transform", `translate(${f1(o.x)} ${f1(o.y)})`); });
  }
  // the sky: clouds = [{k, name, n}] with n the weight of each storm in view; o.sel the storm picked
  function sky(clouds, o = {}) {
    gSky.innerHTML = ""; pickStorm = o.onPick || null;
    clouds.forEach(c => { const w = c.name.toUpperCase().split(" "), cut = w.length > 2 ? Math.ceil(w.length / 2) : w.length;
      c.lines = cut < w.length ? [w.slice(0, cut).join(" "), w.slice(cut).join(" ")] : [w.join(" ")]; });
    const tot = clouds.reduce((a, c) => a + c.n, 0) || 1;
    const L = skyLayout(clouds.map(c => Math.max(0.012, c.n / tot)));   // a storm with nothing in view keeps a small cloud
    const labs = [];
    clouds.forEach((c, i) => {
      const ps = L[i] || [], dim = o.sel && o.sel !== c.k;
      const g = el("g", { class: "storm" + (c.n ? "" : " calm") + (dim ? " back" : "") + (o.sel === c.k ? " on" : ""), "data-k": c.k,
        tabindex: 0, role: "button", "aria-pressed": String(o.sel === c.k), "aria-label": c.name }, gSky);
      el("title", {}, g).textContent = c.n ? `${c.name}: ${c.tip || ""} Select it to light the boughs that answer it.` : `${c.name}: no response in view answers this storm`;
      if (!ps.length) return;
      const off = ((i * 0.6180339 + 0.37) % 1 - 0.5) * 11;     // each storm a shade of its own, so patches tell apart
      const f1 = v => v.toFixed(1), tone = p => Math.max(4, Math.min(94, Math.round(
        (c.n ? 30 : 12) + off + 44 * (SKY_B - p.y) / (SKY_B - SKY_T) + (p.e ? 22 : 0) + (p.j - 0.5) * 7)));
      const mix = v => `color-mix(in oklab, var(--storm) ${v}%, var(--surface))`;
      let h = "";
      [...ps].sort((a, b) => (b.e ? 1 : 0) - (a.e ? 1 : 0) || a.y - b.y).forEach(p => {
        h += `<circle cx="${f1(p.x)}" cy="${f1(p.y)}" r="${f1(p.r)}" fill="${mix(tone(p))}"/>`;
        if (!p.e) h += `<circle cx="${f1(p.x - p.r * 0.26)}" cy="${f1(p.y - p.r * 0.3)}" r="${f1(p.r * 0.6)}" fill="${mix(Math.max(4, tone(p) - 13))}"/>`;
      });
      g.insertAdjacentHTML("beforeend", h);
      const half = Math.max(...c.lines.map(l => l.length)) * 4.2 + 8;   // keep the name inside the frame
      const cx = Math.max(-54 + half, Math.min(1454 - half, ps.reduce((a, p) => a + p.x, 0) / ps.length));
      const cy = ps.reduce((a, p) => a + p.y, 0) / ps.length;
      labs.push({ g, c, cx, cy, half });
    });
    // names last, the picked storm and then the largest first; a small cloud whose name would run into one already
    // written keeps its cloud and tooltip but no name
    const put = [], gLab = el("g", { "pointer-events": "none" }, gSky);   // above every cloud, so no puff covers a name
    labs.sort((a, b) => (b.c.k === o.sel) - (a.c.k === o.sel) || b.c.n - a.c.n).forEach(({ g, c, cx, cy, half }) => {
      const bx = [cx - half + 8, cy - 8, cx + half - 8, cy + 4 + 13 * c.lines.length];
      if (put.some(q => bx[0] < q[2] && q[0] < bx[2] && bx[1] < q[3] && q[1] < bx[3])) return;
      put.push(bx);
      const t = el("text", { x: cx, y: cy + 4, "text-anchor": "middle", class: g.classList.contains("back") ? "back" : "" }, gLab);
      c.lines.forEach((l, i) => (el("tspan", { x: cx, dy: i ? 13 : 0 }, t).textContent = l));
    });
  }
  return { layout: oakLayout, draw, sky };
}
