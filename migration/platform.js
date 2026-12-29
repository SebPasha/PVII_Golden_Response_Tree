// The platform page, part 1: the data, the one selection state every visual reads, the measures, and the visuals the
// tabs share. Part 2 (platform_tabs.js) lays out the three tabs. Plan of 14 December 2026.
//
// Measures (the rule: never let a big plan win by size). A country is read from one national plan edition: its latest
// one, or the one in force in the year picked. Every number is a share of that plan's responses, an index on a fixed
// scale or a rank. A region or peer group is the mean of its countries, each counted once; a plan with fewer than 30
// responses is shown greyed and left out of the means.
"use strict";
const $ = (s, p) => (p || document).querySelector(s), $$ = (s, p) => [...(p || document).querySelectorAll(s)];
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const sum = a => a.reduce((x, y) => x + y, 0), mean = a => a.length ? sum(a) / a.length : null;
const pct = (v, d) => v == null || isNaN(v) ? "–" : (100 * v).toFixed(d == null ? (Math.abs(v) < 0.1 && v ? 1 : 0) : d) + "%";
const ptsf = v => v == null || isNaN(v) ? "–" : (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(Math.abs(v) < 0.0995 ? 1 : 0) + " pts";
const idx = (a, k) => Object.fromEntries(a.map(x => [x[k], x]));
const svgEl = (tag, attrs, parent) => { const e = document.createElementNS(OAK_NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);

// ---------- the data ----------
const P = D.plat, SET = D.set, CTY = SET.countries, PLN = SET.plans, RISKS = D.risks;
const F = idx(D.families, "family_id"), G = idx(D.groups, "group_id"), LVR = idx(D.levers, "lever_id"), SP = idx(D.subpillars, "code");
CTY.forEach((c, i) => { c.i = i; c.plans = []; });
PLN.forEach((p, i) => { p.i = i; CTY[p.c].plans.push(p); });
const SLUG = idx(CTY, "slug"), PID = idx(PLN, "id");
const isNat = p => p.doc_type === "ndp" || p.doc_type === "vision";
const INC = { HIC: "High income", UMIC: "Upper-middle income", LMIC: "Lower-middle income", LIC: "Low income" };
const hdGroup = c => c.hd == null ? "" : c.hd >= 0.8 ? "Very high" : c.hd >= 0.7 ? "High" : c.hd >= 0.55 ? "Medium" : "Low";
const SRC_LABEL = Object.fromEntries(SET.sources.map(s => [s.k, s.label]));
const REGCOL = { "South-East Asia": "var(--people)", "South Asia": "var(--economy)", "East Asia": "var(--gov)", "Pacific": "var(--g-partner)",
  "Europe and Central Asia": "var(--gov)", "Arab States": "var(--economy)", "Africa": "var(--people)", "Latin America and the Caribbean": "var(--g-people)" };
// income per person (GDP per person, PPP) in a year, or the latest year there is
function gdpOf(c, year) { const g = P.gdp[c.slug]; if (!g) return null; const ys = Object.keys(g).map(Number).filter(y => !year || y <= year); if (!ys.length) return null; const y = Math.max(...ys); return [g[y], y]; }
const money = v => v == null ? "–" : "$" + (v >= 10000 ? Math.round(v / 1000) + "k" : (v / 1000).toFixed(1) + "k");

// ---------- the two frameworks: the same responses, organised two ways ----------
const ORDER = [["SMG", ["EXP", "DOM", "GTI"]], ["PFA", ["TSE", "CAP", "FUT"]], ["MCH", ["ANT", "ADA", "AGI", "REF"]]];
const PNAME = idx(D.pillars, "code"), HOLD = { SMG: "H-SEC", PFA: "H-SPE", MCH: "H-SGO" }, HNAME = idx(D.holding, "id");
const GOALP = [null, "People", "People", "People", "People", "People", "Planet", "Prosperity", "Prosperity", "Prosperity", "Prosperity", "Prosperity", "Planet", "Planet", "Planet", "Planet", "Peace", "Partnership"];
const GSHORT = [null, "No poverty", "Zero hunger", "Health", "Education", "Gender equality", "Water", "Energy", "Work and growth", "Industry", "Inequalities", "Cities", "Consumption", "Climate action", "Oceans", "Land", "Institutions", "Partnerships"];
const FW = {
  rhdr: { k: "rhdr", name: "RHDR", leaf: "subpillar", group: "pillar",
    groups: [{ k: "SMG", name: "Smarter Growth", sub: "economy", col: "var(--economy)" }, { k: "PFA", name: "People-first Approach", sub: "people", col: "var(--people)" }, { k: "MCH", name: "Making Change Happen", sub: "governance", col: "var(--gov)" }],
    leaves: ORDER.flatMap(([pc, sps]) => sps.map(sc => ({ k: sc, g: pc, name: SP[sc].name }))),
    w: r => r.rl ? [[r.rl, 1]] : [] },
  sdg: { k: "sdg", name: "SDG", leaf: "goal", group: "group",
    groups: [{ k: "People", name: "People", sub: "goals 1–5", col: "var(--g-people)" }, { k: "Planet", name: "Planet", sub: "goals 6, 12–15", col: "var(--g-planet)" }, { k: "Prosperity", name: "Prosperity", sub: "goals 7–11", col: "var(--g-prosperity)" },
      { k: "Peace", name: "Peace", sub: "goal 16", col: "var(--g-peace)" }, { k: "Partnership", name: "Partnership", sub: "goal 17", col: "var(--g-partner)" }],
    leaves: ["People", "Planet", "Prosperity", "Peace", "Partnership"].flatMap(p => GOALP.map((g, n) => g === p ? { k: "g" + n, g: p, name: n + " " + P.sdg_goals[n - 1], short: n + " " + GSHORT[n] } : null).filter(Boolean)),
    // a response that names several goals gives each an equal part of itself, so goal shares add up like pillar shares
    w: r => r.gl.map(g => ["g" + g, 1 / r.gl.length]) } };
const LEAF = { rhdr: idx(FW.rhdr.leaves, "k"), sdg: idx(FW.sdg.leaves, "k") }, GRP = { rhdr: idx(FW.rhdr.groups, "k"), sdg: idx(FW.sdg.groups, "k") };
const leafCol = (fw, k) => GRP[fw][LEAF[fw][k].g].col;

// ---------- responses ----------
// a row: [plan, name, objective, level, family, lever, framework family or standard branch, sector, orientation, storms,
//  objective label, target, instrument, passages, source key, [number, quote, chapter, urgency, status, basis, flags,
//  SDG targets, agencies, lead, editions, note, budget amount, further levers], re-scored orientation 1-4, urgency -2..2,
//  1 where it answers Democratic Backsliding as an opportunity]
const DS = { plans: SET }, BYPLAN = new Map(), LOADED = { plans: true }, LOADING = {};
function prep(r, k) {
  r.src = k;
  const fam = r[4] && F[r[4]];
  r.rl = fam ? fam.subpillar_code : r[3] === "STD" && HNAME[r[6]] && r[6] !== "H-GOAL" ? r[6] : G[r[6]] ? G[r[6]].subpillar_code : null;
  const gs = new Set(); (r[15][7] || []).forEach(i => { const g = parseInt(DS[k].sdgs[i], 10); if (g >= 1 && g <= 17) gs.add(g); });
  r.gl = [...gs];
}
// the three general (standard) branches are left off this page (his call, 16 Dec): their responses fit no family of the
// tree, so every share is a share of the responses placed on the tree's families and levers
// A plan's own general-branch responses are still part of the plan, so they stay in GEN: they count towards the
// plan's size (the 30-response rule) and towards the two scored indices, which are means over all of a plan's
// responses in the methodology. Shares and every chart of the tree leave them out as before.
const DROPPED = { n: 0 }, GEN = new Map();
function addRows(k, Y) { DS[k] = Y; Y.rows = Y.rows.filter(r => { prep(r, k); if (r.rl && HNAME[r.rl]) { if (k === "plans") { DROPPED.n++; let a = GEN.get(r[0]); if (!a) GEN.set(r[0], a = []); a.push(r); } return false; } return true; });
  Y.rows.forEach(r => { let a = BYPLAN.get(r[0]); if (!a) BYPLAN.set(r[0], a = []); a.push(r); }); }
addRows("plans", SET);
window.PVR = (k, Y) => { if (LOADED[k]) return; addRows(k, Y); LOADED[k] = true; LOADING[k] = false; VIEW.clear(); redraw(); };
function loadSource(k) { if (LOADED[k] || LOADING[k]) return; LOADING[k] = true; const s = document.createElement("script"); s.src = `rows_${k}.js`;
  s.onerror = () => { LOADING[k] = false; S.src.delete(k); redraw(); }; document.head.appendChild(s); }
const tget = (r, f) => DS[r.src][f][{ sectors: r[7], objs: r[10], targets: r[11], instruments: r[12] }[f]] || "";
const BL = new Map(); (SET.blinks || []).forEach(b => { const k = b[0] + "|" + b[1]; if (!BL.has(k)) BL.set(k, []); BL.get(k).push(b); });
const ORI4 = ["", "inactive", "reactive", "proactive", "transformative"];
const oriOf = r => r[16] ? ORI4[r[16]] : r[8] === "BAU" ? "business as usual" : r[8];

// Inside another site's page (asked for with ?embed=1 in the frame's address) the page drops its own title and tabs:
// the host's menu switches tabs, and every change of view is posted to the host as the hash, so it can keep its
// address in step. Being in a frame is not enough: the claude.ai artifact viewer is a frame too, and needs the tabs.
const EMBED = /[?&]embed=1\b/.test(location.search);
if (EMBED) document.documentElement.classList.add("embed");

// ---------- the selection: one state, read by every visual ----------
const S = { tab: "regional", fw: "rhdr", region: "Asia-Pacific", inc: null, hd: null, src: new Set(["plans"]), storm: null, sel: null, year: null, q: "",
  c: null, plan: null, peers: "region", custom: [], layer: "lead", hl: "l", hv: "one", hx: "cal", hy: "share", cmp: false, tv: "plant", lever: null, same: false, sub: false, open: new Set(), sort: "c", dir: 1, page: 0, xk: "rhdr", doc: "all" };
try { const f = localStorage.getItem("gt-fw"); if (f === "sdg" || f === "rhdr") S.fw = f; const t = localStorage.getItem("gt-theme"); if (t) document.documentElement.dataset.theme = t; } catch (e) {}
function readHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.get("tab")) S.tab = h.get("tab"); if (h.get("fw")) S.fw = h.get("fw"); if (h.get("region")) S.region = h.get("region");
  if (h.get("c") && SLUG[h.get("c")]) S.c = h.get("c"); if (h.get("plan") && PID[h.get("plan")]) S.plan = h.get("plan");
  if (h.get("storm") != null && RISKS[+h.get("storm")]) S.storm = +h.get("storm"); if (h.get("year")) S.year = +h.get("year");
  if (h.get("sel")) { const [fw, t, k] = h.get("sel").split("."); if (FW[fw] && (LEAF[fw][k] || GRP[fw][k])) S.sel = { fw, t, k }; }
  if (["ndp", "vision"].includes(h.get("doc"))) S.doc = h.get("doc");
  if (h.get("q")) S.q = h.get("q"); if (h.get("peers")) S.peers = h.get("peers"); if (h.get("custom")) S.custom = h.get("custom").split(",").filter(x => SLUG[x]);
  if (h.get("open")) S.open = new Set(h.get("open").split(","));
  if (h.get("his")) [S.hl, S.hv, S.hx, S.hy] = h.get("his").split("."); S.cmp = h.get("cmp") === "1"; S.tv = h.get("tv") === "oak" ? "oak" : "plant";
  if (h.get("inc")) S.inc = new Set(h.get("inc").split(",")); if (h.get("hd")) S.hd = new Set(h.get("hd").split(","));
}
function writeHash() {
  const h = new URLSearchParams(); h.set("tab", S.tab); if (S.fw !== "rhdr") h.set("fw", S.fw); if (S.doc !== "all") h.set("doc", S.doc);
  if (S.tab === "regional") { h.set("region", S.region); if (S.year) h.set("year", S.year); if (S.inc) h.set("inc", [...S.inc].join(",")); if (S.hd) h.set("hd", [...S.hd].join(",")); }
  if (S.tab === "country" && S.c) { h.set("c", S.c); if (S.plan) h.set("plan", S.plan); if (S.peers !== "region") h.set("peers", S.peers); if (S.peers === "custom" && S.custom.length) h.set("custom", S.custom.join(",")); }
  if (S.storm != null) h.set("storm", S.storm); if (S.sel) h.set("sel", [S.sel.fw, S.sel.t, S.sel.k].join(".")); if (S.q) h.set("q", S.q);
  const his = [S.hl, S.hv, S.hx, S.hy].join("."); if (his !== "l.one.cal.share") h.set("his", his);
  if (S.cmp && S.tab === "country") h.set("cmp", "1"); if (S.tv === "oak" && S.tab === "country") h.set("tv", "oak");
  if (S.open.size) h.set("open", [...S.open].join(","));
  try { history.replaceState(null, "", "#" + h.toString()); } catch (e) { /* a page shown from srcdoc (a file viewer) cannot keep its state in the address */ }
  if (EMBED && parent !== self) parent.postMessage({ goldenTree: location.hash }, "*");
}
const selName = s => !s ? "" : s.t === "g" ? GRP[s.fw][s.k].name : LEAF[s.fw][s.k].name;
function pickSel(k, fw) {   // a bough, a group name, a heat column, a branch in the filter: the same key twice clears it
  fw = fw || S.fw; const t = GRP[fw][k] ? "g" : "l";
  S.sel = S.sel && S.sel.fw === fw && S.sel.k === k ? null : { fw, t, k }; S.lever = null; S.page = 0; redraw();
}
function pickStorm(i) { i = +i; S.storm = S.storm === i ? null : i; S.page = 0; redraw(); }
function openCountry(slug, plan) { S.tab = "country"; S.c = slug; S.plan = plan || null; S.page = 0; S.lever = null; redraw(); scrollTo(0, 0); }

