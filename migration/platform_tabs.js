// The platform page, part 2: the three tabs. Regional overview and Country explorer share one order (filters; headline
// and three facts; risk or opportunity; the tree; orientation and urgency; plans and budgets; then Compare, Policies and
// History one click away). Every band is drawn again from the one selection state whenever anything changes; only the
// plan-year filter leaves History alone.
const YEARS = [2010, 2015, 2020, 2025];
const selOn = () => S.storm != null || !!S.sel || !!S.q;
function selText() { const a = []; if (S.sel) a.push(selName(S.sel)); if (S.storm != null) a.push(RISKS[S.storm]); if (S.q) a.push(`“${S.q}”`); return a.join(" · "); }
const leafName = k => { const l = LEAF[S.fw][k]; return l ? l.short || l.name : k; };
const mcomp = sts => sts.length === 1 ? sts[0].comp : meanMap(sts, s => s.comp);
const matt = sts => sts.length === 1 ? sts[0].att : gmean(sts, s => s.att);
function groupShares(m) { const out = {}; FW[S.fw].leaves.forEach(l => (out[l.g] = (out[l.g] || 0) + (m[l.k] || 0))); return out; }
const topGroup = st => { const g = groupShares(st.comp); return Object.keys(g).sort((a, b) => g[b] - g[a])[0]; };
const INCCOL = { HIC: "var(--gov)", UMIC: "var(--people)", LMIC: "var(--economy)", LIC: "var(--g-people)" };
const regCol = r => REGCOL[r] || (r === "Asia-Pacific" ? "var(--gold)" : r === "Comparators" ? "var(--storm)" : "var(--muted)");

// ---------- headline and three facts: the strongest finding, then scale, difference and change ----------
function factsFor(o) {   // own, ref, prev: lists of plan stats; refLabel, prevLabel, who: words for them
  const A = mcomp(o.own), B = o.ref.length ? mcomp(o.ref) : {}, C = o.prev && o.prev.length ? mcomp(o.prev) : null;
  const leaves = FW[S.fw].leaves.filter(l => !l.std);
  let best = null; leaves.forEach(l => { const d = (A[l.k] || 0) - (B[l.k] || 0); if (!best || Math.abs(d) > Math.abs(best.d)) best = { k: l.k, d }; });
  const top = leaves.reduce((a, l) => ((A[l.k] || 0) > (A[a.k] || 0) ? l : a), leaves[0]);
  let head, facts;
  if (selOn()) {
    const a = matt(o.own), b = o.ref.length ? matt(o.ref) : null, c = C ? matt(o.prev) : null;
    head = `${pct(a)} of ${o.who} answers ${selText()}`;
    facts = [{ v: pct(a), l: "of the responses answer it", n: selText() },
      { v: b == null ? "–" : ptsf(a - b), l: "against " + o.refLabel, n: b == null ? "" : pct(b) + " there" },
      { v: c == null ? "–" : ptsf(a - c), l: "since " + o.prevLabel, n: c == null ? "no earlier plan" : pct(c) + " then" }];
  } else {
    head = `${cap(o.whoShort)} ${o.own.length === 1 ? "gives" : "give"} ${leafName(best.k)} ${ptsf(best.d)} against ${o.refLabel}`;
    facts = [{ v: pct(A[top.k]), l: "on " + leafName(top.k), n: "the largest " + FW[S.fw].leaf },
      { v: ptsf(best.d), l: leafName(best.k) + " against " + o.refLabel, n: `${pct(A[best.k])} against ${pct(B[best.k])}` },
      { v: C ? ptsf((A[best.k] || 0) - (C[best.k] || 0)) : "–", l: leafName(best.k) + " since " + o.prevLabel, n: C ? pct(C[best.k]) + " then" : "no earlier plan" }];
  }
  return factsHtml({ eyebrow: o.eyebrow, head, sub: o.sub, facts });
}

