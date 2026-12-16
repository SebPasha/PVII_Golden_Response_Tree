// The platform page, part 1b: the visuals added on 15 December 2026. A headline with one big number for every section,
// the history chart, the gap branch, the dot cloud, the storm names over the oak, and the oak against its peers.
// All of them read the same selection state S as the rest of the page. The ones that need to know their width (charts and
// the branch) leave an empty box in the HTML; drawCharts() fills it after each redraw and again when the window changes.

// ---------- a headline and one big number at the top of a section ----------
const hl = (big, line, sub, extra) => `<div class="hl"><b class="big num">${big}</b><div class="hl-t"><p class="hl-s">${line}</p>${sub ? `<p class="muted small">${sub}</p>` : ""}</div>${extra || ""}</div>`;
const sgnPts = v => ptsf(v).replace(" pts", "") + "<small>pts</small>";
const sayT = n => String(n).replace(/^(\d+) (.*)/, "$2 (goal $1)"), say = n => esc(sayT(n));   // "13 Climate action" inside a sentence
const placeName = () => S.region === "All" ? "all countries" : S.region;
// the two bars of a comparison: a share against another share, on one scale
const twoBars = (a, b, col, la, lb) => { const m = Math.max(a, b, 0.01), bar = (v, l, c) => `<div class="tb"><span>${esc(l)}</span><i><u style="width:${100 * v / m}%;background:${c}"></u></i><b class="num">${pct(v, 0)}</b></div>`;
  return `<div class="tbs">${bar(a, la, col)}${bar(b, lb, `color-mix(in oklab, ${col} 42%, var(--surface))`)}</div>`; };
// whose plan or plans a section is about: one country's plan, or the average plan of the region in view
function headRisk(sts, own) {
  const att = i => own ? own.storms[i] : gmean(sts, s => s.storms[i]) || 0, ord = RISKS.map((_, i) => i).sort((a, b) => att(b) - att(a)), i = S.storm != null ? S.storm : ord[0], rank = ord.indexOf(i) + 1;
  if (!att(i)) return hl("0%", S.storm != null ? `No response in view answers ${esc(RISKS[i])}` : "No response in view answers a storm");
  const who = own ? esc(own.c.name) + "'s plan" : "the average plan", f = frameCount(sts, i), fr = own && framing(own, i);
  const line = S.storm != null && rank > 1 ? `${esc(RISKS[i])} is number ${rank} of ${RISKS.length} storms in ${who}` : `${esc(RISKS[i])} is the storm ${who} answers most`;
  return hl(pct(att(i), 0), line, `Share of its responses${S.sel ? " on " + esc(selName(S.sel)) : ""}. ` + (own ? (fr ? `The plan ${fr === "opp" ? "also sees an opportunity in it" : fr === "risk" ? "names it only as a risk" : "does not name it"}; its peers average ${pct(gmean(sts, s => s.storms[i]), 0)}.` : `Its peers average ${pct(gmean(sts, s => s.storms[i]), 0)}.`)
    : f.N ? `${f.o} of ${f.N} plans also see an opportunity in it.` : ""));
}
function headTree(sts, own, psts) {
  const st = S.storm != null, m = st ? (own ? own.part : meanMap(sts, s => s.part)) : mcomp(own ? [own] : sts), tot = sum(Object.values(m)), who = own ? esc(own.c.name) : `The average plan in ${esc(placeName())}`;
  const same = S.sel && S.sel.fw === S.fw, v = k => GRP[S.fw][k] ? groupShares(m)[k] || 0 : m[k] || 0;
  if (!tot) return hl("0%", `Nothing on the tree answers ${esc(selText())}`);
  const k = same ? S.sel.k : FW[S.fw].leaves.map(l => l.k).sort((a, b) => v(b) - v(a))[0], x = v(k) / tot, nm = say(GRP[S.fw][k] ? GRP[S.fw][k].name : leafName(k));
  const p = psts && live(psts).length ? (() => { const q = st ? meanMap(psts, s => s.part) : mcomp(live(psts)), t = sum(Object.values(q)) || 1; return (GRP[S.fw][k] ? groupShares(q)[k] || 0 : q[k] || 0) / t; })() : null;
  return hl(pct(x, 0), st ? `${who} answers ${esc(RISKS[S.storm])} ${same ? "with" : "most with"} ${nm}` : same ? `${who} gives this much to ${nm}` : `${who} leans most on ${nm}`,
    `Share of the responses ${st ? "that answer the storm" : "on the tree"}${S.q ? ` that match “${esc(S.q)}”` : ""}${p == null ? "" : `; its peers give it ${pct(p, 0)}`}.`);
}
const ORIW = v => v < 1.5 ? "inactive" : v < 2.5 ? "reactive" : v < 3.5 ? "proactive" : "transformative";
function headIndex(f, kind, me, sts, all) {   // me: the country's own value, or null; sts: the region in view or the peers
  const ref = gmean(sts.filter(s => !s.qo), f), glob = gmean(all.filter(s => !s.qo), f), v = me === undefined ? ref : me, cmp = me === undefined ? glob : ref, who = me === undefined ? "Plans in " + esc(placeName()) : esc(SLUG[S.c].name) + "'s plan", be = me === undefined ? "are" : "is";
  if (v == null) return hl("–", "Not read for this selection", "The re-score covers the latest plans, and needs at least five responses.");
  const than = me === undefined ? "all countries" : "its peers", d = cmp == null ? 0 : v - cmp, self = me === undefined && S.region === "All" && !S.inc && !S.hd;
  if (kind === "fot") return hl(v.toFixed(2), `${who} ${be} closest to ${ORIW(v)}`, self || cmp == null ? "On a scale of 1 to 4." : Math.abs(d) < 0.02 ? `On a scale of 1 to 4; level with ${than}.` : `On a scale of 1 to 4; ${d > 0 ? "more" : "less"} future-oriented than ${than} (${cmp.toFixed(2)}).`);
  const w = v < -0.25 ? "treat the risks as far from urgent" : v < 0.25 ? "treat the risks as routine" : "describe the risks as pressing", s2 = x => (x > -0.005 ? "+" : "−") + Math.abs(x).toFixed(2);
  return hl(s2(v), `${who} ${me === undefined ? w : w.replace("treat", "treats").replace("describe", "describes")}`, self || cmp == null ? "On a scale of −1 to +1." : Math.abs(d) < 0.02 ? `On a scale of −1 to +1; level with ${than}.` : `On a scale of −1 to +1; ${d > 0 ? "more" : "less"} urgent than ${than} (${s2(cmp)}).`);
}
// rows: {k, name, col, a: share of the plan's responses, b: share of the budget's money}
function headBudget(rows, own) {
  if (!rows.length) return "";
  const s = S.sel && S.sel.fw === S.fw ? S.sel : null, g = (s && rows.find(r => r.k === s.k || (s.t === "l" && r.k === LEAF[s.fw][s.k].g))) || [...rows].sort((a, b) => Math.abs(b.b - b.a) - Math.abs(a.b - a.a))[0], d = g.b - g.a;
  const who = own ? esc(own.c.name) + "'s plan talks" : "Plans talk", what = say(g.name), bud = own ? "the budget doesn't follow" : "budgets don't follow";
  // no big number: the section opens on one sentence that names the branch where plan and budget part most
  const pp = pct(g.a, 0) + " of responses", mm = pct(g.b, 0) + " of the money";
  const line = d < -0.02 ? `${who} about ${what} (${pp}); ${bud} (${mm})` : d > 0.02 ? `${own ? "The budget puts" : "Budgets put"} ${mm} into ${what}; ${own ? "the plan gives" : "plans give"} it ${pp}` : `Plan${own ? "" : "s"} and budget${own ? "" : "s"} give ${what} the same weight (${pp}, ${mm})`;
  return `<h2 class="callout">${line}</h2><p class="muted small">Plans carry no money: this sets where a plan puts its attention beside where the budget puts its money.</p>`;
}
function headCompare(sts) {
  const L = live(sts); if (L.length < 2) return "";
  let f = s => s.att, what = selText();
  if (!selOn()) { const m = mcomp(L), k = FW[S.fw].leaves.map(l => l.k).sort((a, b) => (m[b] || 0) - (m[a] || 0))[0]; f = s => s.comp[k] || 0; what = leafName(k); }
  const o = [...L].sort((a, b) => f(b) - f(a)), a = o[0], z = o[o.length - 1];
  return hl(pct(f(a), 0), `${esc(a.c.name)} gives the most to ${say(what)}`, `Share of its plan; ${esc(z.c.name)} gives the least, ${pct(f(z), f(z) ? 0 : 0)}. ${L.length} countries.`);
}
function headPolicies(sts) {
  const rank = leverRank(sts), n = sum(sts.map(s => s.M.length)); if (!n) return hl("0", "No response fits the selection");
  const a = rank[0]; return hl(n.toLocaleString(), `response${n === 1 ? "" : "s"}${selOn() ? " on " + esc(selText()) : " in view"}${a ? `; the lever used most is ${esc(LVR[a.k].lever)}` : ""}`, a && sts.length > 1 ? `Used in ${a.n} of ${live(sts).length} countries' plans.` : a ? `${a.rows} of the plan's responses sit on it.` : "");
}