// ---------- which rows a country is read from ----------
// development plans (ndp) and long-term visions are both national strategies; the Documents filter can keep to one kind.
// A country is read from its latest development plan, or from its vision when it has no development plan to read.
const natRows = p => BYPLAN.get(p.i) || [];
const genRows = p => GEN.get(p.i) || [], planN = p => natRows(p).length + genRows(p).length;   // every response of the plan
const docOK = p => S.doc === "all" || p.doc_type === S.doc;
const LATEST = c => { const b = PID[P.latest[c.slug]] || null; if (!b || docOK(b)) return b;
  const ps = c.plans.filter(p => isNat(p) && docOK(p) && natRows(p).length).sort((a, b) => a.start - b.start || a.end - b.end), ok = ps.filter(p => planN(p) >= P.min_n);
  return (ok.length ? ok : ps).pop() || null; };
function planIn(c, year) {
  let ps = c.plans.filter(p => isNat(p) && docOK(p) && p.start <= year && year <= p.end && natRows(p).length).sort((a, b) => a.start - b.start || a.end - b.end);
  const nd = ps.filter(p => p.doc_type === "ndp" && planN(p) >= P.min_n); if (nd.length) ps = nd;   // a development plan in force wins over a vision
  const ok = ps.filter(p => planN(p) >= P.min_n);
  return (ok.length ? ok : ps).pop() || null;
}
const VIEW = new Map();
function viewRows(p) {   // the plan's own responses, and those of the other sources switched on that fall in its period
  const key = p.i + "|" + [...S.src].sort().join();
  if (VIEW.has(key)) return VIEW.get(key);
  let rows = S.src.has("plans") ? natRows(p) : [];
  S.src.forEach(k => { if (k !== "plans" && LOADED[k]) CTY[p.c].plans.forEach(q => { if (q.doc_type === k && q.start <= p.end && q.end >= p.start) rows = rows.concat(BYPLAN.get(q.i) || []); }); });
  VIEW.set(key, rows); return rows;
}
function passQ(r, q) { if (!q) return true; if (r.txt == null) r.txt = [r[1], r[2], r[15][1], LVR[r[5]] ? LVR[r[5]].lever : "", F[r[4]] ? F[r[4]].family : "", tget(r, "targets"), tget(r, "instruments")].join(" ").toLowerCase(); return r.txt.includes(q); }
function passSel(r, s) {
  if (!s) return true;
  if (s.fw === "rhdr") return !!r.rl && (s.t === "g" ? LEAF.rhdr[r.rl].g === s.k : r.rl === s.k);
  return s.t === "g" ? r.gl.some(g => GOALP[g] === s.k) : r.gl.includes(+s.k.slice(1));
}
// what one plan looks like under a selection. comp: where its responses sit on the framework (shares of the placed
// ones); part: the part of each bough that answers the storm picked; storms: share of its responses on each storm;
// M: the responses the whole selection leaves; att: their share of the plan; fot, urg: the two re-scored indices
const NOF = { storm: null, sel: null, q: "" }, MEMO = new Map();
function stat(p, flt) {
  flt = flt || S; const mk = (flt === S ? "s" : "n") + p.i; if (MEMO.has(mk)) return MEMO.get(mk);
  const V = viewRows(p), w = FW[S.fw].w, q = (flt.q || "").toLowerCase(), cross = flt.sel && flt.sel.fw !== S.fw;
  const st = { p, c: CTY[p.c], n: V.length, nat: natRows(p).length, comp: {}, part: {}, M: [] }; st.thin = planN(p) < P.min_n;
  const sn = RISKS.map(() => 0); let cw = 0, f2 = 0, o = 0, on = 0, u = 0, un = 0;
  for (const r of V) {
    if (!passQ(r, q) || (cross && !passSel(r, flt.sel))) continue;
    const ps = flt.storm == null || r[9].includes(flt.storm);
    for (const [k, x] of w(r)) { st.comp[k] = (st.comp[k] || 0) + x; cw += x; if (ps) st.part[k] = (st.part[k] || 0) + x; }
    if (!cross && !passSel(r, flt.sel)) continue;
    f2++; for (const i of r[9]) sn[i]++;
    if (!ps) continue;
    st.M.push(r);
    if (r[16]) { o += r[16]; on++; } if (r[17] != null) { u += r[17]; un++; }
  }
  if (!flt.sel && S.src.has("plans")) for (const r of genRows(p)) {   // the two indices read the whole plan
    if (!passQ(r, q) || (flt.storm != null && !r[9].includes(flt.storm))) continue;
    if (r[16]) { o += r[16]; on++; } if (r[17] != null) { u += r[17]; un++; }
  }
  for (const k in st.comp) { st.comp[k] /= cw; st.part[k] = (st.part[k] || 0) / cw; }
  st.cw = cw; st.f2 = f2; st.stormN = sn; st.storms = sn.map(x => f2 ? x / f2 : 0);
  st.att = st.n ? st.M.length / st.n : 0;
  st.fot = on >= 5 ? o / on : null; st.urg = un >= 5 ? u / un / 2 : null; st.qo = P.quote_only.includes(st.c.slug);
  MEMO.set(mk, st); return st;
}
const live = sts => sts.filter(s => !s.thin);
const gmean = (sts, f) => mean(live(sts).map(f).filter(x => x != null && !isNaN(x)));
function meanMap(sts, f) { const L = live(sts), out = {}; L.forEach(s => { const m = f(s); for (const k in m) out[k] = (out[k] || 0) + m[k] / L.length; }); return out; }
// shares of a plan by any set of items (leaves, framework families, goals' targets): the selection's responses over the plan
function shares(st, items) { const out = {}; for (const r of st.M) for (const [k, x] of items.w(r)) out[k] = (out[k] || 0) + x; const d = items.den === "n" ? st.n : st.cw; for (const k in out) out[k] /= d || 1; return out; }
// what to break a view down by: the framework's boughs, or one level below the bough picked
function items() {
  const fw = FW[S.fw], s = S.sel && S.sel.fw === S.fw && S.sel.t === "l" ? S.sel : null;
  if (!s) return { level: fw.leaf, list: fw.leaves.map(l => ({ k: l.k, name: l.short || l.name, g: l.g, col: GRP[S.fw][l.g].col })), w: fw.w, den: "cw", pick: true };
  if (S.fw === "rhdr") { const gs = D.groups.filter(g => g.subpillar_code === s.k), col = leafCol("rhdr", s.k);
    return { level: "framework family", list: gs.map(g => ({ k: g.group_id, name: g.group, g: s.k, col })), w: r => r.rl === s.k && G[r[6]] ? [[r[6], 1]] : [], den: "n" }; }
  const goal = +s.k.slice(1), col = leafCol("sdg", s.k), seen = {};
  BYPLAN.forEach(rs => rs.forEach(r => { if (r.gl.includes(goal)) (r[15][7] || []).forEach(i => { const t = DS[r.src].sdgs[i]; if (parseInt(t, 10) === goal) seen[t] = (seen[t] || 0) + 1; }); }));
  const ts = Object.keys(seen).sort((a, b) => seen[b] - seen[a]).slice(0, 10).sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  return { level: "target", list: ts.map(t => ({ k: t, name: "Target " + t, g: s.k, col })), den: "n",
    w: r => { const m = (r[15][7] || []).map(i => DS[r.src].sdgs[i]).filter(t => parseInt(t, 10) === goal && ts.includes(t)); return m.map(t => [t, 1 / m.length]); } };
}
// pools of countries, one plan each
const inRegion = (c, region) => region === "All" || c.region === region || (P.subs[region] || []).includes(c.region);
function pool(region, year, filt) {
  return CTY.filter(c => inRegion(c, region) && (!filt || ((!S.inc || S.inc.has(c.inc)) && (!S.hd || S.hd.has(hdGroup(c))))))
    .map(c => year ? planIn(c, year) : LATEST(c)).filter(p => p && (viewRows(p).length || natRows(p).length));
}
// risk or opportunity, the free three-step reading: step K read each latest plan for the opportunities it sees
function framing(st, i) {
  const K = D.kmsg[st.c.slug]; if (!K || K.plan !== st.p.id) return null;
  // read on the whole plan, so a branch or a search does not change how the plan reads the storm
  const named = stat(st.p, NOF).stormN[i] > 0, opp = K.opp.some(o => o.m === RISKS[i]) || (i === DEMO && demoOpp(st).length > 0);
  return opp ? "opp" : named ? "risk" : "none";
}
// Democratic Backsliding is framed response by response: a reform that strengthens a safeguard is an opportunity, one
// that names a weakening or narrows a safeguard is a risk (backsliding.py), so a plan can hold it as an opportunity only
const DEMO = RISKS.indexOf("Democratic Backsliding"), demoOpp = st => natRows(st.p).filter(r => r[18]);
const asRisk = (st, i) => stat(st.p, NOF).stormN[i] > (i === DEMO ? demoOpp(st).length : 0);
const oppText = (st, i) => { const K = D.kmsg[st.c.slug], o = K && K.plan === st.p.id && K.opp.find(x => x.m === RISKS[i]); return o ? o.o : i === DEMO && demoOpp(st).length ? demoOpp(st)[0][1] : ""; };
function frameCount(sts, i) {   // N: plans read by step K; risk: those that name the storm; o: those that also see an opportunity in it
  // step K read latest plans only: under a plan year the few plans that happen to be latest would stand for the year
  const L = S.year && S.tab === "regional" ? [] : live(sts).filter(s => framing(s, i)), N = L.length, o = L.filter(s => framing(s, i) === "opp").length, k = L.filter(s => framing(s, i) === "risk").length;
  return { N, o, k, none: N - o - k, risk: L.filter(s => asRisk(s, i)).length };
}
// the storms in the concept note's three clusters of risk; the nature and resource storms sit with the existential threats
const RGRP = [["Existential threats", ["Climate Change", "Pandemics", "Biodiversity Loss", "Environmental Degradation and Pollution", "Resource and Energy Pressures"]],
  ["Headwinds to growth and jobs", ["Shifts in Globalisation", "Technological Change", "Demographic Shifts"]], ["Governance risks", ["Democratic Backsliding", "Growing Populism", "Increased Polarisation"]]];