// ---------- filter bars ----------
function fbar(kind) {
  const f = [], sel = (id, label, opts, on) => `<label class="fl${on ? " on" : ""}"><span>${label}</span><select data-f="${id}">${opts}</select></label>`;
  if (kind === "regional") {
    f.push(sel("region", "Region", ["All", ...P.regions].map(r => `<option value="${esc(r)}" ${S.region === r ? "selected" : ""}>${r === "All" ? "All countries" : (P.subs[r] ? "" : " ") + esc(r)}</option>`).join(""), S.region !== "Asia-Pacific"));
    f.push(mselHtml("inc", "Income", MSETS.inc(), S.inc), mselHtml("hd", "RHDR group", MSETS.hd(), S.hd));
  } else {
    const byR = {}; CTY.filter(c => c.plans.some(p => isNat(p) && natRows(p).length)).forEach(c => (byR[c.region] = byR[c.region] || []).push(c));
    f.push(sel("country", "Country", `<option value="">Pick a country</option>` + Object.entries(byR).map(([r, cs]) => `<optgroup label="${esc(r)}">${cs.map(c => `<option value="${c.slug}" ${S.c === c.slug ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</optgroup>`).join(""), !!S.c));
    if (S.c) { const c = SLUG[S.c], cur = curPlan(c);
      f.push(sel("plan", "Plan", editions(c).slice().reverse().map(p => `<option value="${p.id}" ${cur && cur.id === p.id ? "selected" : ""}>${p.start}–${p.end} ${esc(p.title.length > 40 ? p.title.slice(0, 39) + "…" : p.title)}${LATEST(c) === p ? " (latest)" : ""}</option>`).join(""), !!S.plan));
      f.push(sel("peers", "Compare with", Object.entries(PEERS).map(([k, v]) => `<option value="${k}" ${S.peers === k ? "selected" : ""}>${v}</option>`).join(""), S.peers !== "dev")); }
  }
  const allSrc = MSETS.src().map(o => o[0]);
  f.push(mselHtml("src", "Sources", MSETS.src(), S.src.size === allSrc.length ? null : S.src));
  f.push(sel("storm", "Storm", stormOpts(), S.storm != null), sel("branch", "Branch", branchOpts(), !!(S.sel && S.sel.fw === S.fw)));
  if (kind === "regional") f.push(sel("year", "Plan year", `<option value="">Latest plans</option>` + YEARS.slice().reverse().map(y => `<option value="${y}" ${S.year === y ? "selected" : ""}>In force in ${y}</option>`).join(""), !!S.year));
  f.push(`<label class="fl${S.q ? " on" : ""}"><span>Search</span><input type="search" value="${esc(S.q)}" placeholder="pension, care, skills"></label>`);
  const any = selOn() || S.inc || S.hd || S.year || S.lever;
  return f.join("") + selChip() + (any ? `<button type="button" class="clear" data-clear="all">Clear all</button>` : "");
}

// ---------- folds ----------
function fold(id, key, title, tease, body) {
  const d = $("#" + id); d.dataset.fold = key; d.open = S.open.has(key);
  d.innerHTML = `<summary><h2>${title}</h2><span class="tease">${tease}</span></summary>` + (d.open ? `<div class="fb">${body()}</div>` : "");
}
function minis(root, list) { $$("svg[data-mini]", root).forEach(svg => { const x = list[+svg.dataset.mini]; if (x && x.sts.length) tree(svg, x.sts, { mini: true }); }); }
function oakCard(x, i) {
  const g = groupShares(mcomp(x.sts)), tot = sum(Object.values(g)) || 1, tag = x.go ? "button" : "div";
  return `<${tag} ${x.go ? `type="button" data-go="${x.go}" data-plan="${x.plan || ""}"` : ""} class="oakc${x.me ? " me" : ""}"><b>${esc(x.label)}</b><svg data-mini="${i}" aria-hidden="true"></svg>
    <div class="stack">${FW[S.fw].groups.map(gr => `<i style="width:${100 * (g[gr.k] || 0) / tot}%;background:${gr.col}" title="${esc(gr.name)} ${pct((g[gr.k] || 0) / tot)}"></i>`).join("")}</div><small>${esc(x.sub)}</small></${tag}>`;
}
function groupLines(points, label) {   // points: [x, sts, note]; a line a group, and the selection's share when there is one
  const series = FW[S.fw].groups.map(gr => ({ name: gr.name, col: gr.col, pts: points.filter(p => p[1].length).map(p => [p[0], groupShares(mcomp(p[1]))[gr.k] || 0, p[2]]) }));
  if (selOn()) series.push({ name: selText(), col: "var(--gold)", bold: true, dash: true, pts: points.filter(p => p[1].length).map(p => [p[0], matt(p[1]), p[2]]) });
  return linesSvg({ series, label });
}

// ---------- the compact table beside the tree: opens when a bough or a cloud is picked ----------
function side(id, html) { const a = $("#" + id + "-side"), on = !!html; a.hidden = !on; $("#" + id + "-tg").classList.toggle("open", on); a.innerHTML = html || ""; }
const sideHead = sub => `<button type="button" class="x" data-clear="pick" aria-label="Close">×</button><div><span class="eyebrow">${esc(S.storm != null && !S.sel ? "Storm" : S.sel ? FW[S.sel.fw].name + " " + (S.sel.t === "g" ? FW[S.sel.fw].group : FW[S.sel.fw].leaf) : "")}</span><h3>${esc(selText())}</h3><p class="muted">${sub}</p></div>`;
const sideLevers = sts => { const r = leverRank(sts).slice(0, 5); return r.length ? `<span class="eyebrow">Levers used most</span><div class="lv">${r.map(a => `<button type="button" class="lev" data-lever="${a.k}" aria-pressed="${S.lever === a.k}"><span>${esc(LVR[a.k].lever)}</span><small>${a.n} ${a.n === 1 ? "country" : "countries"}</small></button>`).join("")}</div>` : ""; };
function sideRegional(sts) {
  if (!selOn() || S.q && !S.sel && S.storm == null) return "";
  const L = live(sts).sort((a, b) => b.att - a.att), mx = Math.max(0.01, ...L.map(s => s.att)), top = L.slice(0, 10);
  let fr = ""; if (S.storm != null) { const f = frameCount(sts, S.storm); if (f.N) fr = `<p>${f.risk} of ${f.N} plans name it as a risk; ${f.o} also see an opportunity.</p>`; }
  return sideHead(`${pct(gmean(sts, s => s.att))} of the average plan`) + fr + `<span class="eyebrow">Share of each plan</span><table>${top.map(s => `<tr data-go="${s.c.slug}"><td>${esc(s.c.name)}</td><td class="num">${pct(s.att)}</td><td class="b"><span class="mbar" style="width:${100 * s.att / mx}%"></span></td></tr>`).join("")}</table>`
    + (L.length > 10 ? `<p class="note">and ${L.length - 10} more; all are in Compare, below.</p>` : "") + sideLevers(sts);
}
function sideCountry(c, own, peers, psts) {
  if (!selOn() || S.q && !S.sel && S.storm == null) return "";
  const rows = [own, ...live(psts)].sort((a, b) => b.att - a.att), mx = Math.max(0.01, ...rows.map(s => s.att));
  POL.side = own.M.slice(0, 6);
  let fr = ""; if (S.storm != null) { const f = framing(own, S.storm); fr = f ? `<p>The plan ${f === "opp" ? "also sees an opportunity in it" : f === "risk" ? "names it only as a risk" : "does not name it"}.</p>` : ""; }
  return sideHead(`${pct(own.att)} of the plan, against ${pct(gmean(psts, s => s.att))} for its peers`) + fr
    + `<span class="eyebrow">Against its peers</span><table>${rows.map(s => `<tr class="${s === own ? "me" : ""}" data-go="${s.c.slug}"${s.p !== LATEST(s.c) ? ` data-plan="${s.p.id}"` : ""}><td>${esc(s.c.name)}</td><td class="num">${pct(s.att)}</td><td class="b"><span class="mbar" style="width:${100 * s.att / mx}%"></span></td></tr>`).join("")}</table>`
    + (POL.side.length ? `<span class="eyebrow">In the plan (${own.M.length})</span><table>${POL.side.map((r, i) => `<tr data-row="side:${i}"><td>${esc(r[1])}</td></tr>`).join("")}</table>` : "") + sideLevers([own]);
}

// ---------- timelines: plans as bars on a year axis ----------
const TL0 = 2000, TL1 = 2040, tx = y => 100 * (Math.max(TL0, Math.min(TL1, y)) - TL0) / (TL1 - TL0);
function tlAxis(nowLine) {
  let h = ""; for (let y = TL0; y <= TL1; y += 5) h += `<span class="tk${y === TL1 ? " end" : ""}" style="left:${tx(y)}%">${y}</span>`;
  return `<div class="tl-r tl-ax"><div></div><div class="tr">${h}${nowLine != null ? `<i class="now" style="left:${tx(nowLine)}%"></i>` : ""}</div></div>`;
}
function lanes(ps) { const rows = []; ps.forEach(p => { let r = rows.find(r => r[r.length - 1].end < p.start); if (!r) rows.push(r = []); r.push(p); }); return rows; }
const tlBar = (p, cls, tip, label, go, bg) => `<button type="button" class="tlb ${cls}" style="${bg ? "background:" + bg + ";" : ""}left:${tx(p.start)}%;width:${Math.max(0.9, tx(p.end + 1) - tx(p.start))}%" data-go="${go}" data-plan="${p.id}" data-tip="${esc(tip)}">${esc(label)}</button>`;
function countryTimeline(c, cur) {
  const nat = editions(c), sel = selOn(), lab = { sector: "Sector plans", unga: "UN General Assembly", budget: "Budget years" };
  const natRowsHtml = lanes(nat).map((ln, i) => `<div class="tl-r"><div class="tl-l">${i ? "" : "National plans"}</div><div class="tr">${ln.map(p => { const st = stat(p);
    return tlBar(p, (p === cur ? "me" : "") + (st.thin ? " thin" : ""), `${p.title}, ${p.start}–${p.end}: ${st.nat} responses${sel ? `; ${pct(st.att)} on ${selText()}` : ""}${p.doc_type === "vision" ? " (long-term vision)" : ""}`, `${p.start}–${String(p.end).slice(2)}${sel ? " · " + pct(st.att, 0) : ""}`, c.slug); }).join("")}</div></div>`).join("");
  const other = ["sector", "unga", "budget"].map(t => { const ps = c.plans.filter(p => p.doc_type === t && (BYPLAN.get(p.i) || p.n)); if (!ps.length) return "";
    return `<div class="tl-r"><div class="tl-l">${lab[t]}</div><div class="tr">${ps.map(p => `<i class="tld ${t}" style="left:${tx(p.start)}%;width:${Math.max(0.5, tx(p.end + 1) - tx(p.start))}%" data-tip="${esc(p.title)}, ${p.start}–${p.end}: ${p.n} entries"></i>`).join("")}</div></div>`; }).join("");
  return `<div class="tl">${tlAxis(2026)}${natRowsHtml}${other}</div>`;
}
function regionalTimeline(sts) {
  const L = [...sts].sort((a, b) => (a.c.region > b.c.region ? 1 : a.c.region < b.c.region ? -1 : a.c.name.localeCompare(b.c.name))), sel = selOn();
  const mx = sel ? Math.max(0.01, ...L.map(s => s.att)) : 1;
  return `<div class="tl">${tlAxis(S.year || null)}${L.map(s => `<div class="tl-r"><div class="tl-l"><button type="button" data-go="${s.c.slug}">${esc(s.c.name)}</button></div><div class="tr">${editions(s.c).map(p => { const q = stat(p), on = p === s.p;
    return tlBar(p, (on ? "in" : "") + (q.thin ? " thin" : "") + (p.doc_type === "vision" ? " vis" : ""), `${s.c.name}: ${p.title}, ${p.start}–${p.end}${sel ? `; ${pct(q.att)} on ${selText()}` : ""}`, "", s.c.slug, sel ? mixTo("var(--gold)", q.att / mx) : ""); }).join("")}</div></div>`).join("")}</div>`;
}

// ---------- Regional overview ----------
function regionalPool(year) { return pool(S.region, year, true).map(p => stat(p)); }
function renderRegional(el) {
  if (!el.dataset.built) {
    el.dataset.built = 1;
    el.innerHTML = `<div class="fbar" id="rg-f"></div><div id="rg-top"></div>
      <div class="band"><div class="bh"><h2>Risk or opportunity</h2><p>How each plan reads a storm. Pick one to filter the page.</p></div><div id="rg-fr"></div></div>
      <div class="band"><div class="bh"><h2 id="rg-th">The tree</h2><p id="rg-tp"></p></div><div class="treegrid" id="rg-tg"><div class="treebox"><svg id="rg-tree" role="img" aria-label="The response tree"></svg></div><aside class="side" id="rg-side" hidden></aside></div><p class="note" id="rg-tn"></p></div>
      <div id="rg-ind"></div><div class="band" id="rg-bud"></div>
      <details class="fold" id="rg-cmp"></details><details class="fold" id="rg-polf"></details><details class="fold" id="rg-his"></details>`;
  }
  $("#rg-f").innerHTML = fbar("regional");
  const sts = regionalPool(S.year), L = live(sts), name = S.region === "All" ? "all countries" : S.region;
  if (!sts.length) { $("#rg-top").innerHTML = `<p class="note">No country fits these filters.</p>`; return; }
  const out = S.region === "All" ? pool("Comparators", S.year, true).map(p => stat(p)) : pool("All", S.year, true).filter(p => !inRegion(CTY[p.c], S.region)).map(p => stat(p));
  const inAP = S.region === "All" ? pool("Asia-Pacific", S.year, true).map(p => stat(p)) : sts;
  const prevY = S.year && S.year <= 2015 ? 2010 : 2015, prev = regionalPool(prevY);
  let sub = ""; if (S.storm != null) { const f = frameCount(sts, S.storm); if (f.N) sub = `${f.risk} of ${f.N} plans name ${RISKS[S.storm].toLowerCase()} as a risk; ${f.o} also see an opportunity in it.`; }
  $("#rg-top").innerHTML = factsFor({ own: inAP, ref: out, refLabel: S.region === "All" ? "the comparators" : "other countries", prev, prevLabel: "plans of " + prevY,
    who: S.region === "All" ? "the average Asia-Pacific plan" : `the average ${S.region} plan`, whoShort: S.region === "All" ? "Asia-Pacific plans" : S.region + " plans",
    eyebrow: `${S.region === "All" ? "All countries" : S.region} · ${L.length} countries · ${S.year ? "plans in force in " + S.year : "latest national plans"}`, sub });
  // risk or opportunity, a dot a sub-region (or income group inside a sub-region)
  const subs = S.region === "All" ? ["Asia-Pacific", "Comparators"] : P.subs[S.region];
  const groups = subs ? subs.map(g => ({ name: g, sts: sts.filter(s => inRegion(s.c, g)), col: regCol(g) })) : Object.keys(INC).map(k => ({ name: INC[k], sts: sts.filter(s => s.c.inc === k), col: INCCOL[k] })).filter(g => g.sts.length);
  $("#rg-fr").innerHTML = framingHtml(sts, groups, null, name) + `<div class="key">${groups.map(g => `<span><i style="background:${g.col}"></i>${esc(g.name)}</span>`).join("")}<span>Bars: share of plans; a plan can be on both sides. Hollow dot: names it as a risk. Filled dot: also an opportunity.</span></div>`;
  // the tree
  $("#rg-th").textContent = selOn() ? "The tree: " + selText() : "The tree";
  $("#rg-tp").textContent = `${FW[S.fw].name} · foliage is the share of the average plan, each country counted once`;
  tree($("#rg-tree"), sts);
  side("rg", sideRegional(sts));
  const thin = sts.filter(s => s.thin).length;
  $("#rg-tn").textContent = `${L.length} countries${thin ? `; ${thin} thin plans (under ${P.min_n} responses) left out of the means` : ""}. Click a bough or a cloud for its table; click it again to clear.`;
  $("#rg-ind").innerHTML = indexStrips(sts, { sts, label: S.region === "All" ? "Mean" : S.region });
  $("#rg-bud").innerHTML = budgetBand(sts);
  // one click away
  const sel = selOn();
  fold("rg-cmp", "cmp", "Compare", sel ? (() => { const t = [...L].sort((a, b) => b.att - a.att)[0]; return t ? `Highest: ${esc(t.c.name)}, ${pct(t.att)} of its plan` : ""; })() : `Map, context and portfolio of ${L.length} countries`, () => regionalCompare(sts));
  const rank = leverRank(sts), nr = sum(sts.map(s => s.M.length));
  fold("rg-polf", "pol", "Policies", `${nr.toLocaleString()} responses${rank[0] ? " · most used lever: " + esc(LVR[rank[0].k].lever) : ""}`, () => `<div id="rg-pol">${policiesHtml(sts, "rg")}</div>`);
  const hs = YEARS.map(y => [y, regionalPool(y)]);
  if (S.same) { const keep = new Set(hs.map(h => new Set(h[1].map(s => s.c.slug))).reduce((a, b) => new Set([...a].filter(x => b.has(x))))); hs.forEach(h => (h[1] = h[1].filter(s => keep.has(s.c.slug)))); }
  const g0 = groupShares(mcomp(hs[0][1])), g1 = groupShares(mcomp(hs[3][1])), grow = FW[S.fw].groups.map(g => [g, (g1[g.k] || 0) - (g0[g.k] || 0)]).sort((a, b) => b[1] - a[1])[0];
  fold("rg-his", "his", "History and timeline", hs[0][1].length && hs[3][1].length ? `${esc(grow[0].name)} grew most since 2010, ${ptsf(grow[1])}` : "Plans in force in 2010, 2015, 2020 and 2025", () => {
    const list = hs.map(([y, s]) => ({ label: String(y), sts: live(s).length ? s : [], sub: `${live(s).length} countries` }));
    setTimeout(() => minis($("#rg-his"), list));
    return `<div class="sub"><div class="bh"><h3>The tree in plans in force each year</h3><div class="seg sm"><button type="button" data-set="same=false" aria-pressed="${!S.same}">All countries</button><button type="button" data-set="same=true" aria-pressed="${S.same}">Same countries each year</button></div></div>
      <div class="oaks">${list.map(oakCard).join("")}</div></div>
      <div class="sub"><div class="bh"><h3>Share of the average plan</h3><p>The plan-year filter does not move this chart.</p></div>${groupLines(hs.map(([y, s]) => [y, s, live(s).length + " countries"]), "Shares by year")}</div>
      <div class="sub"><div class="bh"><h3>Every country's national plans</h3><p>${selOn() ? "Darker: more of the plan on " + esc(selText()) + ". " : ""}Outlined: the plan read above. Click one to open it.</p></div>${regionalTimeline(sts)}</div>`;
  });
  stars(regionalStars());
}
function budgetBand(sts, own) {
  return `<div class="bh"><h2>Plans and budgets</h2><div class="seg sm"><button type="button" data-set="sub=false" aria-pressed="${!S.sub}">Pillars</button><button type="button" data-set="sub=true" aria-pressed="${S.sub}">Subpillars</button></div></div>` + budgetHtml(sts, own);
}
function regionalCompare(sts) {
  const L = live(sts), sel = selOn(), maxA = Math.max(0.01, ...L.map(s => s.att)), mf = gmean(sts, s => s.fot), mu = gmean(sts, s => s.urg);
  const layers = [["lead", sel ? "Share" : "Leading branch"], ["fot", "Orientation"], ["urg", "Urgency"]].concat(S.storm != null ? [["opp", "Risk or opportunity"]] : []);
  const lay = layers.some(l => l[0] === S.layer) ? S.layer : "lead";
  const FR = { opp: ["var(--gold)", "also an opportunity"], risk: ["var(--storm)", "risk only"], none: ["color-mix(in oklab, var(--muted) 40%, var(--surface))", "not named"] };
  const fill = s => lay === "fot" ? diverge(s.fot, mf, 0.4) : lay === "urg" ? diverge(s.urg, mu, 0.3) : lay === "opp" ? (FR[framing(s, S.storm)] || ["color-mix(in oklab, var(--muted) 18%, var(--surface))"])[0]
    : sel ? mixTo("var(--gold)", s.att / maxA) : GRP[S.fw][topGroup(s)].col;
  const tip = s => (lay === "fot" ? "orientation " + (s.fot == null ? "not read" : s.fot.toFixed(2)) : lay === "urg" ? "urgency " + (s.urg == null ? "not read" : s.urg.toFixed(2)) : lay === "opp" ? (FR[framing(s, S.storm)] || [0, "not read for this plan"])[1]
    : sel ? pct(s.att) + " of the plan" : "leads on " + GRP[S.fw][topGroup(s)].name) + (s.thin ? " (thin plan)" : "");
  const map = `<div class="mapbox">${mapSvg(sts, { fill, tip })}<div class="seg sm">${layers.map(([k, t]) => `<button type="button" data-set="layer=${k}" aria-pressed="${lay === k}">${t}</button>`).join("")}</div>
    <div class="zoom"><button type="button" class="ibtn" data-zoom="0.7" aria-label="Zoom in">+</button><button type="button" class="ibtn" data-zoom="1.4" aria-label="Zoom out">−</button></div></div>`;
  // context: where a country stands against how much of its plan answers the selection
  const th = S.storm != null ? P.themes.find(t => t.id === "risk:" + RISKS[S.storm]) : null;
  const xk = S.xk === "storm" && !th ? "rhdr" : S.xk;
  const xOf = s => xk === "rhdr" ? s.c.hd : xk === "gdp" ? (gdpOf(s.c) || [null])[0] : th && P.ctx[s.c.slug] && P.ctx[s.c.slug][th.exposure] ? P.ctx[s.c.slug][th.exposure][0] : null;
  const xl = xk === "rhdr" ? "RHDR value" : xk === "gdp" ? "Income per person (PPP, log scale)" : th.exposure_label || th.exposure;
  const xopts = [["storm", th ? "Exposure: " + (th.exposure_label || th.exposure) : "Exposure to the storm picked"], ["rhdr", "RHDR value"], ["gdp", "Income per person"]];
  const scatter = sel ? scatterSvg({ pts: sts.map(s => ({ x: xOf(s), y: s.att, name: s.c.name, slug: s.c.slug, col: regCol(s.c.region), dim: s.thin })), logx: xk === "gdp",
    xl, yl: "Share of the plan on " + selText(), fmtx: xk === "gdp" ? money : v => (Math.abs(v) >= 100 ? Math.round(v) : +v.toFixed(Math.abs(v) < 1 ? 3 : 1)).toString(), fmty: v => pct(v, 0),
    note: xk === "storm" || (S.xk === "storm" && th) ? `Exposure: ${th.exposure_label || th.exposure}${th.src ? " (" + th.src + ")" : ""}.` : xk === "gdp" ? "Income: World Bank, GDP per person at PPP." : "RHDR value: UNDP." })
    : `<p class="note">Pick a storm or a bough to plot its share of each plan against the country's context.</p>`;
  const sorted = [...sts].sort((a, b) => (a.c.region > b.c.region ? 1 : a.c.region < b.c.region ? -1 : a.c.name.localeCompare(b.c.name)));
  const it = items(), all = pool("All", S.year, false).map(p => stat(p));
  return `<div class="cols"><div class="sub"><div class="bh"><h3>Map</h3><p>Click a country to open it.</p></div>${map}</div>
    <div class="sub"><div class="bh"><h3>Context</h3><label class="fl"><span>Across</span><select data-f="xk">${xopts.map(([k, t]) => `<option value="${k}" ${S.xk === k ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label></div>${scatter}</div></div>
    <div class="sub"><div class="bh"><h3>Portfolio</h3><p>Share of each plan by ${esc(it.level)}${it.pick ? "; click a column to filter" : ""}.</p></div>${heatHtml(sorted, it, { avg: [{ label: S.region === "All" ? "All countries" : S.region, sts }, ...(S.region === "All" ? [] : [{ label: "All countries", sts: all }])] })}</div>`;
}
function regionalStars() {
  const M = P.messages || {}, out = [], R = (M.regions || {})[S.region];
  if (R) out.push({ e: S.region, t: R.h, h: `<ul>${R.b.map(b => `<li>${esc(b)}</li>`).join("")}</ul>` });
  (M.cross || []).forEach(m => out.push({ e: "Asia-Pacific against the comparators", t: m.h, h: `<p><b class="num">${esc(m.k)}</b> ${esc(m.kl)}</p><p>${esc(m.t)}</p>` }));
  return out;
}

// ---------- Country explorer ----------
const PEERS = { dev: "Similar development level", region: "Same sub-region", income: "Same income group", stage: "Same income level, earlier plans", custom: "My own pick" };
const editions = c => c.plans.filter(p => isNat(p) && natRows(p).length).sort((a, b) => a.start - b.start || a.end - b.end);
function curPlan(c) { const p = S.plan && PID[S.plan]; if (p && CTY[p.c] === c) return p; const e = editions(c); return LATEST(c) || e[e.length - 1] || null; }
function devDist(a, b) {   // development level: the RHDR value and income per person, on comparable scales
  const ga = gdpOf(a), gb = gdpOf(b); if (a.hd == null || b.hd == null || !ga || !gb) return Infinity;
  return Math.hypot((a.hd - b.hd) / 0.08, Math.log(ga[0] / gb[0]) / 0.5);
}
function peersOf(c) {
  const ok = x => x !== c && LATEST(x) && natRows(LATEST(x)).length >= P.min_n, cand = CTY.filter(ok), g = gdpOf(c);
  const tag = x => `RHDR ${x.hd == null ? "–" : x.hd.toFixed(3)} · ${money((gdpOf(x) || [null])[0])}`;
  const near = xs => xs.map(x => ({ x, d: devDist(c, x) })).sort((a, b) => a.d - b.d).map(o => o.x);
  if (S.peers === "custom") return S.custom.map(s => SLUG[s]).filter(x => x && x !== c && LATEST(x)).map(x => ({ c: x, p: LATEST(x), why: "your pick" }));
  if (S.peers === "region") return near(cand.filter(x => x.region === c.region)).map(x => ({ c: x, p: LATEST(x), why: x.region }));
  if (S.peers === "income") return near(cand.filter(x => x.inc === c.inc)).slice(0, 8).map(x => ({ c: x, p: LATEST(x), why: INC[x.inc] + " · " + tag(x) }));
  if (S.peers === "stage" && g) {   // plans other countries wrote when their income per person was close to this country's today
    const out = [];
    CTY.forEach(x => { if (x === c) return; let best = null;
      editions(x).forEach(p => { if (natRows(p).length < P.min_n) return; const gx = gdpOf(x, p.start); if (!gx || gx[1] < p.start - 2) return; const d = Math.abs(Math.log(gx[0] / g[0]));
        if (d < 0.3 && (!best || d < best.d)) best = { c: x, p, d, why: `${p.start}–${p.end} plan, income then ${money(gx[0])}` }; });
      if (best) out.push(best); });
    return out.sort((a, b) => a.d - b.d).slice(0, 6);
  }
  return near(cand).slice(0, 6).map(x => ({ c: x, p: LATEST(x), why: tag(x) }));
}
function renderCountry(el) {
  if (!el.dataset.built) {
    el.dataset.built = 1;
    el.innerHTML = `<div class="fbar" id="ct-f"></div><div id="ct-pick"></div><div id="ct-body" class="wrap" style="padding-right:0"><div id="ct-top"></div>
      <div class="band"><div class="bh"><h2>Timeline</h2><p id="ct-tlp">Every plan we read. Click a national plan to read it.</p></div><div id="ct-tl"></div></div>
      <div class="band"><div class="bh"><h2>Risk or opportunity</h2><p id="ct-frp"></p></div><div id="ct-fr"></div></div>
      <div class="band"><div class="bh"><h2 id="ct-th">The tree</h2><p id="ct-tp"></p></div><div class="treegrid" id="ct-tg"><div class="treebox"><svg id="ct-tree" role="img" aria-label="The plan's tree"></svg></div><aside class="side" id="ct-side" hidden></aside></div><p class="note" id="ct-tn"></p>
        <div class="sub"><div class="bh"><h3>Plan by plan</h3><p id="ct-tbp"></p></div><div id="ct-tab"></div></div></div>
      <div id="ct-ind"></div><div class="band" id="ct-bud"></div>
      <details class="fold" id="ct-cmp"></details><details class="fold" id="ct-polf"></details><details class="fold" id="ct-his"></details></div>`;
  }
  $("#ct-f").innerHTML = fbar("country");
  const c = S.c && SLUG[S.c], p = c && curPlan(c);
  $("#ct-body").hidden = !p;
  if (!p) {   // no country is picked for the reader
    const byR = {}; CTY.filter(x => editions(x).length).forEach(x => (byR[x.region] = byR[x.region] || []).push(x));
    $("#ct-pick").innerHTML = `<div class="band"><div class="bh"><h2>Pick a country</h2><p>${CTY.filter(x => editions(x).length).length} countries with a national plan</p></div>
      ${Object.entries(byR).map(([r, cs]) => `<div class="sub"><span class="eyebrow">${esc(r)}</span><div class="peers">${cs.map(x => `<button type="button" class="peer" data-go="${x.slug}"><b>${esc(x.name)}</b><span>${esc(INC[x.inc] || "")}</span></button>`).join("")}</div></div>`).join("")}</div>`;
    stars([]); return;
  }
  $("#ct-pick").innerHTML = "";
  const own = stat(p), peers = peersOf(c), psts = peers.map(x => stat(x.p)), eds = editions(c), pi = eds.indexOf(p), prevP = pi > 0 ? eds[pi - 1] : null;
  let sub = ""; if (S.storm != null) { const f = framing(own, S.storm); sub = f === "opp" ? `The plan also sees an opportunity in ${RISKS[S.storm].toLowerCase()}: ${oppText(own, S.storm)}` : f === "risk" ? `The plan names ${RISKS[S.storm].toLowerCase()} only as a risk.` : f === "none" ? `The plan does not name ${RISKS[S.storm].toLowerCase()}.` : ""; }
  $("#ct-top").innerHTML = factsFor({ own: [own], ref: live(psts), refLabel: "its peers", prev: prevP ? [stat(prevP)] : [], prevLabel: prevP ? `the ${prevP.start}–${prevP.end} plan` : "the last plan",
    who: c.name + "'s plan", whoShort: c.name, eyebrow: `${c.name} · ${p.title} · ${p.start}–${p.end}${own.thin ? " · thin plan" : ""}`, sub });
  $("#ct-tl").innerHTML = countryTimeline(c, p);
  // risk or opportunity: the plan's own reading, the peers' bars and the peers' and region's balance as dots
  const reg = pool(c.region, null).map(q => stat(q));
  $("#ct-frp").textContent = `${c.name}'s reading of each storm, against its peers.`;
  $("#ct-fr").innerHTML = framingHtml(psts, [{ name: "Peers", sts: psts, col: "var(--gov)" }, { name: c.region, sts: reg, col: regCol(c.region) }], own, "peers")
    + `<div class="key"><span><i style="background:var(--gov)"></i>Peers</span><span><i style="background:${regCol(c.region)}"></i>${esc(c.region)}</span><span>Bars: the peers' plans. Tag: this plan. Pressing: share of the plan's responses on the storm described as pressing or a crisis.</span></div>`;
  $("#ct-th").textContent = selOn() ? "The tree: " + selText() : "The tree";
  $("#ct-tp").textContent = `${FW[S.fw].name} · foliage is the share of this plan's responses`;
  tree($("#ct-tree"), [own]);
  side("ct", sideCountry(c, own, peers, psts));
  $("#ct-tn").textContent = `A bough is full where the plan gives it at least the all-country share; dots mark the rest. Click a bough or a cloud for its table.`;
  const it = items(), est = eds.map(q => stat(q));
  $("#ct-tbp").textContent = `Share of each national plan by ${it.level}.`;
  $("#ct-tab").innerHTML = heatHtml(est, it, { plan: true, mePlan: p.id, avg: [{ label: "Peers", sts: psts }] });
  const all = pool("All", null).map(q => stat(q)).map(s => (s.c === c ? own : s));
  if (!all.includes(own)) all.push(own);
  $("#ct-ind").innerHTML = indexStrips(all, { sts: psts, label: "Peers" }, c.slug, new Set(peers.map(x => x.c.slug)));
  $("#ct-bud").innerHTML = budgetBand([own], own);
  // one click away
  const gaps = gapRows(own, psts, it), g0 = gaps.filter(g => g.k).sort((a, b) => Math.abs(b.d) - Math.abs(a.d))[0];
  fold("ct-cmp", "cmp", "Compare", `${peers.length} peers: ${esc(peers.slice(0, 4).map(x => x.c.name).join(", "))}${peers.length > 4 ? "…" : ""}${g0 ? ` · widest gap ${esc(g0.name)} ${ptsf(g0.d)}` : ""}`, () => countryCompare(c, own, peers, psts, gaps));
  const rank = leverRank([own]);
  fold("ct-polf", "pol", "Policies", `${own.M.length.toLocaleString()} responses${rank[0] ? " · most used lever: " + esc(LVR[rank[0].k].lever) : ""}`, () => `<div id="ct-pol">${policiesHtml([own], "ct")}</div>`);
  fold("ct-his", "his", "History", `${eds.length} national plan${eds.length === 1 ? "" : "s"}, ${eds[0].start}–${eds[eds.length - 1].end}`, () => {
    const list = eds.slice(-6).map(q => ({ label: `${q.start}–${q.end}`, sts: [stat(q)], sub: q.title.length > 34 ? q.title.slice(0, 33) + "…" : q.title, go: c.slug, plan: q.id, me: q === p }));
    setTimeout(() => minis($("#ct-his"), list));
    return `<div class="sub"><div class="bh"><h3>The tree, plan by plan</h3><p>Click one to read it.</p></div><div class="oaks">${list.map(oakCard).join("")}</div></div>
      <div class="sub"><div class="bh"><h3>Share of each plan</h3></div>${groupLines(eds.map(q => [q.start, [stat(q)], q.title]), "Shares by plan")}</div>`;
  });
  const K = D.kmsg[c.slug];
  stars(K && K.plan === p.id ? K.messages.map(m => ({ e: `${c.name} · key message`, t: m.title, h: `<p>${esc(m.sentence || "")}</p>${m.card ? `<p>${esc(m.card)}</p>` : ""}${m.gap ? `<p class="muted"><b>Gap.</b> ${esc(m.gap)}</p>` : ""}${(m.evidence || []).length ? `<ul>${m.evidence.slice(0, 5).map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}<p class="note">Written by the model from this plan's responses; advantages are read from the plan, not from outside data.</p>` })) : []);
}
function gapRows(own, psts, it) {
  const a = shares(own, it), b = meanMap(psts, s => shares(s, it));
  return it.list.map(x => ({ k: x.k, name: x.name, col: x.col, a: a[x.k] || 0, b: b[x.k] || 0, d: (a[x.k] || 0) - (b[x.k] || 0) }));
}
function countryCompare(c, own, peers, psts, gaps) {
  const it = items(), mx = Math.max(0.05, ...gaps.flatMap(g => [g.a, g.b])) * 1.1, l = v => 100 * v / mx;
  const others = CTY.filter(x => x !== c && LATEST(x) && !peers.some(y => y.c === x));
  const chips = `<div class="peers">${peers.map(x => `<span class="peer"><button type="button" data-go="${x.c.slug}"${x.p !== LATEST(x.c) ? ` data-plan="${x.p.id}"` : ""}><b>${esc(x.c.name)}</b></button><span>${esc(x.why)}</span><button type="button" data-peer="${x.c.slug}" aria-label="Leave ${esc(x.c.name)} out">×</button></span>`).join("")}
    <label class="fl"><span>Add</span><select data-f="addpeer"><option value="">a country</option>${others.map(x => `<option value="${x.slug}">${esc(x.name)}</option>`).join("")}</select></label></div>`;
  const bars = `<div class="db"><div class="db-row h"><div>${esc(cap(it.level))}</div><div class="key"><span><i style="border:2.5px solid var(--ink);background:var(--surface)"></i>${esc(c.name)}</span><span><i style="background:var(--ink)"></i>peers' mean</span></div><div style="text-align:right">${esc(c.name)} − peers</div></div>`
    + gaps.map(g => `<div class="db-row${it.pick ? " click" : ""}" ${it.pick ? `data-sel="${g.k}"` : ""}><div class="db-l"><i style="background:${g.col}"></i><span>${esc(g.name)}</span></div>
      <div class="db-t"><span class="ln" style="left:${l(Math.min(g.a, g.b))}%;width:${Math.abs(l(g.a) - l(g.b))}%"></span><span class="a" style="left:${l(g.a)}%;border-color:${g.col}" data-tip="${esc(c.name)}: ${pct(g.a)}"></span><span class="b" style="left:${l(g.b)}%;background:${g.col}" data-tip="Peers: ${pct(g.b)}"></span></div>
      <div class="db-g ${g.d >= 0 ? "up" : "dn"}">${ptsf(g.d)}</div></div>`).join("") + `</div>`;
  // levers the peers use that this plan does not, with their own responses as examples; when the peers have few, the
  // same for every other country, so a narrow selection still shows options
  const mine = new Set(own.M.map(r => r[5]).filter(Boolean));
  const missing = sts => { const acc = {};
    sts.forEach(s => { const seen = {}; s.M.forEach(r => { if (r[5] && !mine.has(r[5])) (seen[r[5]] = seen[r[5]] || []).push(r); });
      for (const k in seen) { const a = (acc[k] = acc[k] || { k, n: 0, sh: 0, rows: [] }); a.n++; a.sh += seen[k].length / (s.n || 1) / sts.length; a.rows.push(...seen[k].slice(0, 2)); } });
    return Object.values(acc).filter(a => LVR[a.k]).sort((a, b) => b.n - a.n || b.sh - a.sh); };
  const fromPeers = missing(psts).slice(0, 10), seen = new Set(fromPeers.map(a => a.k));
  const rest = live(pool("All", null).map(q => stat(q))).filter(s => s.c !== c && !peers.some(x => x.c === s.c.slug || x.c === s.c));
  const fromAll = fromPeers.length >= 6 ? [] : missing(rest).filter(a => !seen.has(a.k) && a.n >= 2).slice(0, 8 - Math.min(4, fromPeers.length));
  POL.gap = []; const ex = r => { POL.gap.push(r); const q = PLN[r[0]]; return `<button type="button" class="btn" style="text-align:left" data-row="gap:${POL.gap.length - 1}"><b>${esc(r[1])}</b>${r[15][1] ? `<blockquote>${esc(String(r[15][1]).slice(0, 260))}${String(r[15][1]).length > 260 ? "…" : ""}</blockquote>` : ""}<cite>${esc(CTY[q.c].name)} · ${esc(q.title)} ${q.start}–${q.end}</cite></button>`; };
  const gl = (xs, N, who) => `<div class="gaplist">${xs.map(a => `<details class="gap"><summary><span>${esc(LVR[a.k].lever)}</span><small>${a.n} of ${N} ${who}</small><small>${pct(a.sh)} of their plans</small></summary><div class="ex">${a.rows.slice(0, 3).map(ex).join("")}</div></details>`).join("")}</div>`;
  const list = (fromPeers.length ? gl(fromPeers, psts.length, "peers") : `<p class="note">The peers use no lever that this plan leaves out${selOn() ? " in this selection" : ""}.</p>`)
    + (fromAll.length ? `<span class="eyebrow">Also in other countries' plans</span>` + gl(fromAll, rest.length, "countries") : "");
  return `<div class="sub"><div class="bh"><h3>Compared with</h3><p>${esc(PEERS[S.peers])}. Change it in the filter bar, or leave a country out.</p></div>${chips}</div>
    <div class="cols"><div class="sub"><div class="bh"><h3>Where the plan differs</h3><p>Share of the plan${selOn() ? " on " + esc(selText()) : ""}.</p></div>${bars}</div>
    <div class="sub"><div class="bh"><h3>What peers do that this plan does not</h3><p>Levers in the peers' plans${selOn() ? " for this selection" : ""}; open one for examples.</p></div>${list}</div></div>`;
}

// ---------- Methodology: six steps, Thailand's latest national plan as the example, ending on the mother tree ----------
function renderMethod(el) {
  stars([]);
  const th = SLUG.thailand, tp = th && LATEST(th), tr = tp ? natRows(tp) : [], ts = tp ? stat(tp, NOF) : null;
  const n = t => PLN.filter(p => (t === "nat" ? isNat(p) : p.doc_type === t)).length, nt = t => th ? th.plans.filter(p => (t === "nat" ? isNat(p) : p.doc_type === t)).length : 0;
  const docs = [["nat", "National plans", "var(--gov)"], ["sector", "Sector plans", "var(--people)"], ["unga", "UN General Assembly statements", "var(--storm)"], ["budget", "Budget books", "var(--gold)"]];
  const ex = tr.filter(r => r[15][1] && r[5] && r.rl && !LEAF.rhdr[r.rl].std);
  const pickEx = ["SMG", "PFA", "MCH"].map(g => ex.find(r => LEAF.rhdr[r.rl].g === g)).filter(Boolean);
  const one = pickEx[0], fam = one && F[one[4]], lv = one && LVR[one[5]];
  const storms = ts ? RISKS.map((r, i) => [r, ts.storms[i]]).sort((a, b) => b[1] - a[1]).slice(0, 6) : [];
  const nat = []; BYPLAN.forEach((rs, i) => { if (isNat(PLN[i])) nat.push(...rs); });
  const onLever = nat.filter(r => r[5]).length / (nat.length || 1);
  const fw = FW[S.fw], ladder = S.fw === "rhdr"
    ? [[3, "pillars", "Smarter Growth, People-first Approach, Making Change Happen"], [D.subpillars.length, "subpillars", "plus a standard branch on each pillar"], [D.groups.length, "framework families", "the reviewers' families"], [D.families.length, "families", ""], [D.levers.length, "levers", "mechanisms backed by literature, in plan language"]]
    : [[5, "groups", "People, Planet, Prosperity, Peace, Partnership"], [17, "goals", "a response naming several goals gives each an equal part"], [169, "targets", "as tagged on each response"]];
  el.innerHTML = `<div class="band"><span class="eyebrow">Methodology</span><h2>From a plan's own words to one tree for all countries</h2><p class="muted">${CTY.length} countries, ${PLN.length} documents. The running example is ${th ? esc(th.name) + "'s " + esc(tp.title) + ` (${tp.start}–${tp.end})` : "one national plan"}.</p></div>
  <div class="band steps">
    <div class="step"><h2>The documents</h2><div class="sb"><div class="docs">${docs.map(([t, l, c]) => `<div class="doc" style="--c:${c}"><b class="num">${n(t)}</b><span>${l}</span><span class="muted small">${th ? esc(th.name) + ": " + nt(t) : ""}</span></div>`).join("")}</div>
      <p class="note">Each document is read for the period it covers, so a country has a series of plans over time.</p></div></div>
    <div class="step"><h2>The context</h2><div class="sb"><p>The plan is read first for the storms it sees coming: eleven risks, from climate change to polarisation.</p>
      <div class="tags">${storms.map(([r, v]) => `<span class="tag"><b>${esc(r)}</b>${pct(v)} of the responses answer it</span>`).join("")}</div></div></div>
    <div class="step"><h2>The responses</h2><div class="sb"><p>Every policy response is drawn out with its quote, objective, target group, instrument and storms: ${tr.length.toLocaleString()} in this plan.</p>
      <div class="tags">${pickEx.map(r => `<span class="tag"><b>${esc(r[1])}</b><span class="muted">“${esc(String(r[15][1]).slice(0, 150))}${String(r[15][1]).length > 150 ? "…" : ""}”</span></span>`).join("")}</div></div></div>
    <div class="step"><h2>The framework</h2><div class="sb"><p>${S.fw === "rhdr" ? "The RHDR framework, from pillars down to levers." : "The same responses, read by the Sustainable Development Goals."} The switch at the top changes it on every tab.</p>
      <div class="ladder">${ladder.map(([v, l, d]) => `<div class="rung"><b class="num">${v}</b>${esc(l)}${d ? `<div class="note">${esc(d)}</div>` : ""}</div>`).join("")}</div></div></div>
    <div class="step"><h2>Placing the responses</h2><div class="sb"><p>Each response is placed on the deepest level it fits: ${pct(onLever)} of national-plan responses reach a lever; the rest stay on a family or branch.</p>
      ${one ? `<div class="parts"><div class="part"><span class="eyebrow">Response</span><p><b>${esc(one[1])}</b></p><p class="small muted">“${esc(String(one[15][1]).slice(0, 180))}”</p></div>
        <div class="part"><span class="eyebrow">On the tree</span><p>${esc([PNAME[LEAF.rhdr[one.rl].g].name, LEAF.rhdr[one.rl].name, fam ? G[fam.group_id].group : "", fam ? fam.family : "", lv ? lv.lever : ""].filter(Boolean).join(" › "))}</p></div>
        <div class="part"><span class="eyebrow">Read as</span><p>${esc(oriOf(one))}${one[9].length ? "; answers " + esc(one[9].map(i => RISKS[i]).join(", ")) : ""}${one.gl.length ? "; SDG " + one.gl.join(", ") : ""}</p></div></div>` : ""}</div></div>
    <div class="step"><h2>The mother tree</h2><div class="sb"><p>Every country's latest national plan, each counted once. Click a bough or a cloud to open the Regional overview on it.</p>
      <div class="treebox"><svg id="me-tree" role="img" aria-label="The mother tree"></svg></div></div></div>
  </div>`;
  const all = CTY.map(LATEST).filter(p => p && natRows(p).length >= P.min_n).map(p => stat(p, NOF));
  const go = f => k => { S.tab = "regional"; S.region = "All"; S.year = null; f(k); scrollTo(0, 0); };
  tree($("#me-tree"), all, { flt: NOF, onPick: go(k => pickSel(k)), onStorm: go(k => pickStorm(k)) });
}

// ---------- one redraw for everything ----------
function redraw() {
  MEMO.clear();
  const ae = document.activeElement, sq = ae && ae.type === "search", caret = sq ? ae.selectionStart : 0;
  $$("[data-fw]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.fw === S.fw)));
  $$(".tab").forEach(b => b.setAttribute("aria-selected", String(b.dataset.tab === S.tab)));
  if (!["method", "regional", "country"].includes(S.tab)) S.tab = "regional";
  ["method", "regional", "country"].forEach(t => ($("#tab-" + t).hidden = t !== S.tab));
  ({ method: renderMethod, regional: renderRegional, country: renderCountry })[S.tab]($("#tab-" + S.tab));
  writeHash();
  if (sq) { const i = $(`#tab-${S.tab} input[type=search]`); if (i) { i.focus(); i.setSelectionRange(caret, caret); } }
}
document.addEventListener("change", e => { const t = e.target; if (t.dataset.f !== "addpeer" || !t.value) return;
  const base = S.peers === "custom" ? S.custom : peersOf(SLUG[S.c]).map(x => x.c.slug); S.custom = base.concat(t.value); S.peers = "custom"; redraw(); });
addEventListener("hashchange", () => { readHash(); redraw(); });
S.xk = "storm";
readHash();
$("#foot").textContent = `Built ${D.built || ""}. ${CTY.length} countries, ${PLN.filter(isNat).length} national plans. Shares, not counts: each country counts once.`;
redraw();
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