// ---------- boxes drawn to their own width ----------
const CH = {};
const chartBox = (id, draw, cls) => { CH[id] = draw; return `<div class="cbox ${cls || ""}" data-chart="${id}"></div>`; };
function drawCharts() { $$("[data-chart]").forEach(el => { const f = CH[el.dataset.chart]; if (f && el.clientWidth) f(el, el.clientWidth); }); }
{ let t = 0, w = innerWidth; addEventListener("resize", () => { if (innerWidth === w) return; w = innerWidth; clearTimeout(t); t = setTimeout(drawCharts, 120); }); }
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => setTimeout(drawCharts));
const MC = document.createElement("canvas").getContext("2d");
const textW = (s, font) => { MC.font = font; return MC.measureText(s).width; };
const BODYF = '"IBM Plex Sans", system-ui, sans-serif';
function wrapPx(s, w, font) { const out = [""]; String(s).split(" ").forEach(x => { const l = out[out.length - 1], t = l ? l + " " + x : x; if (l && textW(t, font) > w) out.push(x); else out[out.length - 1] = t; }); return out; }

// ---------- the dot cloud: a dot a response, lit when it answers the storm ----------
// the lit dots fill the middle and are coloured by their place on the framework in view, so the cloud also shows with
// what the plan answers the storm
function dotCloud(id, rows, lit, o = {}) {
  const fw = FW[S.fw], gOf = r => { const w = fw.w(r)[0]; return w ? LEAF[S.fw][w[0]].g : null; }, on = rows.filter(lit), off = rows.filter(r => !on.includes(r));
  POL[id] = on.concat(off);
  const gs = fw.groups.map(g => ({ ...g, n: on.filter(r => gOf(r) === g.k).length })).filter(g => g.n), none = on.length - sum(gs.map(g => g.n));
  return chartBox(id, (el, W) => {
    const n = rows.length, H = Math.round(Math.min(260, Math.max(170, W * 0.5))), ax = 1.35, pit = Math.min(15, 0.94 * Math.min(H / 2 / Math.sqrt(n + 2) , W / 2 / ax / Math.sqrt(n + 2)));
    const at = i => { const r = pit * Math.sqrt(i + 0.5), a = i * 2.399963; return [W / 2 + ax * r * Math.cos(a), H / 2 + r * Math.sin(a), a, i]; };
    const core = on.map((_, i) => at(i)).sort((a, b) => Math.atan2(a[1] - H / 2, a[0] - W / 2) - Math.atan2(b[1] - H / 2, b[0] - W / 2));
    const ord = [...on].map((r, i) => [r, i]).sort((a, b) => fw.groups.findIndex(g => g.k === gOf(a[0])) - fw.groups.findIndex(g => g.k === gOf(b[0])));
    const R = Math.max(1.8, pit * 0.74), dot = (r, i, x, y, col) => `<circle class="dc${col ? " on" : ""}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(col ? R : R * 0.82).toFixed(1)}"${col ? ` style="fill:${col}"` : ""} data-row="${id}:${i}" data-tip="${esc(r[1])}${r[9].length ? " · answers " + esc(r[9].map(k => RISKS[k]).join(", ")) : " · answers no storm"}"/>`;
    el.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${on.length} of ${n} responses lit">${off.map((r, j) => { const p = at(on.length + j); return dot(r, on.length + j, p[0], p[1], ""); }).join("")}${ord.map(([r, i], j) => dot(r, i, core[j][0], core[j][1], gOf(r) ? GRP[S.fw][gOf(r)].col : "var(--storm)")).join("")}</svg>`;
  }, "cloud") + `<div class="key">${gs.map(g => `<span><i style="background:${g.col}"></i>${esc(g.name)} ${g.n}</span>`).join("")}${none ? `<span><i style="background:var(--storm)"></i>not placed ${none}</span>` : ""}<span><i class="offdot"></i>${o.off || "does not answer it"} ${off.length}</span></div>`;
}