// how urgently a plan describes the storm: the share of its re-scored responses on the storm read as pressing or crisis
function pressing(st, i) { let n = 0, h = 0; for (const r of natRows(st.p)) if (r[17] != null && r[9].includes(i)) { n++; if (r[17] >= 1) h++; } return n >= 3 ? h / n : null; }

// ---------- the tree ----------
const BASE = {};
function baseComp(fw) {   // every country's latest plan, national plans only, nothing selected: the tree in full bloom
  if (BASE[fw]) return BASE[fw];
  const out = {}, ps = CTY.map(LATEST).filter(p => p && planN(p) >= P.min_n);
  ps.forEach(p => { const m = {}; let t = 0; natRows(p).forEach(r => FW[fw].w(r).forEach(([k, x]) => { m[k] = (m[k] || 0) + x; t += x; })); for (const k in m) out[k] = (out[k] || 0) + m[k] / t / ps.length; });
  return BASE[fw] = out;
}
const OAKS = {}, LAY = {};
function tree(svg, sts, o = {}) {
  const id = svg.id + (o.mini ? "" : S.fw === "sdg" ? "" : ""), fw = FW[S.fw];
  if (!svg._oak) svg._oak = makeOak(svg, { mini: o.mini, sky: o.sky });
  if (!LAY[S.fw]) LAY[S.fw] = svg._oak.layout(fw.groups, fw.leaves, baseComp(S.fw));
  const one = sts.length === 1, n = one ? sts[0].comp : meanMap(sts, s => s.comp), flt = o.flt || S, d = {};
  if (flt.storm != null) { d.part = one ? sts[0].part : meanMap(sts, s => s.part); d.partName = RISKS[flt.storm]; }
  if (flt.sel && flt.sel.fw === S.fw) { if (flt.sel.t === "l") d.sel = flt.sel.k; else d.dim = new Set(fw.leaves.filter(l => l.g !== flt.sel.k).map(l => l.k)); }
  if (o.cmp) { d.part = null; d.tint = o.cmp.tint; d.diff = o.cmp.diff; }
  d.onPick = o.onPick || (k => pickSel(k));
  svg._oak.draw(LAY[S.fw], n, d);
  if (o.mini || o.sky === false) return;
  const onStorm = o.onStorm || (k => pickStorm(k)), vals = RISKS.map((name, i) => ({ i, name, v: one ? sts[0].storms[i] : gmean(sts, s => s.storms[i]) || 0 }));
  svg._oak.sky(vals.map(x => ({ k: String(x.i), name: x.name, n: x.v, tip: pct(x.v) + " of the responses in view answer it." })), { sel: flt.storm == null ? null : String(flt.storm), onPick: onStorm });
  const box = $("#" + svg.id + "-sn"); if (box) stormNames(box, vals, { sel: flt.storm, onPick: onStorm });
}

// ---------- shared visuals (each returns HTML; clicks are read from data- attributes, see the end of the file) ----------
// risk or opportunity: a row a storm, grouped by the three clusters, with a risk bar to the left and an opportunity bar to
// the right. Each bar is how much the plans talk about the storm (the share of their responses that answer it, each
// country counted once) times the share of plans that read it that way, so a storm that is talked about a lot and mostly
// as a risk has a long risk bar and a short opportunity bar. Step K reads latest plans only; other plan years show the
// talk alone, in grey. A pair of dots a sub-group (hollow: risk, filled: opportunity); a click on one sets the region.
const netOf = f => f.N ? (f.o - f.risk) / f.N : null;
const sgn = v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2);
// the pop-up behind a storm's name: how the plans in view frame it as an opportunity (step K's reading of each plan)
// and as a risk (the plans' own responses on it), country by country, in the plans' words
const FRCTX = {};
// a map of the same countries, each shaded by how its plan frames the storm (the page map's zoom is kept as it was)
function frMap(sts, i) {
  // one colour a country, on a gradient: gold where the plan names the storm only as a risk, dark green where it also
  // sees an opportunity, deeper the larger the share of the plan on it (his ask, 16 Dec); grey where it does not name it
  const GO = "var(--gold)", GR = "#1f5c3d", PALE = "color-mix(in oklab, var(--gold) 12%, var(--surface))", NONE = "color-mix(in oklab, var(--muted) 30%, var(--surface))";
  const sc = s => { const f = framing(s, i); return f === "opp" ? s.storms[i] : f === "risk" ? -s.storms[i] : null; };
  const mx = Math.max(0.001, ...sts.map(s => Math.abs(sc(s) || 0)));
  const col = s => { const v = sc(s); if (v == null) return NONE; const t = Math.round(100 * Math.min(1, Math.sqrt(Math.abs(v) / mx))); return `color-mix(in oklab, ${v >= 0 ? GR : GO} ${t}%, ${PALE})`; };
  const keep = { k: MAPZ.k, box: MAPZ.box }; MAPZ.k = null;
  const svg = mapSvg(sts, { fill: col, tip: s => { const f = framing(s, i); return (f === "opp" ? "also sees an opportunity" : f === "risk" ? "names it only as a risk" : "does not name it") + ` · ${pct(s.storms[i], 0)} of its plan` + (s.thin ? " (thin plan)" : ""); } });
  MAPZ.k = keep.k; MAPZ.box = keep.box;
  return svg ? `<div class="frmap">${svg.replace(" data-map", "")}<div class="frgrad"><span>Risk only</span><i style="background:linear-gradient(90deg, ${GO}, ${PALE} 50%, ${GR})"></i><span>Also an opportunity</span><span class="nn"><i style="background:${NONE}"></i>does not name it</span></div>
    <p class="note">Deeper colour: a larger share of the plan on ${esc(RISKS[i])}${mx >= 0.001 ? ` (darkest at ${pct(mx, 0)})` : ""}.</p></div>` : "";
}
function framePop(i, ctx) {
  // the five plans that lean most towards the storm as an opportunity and the five most set on it as a risk: a plan that
  // also sees an opportunity scores its share of responses on the storm, one that names it only as a risk the minus of
  // it; good pairs to compare later
  const { sts, own } = FRCTX[ctx] || {}; if (!sts) return;
  const L = live(own ? [own].concat(sts.filter(s => s !== own)) : sts).filter(s => framing(s, i) && framing(s, i) !== "none");
  const cut = (t, n) => { t = String(t || "").replace(/\s+/g, " ").trim(); return t.length > n ? t.slice(0, n).replace(/\s\S*$/, "") + "…" : t; };
  const sc = s => (framing(s, i) === "opp" ? 1 : -1) * s.storms[i], o = [...L].sort((a, b) => sc(b) - sc(a));
  const quote = s => { const rs = natRows(s.p).filter(r => r[9].includes(i) && !(i === DEMO && r[18]) && r[15] && r[15][1]); const r = rs.find(r => r[17] != null && r[17] >= 1) || rs[0]; return r ? r[15][1] : ""; };
  const top = o.filter(s => sc(s) > 0).slice(0, 5), bot = o.filter(s => sc(s) < 0).reverse().slice(0, 5);
  const li = (xs, opp) => xs.map(s => `<li><button type="button" class="lk" data-go="${s.c.slug}">${esc(s.c.name)}</button>${own && s === own ? " (this plan)" : ""} <span class="muted">${pct(s.storms[i], 0)} of its plan</span><br>${opp ? esc(cut(oppText(s, i), 160)) : "“" + esc(cut(quote(s), 160)) + "”"}</li>`).join("");
  pop(`<h3>${esc(RISKS[i])}</h3><div class="frp"><div><span class="eyebrow">Most opportunity-minded · ${top.length} of ${L.length}</span>${top.length ? `<ol>${li(top, true)}</ol>` : `<p class="muted">No plan here sees an opportunity in it.</p>`}</div>
    <div><span class="eyebrow">Most risk-minded · ${bot.length} of ${L.length}</span>${bot.length ? `<ol>${li(bot, false)}</ol>` : `<p class="muted">No plan here names it only as a risk.</p>`}</div></div>
    <p class="note">Ranked by share of the plan on the storm. Left: plans that ${i === DEMO ? "see an opportunity (step K's reading, or a reform that strengthens a safeguard)" : "also see an opportunity (step K's reading)"}. Right: plans that name it only as a risk (their own words).</p>
    ${frMap(own ? [own].concat(sts.filter(s => s !== own)) : sts, i)}
    <button type="button" class="lk" data-storm="${i}" data-close>Filter the page to ${esc(RISKS[i])}</button>`);
}
function framingHtml(sts, groups, own, what) {
  FRCTX[own ? "ct" : "rg"] = { sts, own };
  const attOf = (ss, i) => ss.length === 1 ? ss[0].storms[i] : gmean(ss, s => s.storms[i]) || 0;
  const sides = (ss, i, f) => { const a = attOf(ss, i); return f.N ? [a * f.risk / f.N, a * f.o / f.N] : [a, null]; };
  const row = i => { const f = frameCount(sts, i), ow = own ? framing(own, i) : undefined, att = own ? own.storms[i] : attOf(sts, i);
    const [rv, ov] = own ? (ow ? [ow === "none" || !asRisk(own, i) ? 0 : att, ow === "opp" ? att : 0] : [att, null]) : sides(sts, i, f);
    return { i, name: RISKS[i], ...f, att, rv, ov, net: own ? null : netOf(f), own: ow, press: own ? pressing(own, i) : gmean(sts, s => pressing(s, i)) }; };
  const all = RISKS.map((_, i) => row(i)), anyK = all.some(r => r.N || r.own);
  const gv = groups.filter(g => g.sts.length).map(g => ({ g, v: RISKS.map((_, i) => { const f = frameCount(g.sts, i); return { f, sd: sides(g.sts, i, f) }; }) }));
  const mx = Math.max(1e-9, ...all.flatMap(r => [r.rv, r.ov || 0]), ...gv.flatMap(x => x.v.flatMap(y => [y.sd[0], y.sd[1] || 0])));
  const w = v => 50 * Math.min(1, v / mx), lab = { opp: "also opportunity", risk: "risk only", none: "not named" };
  const line = r => {
    // one dot a sub-region (or peer group): its net, the opportunity bar less the risk bar, so it sits on the side that wins
    // dots at the same net (East Asia and the Pacific can both sit at 0) are set side by side, so none hides another
    const ds = gv.map(({ g, v }) => { const { f, sd } = v[r.i]; if (sd[1] == null) return null; const net = sd[1] - sd[0]; return { g, f, net, x: net >= 0 ? 50 + w(net) : 50 - w(-net) }; }).filter(Boolean).sort((a, b) => a.x - b.x);
    const cl_ = []; ds.forEach(d => { const c = cl_[cl_.length - 1]; if (c && d.x - c[c.length - 1].x < 1.2) c.push(d); else cl_.push([d]); });
    cl_.forEach(c => c.forEach((d, j) => (d.dx = (j - (c.length - 1) / 2) * 12)));
    const dots = ds.map(({ g, f, net, x, dx }) => { const at = g.region ? ` data-region="${esc(g.region)}" data-rs="${r.i}"` : "", go = g.region ? " go" : "", cl = g.region ? " Click to filter the page to it." : "";
      const side = net > 0.0005 ? "net opportunity" : net < -0.0005 ? "net risk" : "balanced";
      return `<i class="dot${go}" style="left:${x}%;margin-left:${dx - 5}px;background:${g.col}"${at} data-tip="${esc(g.name)}: ${side} (${f.risk} of ${f.N} plans name it as a risk, ${f.o} also see an opportunity).${cl}"></i>`; }).join("");
    const tip = `${pct(r.att)} of the responses in view answer it.` + (r.N && !own ? ` Of ${r.N} plans: ${r.risk} name it as a risk, ${r.o} also see an opportunity, ${r.none} do not name it (net ${sgn(r.net)}).` : "") + (r.press != null ? " Pressing: share of its responses described as pressing or a crisis." : "");
    return `<button type="button" class="fr-row${S.storm === r.i ? " sel" : ""}${S.storm != null && S.storm !== r.i ? " off" : ""}" data-frpop="${r.i}|${own ? "ct" : "rg"}" ${own && r.own === "opp" ? `data-tip="${esc(oppText(own, r.i))}"` : ""}>
      <div class="fr-l">${own && r.own ? `<em class="${r.own}">${r.own === "opp" && r.i === DEMO && !asRisk(own, r.i) ? "opportunity" : lab[r.own]}</em>` : ""}<span>${esc(r.name)}</span></div>
      <div class="fr-bar"><span class="neg${r.ov == null ? " grey" : ""}" style="width:${w(r.rv)}%"></span>${r.ov ? `<span class="pos" style="width:${w(r.ov)}%"></span>` : ""}${dots}</div>
      <div class="fr-n" data-tip="${esc(tip)}"><b>${pct(r.att, 0)}</b>${r.N && !own ? ` · ${r.risk} risk · ${r.o} opp. · <b class="${r.net < -0.05 ? "nr" : r.net > 0.05 ? "no" : ""}">net ${sgn(r.net)}</b>` : ""}${r.press != null ? ` · ${pct(r.press, 0)} pressing` : ""}</div></button>`; };
  return `<div class="fr"><div class="fr-ax"><div></div><div><span>← risk</span><span>opportunity →</span></div><div>${esc(what)}: share of responses · plans · net</div></div>`
    + RGRP.map(([g, names]) => `<div class="fr-g">${esc(g)}</div>` + names.map(n => all[RISKS.indexOf(n)]).filter(Boolean).sort((a, b) => b.att - a.att).map(line).join("")).join("")
    + (anyK ? "" : `<p class="note">Risk or opportunity is read for each country's latest plan only, so ${S.year ? "plans in force in " + S.year : "this plan edition"} show how much they talk about each storm, in grey.</p>`) + `</div>`;
}
// a dot strip: one dot a country on a fixed scale
function stripHtml(o) {
  // a dot plot: each dot takes the lowest row where it does not touch a dot already placed, so none hides another
  const x = v => Math.max(0, Math.min(100, 100 * (v - o.lo) / (o.hi - o.lo))), rows = [];
  const dots = o.dots.filter(d => d.v != null).sort((a, b) => a.v - b.v).map(d => { const l = x(d.v);
    let k = 1; while ((rows[k] || []).some(p => Math.abs(p - l) < 1.9)) k++; (rows[k] = rows[k] || []).push(l);
    return `<button type="button" class="d ${d.cls || ""}" style="left:${l}%;bottom:${18 + k * 10}px" data-go="${d.slug}" data-tip="${esc(d.name)}: ${o.fmt(d.v)}${d.note ? " · " + esc(d.note) : ""}"></button>`; }).join("");
  // two averages: the lower one labelled to the left of its line, the higher one to the right, so the labels never overlap
  const ms = o.marks.filter(m => m.v != null), lo = ms.length === 2 ? (ms[0].v <= ms[1].v ? ms[0] : ms[1]) : null;
  // near the right edge both go to the left, the lower one a line higher, so neither runs off the card
  const edge = lo && x(Math.max(ms[0].v, ms[1].v)) > 70;
  const marks = ms.map(m => { const left = lo ? (edge || m === lo) : x(m.v) > 70; return `<div class="mk ${m.cls || ""}${left ? " l" : ""}${edge && m === lo ? " up" : ""}" style="left:${x(m.v)}%"><span>${esc(m.label)} ${o.fmt(m.v)}</span></div>`; }).join("");
  return `<div class="strip"><div class="ax"></div>${o.ticks.map(([v, t]) => `<div class="tk" style="left:${x(v)}%">${esc(t)}</div>`).join("")}${marks}${dots}</div>`;
}
function indexStrips(sts, ref, me, peerSet) {   // sts: the dots; ref: what the bold marker averages, with its label
  const all = pool("All", null).map(p => stat(p));
  const dots = f => sts.map(s => ({ v: f(s), name: s.c.name, slug: s.c.slug, note: s.thin ? "thin plan" : s.qo ? "read from quotes only" : "",
    cls: me && s.c.slug === me ? "me" : s.thin || s.qo ? "hollow" : !peerSet || peerSet.has(s.c.slug) ? "in" : "" }));
  const ok = s => !s.qo;   // countries read from quotes alone keep their own dot but stay out of the means
  const mk = f => [{ v: gmean(ref.sts.filter(ok), f), label: ref.label }, { v: gmean(all.filter(ok), f), label: "All countries", cls: "all" }];
  const n = sts.filter(s => s.fot != null).length;
  const note = S.year && S.tab === "regional" ? " The re-score covers latest plans only, so a plan year leaves these empty." : "";
  const mine = me ? sts.find(s => s.c.slug === me) : null, hd = (f, k) => headIndex(f, k, me ? (mine ? f(mine) : null) : undefined, ref.sts, all);
  return `<div class="two"><div class="band"><div class="bh"><h2>Future orientation</h2><p>1 inactive · 2 reactive · 3 proactive · 4 transformative</p></div>${hd(s => s.fot, "fot")}
      ${stripHtml({ lo: 1.8, hi: 3.6, ticks: [[2, "2 reactive"], [2.5, "2.5"], [3, "3 proactive"], [3.5, "3.5"]], dots: dots(s => s.fot), marks: mk(s => s.fot), fmt: v => v.toFixed(2) })}
      <p class="note">Mean over the responses in view, each read again from its passages. ${n} countries, one dot each.${note}</p></div>
    <div class="band"><div class="bh"><h2>Perception of urgency</h2><p>−1 no urgency · 0 routine · +1 crisis</p></div>${hd(s => s.urg, "urg")}
      ${stripHtml({ lo: -0.7, hi: 0.5, ticks: [[-0.5, "−0.5"], [-0.25, "−0.25"], [0, "0 routine"], [0.25, "+0.25"]], dots: dots(s => s.urg), marks: mk(s => s.urg), fmt: v => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(2) })}
      <p class="note">How urgently each response describes the risk it answers. ${sts.filter(s => s.urg != null).length} countries, one dot each; hollow dots are thin plans or plans read from quotes only.</p></div></div>`;
}
// plans against budgets: a row a pillar (or subpillar, SDG group, goal). Plan side: the share of the plan's responses
// in view (every filter: sources, plan year, storm, search) on the row. Money side: the share of the budget's money on
// it, over the comparable budget years inside the period of the plan in view (programme lines, main placement only).
// The branch filter keeps the rows of that branch. Budget lines carry no storm tags and no SDG tags: under the SDG a
// line on a framework family takes the goal mix of the national responses on that family, and lines on the general
// (standard) branches or on no branch are left out; the note says how much money that is.
function budgetMoney(s) {
  const bm = P.bm[s.c.slug]; if (!bm) return null;
  const ys = Object.keys(bm).filter(y => +y >= s.p.start && +y <= s.p.end).sort(); if (!ys.length) return null;
  const m = {}; let gen = 0, none = 0;
  ys.forEach(y => { for (const k in bm[y]) { const v = bm[y][k] / ys.length, [leaf, fam] = k.split("|");
    if (!leaf) { none += v; continue; } if (HNAME[leaf]) { gen += v; continue; }
    if (S.fw === "rhdr") { if (LEAF.rhdr[leaf]) m[leaf] = (m[leaf] || 0) + v; }
    else if (fam && P.famgoal[fam]) for (const g in P.famgoal[fam]) m["g" + g] = (m["g" + g] || 0) + v * P.famgoal[fam][g]; } });
  const on = sum(Object.values(m)) || 1; for (const k in m) m[k] /= on;
  return { m, ys, gen, none, cov: S.fw === "rhdr" ? 1 - none - gen : on };
}
function planMix(s) {
  const q = (S.q || "").toLowerCase(), cross = S.sel && S.sel.fw !== S.fw;
  const rows = !S.sel ? s.M : viewRows(s.p).filter(r => passQ(r, q) && (S.storm == null || r[9].includes(S.storm)) && (!cross || passSel(r, S.sel)));
  const m = {}; let t = 0; rows.forEach(r => FW[S.fw].w(r).forEach(([k, x]) => { m[k] = (m[k] || 0) + x; t += x; }));
  for (const k in m) m[k] /= t || 1; return t ? m : null;
}
function budgetHtml(sts, own) {
  const fw = FW[S.fw], sdg = S.fw === "sdg";
  if (!S.src.has("plans")) return `<p class="note">Tick Development plans or Long-term visions under Sources: the plan side needs the plans.</p>`;
  const B = (own ? [own] : live(sts)).map(s => ({ s, mo: budgetMoney(s), pl: planMix(s) })).filter(x => x.mo && x.pl);
  if (!B.length) return `<p class="note">${own ? esc(own.c.name) + " has no budget years that add up to their stated totals inside this plan's period, so plan and budget cannot be set side by side yet." : "No country in view has comparable budget years inside the period of its plan."}</p>`;
  const sel = S.sel && S.sel.fw === S.fw ? S.sel : null;
  let rows = S.sub ? fw.leaves.map(l => ({ ks: [l.k], g: l.g, k: l.k, name: sdg ? l.short : l.std ? cap(l.name) : l.name, col: leafCol(S.fw, l.k) }))
    : fw.groups.map(g => ({ ks: fw.leaves.filter(l => l.g === g.k).map(l => l.k), g: g.k, k: g.k, name: sdg ? g.name + " (" + g.sub + ")" : g.name, col: g.col }));
  if (sel) rows = rows.filter(r => sel.t === "g" ? r.g === sel.k : S.sub ? r.k === sel.k : r.g === LEAF[S.fw][sel.k].g);
  const mx = S.sub ? 0.4 : 0.7;
  const gaps = rows.map(r => { const v = B.map(x => [sum(r.ks.map(k => x.pl[k] || 0)), sum(r.ks.map(k => x.mo.m[k] || 0))]);
    return { r, a: mean(v.map(x => x[0])), b: mean(v.map(x => x[1])) }; }).filter(x => x.a > 0.003 || x.b > 0.003);
  const body = gaps.map(({ r, a, b }) => { const l = x => Math.min(100, 100 * x / mx);
    return `<div class="db-row"><div class="db-l"><i style="background:${r.col}"></i><span>${esc(r.name)}</span></div>
      <div class="db-t"><span class="ln" style="left:${l(Math.min(a, b))}%;width:${Math.abs(l(a) - l(b))}%"></span><span class="a" style="left:${l(a)}%;border-color:${r.col}" data-tip="Plan: ${pct(a)} of responses in view"></span><span class="b" style="left:${l(b)}%;background:${r.col}" data-tip="Budget: ${pct(b)} of the money${sdg ? " read" : ""}"></span></div>
      <div class="db-g ${b - a >= 0 ? "up" : "dn"}">${ptsf(b - a)}</div></div>`; }).join("");
  const gen = mean(B.map(x => x.mo.gen)), none = mean(B.map(x => x.mo.none)), cov = mean(B.map(x => x.mo.cov));
  const who = own ? `Budget years ${B[0].mo.ys.join(", ")}` : `${B.length} of ${live(sts).length} countries in view have comparable budget years inside their plan's period; each counted once`;
  const genTxt = sdg ? `Budget lines carry no SDG tags: a line on a framework family takes the goal mix of the plan responses on that family; lines on the general branches (${pct(gen, 0)} of the money) or on no branch (${pct(none, 0)}) are left out, so this reads ${pct(cov, 0)} of the money.`
    : `The general (standard) branches are left off this page: ${pct(gen, 0)} of the money sits there${none >= 0.005 ? ` and ${pct(none, 0)} on no branch` : ""}, so money shares are of the ${pct(cov, 0)} on the tree's branches.`;
  return `<div class="db"><div class="db-row h"><div>${S.sub ? (sdg ? "Goal" : "Subpillar") : (sdg ? "SDG group" : "Pillar")}</div><div class="key"><span><i style="border:2.5px solid var(--ink);background:var(--surface)"></i>share of plan responses in view</span><span><i style="background:var(--ink)"></i>share of budget money</span></div><div style="text-align:right">budget − plan</div></div>${body}</div>
    <p class="note">${who}; programme lines, main placement only. ${genTxt} The plan side follows every filter; budget lines carry no storm tags, so ${S.storm != null ? "with a storm picked the plan side is its responses on " + esc(RISKS[S.storm]) + " while the money side is the whole budget" : "the money side cannot follow a storm"}.</p>`;
}
// a heat table: countries down, the framework's boughs across, each cell a share of the plan
function heatHtml(sts, it, o = {}) {
  const sh = sts.map(s => shares(s, it)), mx = Math.max(0.02, ...sh.flatMap((m, i) => sts[i].thin ? [] : Object.values(m)));
  const groups = []; it.list.forEach(c => { const g = groups[groups.length - 1]; if (g && g.k === c.g) g.n++; else groups.push({ k: c.g, n: 1, col: c.col }); });
  const gname = k => (GRP[S.fw][k] || LEAF[S.fw][k] || { name: "" }).name;
  const cell = (v, col) => `<td style="background:color-mix(in oklab, ${col} ${Math.round(Math.min(1, (v || 0) / mx) * 82)}%, var(--surface))">${v ? (100 * v).toFixed(v < 0.0995 ? 1 : 0) : "·"}</td>`;
  const avg = o.avg || [];
  return `<div class="heat"><table><thead><tr><th></th>${groups.map(g => `<th class="g" colspan="${g.n}" style="--c:${g.col}">${esc(gname(g.k))}</th>`).join("")}</tr>
    <tr><th class="eyebrow">% of the plan</th>${it.list.map(c => `<th>${it.pick ? `<button type="button" data-sel="${c.k}">${esc(c.name)}</button>` : esc(c.name)}</th>`).join("")}</tr></thead><tbody>
    ${avg.map(a => { const m = meanMap(a.sts, s => shares(s, it)); return `<tr class="avg"><th>${esc(a.label)}</th>${it.list.map(c => cell(m[c.k], c.col)).join("")}</tr>`; }).join("")}
    ${sts.map((s, i) => `<tr class="${s.c.slug === o.me || s.p.id === o.mePlan ? "me" : ""}${s.thin ? " thin" : ""}"><th><button type="button" data-go="${s.c.slug}" ${o.plan ? `data-plan="${s.p.id}"` : ""}>${esc(s.c.name)}${o.plan ? ` <span class="muted">${s.p.start}–${String(s.p.end).slice(2)}</span>` : ""}</button></th>${it.list.map(c => cell(sh[i][c.k], c.col)).join("")}</tr>`).join("")}
    </tbody></table></div>`;
}
// a scatter of countries
function scatterSvg(o) {
  const W = o.W || 620, H = o.H || 360, L = 52, R = 14, T = 12, B = 44, pts = o.pts.filter(p => p.x != null && p.y != null && (!o.logx || p.x > 0));
  if (pts.length < 3) return `<p class="note">Too few countries have both values to draw this.</p>`;
  const fx = o.logx ? Math.log : v => v, xs = pts.map(p => fx(p.x)), x0 = Math.min(...xs), x1 = Math.max(...xs), y1 = Math.max(0.01, ...pts.map(p => p.y)) * 1.08;
  const X = v => L + (W - L - R) * (fx(v) - x0) / ((x1 - x0) || 1), Y = v => H - B - (H - T - B) * v / y1;
  let g = ""; for (let i = 0; i <= 4; i++) { const v = y1 * i / 4; g += `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="axl" x="${L - 6}" y="${Y(v) + 3}" text-anchor="end">${o.fmty(v)}</text>`; }
  for (let i = 0; i <= 4; i++) { const t = x0 + (x1 - x0) * i / 4, v = o.logx ? Math.exp(t) : t; g += `<text class="axl" x="${L + (W - L - R) * i / 4}" y="${H - B + 17}" text-anchor="${i === 4 ? "end" : "middle"}">${o.fmtx(v)}</text>`; }
  // a least-squares line, to show the direction only
  const n = pts.length, mx = mean(xs), my = mean(pts.map(p => p.y)), sxx = sum(xs.map(x => (x - mx) ** 2)), sxy = sum(pts.map((p, i) => (xs[i] - mx) * (p.y - my))), b = sxx ? sxy / sxx : 0;
  const syy = sum(pts.map(p => (p.y - my) ** 2)), rr = sxx && syy ? sxy / Math.sqrt(sxx * syy) : 0;
  const yy = t => Math.max(0, Math.min(y1, my + b * (t - mx)));
  g += `<line x1="${L}" x2="${W - R}" y1="${Y(yy(x0))}" y2="${Y(yy(x1))}" stroke="var(--muted)" stroke-dasharray="4 4"/>`;
  const lab = new Set([...pts].sort((a, b) => b.y - a.y).slice(0, 4).concat([...pts].sort((a, b) => fx(b.x) - fx(a.x)).slice(0, 2), [...pts].sort((a, b) => fx(a.x) - fx(b.x)).slice(0, 2), pts.filter(p => p.me)).map(p => p.slug));
  // a name is written only where it does not run into one already written (the country's own first, then the highest)
  const box = p => { const w = 6.4 * p.name.length, x = X(p.x), end = x > W - 120; return [end ? x - 8 - w : x + 8, Y(p.y) - 8, end ? x - 8 : x + 8 + w, Y(p.y) + 5]; };
  const placed = [], show = new Set();
  [...pts].filter(p => lab.has(p.slug)).sort((a, b) => (b.me ? 1 : 0) - (a.me ? 1 : 0) || b.y - a.y).forEach(p => { const q = box(p);
    if (!placed.some(r => q[0] < r[2] && r[0] < q[2] && q[1] < r[3] && r[1] < q[3])) { placed.push(q); show.add(p.slug); } });
  g += pts.map(p => `<circle class="pt" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${p.me ? 7 : 5}" fill="${p.col}" ${p.me ? 'stroke="var(--ink)" stroke-width="2"' : ""} opacity="${p.dim ? 0.35 : 1}" data-go="${p.slug}" data-tip="${esc(p.name)}: ${o.fmtx(p.x)}, ${o.fmty(p.y)}"/>`
    + (show.has(p.slug) ? `<text class="ptl" x="${(X(p.x) + (X(p.x) > W - 120 ? -8 : 8)).toFixed(1)}" y="${(Y(p.y) + 3).toFixed(1)}"${X(p.x) > W - 120 ? ' text-anchor="end"' : ""}>${esc(p.name)}</text>` : "")).join("");
  g += `<text class="axt" x="${(L + W - R) / 2}" y="${H - 6}" text-anchor="middle">${esc(o.xl)}</text><text class="axt" x="12" y="${(T + H - B) / 2}" text-anchor="middle" transform="rotate(-90 12 ${(T + H - B) / 2})">${esc(o.yl)}</text>`;
  return `<div class="chart${o.W ? " wide" : ""}"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.xl)} against ${esc(o.yl)}">${g}</svg></div><p class="note">${esc(o.note || "")} The dashed line shows the direction only (r = ${rr.toFixed(2)}, ${n} countries); it is a description, not a cause.</p>`;
}
// the world map, zoomed to the countries in view; layer buttons sit on the map
const MAPZ = { k: null, box: null };
function mapSvg(sts, o) {
  const M = D.wmap; if (!M) return "";
  const by = Object.fromEntries(sts.map(s => [s.c.slug, s])), ptsIn = sts.map(s => M.pts[s.c.slug]).filter(Boolean);
  const sig = sts.map(s => s.c.slug).join();
  if (MAPZ.k !== sig && ptsIn.length) { const xs = ptsIn.map(p => p[0]), ys = ptsIn.map(p => p[1]); let x0 = Math.min(...xs) - 40, x1 = Math.max(...xs) + 40, y0 = Math.min(...ys) - 34, y1 = Math.max(...ys) + 34;
    const ar = M.w / M.h; if ((x1 - x0) / (y1 - y0) < ar) { const w = (y1 - y0) * ar, c = (x0 + x1) / 2; x0 = c - w / 2; x1 = c + w / 2; } else { const h = (x1 - x0) / ar, c = (y0 + y1) / 2; y0 = c - h / 2; y1 = c + h / 2; }
    MAPZ.k = sig; MAPZ.box = [x0, y0, x1 - x0, y1 - y0]; }
  const box = MAPZ.box || [0, 0, M.w, M.h], sc = box[2] / M.w;
  let g = `<path class="land" d="${M.land}"/>`;
  Object.entries(M.countries).forEach(([slug, d]) => { const s = by[slug], c = SLUG[slug]; if (!c) return;
    g += `<path class="cty${s ? "" : " out"}${slug === o.me ? " me" : ""}" d="${d}" ${s ? `fill="${o.fill(s)}" data-go="${slug}" data-tip="${esc(c.name)}: ${esc(o.tip(s))}"` : `data-tip="${esc(c.name)}: not in view"`}/>`; });
  // small states get a dot, so they can be seen and picked
  sts.forEach(s => { const p = M.pts[s.c.slug]; if (p && (!M.countries[s.c.slug] || M.countries[s.c.slug].length < 400)) g += `<circle class="cty" cx="${p[0]}" cy="${p[1]}" r="${5 * sc}" fill="${o.fill(s)}" data-go="${s.c.slug}" data-tip="${esc(s.c.name)}: ${esc(o.tip(s))}"/>`; });
  return `<svg viewBox="${box.map(v => v.toFixed(1)).join(" ")}" role="img" aria-label="Map of the countries in view" data-map>${g}</svg>`;
}
function mapZoom(f) { const b = MAPZ.box; if (!b) return; const cx = b[0] + b[2] / 2, cy = b[1] + b[3] / 2, w = Math.min(D.wmap.w, b[2] * f), h = w * D.wmap.h / D.wmap.w; MAPZ.box = [cx - w / 2, cy - h / 2, w, h];
  $$("[data-map]").forEach(s => s.setAttribute("viewBox", MAPZ.box.map(v => v.toFixed(1)).join(" "))); }