// ---------- the storm names over the oak: plain text, sized by how much of the view answers each storm ----------
function stormNames(box, vals, o) {
  const mx = Math.max(1e-9, ...vals.map(x => x.v)), by = [...vals].sort((a, b) => b.v - a.v), row = [];
  by.forEach((x, i) => (i % 2 ? row.unshift(x) : row.push(x)));   // the heaviest in the middle
  box.innerHTML = row.map(x => `<button type="button" class="sn${x.v ? "" : " calm"}${o.sel == null ? "" : o.sel === x.i ? " on" : " back"}" data-sn="${x.i}" aria-pressed="${o.sel === x.i}" style="--s:${(x.v / mx).toFixed(3)}" data-tip="${esc(x.name)}: ${pct(x.v)} of the responses in view answer it. Click to light the boughs that do.">${esc(x.name)} <small>${pct(x.v, 0)}</small></button>`).join("");
  box.onclick = e => { const b = e.target.closest("[data-sn]"); if (b) o.onPick(b.dataset.sn); };
}

// ---------- the oak against its peers ----------
function oakCompare(own, psts) {   // own minus the peers' mean, a bough at a time; with a storm picked, the part that answers it
  const key = S.storm != null ? "part" : "comp", a = own[key], b = meanMap(psts, s => s[key]);
  const rows = FW[S.fw].leaves.map(l => ({ k: l.k, name: l.short || l.name, a: a[l.k] || 0, b: b[l.k] || 0 })).map(r => ({ ...r, d: r.a - r.b })).filter(r => r.a || r.b), mx = Math.max(0.01, ...rows.map(r => Math.abs(r.d)));
  const col = d => `color-mix(in oklab, ${d >= 0 ? "var(--gold)" : "var(--storm)"} ${Math.round(15 + 85 * Math.min(1, Math.abs(d) / mx))}%, color-mix(in oklab, var(--muted) 45%, var(--surface)))`;
  return { rows, tint: Object.fromEntries(rows.map(r => [r.k, col(r.d)])), diff: Object.fromEntries(rows.map(r => [r.k, r.d])), col };
}
function oakCompareHtml(c, own, cmp) {
  const o = [...cmp.rows].sort((a, b) => b.d - a.d), up = o.filter(r => r.d > 0).slice(0, 2), dn = o.filter(r => r.d < 0).slice(-2).reverse();
  const li = r => `<button type="button" class="oc" data-sel="${r.k}"><i style="background:${cmp.col(r.d)}"></i><span>${esc(r.name)}</span><small>${pct(r.a, 0)} against ${pct(r.b, 0)}</small><b class="num">${ptsf(r.d)}</b></button>`;
  return `<div class="ocs"><div><span class="eyebrow">Furthest above its peers</span>${up.map(li).join("") || `<p class="note">No bough is above.</p>`}</div><div><span class="eyebrow">Furthest below its peers</span>${dn.map(li).join("") || `<p class="note">No bough is below.</p>`}</div></div>
    <div class="key"><span><i style="background:var(--gold)"></i>above the peers' average</span><span><i style="background:var(--storm)"></i>below it</span><span>The stronger the colour, the wider the gap. How full a bough is still shows this plan's own share.</span></div>`;
}