const mixTo = (col, t) => `color-mix(in oklab, ${col} ${Math.round(18 + 72 * Math.max(0, Math.min(1, t)))}%, var(--surface))`;
// colours that diverge around the mean of the countries shown
function diverge(v, m, span) { if (v == null) return "color-mix(in oklab, var(--muted) 30%, var(--surface))"; const t = Math.max(-1, Math.min(1, (v - m) / (span || 1))); return `color-mix(in oklab, ${t >= 0 ? "var(--gov)" : "var(--economy)"} ${Math.round(12 + 70 * Math.abs(t))}%, var(--surface))`; }

// ---------- policies: lever, response, evidence ----------
function leverRank(sts) {
  const L = live(sts).length || 1, acc = {};
  sts.forEach(s => { const seen = {}; s.M.forEach(r => { if (r[5]) seen[r[5]] = (seen[r[5]] || 0) + 1; });
    for (const k in seen) { const a = acc[k] = acc[k] || { k, sh: 0, n: 0, rows: 0 }; if (!s.thin) { a.sh += seen[k] / s.n / L; a.n++; } a.rows += seen[k]; } });
  return Object.values(acc).filter(a => LVR[a.k]).sort((a, b) => b.sh - a.sh || b.rows - a.rows);
}
const flagsOf = r => { const f = r[15][6]; return [f & 2 ? "target" : "", f & 1 ? "timeline" : "", f & 4 ? "monitoring" : ""].filter(Boolean); };
const fundOf = r => BL.get(r[0] + "|" + r[15][0]) || [];
function evidenceChips(r) {
  const fl = flagsOf(r), fu = fundOf(r), src = r.src === "plans" ? "in the plan" : r.src === "sector" ? "in a sector plan" : r.src === "unga" ? "UNGA statement" : "budget line";
  return `<span class="chip">${src}</span>` + (fl.length ? `<span class="chip ok" title="The response carries a ${fl.join(", ")}">specified: ${fl.join(", ")}</span>` : "") + (fu.length ? `<span class="chip gold" title="A budget line matches it">funded</span>` : "");
}
const SORTS = { c: r => CTY[PLN[r[0]].c].name, n: r => r[1], l: r => (LVR[r[5]] || F[r[4]] || { lever: "~", family: "~" }).lever || F[r[4]].family, o: r => -(r[16] || (r[8] === "transformative" ? 4 : r[8] === "proactive" ? 3 : 1.5)), e: r => -(flagsOf(r).length + 2 * (fundOf(r).length > 0)) };
function policiesHtml(sts, id, o = {}) {
  const rank = leverRank(sts), lev = S.lever && rank.find(a => a.k === S.lever) ? S.lever : null;
  let rows = sts.flatMap(s => s.M); if (lev) rows = rows.filter(r => r[5] === lev || (r[15][13] || []).some(a => a[0] === lev));
  const f = SORTS[S.sort] || SORTS.c; rows = rows.map((r, i) => [f(r), i, r]).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]) * S.dir).map(x => x[2]);
  POL[id] = rows;
  const per = 12, pages = Math.max(1, Math.ceil(rows.length / per)); S.page = Math.min(S.page, pages - 1);
  const th = (k, t) => `<th data-sort="${k}">${t}${S.sort === k ? (S.dir > 0 ? " ↑" : " ↓") : ""}</th>`;
  // on the RHDR by framework family; on the SDG by the goal most of a lever's responses name
  const byG = {}; rank.slice(0, 40).forEach(a => { let k, name;
    if (S.fw === "sdg") { const w = leverWhere(a.k); if (!w) return; k = w[1]; name = LEAF.sdg[k].short; } else { const g = G[F[LVR[a.k].family_id].group_id]; k = g.group_id; name = g.group; }
    (byG[k] = byG[k] || { name, sh: 0, a: [] }).a.push(a); byG[k].sh += a.sh; });
  const list = Object.values(byG).sort((a, b) => b.sh - a.sh).map(x => `<h4>${esc(x.name)}</h4>` + x.a.map(a =>
    `<button type="button" class="lev" data-lever="${a.k}" aria-pressed="${lev === a.k}" data-tip="${esc(LVR[a.k].lever_full || LVR[a.k].lever)}"><span>${esc(LVR[a.k].lever)}</span><small>${pct(a.sh)} · ${a.n} ${a.n === 1 ? "country" : "countries"}</small></button>`).join("")).join("");
  return `<div class="pol"><div class="sub"><div class="bh"><h3>Levers used most</h3></div><p class="note">${S.fw === "sdg" ? "By the goal most of a lever's responses name" : "By framework family"}. Share of a plan's responses, each country counted once.</p><div class="levlist">${list || `<p class="note">No response in the selection sits on a lever.</p>`}</div></div>
    <div class="sub"><div class="ptools"><span><b class="num">${rows.length.toLocaleString()}</b> responses${lev ? ` on <span class="selchip">${esc(LVR[lev].lever)}<button type="button" data-lever="${lev}" aria-label="Clear the lever">×</button></span>` : ""}</span>
      <button type="button" class="btn" data-csv="${id}">Download as CSV</button></div>
    <table class="ptab"><thead><tr>${th("n", "Response")}${th("c", "Country · plan")}${th("l", "Lever")}<th>Storms</th>${th("o", "Orientation")}${th("e", "Evidence")}</tr></thead><tbody>
    ${rows.slice(S.page * per, S.page * per + per).map((r, i) => { const p = PLN[r[0]]; return `<tr class="r" data-row="${id}:${S.page * per + i}"><td><b>${esc(r[1])}</b></td><td>${esc(CTY[p.c].name)}<br><span class="muted small">${esc(p.doc_type === "ndp" || p.doc_type === "vision" ? "" : SRC_LABEL[r.src] + " · ")}${p.start}–${p.end}</span></td>
      <td>${esc(LVR[r[5]] ? LVR[r[5]].lever : F[r[4]] ? F[r[4]].family + " (family)" : r.rl && HNAME[r.rl] ? LEAF.rhdr[r.rl].name : "not placed")}${S.fw === "sdg" ? `<br><span class="muted small">${r.gl.length ? "SDG " + [...r.gl].sort((a, b) => a - b).join(", ") : "no SDG named"}</span>` : ""}</td><td>${r[9].map(i => `<span class="chip st">${esc(RISKS[i])}</span>`).join("")}</td><td>${esc(oriOf(r))}</td><td>${evidenceChips(r)}</td></tr>`; }).join("")}
    </tbody></table>
    <div class="pager"><button type="button" class="btn" data-page="-1" ${S.page ? "" : "disabled"}>‹</button><span class="num">${S.page + 1} of ${pages}</span><button type="button" class="btn" data-page="1" ${S.page < pages - 1 ? "" : "disabled"}>›</button></div></div></div>`;
}
const POL = {};
// the policy card: what is proposed, where it sits, the storms, the evidence status and the literature behind its lever
const PSG = {};
window.PVD = (id, d) => { PSG[id] = d; };
function loadPsg(p, then) { if (PSG[p.id]) return then(); const s = document.createElement("script"); s.src = "detail/" + (isNat(p) ? p.id : CTY[p.c].slug + "_" + p.doc_type) + ".js";
  s.onload = s.onerror = () => { if (!PSG[p.id]) PSG[p.id] = { err: true }; then(); }; document.head.appendChild(s); }