// ---------- the gap branch: the levers the peers use most, gold where this plan has them too ----------
// with no storm picked, the levers are those the peers use against the risks this plan names most (its top three
// storms); with a storm picked, those against that storm (s.M already keeps only its responses)
function gapRisks(own) { return S.storm != null ? [] : RISKS.map((r, i) => [i, own.storms[i] || 0]).filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]).slice(0, 3).map(x => x[0]); }
function gapLevers(own, psts, rest) {
  const top = gapRisks(own), on = r => !top.length || r[9].some(i => top.includes(i));
  const mine = new Set(own.M.map(r => r[5]).filter(Boolean)), use = sts => { const acc = {};
    live(sts).forEach(s => { const seen = {}; s.M.forEach(r => { if (r[5] && LVR[r[5]] && on(r)) (seen[r[5]] = seen[r[5]] || []).push(r); });
      for (const k in seen) { const a = acc[k] = acc[k] || { k, n: 0, sh: 0, rows: [], has: mine.has(k) }; a.n++; a.sh += seen[k].length / (s.n || 1) / live(sts).length; a.rows.push(...seen[k].slice(0, 2)); } });
    return Object.values(acc).sort((a, b) => b.n - a.n || b.sh - a.sh); };
  let list = use(psts).slice(0, 12), N = live(psts).length, who = "peers";
  if (list.length < 6) { const r = live(rest()), x = use(r).slice(0, 12); if (x.length > list.length) { list = x; N = r.length; who = "other countries"; } }   // a narrow selection: look beyond the peers
  return { list, N, who, has: list.filter(a => a.has).length, risks: top.map(i => RISKS[i]) };
}
let GAPS = [];
function gapBranch(g) {
  GAPS = g.list;
  return chartBox("gapb", (el, W) => {
    const two = W >= 640, side = two ? W / 2 : W, tw = two ? Math.min(90, side * 0.2) : 44, x0 = two ? W / 2 : 14, font = "500 13px " + BODYF, lw = side - tw - 56 - (two ? 0 : 14), leaf = 13;
    const it = g.list.map(a => ({ a, ls: wrapPx(LVR[a.k].lever, lw, font) })), rows = two ? Math.ceil(it.length / 2) : it.length;
    const hgt = i => Math.max(...(two ? [it[2 * i], it[2 * i + 1]] : [it[i]]).filter(Boolean).map(x => x.ls.length * 16 + 16)) + 14;
    const ys = []; let y = 14; for (let i = 0; i < rows; i++) { const h = hgt(i); ys.push(y + h / 2); y += h; } const H = y + 26;
    const wig = v => x0 + (two ? 7 : 3) * Math.sin(v / 46), L = [], R = [];
    for (let v = 4; v <= H; v += 8) { const w = (two ? 2 : 1.5) + (two ? 7 : 4) * v / H; L.push(`${(wig(v) - w).toFixed(1)},${v}`); R.push(`${(wig(v) + w).toFixed(1)},${v}`); }
    const t = it.map((x, i) => { const r = two ? i >> 1 : i, d = two && i % 2 === 0 ? -1 : 1, yy = ys[r], xb = wig(yy + 22), xe = x0 + d * tw, has = x.a.has, tx = xe + d * (leaf * 2 + 14), n = x.ls.length, ty = yy - (n * 16 + 14) / 2 + 12;
      const tip = `${x.a.n} of ${g.N} ${g.who} use it, ${pct(x.a.sh)} of their plans on average. ${has ? "Click for this plan's policies on it." : "This plan does not. Click for examples."}`;
      return `<g class="twig${has ? " has" : ""}" tabindex="0" role="button" ${has ? `data-lever="${x.a.k}"` : `data-gap="${i}"`} aria-label="${esc(LVR[x.a.k].lever)}: ${has ? "in this plan" : "not in this plan"}" data-tip="${esc(tip)}">
        <rect x="${d < 0 ? 0 : x0}" y="${(yy - hgt(r) / 2 + 2).toFixed(1)}" width="${side - (two ? 8 : 14)}" height="${hgt(r) - 4}" rx="8" class="hit"/>
        <path class="tw" d="M${xb.toFixed(1)},${(yy + 22).toFixed(1)} Q${(x0 + d * tw * 0.45).toFixed(1)},${(yy + 10).toFixed(1)} ${xe.toFixed(1)},${yy.toFixed(1)}"/>
        <path class="lf" d="M0,0C5,-11 19,-12 26,0C19,12 5,11 0,0Z" transform="translate(${xe.toFixed(1)} ${yy.toFixed(1)}) rotate(${d < 0 ? 180 : 0})"/>
        ${has ? `<path class="rib" d="M${xe.toFixed(1)},${yy.toFixed(1)}h${d * 19}"/>` : `<path class="xx" d="M${xe + d * leaf - 8},${yy - 8} l16,16 m0,-16 l-16,16"/>`}
        <text text-anchor="${d < 0 ? "end" : "start"}">${x.ls.map((l, j) => `<tspan x="${tx.toFixed(1)}" y="${(ty + j * 16).toFixed(1)}">${esc(l)}</tspan>`).join("")}<tspan class="sub" x="${tx.toFixed(1)}" y="${(ty + n * 16 - 1).toFixed(1)}">${x.a.n} of ${g.N} ${g.who}</tspan></text></g>`; }).join("");
    el.innerHTML = `<svg width="${W}" height="${H}" role="group" aria-label="Levers the ${g.who} use most">${`<path class="stem" d="M${L.join("L")}L${R.reverse().join("L")}Z"/>`}${t}</svg>`;
  }, "gapb");
}
function gapPop(i) {   // a lever the plan lacks: how the peers word it
  const a = GAPS[i]; POL.gap = a.rows.slice(0, 3);
  pop(`<span class="eyebrow">A lever this plan does not use${selOn() ? " on " + esc(selText()) : ""}</span><h3>${esc(LVR[a.k].lever)}</h3><div class="ex">${POL.gap.map((r, j) => { const q = PLN[r[0]], t = String(r[15][1] || ""); return `<button type="button" class="btn" style="text-align:left" data-row="gap:${j}"><b>${esc(r[1])}</b>${t ? `<blockquote>${esc(t.slice(0, 260))}${t.length > 260 ? "…" : ""}</blockquote>` : ""}<cite>${esc(CTY[q.c].name)} · ${esc(q.title)} ${q.start}–${q.end}</cite></button>`; }).join("")}
    <div><button type="button" class="btn" data-find-lever="${a.k}">All policies on this lever, every country</button></div></div>`);
}