function cardHtml(r) {
  const p = PLN[r[0]], c = CTY[p.c], lv = LVR[r[5]], fam = F[r[4]], d = r[15], fu = fundOf(r), sdg = (d[7] || []).map(i => DS[r.src].sdgs[i]);
  const st = stat(isNat(p) ? p : LATEST(c) || p), fr = S.storm != null && isNat(p) ? framing(st, S.storm) : null;
  const place = r.rl ? [PNAME[LEAF.rhdr[r.rl].g].name, LEAF.rhdr[r.rl].name, fam ? G[fam.group_id].group : "", fam ? fam.family : "", lv ? lv.lever : ""].filter(Boolean).join(" › ") : "not placed on the tree";
  const lit = lv && lv.evidence_finding ? `<dt>Evidence on this lever</dt><dd>${esc(lv.evidence_finding)} <span class="muted">${esc(lv.intervention_evidence || "")} Strength of the evidence: ${esc(lv.evidence_strength || "not graded")}${lv.evidence_design ? ", " + esc(lv.evidence_design) : ""}.</span>${lv.evidence_url ? ` <a href="${esc(lv.evidence_url)}" target="_blank" rel="noopener">Source</a>` : ""}<br><span class="muted small">This is the literature on the lever in general, not an evaluation of this country's policy.</span></dd>` : "";
  return `<div class="card"><div><span class="eyebrow">${esc(c.name)} · ${esc(p.title)} · ${p.start}–${p.end}</span><h3>${esc(r[1])}</h3></div>
    ${d[1] ? `<blockquote>${esc(d[1])}</blockquote>` : ""}
    <div>${evidenceChips(r)}${r[9].map(i => `<span class="chip st">${esc(RISKS[i])}</span>`).join("")}${fr ? `<span class="chip">${esc(RISKS[S.storm])} in this plan: ${fr === "opp" ? "also an opportunity" : fr === "risk" ? "risk only" : "not named"}</span>` : ""}</div>
    <dl><dt>What is proposed</dt><dd>${esc(r[2] || tget(r, "objs"))}</dd>
    <dt>For whom</dt><dd>${esc(tget(r, "targets") || "not stated")}</dd><dt>Instrument</dt><dd>${esc(tget(r, "instruments") || "not stated")}</dd>
    <dt>On the tree</dt><dd>${esc(place)}</dd><dt>Orientation</dt><dd>${esc(oriOf(r))}</dd>
    ${sdg.length ? `<dt>SDG targets</dt><dd>${esc(sdg.join(", "))}</dd>` : ""}
    ${fu.length ? `<dt>Budget lines</dt><dd>${fu.slice(0, 4).map(b => `${esc(b[4])} (${b[5]}${b[6] ? ", " + esc(b[6]) : ""})`).join("; ")}</dd>` : ""}
    ${lit}</dl>
    <div id="psg" class="small muted">Reading the passage…</div>
    <div><button type="button" class="btn" data-go="${c.slug}" data-plan="${isNat(p) ? p.id : ""}">Open ${esc(c.name)}</button> ${lv ? `<button type="button" class="btn" data-find-lever="${lv.lever_id}">Find this lever in other countries</button>` : ""}</div></div>`;
}
function showCard(r) {
  pop(cardHtml(r)); const p = PLN[r[0]];
  loadPsg(p, () => { const el = $("#psg"); if (!el) return; const d = PSG[p.id], ps = d && d.s && d.s[r[15][0]];
    el.innerHTML = ps && ps.length ? ps.slice(0, 2).map(x => `<p><b>${esc(d.docs[x[0]])}${x[1] ? ", page " + esc(x[1]) : ""}.</b> ${esc(String(x[2]).slice(0, 700))}${String(x[2]).length > 700 ? "…" : ""}</p>`).join("") : "The source passage is not stored for this response; the quote above is from the document."; });
}
function csv(rows) {
  const q = v => '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"';
  const head = ["country", "region", "income_group", "rhdr_value", "plan", "period", "source", "response", "what_is_proposed", "target_group", "instrument", "rhdr_pillar", "rhdr_subpillar", "framework_family", "family", "lever", "storms",
    "orientation", "urgency_minus2_to_2", "specified", "funded", "sdg_goals", "sdg_targets", "quote"].concat(S.storm != null ? ["plan_reads_" + RISKS[S.storm].toLowerCase().replace(/\W+/g, "_") + "_as"] : []);
  const out = [head.join(",")];
  rows.forEach(r => { const p = PLN[r[0]], c = CTY[p.c], fam = F[r[4]], lf = r.rl && LEAF.rhdr[r.rl], st = S.storm != null && isNat(p) ? framing(stat(p), S.storm) : "";
    out.push([c.name, c.region, c.inc, c.hd, p.title, p.start + "-" + p.end, SRC_LABEL[r.src], r[1], r[2], tget(r, "targets"), tget(r, "instruments"), lf ? PNAME[lf.g].name : "", lf ? lf.name : "", fam ? G[fam.group_id].group : "", fam ? fam.family : "",
      LVR[r[5]] ? LVR[r[5]].lever : "", r[9].map(i => RISKS[i]).join("; "), oriOf(r), r[17] == null ? "" : r[17], flagsOf(r).join("; "), fundOf(r).length ? "yes" : "", r.gl.join("; "), (r[15][7] || []).map(i => DS[r.src].sdgs[i]).join("; "), r[15][1]]
      .concat(S.storm != null ? [st === "opp" ? "also an opportunity" : st === "risk" ? "risk only" : st === "none" ? "not named" : ""] : []).map(q).join(",")); });
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["﻿" + out.join("\n")], { type: "text/csv" }));
  a.download = "golden_response_tree_" + (S.tab === "country" && S.c ? S.c : S.region.toLowerCase().replace(/\W+/g, "_")) + (S.storm != null ? "_" + RISKS[S.storm].toLowerCase().replace(/\W+/g, "_") : "") + ".csv"; a.click();
}

// ---------- key-message stars, pop-up, tooltip ----------
let STARS = [];
function stars(list) { STARS = list; $("#stars").innerHTML = list.length ? `<span class="eyebrow">Key messages</span>` + list.map((s, i) => `<button type="button" class="star" data-star="${i}" aria-label="${esc(s.t)}">★<span>${esc(s.t)}</span></button>`).join("") : ""; }
function pop(html) { const d = $("#pop"); d.innerHTML = `<button type="button" class="x" data-close aria-label="Close">×</button>` + html; if (!d.open) d.showModal(); }
$("#pop").addEventListener("click", e => { if (e.target === e.currentTarget || e.target.closest("[data-close]")) e.currentTarget.close(); });
{ const tip = $("#tip");
  document.addEventListener("mouseover", e => { const t = e.target.closest && e.target.closest("[data-tip]"); if (!t || !t.dataset.tip) { tip.hidden = true; return; } tip.classList.remove("rich"); tip.textContent = t.dataset.tip; tip.hidden = false; });
  const place = e => { if (tip.hidden) return; const w = tip.offsetWidth, x = Math.min(innerWidth - w - 8, e.clientX + 14); tip.style.left = Math.max(4, x) + "px"; tip.style.top = (e.clientY + 18 + tip.offsetHeight > innerHeight ? e.clientY - tip.offsetHeight - 10 : e.clientY + 18) + "px"; };
  document.addEventListener("mousemove", place);
  window.showTip = (html, e) => { tip.classList.add("rich"); if (tip._h !== html || tip.hidden) tip.innerHTML = tip._h = html; tip.hidden = false; place(e); };   // several lines, for the history chart
  addEventListener("keydown", e => { const g = e.target.closest && e.target.closest("svg g.twig"); if (g && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); g.dispatchEvent(new MouseEvent("click", { bubbles: true })); } }); }