// ---------- history ----------
// What the lines are (pillars, subpillars, framework families or storms; SDG groups, goals or storms), over calendar
// years or plan after plan, as a share of the plan or as the change since the first one. One chart colours up to three
// lines and leaves the rest grey; small charts give each branch (or each country) a chart of its own on one scale.
const HL = { rhdr: [["g", "Pillars"], ["l", "Subpillars"], ["f", "Framework families"], ["s", "Storms"]], sdg: [["g", "Groups"], ["l", "Goals"], ["s", "Storms"]] };
const hLevel = () => HL[S.fw].some(x => x[0] === S.hl) ? S.hl : "l";
const HSTORM = ["var(--gov)", "var(--g-people)", "var(--people)", "var(--economy)", "var(--bark)", "var(--g-partner)", "var(--storm)", "var(--g-prosperity)", "var(--gov)", "var(--economy)", "var(--people)"];
function hLines(lv) {
  const fw = FW[S.fw];
  if (lv === "s") return RISKS.map((r, i) => ({ k: "s" + i, name: r, col: HSTORM[i] }));
  if (lv === "g") return fw.groups.map(g => ({ k: g.k, name: g.name, col: g.col }));
  if (lv === "l") return fw.leaves.filter(l => !l.std).map(l => ({ k: l.k, name: l.short || (l.std ? cap(l.name) : l.name), col: GRP[S.fw][l.g].col, g: l.g }));
  const s = S.sel && S.sel.fw === "rhdr" ? S.sel : null;
  return D.groups.filter(g => !s || (s.t === "l" ? g.subpillar_code === s.k : LEAF.rhdr[g.subpillar_code].g === s.k)).map(g => ({ k: g.group_id, name: g.group, col: leafCol("rhdr", g.subpillar_code), g: LEAF.rhdr[g.subpillar_code].g, leaf: g.subpillar_code }));
}
// the responses behind one line in one plan, under the storm, search and (for storms and the other framework) the branch
function hRows(st, lv, k) {
  const q = (S.q || "").toLowerCase(), cross = S.sel && S.sel.fw !== S.fw;
  return viewRows(st.p).filter(r => passQ(r, q) && (S.storm == null || lv === "s" || r[9].includes(S.storm)) && (lv === "s" || cross ? passSel(r, S.sel) : true)
    && (lv === "s" ? r[9].includes(+k.slice(1)) : lv === "f" ? r[6] === k : lv === "g" ? FW[S.fw].w(r).some(x => LEAF[S.fw][x[0]].g === k) : FW[S.fw].w(r).some(x => x[0] === k)));
}
function hVal(st, lv, k) {   // a line's share in one plan
  if (lv === "s") return st.storms[+k.slice(1)];
  if (lv === "f") { if (!st.fam) { st.fam = {}; const q = (S.q || "").toLowerCase(), cross = S.sel && S.sel.fw !== S.fw; viewRows(st.p).forEach(r => { if (G[r[6]] && passQ(r, q) && (S.storm == null || r[9].includes(S.storm)) && (!cross || passSel(r, S.sel))) st.fam[r[6]] = (st.fam[r[6]] || 0) + 1 / (st.n || 1); }); } return st.fam[k] || 0; }
  const m = S.storm != null ? st.part : st.comp; return lv === "g" ? groupShares(m)[k] || 0 : m[k] || 0;
}
const hMean = (sts, lv, k) => sts.length === 1 ? hVal(sts[0], lv, k) : gmean(sts, s => hVal(s, lv, k));
// points: [{x0, x1, lab, sts, title, plan, year}] in time order. One line each with its values, change and colour
function hSeries(points, lv) {
  const ls = hLines(lv).map(l => ({ ...l, pts: points.map(p => ({ ...p, v: hMean(p.sts, lv, l.k) || 0 })) })).filter(l => l.pts.some(p => p.v > 0));
  ls.forEach(l => { l.d = l.pts.length > 1 ? l.pts[l.pts.length - 1].v - l.pts[0].v : 0; l.end = l.pts.length ? l.pts[l.pts.length - 1].v : 0; });
  const sel = S.sel && S.sel.fw === S.fw ? S.sel.k : null, inS = l => lv === "s" ? S.storm != null && l.k === "s" + S.storm : sel && (l.k === sel || l.g === sel || l.leaf === sel);
  // in colour: what the filters pick, then the line that rose most, the one that fell most, and the largest
  const by = f => [...ls].sort((a, b) => f(b) - f(a)), hi = [];
  const add = l => { if (l && hi.length < 3 && !hi.includes(l)) hi.push(l); };
  const p = by(l => Math.abs(l.d) + l.end / 100).filter(inS); p.slice(0, 3).forEach(add);
  if (!(p.length > 1)) { if (points.length > 1) { add(by(l => l.d)[0]); add(by(l => -l.d)[0]); } by(l => l.end).slice(0, 3).forEach(add); }
  const used = {}; hi.forEach(l => { const n = used[l.col] = (used[l.col] || 0) + 1; l.hi = true; l.base = l.col; l.col = n === 1 ? l.col : n === 2 ? `color-mix(in oklab, ${l.col} 55%, var(--ink))` : `color-mix(in oklab, ${l.col} 60%, var(--gold))`; });
  return { ls, hi };
}
// the main turning point among the lines in colour: the widest lasting overtaking, or else the largest single step
function hTurn(hi, word, steps) {   // steps: only the largest step (a chart of changes does not show who is ahead)
  let best = null; const n = hi.length ? hi[0].pts.length : 0; if (n < 2) return null;
  if (!steps) hi.forEach(a => hi.forEach(b => { if (a === b) return; for (let i = 1; i < n; i++) { const was = a.pts[i - 1].v - b.pts[i - 1].v, now = a.pts[i].v - b.pts[i].v, end = a.pts[n - 1].v - b.pts[n - 1].v;
    if (was < 0 && now > 0 && end > 0.01 && (!best || end - was > best.w)) best = { w: end - was, i, l: a, t: `${sayT(a.name)} overtakes ${sayT(b.name)}` }; } }));
  if (!best) hi.forEach(a => { for (let i = 1; i < n; i++) { const d = a.pts[i].v - a.pts[i - 1].v; if (Math.abs(d) > 0.005 && (!best || Math.abs(d) > best.w)) best = { w: Math.abs(d), i, l: a, t: `${sayT(a.name)} ${d > 0 ? "up" : "down"} ${Math.abs(100 * d).toFixed(d < 0.0995 && d > -0.0995 ? 1 : 0)} pts${word}` }; } });
  return best;
}
const niceStep = (range, n) => { const raw = range / n, p = Math.pow(10, Math.floor(Math.log10(raw))); return [1, 2, 5, 10].map(x => x * p).find(x => x >= raw * 0.999); };
function hTip(l, i, lv, o) {
  const p = l.pts[i], prev = i ? l.pts[i - 1] : null, one = p.sts.length === 1 && p.plan, L = live(p.sts), rows = p.sts.map(s => [s, hRows(s, lv, l.k)]), all = rows.flatMap(x => x[1]), cnt = {};
  all.forEach(r => { if (LVR[r[5]]) cnt[r[5]] = (cnt[r[5]] || 0) + 1; });
  const top = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0], ex = all.find(r => r[15][1] && (!top || r[5] === top[0])) || all.find(r => r[15][1]), q = ex && String(ex[15][1]);
  return `<b>${esc(l.name)}</b><span class="tv">${pct(p.v)}${prev ? ` <em>${ptsf(p.v - prev.v)} on ${one ? "the plan before" : esc(prev.lab)}</em>` : ""}</span>`
    + (one ? `<span>${esc(CTY[PID[p.plan].c].name)}: ${esc(p.title)}, ${esc(p.lab)}</span><span>${all.length} of the plan's ${p.sts[0].n} responses</span>`
      : `<span>Plans in force in ${esc(p.lab)}: ${L.length} countries, ${all.length.toLocaleString()} responses</span><span>Most in ${[...L].sort((a, b) => hVal(b, lv, l.k) - hVal(a, lv, l.k)).slice(0, 3).map(s => `${esc(s.c.name)} ${pct(hVal(s, lv, l.k), 0)}`).join(", ")}</span>`)
    + (top ? `<span><i>Lever used most:</i> ${esc(LVR[top[0]].lever)}</span>` : "") + (q ? `<span class="tq">“${esc(q.slice(0, 130))}${q.length > 130 ? "…" : ""}”</span>` : "") + (o.drill === false ? "" : `<span class="th">Click for these policies</span>`);
}
// draws lines into a box. o: {ls, lv, span (each point is a plan's period), y: "share"|"chg", H, mini, ann, max, min, dom, ref, ticks}
function hDraw(el, W, o) {
  const mini = o.mini, narrow = W < 620, share = o.y !== "chg", val = (l, i) => share ? l.pts[i].v : l.pts[i].v - l.pts[0].v, fy = v => share ? pct(v, 0) : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(100 * v).toFixed(0);
  const hi = o.ls.filter(l => l.hi), lo = o.ls.filter(l => !l.hi), every = o.ls.concat(o.ref ? [o.ref] : []).flatMap(l => l.pts.map((_, i) => val(l, i)));
  const mx = o.max != null ? o.max : Math.max(0.01, ...every), mn = o.min != null ? o.min : Math.min(0, ...every), st = niceStep((mx - mn) || 0.01, mini ? 3 : 5), y1 = Math.ceil(mx / st - 0.001) * st, y0 = Math.floor(mn / st + 0.001) * st;
  const lf = "600 13px " + BODYF, lw = narrow ? 0 : Math.min(210, Math.max(90, ...hi.map(l => textW(l.name, lf)))), labs = mini || narrow ? [] : hi.map(l => ({ l, ls: wrapPx(l.name, lw, lf) }));
  const T = o.ann && !mini ? 44 : mini ? 8 : 12, B = mini ? 20 : o.ns ? 42 : 28, LM = mini ? 30 : 42, R = mini ? 12 : labs.length ? lw + 22 : 16, H = o.H || (mini ? 118 : narrow ? 280 : 360);
  const [d0, d1] = o.dom, X = v => LM + (W - LM - R) * (v - d0) / ((d1 - d0) || 1), Y = v => H - B - (H - T - B) * (v - y0) / ((y1 - y0) || 1), f = v => v.toFixed(1);
  let g = ""; for (let v = y0; v <= y1 + st / 9; v += st) g += `<line class="grid${Math.abs(v) < 1e-9 ? " zero" : ""}" x1="${LM}" x2="${W - R}" y1="${f(Y(v))}" y2="${f(Y(v))}"/><text class="axl" x="${LM - 7}" y="${f(Y(v) + 3.5)}" text-anchor="end">${fy(v)}</text>`;
  // x labels: as many as fit without touching
  let last = -1e9; const ft = '500 10.5px "IBM Plex Mono", monospace'; o.ticks.forEach(([v, t, n]) => { const w = Math.max(textW(t, ft), n ? textW(n, ft) : 0) / 2, x = Math.max(w, Math.min(W - w - 1, X(v))); if (x - w < last + (mini ? 6 : 10)) return; last = x + w;
    g += `<text class="axl" x="${f(x)}" y="${H - B + 16}" text-anchor="middle">${esc(t)}</text>${n ? `<text class="axl fade" x="${f(x)}" y="${H - B + 30}" text-anchor="middle">${esc(n)}</text>` : ""}`; });
  const hit = [], line = (l, cls, col) => { let h = "", c = "", px = null, py = null; const span = l.span == null ? o.span : l.span;
    l.pts.forEach((p, i) => { const a = X(p.x0), b = span ? X(p.x1) - 1.5 : a, y = Y(val(l, i)); hit.push({ a, b, y, l, i });
      if (px != null) { const m = (px + a) / 2; if (span) c += `<path class="cn${p.x0 - l.pts[i - 1].x1 > 0.01 ? " gap" : ""}" d="M${f(px)},${f(py)}C${f(m)},${f(py)} ${f(m)},${f(y)} ${f(a)},${f(y)}"/>`; else h += `C${f(m)},${f(py)} ${f(m)},${f(y)} ${f(a)},${f(y)}`; } else if (!span) h = `M${f(a)},${f(y)}`;
      if (span) c += `<path class="sp" d="M${f(a)},${f(y)}H${f(Math.max(b, a + 3))}"/>`; px = b; py = y; });
    const n = l.pts.length, e = n ? `<circle class="pe" cx="${f(px)}" cy="${f(py)}" r="${mini ? 3 : 4}"/>` : "";
    return `<g class="ser ${cls}" data-s="${esc(l.k)}" style="--c:${col}">${span ? c : h ? `<path class="ln" d="${h}"/>` : ""}${cls === "lo" || (cls === "ref") ? "" : e}</g>`; };
  if (o.ref) g += line(o.ref, "ref", "var(--muted)"); const nref = hit.length;
  g += lo.map(l => line(l, "lo", "var(--muted)")).join("") + [...hi].reverse().map(l => line(l, "hi", l.col)).join("");
  // names and values at the line ends, pushed apart where lines end close together
  if (labs.length) { labs.forEach(b => { b.h = b.ls.length * 15 + 15; b.y = Y(val(b.l, b.l.pts.length - 1)) - b.h / 2; }); labs.sort((a, b) => a.y - b.y);
    labs.forEach((b, i) => { b.y = Math.max(i ? labs[i - 1].y + labs[i - 1].h + 5 : 2, b.y); }); for (let i = labs.length - 1; i >= 0; i--) b_up(labs, i, H - B + 2);
    g += labs.map(b => `<g class="endl"><line x1="${W - R + 3}" x2="${W - R + 9}" y1="${f(Y(val(b.l, b.l.pts.length - 1)))}" y2="${f(b.y + b.h / 2)}" style="stroke:${b.l.col}"/><text>${b.ls.map((t, j) => `<tspan x="${W - R + 13}" y="${f(b.y + 12 + 15 * j)}">${esc(t)}</tspan>`).join("")}<tspan class="v" style="fill:${b.l.col}" x="${W - R + 13}" y="${f(b.y + 12 + 15 * b.ls.length)}">${share ? pct(b.l.end, 0) : ptsf(b.l.d)}</tspan></text></g>`).join(""); }
  if (o.ann && !mini) { const p = o.ann.l.pts[o.ann.i], x = X(p.x0), y = Y(val(o.ann.l, o.ann.i)), t = `${p.lab.slice(0, 4)}: ${o.ann.t}`, ls = wrapPx(t, Math.min(W - 16, 420), "600 12.5px " + BODYF), w = Math.max(...ls.map(z => textW(z, "600 12.5px " + BODYF))) / 2 + 4, cx = Math.max(w, Math.min(W - w, x));
    g += `<g class="ann"><line x1="${f(x)}" x2="${f(x)}" y1="${ls.length > 1 ? 34 : 20}" y2="${f(y - 5)}"/><circle cx="${f(x)}" cy="${f(y)}" r="5.5"/><text text-anchor="middle">${ls.slice(0, 2).map((z, j) => `<tspan x="${f(cx)}" y="${13 + 15 * j}">${esc(z)}</tspan>`).join("")}</text></g>`; }
  el.innerHTML = (narrow && !mini ? `<div class="key endk">${hi.map(l => `<span><i style="background:${l.col}"></i><b>${esc(l.name)}</b> ${share ? pct(l.end, 0) : ptsf(l.d)}</span>`).join("")}</div>` : "") + `<svg width="${W}" height="${H}" role="img" aria-label="${esc(o.label || "Shares over time")}">${g}<circle class="cur" r="6" visibility="hidden"/></svg>`;
  // the nearest point under the pointer answers, so a thin line is easy to hit; the lines in colour win a near tie
  const svg = $("svg", el), cur = $(".cur", svg), near = e => { const b = svg.getBoundingClientRect(), mx_ = e.clientX - b.left, my = e.clientY - b.top; let w = null, wd = mini ? 60 : 46;
    hit.forEach((h, j) => { if (j < nref) return; const dx = mx_ < h.a ? h.a - mx_ : mx_ > h.b ? mx_ - h.b : 0, d = Math.hypot(dx, h.y - my) - (h.l.hi ? 4 : 0); if (d < wd) { wd = d; w = h; } }); return w && { ...w, mx: Math.max(w.a, Math.min(w.b, mx_)) }; };
  let lit = null; const clear = () => { if (lit) lit.classList.remove("hov"); lit = null; cur.setAttribute("visibility", "hidden"); svg.style.cursor = ""; };
  svg.onmousemove = e => { const h = near(e); clear(); if (!h) { $("#tip").hidden = true; return; } lit = [...svg.querySelectorAll(".ser")].find(x => x.dataset.s === h.l.k && !x.classList.contains("ref")); if (lit) lit.classList.add("hov");
    cur.setAttribute("cx", h.mx); cur.setAttribute("cy", h.y); cur.setAttribute("visibility", "visible"); svg.style.cursor = "pointer"; showTip(o.tip ? o.tip(h.l, h.i) : hTip(h.l, h.i, o.lv, o), e); };
  svg.onmouseleave = () => { clear(); $("#tip").hidden = true; };
  svg.onclick = e => { const h = near(e); if (!h) return; e.stopPropagation(); $("#tip").hidden = true; hDrill(h.l, h.l.pts[h.i], o.lv); };
}
function b_up(a, i, lim) { const max = (i === a.length - 1 ? lim : a[i + 1].y - 5) - a[i].h; if (a[i].y > max) a[i].y = max; }
function hDrill(l, p, lv) {   // a point opens the policies behind it: its plan or year, and its branch or storm
  if (p.plan) { const c = CTY[PID[p.plan].c]; if (S.tab !== "country" || S.c !== c.slug) { S.tab = "country"; S.c = c.slug; } S.plan = p.plan; } else S.year = p.year;
  const k = l.pick || l.k; if (lv === "s") S.storm = +k.slice(1); else if (lv === "f") S.sel = { fw: "rhdr", t: "l", k: G[k].subpillar_code }; else S.sel = { fw: S.fw, t: lv, k };
  S.lever = null; S.page = 0; S.open.add("pol"); redraw(); goPolicies();
}
const segBtns = (key, opts, cur) => `<div class="seg sm">${opts.map(([k, t]) => `<button type="button" data-set="${key}=${k}" aria-pressed="${cur === k}">${t}</button>`).join("")}</div>`;
// o.ref(sts by year): the grey comparison line of the small charts; o.countries: the plans of each country in view
function historyHtml(points, o) {
  const lv = hLevel(), live_ = points.filter(p => live(p.sts).length || p.sts.length === 1), reg = !!o.countries, view = S.hv === "cty" && !reg ? "one" : S.hv, ord = S.hx === "ord" && !reg, y = S.hy;
  if (!live_.length) return `<p class="note">No plan in view to draw.</p>`;
  const pts = ord ? live_.map((p, i) => ({ ...p, x0: i, x1: i })) : live_, { ls, hi } = hSeries(pts, lv);
  const ctl = `<div class="hctl">${[["Lines", "hl", HL[S.fw], lv], ["Show", "hv", [["one", "One chart"], ["mini", "A chart each"]].concat(reg ? [["cty", "By country"]] : []), view], reg ? null : ["Across", "hx", [["cal", "Years"], ["ord", "Plan after plan"]], ord ? "ord" : "cal"], ["Up", "hy", [["share", "Share of the plan"], ["chg", "Change since the first"]], y]].filter(Boolean).map(([t, k, opts, cur]) => `<span><span class="eyebrow">${t}</span>${segBtns(k, opts, cur)}</span>`).join("")}</div>`;
  if (!ls.length) return ctl + `<p class="note">No response in the selection to draw.</p>`;
  const n = pts.length, span = !reg && !ord, dom = ord ? [0, Math.max(1, n - 1)] : [pts[0].x0, span ? Math.max(...pts.map(p => p.x1)) : Math.max(pts[0].x0 + 1, pts[n - 1].x0)];
  const yrs = dom[1] - dom[0], ystep = yrs <= 8 ? 1 : yrs <= 16 ? 2 : 5, yt = []; for (let v = Math.ceil(dom[0] / ystep) * ystep; v <= dom[1]; v += ystep) yt.push([v, String(v)]);
  const ticks = ord ? pts.map((p, i) => [i, p.lab]) : reg ? yt.map(([v, t]) => { const p = pts.find(q => q.x0 === v); return [v, t, p ? live(p.sts).length + " plans" : ""]; }) : yt;
  const up = [...ls].sort((a, b) => b.d - a.d)[0], dn = [...ls].sort((a, b) => a.d - b.d)[0], sel0 = hi[0], picked = S.sel && S.sel.fw === S.fw || lv === "s" && S.storm != null;
  const t0 = pts[0].lab.slice(0, 4), head = n < 2 ? hl(pct([...ls].sort((a, b) => b.end - a.end)[0].end, 0), `One plan so far: ${say([...ls].sort((a, b) => b.end - a.end)[0].name)} is its largest ${lv === "s" ? "storm" : "branch"}`, "A second plan is needed before there is a change to show.")
    : picked && sel0 ? hl(sgnPts(sel0.d), `${say(sel0.name)} went from ${pct(sel0.pts[0].v, 0)} to ${pct(sel0.end, 0)} since ${t0}`, up !== sel0 && up.d > 0 ? `${say(up.name)} grew most, ${ptsf(up.d)}.` : dn.d < 0 ? `${say(dn.name)} fell most, ${ptsf(dn.d)}.` : "")
    : hl(sgnPts(up.d), `${say(up.name)} ${up.d > 0 ? "grew" : "changed"} most since ${t0}`, dn.d < 0 ? `${say(dn.name)} fell most, ${ptsf(dn.d)}.` : "");
  const scope = (lv !== "s" && S.storm != null ? `Only responses that answer ${esc(RISKS[S.storm])}. ` : lv === "s" && S.sel ? `Only responses on ${esc(selName(S.sel))}. ` : "") + (S.q ? `Only responses that match “${esc(S.q)}”. ` : "");
  const foot = scope + (view === "one" ? `In colour: ${picked ? "what the filters pick" + (hi.length > 1 && sel0 ? ", and the lines that moved most" : "") : "the lines that moved most, and the largest"}. Point at any line for its name. ` : `Grey dashes: ${o.refName}. `)
    + (reg ? `${view === "cty" ? "Each bar is a plan over its period. " : "Every year reads the plan then in force in each country, so the countries change over time. "}` : span ? "Each bar is a plan over the years it covers; dotted where no plan was in force. " : "");
  let body;
  if (view === "one") body = chartBox("his", (el, W) => hDraw(el, W, { ls, lv, span, y, dom, ticks, ns: reg, ann: hTurn(hi, reg ? " in a year" : " on the plan before", y === "chg") }));
  else if (view === "mini") {
    const refp = o.ref ? o.ref().filter(p => p.x0 >= dom[0] && p.x0 <= dom[1]) : [], rs = ls.map(l => !ord && refp.length > 1 ? { k: l.k, span: false, pts: refp.map(p => ({ ...p, v: hMean(p.sts, lv, l.k) || 0 })) } : null);
    const vs = ls.concat(rs.filter(Boolean)).flatMap(l => l.pts.map(p => y === "chg" ? p.v - l.pts[0].v : p.v)), max = Math.max(0.01, ...vs), min = Math.min(0, ...vs), mt = ord ? ticks : [[dom[0], String(dom[0])], [dom[1], String(dom[1])]];
    body = `<div class="minis">${ls.map((l, i) => `<div class="mini"><div class="mh"><i style="background:${l.base || l.col}"></i><span>${esc(l.name)}</span><b class="num">${y === "chg" ? ptsf(l.d) : pct(l.end, 0)}</b></div>${chartBox("hm" + i, (el, W) => hDraw(el, W, { ls: [{ ...l, hi: true, col: l.base || l.col }], lv, span, y, dom, ticks: mt, mini: true, max, min, ref: rs[i] }))}</div>`).join("")}</div>`;
  } else {   // a small chart a country, on the line the filters pick or the one that moved most
    const l = hi[0], cs = o.countries().map(c => { const eds = lineEds(c).filter(p => natRows(p).length >= P.min_n), q = planPoints(eds).map(p => ({ ...p, v: hVal(p.sts[0], lv, l.k) || 0 })); return { k: c.slug, pick: l.k, name: c.name, hi: true, col: l.base || l.col, pts: q }; }).filter(x => x.pts.length);
    cs.forEach(x => { x.end = x.pts[x.pts.length - 1].v; x.d = x.end - x.pts[0].v; }); cs.sort((a, b) => y === "chg" ? b.d - a.d : b.end - a.end);
    const ref = { k: l.k, span: false, pts: l.pts }, dm = [Math.min(dom[0], ...cs.map(x => x.pts[0].x0)), Math.max(dom[1], ...cs.map(x => x.pts[x.pts.length - 1].x1))], vs = cs.concat([ref]).flatMap(x => x.pts.map(p => y === "chg" ? p.v - x.pts[0].v : p.v));
    cs.forEach(x => x.pts.forEach(p => { p.x1 = Math.min(p.x1, dm[1]); }));
    body = `<p class="small"><b>${esc(l.name)}</b>, country by country, ${y === "chg" ? "largest rise" : "largest share"} first</p><div class="minis">${cs.map((x, i) => `<div class="mini"><div class="mh"><i style="background:${x.col}"></i><span>${esc(x.name)}</span><b class="num">${y === "chg" ? (x.pts.length > 1 ? ptsf(x.d) : "one plan") : pct(x.end, 0)}</b></div>${chartBox("hc" + i, (el, W) => hDraw(el, W, { ls: [x], lv, span: true, y, dom: dm, ticks: dm.map(v => [v, String(v)]), mini: true, max: Math.max(0.01, ...vs), min: Math.min(0, ...vs), ref, tip: (s, j) => hTip({ ...s, k: l.k, name: l.name }, j, lv, {}) }))}</div>`).join("")}</div>`;
  }
  return head + ctl + body + `<p class="note">${foot}Click a point for the policies behind it.</p>`;
}
// a country's plans as points: a plan runs from its first year to the end of its last, or until the next one starts
const planPoints = eds => eds.map((p, i) => { const nx = eds[i + 1], end = p.end + 1; return { x0: p.start, x1: nx && nx.start > p.start && nx.start < end ? nx.start : end, lab: `${p.start}–${p.end}`, title: p.title, plan: p.id, sts: [stat(p)] }; });