// ---------- filter controls ----------
const selChip = () => (S.storm != null ? `<span class="selchip">${esc(RISKS[S.storm])}<button type="button" data-storm="${S.storm}" aria-label="Clear the storm">×</button></span>` : "")
  + (S.sel ? `<span class="selchip">${esc(selName(S.sel))}${S.sel.fw !== S.fw ? ` <span class="muted">(${FW[S.sel.fw].name})</span>` : ""}<button type="button" data-clear="sel" aria-label="Clear the branch">×</button></span>` : "");
const stormOpts = () => `<option value="">All storms</option>` + RGRP.map(([g, ns]) => `<optgroup label="${esc(g)}">${ns.map(r => { const i = RISKS.indexOf(r); return i < 0 ? "" : `<option value="${i}" ${S.storm === i ? "selected" : ""}>${esc(r)}</option>`; }).join("")}</optgroup>`).join("");
const branchOpts = () => { const fw = FW[S.fw], cur = S.sel && S.sel.fw === S.fw ? S.sel.k : ""; return `<option value="">All of the tree</option>` + fw.groups.map(g =>
  `<option value="${g.k}" ${cur === g.k ? "selected" : ""}>${esc(g.name)} (all)</option>` + fw.leaves.filter(l => l.g === g.k).map(l => `<option value="${l.k}" ${cur === l.k ? "selected" : ""}>  ${esc(l.short || l.name)}</option>`).join("")).join(""); };
function mselHtml(id, label, opts, set) {   // a dropdown of ticks with "Select all" first; null means everything
  const txt = !set ? "All" : set.size === 1 ? opts.find(o => set.has(o[0]))[1] : set.size + " of " + opts.length;
  return `<span class="fl${set ? " on" : ""}" data-msel="${id}"><span>${label}</span><button type="button" data-mopen="${id}">${esc(txt)} ▾</button>${MOPEN === id ? `<div class="pop"><label><input type="checkbox" data-mall="${id}" ${set ? "" : "checked"}> <b>Select all</b></label>
    ${opts.map(o => `<label><input type="checkbox" data-mopt="${id}" value="${esc(o[0])}" ${!set || set.has(o[0]) ? "checked" : ""}> ${esc(o[1])}</label>`).join("")}</div>` : ""}</span>`;
}
let MOPEN = null;
const MSETS = { inc: () => Object.entries(INC), hd: () => ["Very high", "High", "Medium", "Low"].map(x => [x, x]), src: () => [["ndp", "Development plans (NDP)"], ["vision", "Long-term visions"]].concat(SET.sources.filter(s => s.k !== "plans").map(s => [s.k, s.label])) };
// the Sources filter shows development plans and long-term visions as two choices; underneath, national strategies are
// the "plans" source and S.doc keeps to one kind or both
const srcShown = () => { const o = new Set([...S.src].filter(k => k !== "plans")); if (S.src.has("plans")) (S.doc === "all" ? ["ndp", "vision"] : [S.doc]).forEach(k => o.add(k)); return o; };
function srcSet(set) {
  const nd = set.has("ndp"), vi = set.has("vision"), rest = [...set].filter(k => k !== "ndp" && k !== "vision");
  S.src = new Set(rest); if (nd || vi || !rest.length) S.src.add("plans");
  S.doc = nd && !vi ? "ndp" : vi && !nd ? "vision" : "all"; S.plan = null; S.src.forEach(loadSource); VIEW.clear();
}

// ---------- one place for clicks ----------
function goPolicies() { setTimeout(() => { const t = $(`#${S.tab === "country" ? "ct" : "rg"}-pol .ptools`) || $(`#${S.tab === "country" ? "ct" : "rg"}-polf`); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); }, 40); }
document.addEventListener("click", e => {
  const t = e.target, q = s => t.closest && t.closest(s);
  let m;
  if (MOPEN && !q("[data-msel]")) { MOPEN = null; redraw(); }
  if ((m = q("[data-mopen]"))) { MOPEN = MOPEN === m.dataset.mopen ? null : m.dataset.mopen; redraw(); return; }
  if ((m = q("[data-tab]"))) { S.tab = m.dataset.tab; S.page = 0; redraw(); scrollTo(0, 0); return; }
  if ((m = q("[data-fw]"))) { S.fw = m.dataset.fw; try { localStorage.setItem("gt-fw", S.fw); } catch (x) {} redraw(); return; }
  if ((m = q("[data-star]"))) { const s = STARS[+m.dataset.star]; pop(`<span class="eyebrow">${esc(s.e || "Key message")}</span><h3>${esc(s.t)}</h3>${s.h}`); return; }
  if ((m = q("[data-find-lever]"))) { $("#pop").close(); S.tab = "regional"; S.region = "All"; S.lever = m.dataset.findLever; S.sel = null; S.storm = null; S.open.add("pol"); S.page = 0; redraw(); setTimeout(() => $("#rg-pol").scrollIntoView(), 50); return; }
  if ((m = q("[data-go]"))) { if ($("#pop").open) $("#pop").close(); openCountry(m.dataset.go, m.dataset.plan || null); return; }
  if ((m = q("[data-region]"))) { S.region = m.dataset.region; S.storm = +m.dataset.rs; S.page = 0; redraw(); setTimeout(() => { const t = $("#rg-tg"); t && t.scrollIntoView({ behavior: "smooth", block: "center" }); }, 30); return; }
  if ((m = q("[data-gap]"))) { gapPop(+m.dataset.gap); return; }
  if ((m = q("[data-frpop]"))) { const [i, c] = m.dataset.frpop.split("|"); framePop(+i, c); return; }
  if ((m = q("[data-storm]"))) { if ($("#pop").open) $("#pop").close(); pickStorm(m.dataset.storm); return; }
  if ((m = q("[data-sel]"))) { pickSel(m.dataset.sel); return; }
  if ((m = q("[data-clear]"))) { if (m.dataset.clear === "sel") S.sel = null; else if (m.dataset.clear === "pick") { S.sel = null; S.storm = null; } else { S.storm = null; S.sel = null; S.q = ""; S.inc = S.hd = null; S.year = null; S.lever = null; S.doc = "all"; S.plan = null; S.peers = "region"; S.custom = []; S.cmp = false; S.src = new Set(["plans"]); $$("input[type=search]").forEach(i => (i.value = "")); } S.page = 0; redraw(); return; }
  if ((m = q("[data-lever]"))) { S.lever = S.lever === m.dataset.lever ? null : m.dataset.lever; S.page = 0; if (S.lever) S.open.add("pol"); redraw(); if (S.lever) goPolicies(); return; }
  if ((m = q("[data-sort]"))) { const k = m.dataset.sort; if (S.sort === k) S.dir = -S.dir; else { S.sort = k; S.dir = 1; } S.page = 0; redraw(); return; }
  if ((m = q("[data-page]"))) { S.page += +m.dataset.page; redraw(); return; }
  if ((m = q("[data-csv]"))) { csv(POL[m.dataset.csv] || []); return; }
  if ((m = q("[data-row]"))) { const [id, i] = m.dataset.row.split(":"); showCard(POL[id][+i]); return; }
  if ((m = q("[data-set]"))) { const [k, v] = m.dataset.set.split("="); S[k] = v === "true" ? true : v === "false" ? false : v; redraw(); return; }
  if ((m = q("[data-zoom]"))) { mapZoom(+m.dataset.zoom); return; }
  if ((m = q("[data-peer]"))) { const s = m.dataset.peer, base = S.peers === "custom" ? S.custom : peersOf(SLUG[S.c]).map(x => x.c.slug); S.custom = base.includes(s) ? base.filter(x => x !== s) : base.concat(s); S.peers = "custom"; redraw(); return; }
  if (t.id === "theme") { const r = document.documentElement, dark = r.dataset.theme ? r.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; r.dataset.theme = dark ? "light" : "dark"; try { localStorage.setItem("gt-theme", r.dataset.theme); } catch (x) {} return; }
});
document.addEventListener("change", e => {
  const t = e.target;
  if (t.dataset.mall) { const id = t.dataset.mall; if (id === "src") srcSet(new Set(t.checked ? MSETS.src().map(o => o[0]) : ["ndp", "vision"])); else S[id] = t.checked ? null : new Set(); VIEW.clear(); S.page = 0; redraw(); return; }
  if (t.dataset.mopt) { const id = t.dataset.mopt, all = MSETS[id]().map(o => o[0]); let set = new Set(id === "src" ? srcShown() : S[id] || all); t.checked ? set.add(t.value) : set.delete(t.value);
    if (id === "src") srcSet(set); else S[id] = set.size === all.length ? null : set; S.page = 0; redraw(); return; }
  if (t.dataset.f === "storm") { S.storm = t.value === "" ? null : +t.value; S.page = 0; redraw(); }
  else if (t.dataset.f === "branch") { if (t.value) { S.sel = { fw: S.fw, t: GRP[S.fw][t.value] ? "g" : "l", k: t.value }; } else S.sel = null; S.lever = null; S.page = 0; redraw(); }
  else if (t.dataset.f === "region") { S.region = t.value; redraw(); }
  else if (t.dataset.f === "year") { S.year = t.value ? +t.value : null; redraw(); }
  else if (t.dataset.f === "doc") { S.doc = t.value; S.plan = null; S.page = 0; redraw(); }
  else if (t.dataset.f === "country") { S.c = t.value || null; S.plan = null; S.page = 0; S.lever = null; redraw(); }
  else if (t.dataset.f === "plan") { S.plan = t.value || null; S.page = 0; redraw(); }
  else if (t.dataset.f === "peers") { S.peers = t.value; redraw(); }
  else if (t.dataset.f === "xk") { S.xk = t.value; redraw(); }
});
let QT = 0;
document.addEventListener("input", e => { if (e.target.type !== "search") return; clearTimeout(QT); const v = e.target.value; QT = setTimeout(() => { S.q = v.trim(); S.page = 0; redraw(true); }, 250); });
document.addEventListener("toggle", e => { const d = e.target; if (!d.matches || !d.matches("details.fold")) return; const k = d.dataset.fold; if (d.open === S.open.has(k)) return; d.open ? S.open.add(k) : S.open.delete(k); redraw(); }, true);
