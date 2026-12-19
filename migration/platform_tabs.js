// The platform page, part 2: the three tabs. Regional overview and Country explorer share one order (filters; risk or
// opportunity; the tree; orientation and urgency; plans and budgets; then Compare, Policies and History one click away;
// key messages as stars on the right). Every band is drawn again from the one selection state whenever anything changes; only the
// plan-year filter leaves History alone.
const YEARS = [2010, 2015, 2020, 2025], HYEARS = Array.from({ length: 17 }, (_, i) => 2010 + i);
const selOn = () => S.storm != null || !!S.sel || !!S.q;
function selText() { const a = []; if (S.sel) a.push(selName(S.sel)); if (S.storm != null) a.push(RISKS[S.storm]); if (S.q) a.push(`“${S.q}”`); return a.join(" · "); }
const leafName = k => { const l = LEAF[S.fw][k]; return l ? l.short || l.name : k; };
const mcomp = sts => sts.length === 1 ? sts[0].comp : meanMap(sts, s => s.comp);
const matt = sts => sts.length === 1 ? sts[0].att : gmean(sts, s => s.att);
function groupShares(m) { const out = {}; FW[S.fw].leaves.forEach(l => (out[l.g] = (out[l.g] || 0) + (m[l.k] || 0))); return out; }
const topGroup = st => { const g = groupShares(st.comp); return Object.keys(g).sort((a, b) => g[b] - g[a])[0]; };
const INCCOL = { HIC: "var(--gov)", UMIC: "var(--people)", LMIC: "var(--economy)", LIC: "var(--g-people)" };
const regCol = r => REGCOL[r] || (r === "Asia-Pacific" ? "var(--gold)" : r === "Comparators" ? "var(--storm)" : "var(--muted)");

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
      const opt = p => `<option value="${p.id}" ${cur && cur.id === p.id ? "selected" : ""}>${p.start}–${p.end} ${esc(p.title.length > 40 ? p.title.slice(0, 39) + "…" : p.title)}${LATEST(c) === p ? " (latest)" : ""}</option>`, eds = editions(c).slice().reverse();
      f.push(sel("plan", "Plan year", [["ndp", "Development plans"], ["vision", "Long-term visions"]].map(([k, t]) => { const xs = eds.filter(p => p.doc_type === k); return xs.length ? `<optgroup label="${t}">${xs.map(opt).join("")}</optgroup>` : ""; }).join(""), !!S.plan));
      f.push(sel("peers", "Compare with", Object.entries(PEERS).map(([k, v]) => `<option value="${k}" ${S.peers === k ? "selected" : ""}>${v}</option>`).join(""), S.peers !== "region")); }
  }
  const allSrc = MSETS.src().map(o => o[0]), shown = srcShown();
  f.push(mselHtml("src", "Sources", MSETS.src(), shown.size === allSrc.length ? null : shown));
  f.push(sel("storm", "Storm", stormOpts(), S.storm != null), sel("branch", "Branch", branchOpts(), !!(S.sel && S.sel.fw === S.fw)));
  if (kind === "regional") f.push(sel("year", "Plan year", `<option value="">Latest plans</option>` + [...new Set([...YEARS, S.year].filter(Boolean))].sort((a, b) => b - a).map(y => `<option value="${y}" ${S.year === y ? "selected" : ""}>In force in ${y}</option>`).join(""), !!S.year));
  f.push(`<label class="fl${S.q ? " on" : ""}"><span>Search</span><input type="search" value="${esc(S.q)}" placeholder="pension, care, skills"></label>`);
  const any = selOn() || S.inc || S.hd || S.year || S.lever || S.doc !== "all" || (kind === "country" && !!S.c) || S.src.size !== 1 || !S.src.has("plans");   // on the Country explorer it is always there once a country is open
  return f.join("") + selChip() + (any ? `<button type="button" class="clear" data-clear="all">Clear all</button>` : "");
}

// ---------- folds ----------
function fold(id, key, title, tease, body) {
  const d = $("#" + id); d.dataset.fold = key; d.open = S.open.has(key);
  d.innerHTML = `<summary><h2>${title}</h2><span class="tease">${tease}</span></summary>` + (d.open ? `<div class="fb">${body()}</div>` : "");
}
function minis(root, list) { $$("svg[data-mini]", root).forEach(svg => { const x = list[+svg.dataset.mini]; if (x && x.sts.length) tree(svg, x.sts, { mini: true }); }); }
// an oak snapshot: under it each pillar's share of the plan (each country counted once), and the change since the one before
function oakCard(x, i, arr) {
  const sh = y => { const g = groupShares(mcomp(y.sts)), t = sum(Object.values(g)) || 1; const o = {}; for (const k in g) o[k] = g[k] / t; return o; };
  const g = sh(x), prev = i > 0 && arr && arr[i - 1].sts.length ? sh(arr[i - 1]) : null, tag = x.go ? "button" : "div";
  return `<${tag} ${x.go ? `type="button" data-go="${x.go}" data-plan="${x.plan || ""}"` : ""} class="oakc${x.me ? " me" : ""}" title="${esc(x.sub)}"><b>${esc(x.label)}</b><svg data-mini="${i}" aria-hidden="true"></svg>
    ${x.sts.length ? `<div class="psh">${FW[S.fw].groups.map(gr => { const v = g[gr.k] || 0, d = prev ? v - (prev[gr.k] || 0) : null;
      return `<span style="color:${gr.col}" title="${esc(gr.name)}">${esc(S.fw === "rhdr" ? cap(gr.sub) : gr.name)} <b>${pct(v, 0)}</b>${d != null && Math.abs(d) >= 0.005 ? `<em class="${d > 0 ? "up" : "dn"}">${d > 0 ? "▲" : "▼"}${Math.abs(100 * d).toFixed(0)}</em>` : ""}</span>`; }).join("")}</div>` : `<small>no plans in force</small>`}</${tag}>`;
}
// ---------- the compact table beside the tree: opens when a bough or a cloud is picked ----------
function side(id, html) { const a = $("#" + id + "-side"), on = !!html; a.hidden = !on; $("#" + id + "-tg").classList.toggle("open", on); a.innerHTML = html || ""; }
const sideHead = sub => `<button type="button" class="x" data-clear="pick" aria-label="Close">×</button><div><span class="eyebrow">${esc(S.storm != null && !S.sel ? "Storm" : S.sel ? FW[S.sel.fw].name + " " + (S.sel.t === "g" ? FW[S.sel.fw].group : FW[S.sel.fw].leaf) : "")}</span><h3>${esc(selText())}</h3><p class="muted">${sub}</p></div>`;
// levers used most, grouped by the branch they sit on, so it is clear where on the tree each one grows: on the RHDR its
// pillar and subpillar; on the SDG its group and the goal most of its responses name (levers carry no goal of their
// own). A group and a branch open and close, and stay as the reader left them while the page redraws
const LVO = { set: null };
let LGOAL = null;
function leverGoal(k) {
  if (!LGOAL) { const m = {}; SET.rows.forEach(r => { if (!r[5] || !r.gl.length) return; const o = m[r[5]] = m[r[5]] || {}; r.gl.forEach(g => (o[g] = (o[g] || 0) + 1 / r.gl.length)); });
    LGOAL = {}; for (const l in m) LGOAL[l] = +Object.entries(m[l]).sort((a, b) => b[1] - a[1])[0][0]; }
  return LGOAL[k] || null;
}
function leverWhere(k) {   // [group key, branch key] of a lever on the framework in view
  if (S.fw === "sdg") { const g = leverGoal(k); return g ? [GOALP[g], "g" + g] : null; }
  const fam = F[LVR[k].family_id], sp = fam && fam.subpillar_code; return sp && LEAF.rhdr[sp] ? [LEAF.rhdr[sp].g, sp] : null;
}
function sideLevers(sts, per = 5) {
  // every figure is a share of the responses in view (those on the storm or branch picked), so the branches add up to
  // 100%; across countries each country's own split is averaged, each country counted once (his ask, 16 Dec)
  const rank = leverRank(sts); if (!rank.length) return "";
  const who = k => sts.map(s => ({ s, v: s.M.filter(x => x[5] === k).length / (s.M.length || 1) })).filter(x => x.v > 0).sort((a, b) => b.v - a.v);
  const tree_ = {}, node = sp => { const lf = LEAF[S.fw][sp], g = lf.g, P_ = tree_[g] = tree_[g] || { g, sh: 0, subs: {} };
    return [P_, P_.subs[sp] = P_.subs[sp] || { k: sp, name: S.fw === "sdg" ? lf.short : lf.name, sh: 0, rest: 0, lv: [] }]; };
  const LV = {}, onLev = new Set(); rank.forEach(a => { const w = leverWhere(a.k); if (!w || !LEAF[S.fw][w[1]]) return; onLev.add(a.k); LV[a.k] = { ...a, sh: 0, sp: w[1] }; });
  const C = live(sts).filter(s => s.M.length), L = C.length || 1;
  C.forEach(s => s.M.forEach(r => { const u = 1 / s.M.length / L;
    if (r[5] && onLev.has(r[5])) { const a = LV[r[5]], [P_, Q] = node(a.sp); a.sh += u; P_.sh += u; Q.sh += u; return; }
    const ws = FW[S.fw].w(r), t = sum(ws.map(x => x[1])) || 1; ws.forEach(([sp, w]) => { if (!LEAF[S.fw][sp]) return; const v = u * w / t, [P_, Q] = node(sp); P_.sh += v; Q.sh += v; Q.rest += v; }); }));
  Object.values(LV).sort((a, b) => b.sh - a.sh || b.n - a.n).forEach(a => node(a.sp)[1].lv.push(a));
  const ps = Object.values(tree_).sort((a, b) => b.sh - a.sh), one = sts.length === 1;
  if (!LVO.set) LVO.set = new Set();
  // nothing opened yet in this view: open the biggest group and its biggest branch
  const dflt = ps.some(P_ => LVO.set.has("p:" + P_.g)) || !ps[0] ? new Set() : new Set(["p:" + ps[0].g, "s:" + Object.values(ps[0].subs).sort((a, b) => b.sh - a.sh)[0].k]);
  const cur = S.lever && LVR[S.lever] ? leverWhere(S.lever) : null;
  const isOpen = k => LVO.set.has(k) || dflt.has(k) || (cur && (k === "p:" + cur[0] || k === "s:" + cur[1]));
  const lev = a => { const w = who(a.k), fam = F[LVR[a.k].family_id];
    return `<button type="button" class="lev lev2" data-lever="${a.k}" aria-pressed="${S.lever === a.k}" data-tip="${esc(fam ? G[fam.group_id].group + " › " + fam.family : "")}"><span>${esc(LVR[a.k].lever)}</span><small>${one ? pct(a.sh) : `${pct(a.sh)} · in ${a.n} ${a.n === 1 ? "country" : "countries"}`}</small>${one ? "" : `<em>${w.slice(0, 4).map(x => `${esc(x.s.c.name)} ${pct(x.v)}`).join(" · ")}${w.length > 4 ? ` · +${w.length - 4} more` : ""}</em>`}</button>`; };
  return `<span class="eyebrow">Of the responses on ${esc(selText())}: where they sit · click a lever for its policies</span><div class="lvg">${ps.map(P_ => { const gr = GRP[S.fw][P_.g] || {};
    return `<details class="lp" data-lvo="p:${P_.g}" ${isOpen("p:" + P_.g) ? "open" : ""}><summary><i style="background:${gr.col}"></i><b>${esc(S.fw === "sdg" ? gr.name + " (" + gr.sub + ")" : PNAME[P_.g].name)}</b><small>${pct(P_.sh)}</small></summary>
      ${Object.values(P_.subs).sort((a, b) => b.sh - a.sh).map(Q => `<details class="ls" data-lvo="s:${Q.k}" ${isOpen("s:" + Q.k) ? "open" : ""}><summary>${esc(Q.name)}<small>${pct(Q.sh)}${Q.lv.length ? ` · ${Q.lv.length} lever${Q.lv.length === 1 ? "" : "s"} used` : ""}</small></summary>
        <div class="lv">${Q.lv.slice(0, per).map(lev).join("")}${Q.lv.length > per ? `<p class="note">+${Q.lv.length - per} more levers in Policies, below.</p>` : ""}${Q.rest >= 0.0005 ? `<p class="lrest"><span>On the branch, no single lever</span><small>${pct(Q.rest)}</small></p>` : ""}</div></details>`).join("")}</details>`; }).join("")}</div>
    <p class="note">Every figure is a share of ${one ? "the plan's" : "each plan's"} responses on ${esc(selText())}, so the branches add up to 100%${one ? "" : " (each country's split averaged, each country counted once)"}. "Levers used": levers with at least one of those responses${one ? "" : "; \"in N countries\": countries whose plans use the lever, then each one's share of its own responses on it"}. "No single lever": responses on one of the branch's families but on no lever.${S.fw === "sdg" ? " A lever sits under the goal most of its responses name; a response naming several goals is split between them; responses with no SDG goal are left out." : ""}</p>`;
}
document.addEventListener("toggle", e => { const d = e.target; if (!d.dataset || !d.dataset.lvo) return; if (!LVO.set) LVO.set = new Set(); d.open ? LVO.set.add(d.dataset.lvo) : LVO.set.delete(d.dataset.lvo); }, true);
function sideRegional(sts) {
  if (!selOn() || S.q && !S.sel && S.storm == null) return "";
  const top = live(sts).sort((a, b) => b.att - a.att);
  let fr = ""; if (S.storm != null) { const f = frameCount(sts, S.storm); if (f.N) fr = `<p>${f.risk} of ${f.N} plans name it as a risk; ${f.o} also see an opportunity.</p>`; }
  return sideHead(`${pct(gmean(sts, s => s.att))} of the average plan · most in ${top.slice(0, 3).map(s => esc(s.c.name)).join(", ")}`) + fr + sideLevers(sts);
}
function sideCountry(c, own, peers, psts) {
  if (!selOn() || S.q && !S.sel && S.storm == null) return "";
  const rows = [own, ...live(psts)].sort((a, b) => b.att - a.att), mx = Math.max(0.01, ...rows.map(s => s.att));
  POL.side = own.M.slice(0, 6);
  let fr = ""; if (S.storm != null) { const f = framing(own, S.storm); fr = f ? `<p>The plan ${f === "opp" ? "also sees an opportunity in it" : f === "risk" ? "names it only as a risk" : "does not name it"}.</p>` : ""; }
  return sideHead(`${pct(own.att)} of the plan, against ${pct(gmean(psts, s => s.att))} for its peers`) + fr + sideLevers([own])
    + `<span class="eyebrow">Against its peers · share of each plan on ${esc(selText())}</span><table>${rows.map(s => `<tr class="${s === own ? "me" : ""}" data-go="${s.c.slug}"${s.p !== LATEST(s.c) ? ` data-plan="${s.p.id}"` : ""}><td>${esc(s.c.name)}</td><td class="num">${pct(s.att)}</td><td class="b"><span class="mbar" style="width:${100 * s.att / mx}%"></span></td></tr>`).join("")}</table>` + `<p class="note">How much of each plan answers it, which is attention in the plan. It says nothing on how the country is doing.</p>`
    + (POL.side.length ? `<span class="eyebrow">In the plan (${own.M.length})</span><table>${POL.side.map((r, i) => `<tr data-row="side:${i}"><td>${esc(r[1])}</td></tr>`).join("")}</table>` : "");
}

// ---------- Regional overview ----------
function regionalPool(year) { return pool(S.region, year, true).map(p => stat(p)); }
function renderRegional(el) {
  if (!el.dataset.built) {
    el.dataset.built = 1;
    el.innerHTML = `<div class="fbar" id="rg-f"></div><div id="rg-top"></div>
      <div class="band"><div class="bh"><h2>Risk or opportunity</h2><p>Click a storm for the countries most opportunity- and most risk-minded about it.</p></div><div id="rg-fr"></div></div>
      <div class="band"><div class="bh"><h2 id="rg-th">The tree</h2><p id="rg-tp"></p></div><div id="rg-thl"></div><div class="treegrid" id="rg-tg"><div class="treebox"><svg id="rg-tree" role="img" aria-label="The response tree"></svg></div><aside class="side" id="rg-side" hidden></aside></div><p class="note" id="rg-tn"></p></div>
      <div class="band" id="rg-bud"></div><div id="rg-ind"></div>
      <details class="fold" id="rg-cmp"></details><details class="fold" id="rg-his"></details><details class="fold" id="rg-polf"></details>`;
  }
  $("#rg-f").innerHTML = fbar("regional");
  const sts = regionalPool(S.year), L = live(sts), name = S.region === "All" ? "all countries" : S.region;
  if (!sts.length) { $("#rg-top").innerHTML = `<p class="note">No country fits these filters.</p>`; return; }
  const out = S.region === "All" ? pool("Comparators", S.year, true).map(p => stat(p)) : pool("All", S.year, true).filter(p => !inRegion(CTY[p.c], S.region)).map(p => stat(p));
  const inAP = S.region === "All" ? pool("Asia-Pacific", S.year, true).map(p => stat(p)) : sts;
  const prevY = S.year && S.year <= 2015 ? 2010 : 2015, prev = regionalPool(prevY);
  $("#rg-top").innerHTML = "";
  // risk or opportunity, a dot a sub-region (or income group inside a sub-region)
  const subs = S.region === "All" ? ["Asia-Pacific", "Comparators"] : P.subs[S.region];
  const groups = subs ? subs.map(g => ({ name: g, sts: sts.filter(s => inRegion(s.c, g)), col: regCol(g), region: P.regions.includes(g) ? g : null })) : Object.keys(INC).map(k => ({ name: INC[k], sts: sts.filter(s => s.c.inc === k), col: INCCOL[k] })).filter(g => g.sts.length);
  $("#rg-fr").innerHTML = headRisk(sts) + framingHtml(sts, groups, null, name) + `<div class="key">${groups.map(g => `<span><i style="background:${g.col}"></i>${esc(g.name)}</span>`).join("")}<span>Each bar: how much plans talk about the storm × the share of plans that read it as a risk (left) or also as an opportunity (right). Dots: one a sub-group, at its net (opportunity bar less risk bar); click one to filter the page to it.</span></div>`;
  // the tree
  $("#rg-th").textContent = selOn() ? "The tree: " + selText() : "The tree";
  $("#rg-tp").textContent = `${FW[S.fw].name} · foliage is the share of the average plan, each country counted once`;
  $("#rg-thl").innerHTML = headTree(sts);
  tree($("#rg-tree"), sts);
  side("rg", sideRegional(sts));
  const thin = sts.filter(s => s.thin).length;
  const nv = L.filter(s => s.p.doc_type === "vision").length;
  $("#rg-tn").textContent = `${L.length} countries${nv ? ` (${nv} read from a long-term vision, their ${S.year ? "national strategy in force" : "latest national strategy"}; Sources can leave them out)` : ""}${thin ? `; ${thin} thin plans (under ${P.min_n} responses) left out of the means` : ""}. Click a bough or a cloud for its table; click it again to clear.`;
  $("#rg-ind").innerHTML = indexStrips(sts, { sts, label: S.region === "All" ? "Mean" : S.region });
  $("#rg-bud").innerHTML = budgetBand(sts);
  // one click away
  const sel = selOn();
  fold("rg-cmp", "cmp", "Compare", sel ? (() => { const t = [...L].sort((a, b) => b.att - a.att)[0]; return t ? `Highest: ${esc(t.c.name)}, ${pct(t.att)} of its plan` : ""; })() : `Map, context and portfolio of ${L.length} countries`, () => headCompare(sts) + regionalCompare(sts));
  const rank = leverRank(sts), nr = sum(sts.map(s => s.M.length));
  fold("rg-polf", "pol", "Policies", `${nr.toLocaleString()} responses${rank[0] ? " · most used lever: " + esc(LVR[rank[0].k].lever) : ""}`, () => `${headPolicies(sts)}<div id="rg-pol">${policiesHtml(sts, "rg")}</div>`);
  const hs = YEARS.map(y => [y, regionalPool(y)]);
  if (S.same) { const keep = new Set(hs.map(h => new Set(h[1].map(s => s.c.slug))).reduce((a, b) => new Set([...a].filter(x => b.has(x))))); hs.forEach(h => (h[1] = h[1].filter(s => keep.has(s.c.slug)))); }
  fold("rg-his", "his", "History", "Year by year, by branch or storm", () => {
    const list = hs.map(([y, s]) => ({ label: String(y), sts: live(s).length ? s : [], sub: `${live(s).length} countries` }));
    setTimeout(() => minis($("#rg-his"), list));
    const enough = ps => { const m = Math.max(3, 0.45 * Math.max(...ps.map(p => live(p.sts).length))); return ps.filter(p => live(p.sts).length >= Math.min(m, L.length)); };   // early years with a handful of plans would move the mean on their own
    const keep = S.same ? new Set(hs[0][1].map(s => s.c.slug)) : null, at = (reg, filt) => enough(HYEARS.map(y => ({ x0: y, x1: y, year: y, lab: String(y), sts: pool(reg, y, filt).map(p => stat(p)).filter(s => !keep || !filt || keep.has(s.c.slug)) })));
    const ref = S.region === "All" ? "Asia-Pacific" : "All";
    // the oaks first, the trend lines under them
    return `<div class="sub"><div class="bh"><h3>The tree in plans in force each year</h3><div class="seg sm"><button type="button" data-set="same=false" aria-pressed="${!S.same}">All countries</button><button type="button" data-set="same=true" aria-pressed="${S.same}">Same countries each year</button></div></div><div class="oaks">${list.map(oakCard).join("")}</div></div>
      <div class="sub"><div class="bh"><h3>What plans put their responses into, year by year</h3></div>
      ${historyHtml(at(S.region, true), { countries: () => sts.map(s => s.c), ref: () => at(ref, false), refName: ref === "All" ? "all countries" : ref })}<p class="note">The plan-year filter does not move this chart; it starts in the first year with enough plans in force to compare.</p></div>`;
  });
  stars(regionalStars());
}
function budgetBand(sts, own) {
  return `<div class="bh bh-b"><div class="seg sm"><button type="button" data-set="sub=false" aria-pressed="${!S.sub}">${S.fw === "sdg" ? "Groups" : "Pillars"}</button><button type="button" data-set="sub=true" aria-pressed="${S.sub}">${S.fw === "sdg" ? "Goals" : "Subpillars"}</button></div></div>` + budgetHtml(sts, own);
}
// where the context variables come from (context_fetch.py and compare.py; country_groups.json for the RHDR value)
const SFO = new Set();
document.addEventListener("toggle", e => { const d = e.target; if (!d.dataset || !d.dataset.sfo) return; d.open ? SFO.add(d.dataset.sfo) : SFO.delete(d.dataset.sfo); }, true);
const CTXSRC = { rhdr: ["RHDR value", "UNDP Human Development Report 2025, values for 2023"], gdp: ["Income per person", "World Bank WDI, NY.GDP.PCAP.PP.KD (GDP per person, PPP, constant 2021 international $)"],
  ndgain_vul: ["Climate Change", "ND-GAIN Country Index, vulnerability score 0–1 (University of Notre Dame)"], ihr: ["Pandemics", "WHO, IHR core capacity score (SPAR), indicator SDGIHR2021"],
  rli: ["Biodiversity Loss", "Red List Index, SDG indicator 15.5.1 (IUCN and BirdLife, via the UN SDG database)"], pm25: ["Environmental Degradation and Pollution", "World Bank WDI, EN.ATM.PM25.MC.M3 (PM2.5, mean annual exposure)"],
  energy_imp: ["Resource and Energy Pressures", "World Bank WDI, EG.IMP.CONS.ZS (net energy imports, % of energy use)"], trade: ["Shifts in Globalisation", "World Bank WDI, NE.TRD.GNFS.ZS (trade, % of GDP)"],
  hitech: ["Technological Change", "World Bank WDI, NV.MNF.TECH.ZS.UN (medium and high-tech share of manufacturing value added)"], dep_total: ["Demographic Shifts", "World Bank WDI, SP.POP.DPND.OL + SP.POP.DPND.YG (old-age plus youth dependency ratio)"],
  ldi_fall: ["Democratic Backsliding", "V-Dem Liberal Democracy Index (v2x_libdem), fall over the last 10 years"], polar: ["Increased Polarisation", "V-Dem political polarisation (v2cacamps)"] };
function ctxSources() {
  return `<details class="srcs"><summary>Where these numbers come from</summary><table class="mini-t">${Object.values(CTXSRC).map(([v, src]) => `<tr><td>${esc(v)}</td><td>${esc(src)}</td></tr>`).join("")}<tr><td>Growing Populism</td><td>no exposure series; pick RHDR value or income instead</td></tr></table><p class="note">The latest year each country has. Exposure series are fetched by context_fetch.py; the dependency ratio and the democracy fall are worked out in compare.py.</p></details>`;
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
  const scatter = sel ? scatterSvg({ W: 1100, H: 440, pts: sts.map(s => ({ x: xOf(s), y: s.att, name: s.c.name, slug: s.c.slug, col: regCol(s.c.region), dim: s.thin })), logx: xk === "gdp",
    xl, yl: "Share of the plan on " + selText(), fmtx: xk === "gdp" ? money : v => (Math.abs(v) >= 100 ? Math.round(v) : +v.toFixed(Math.abs(v) < 1 ? 3 : 1)).toString(), fmty: v => pct(v, 0),
    note: xk === "storm" || (S.xk === "storm" && th) ? `Exposure: ${th.exposure_label || th.exposure}${th.src ? " (" + th.src + ")" : ""}.` : xk === "gdp" ? "Income: World Bank, GDP per person at PPP." : "RHDR value: UNDP." })
    : `<p class="note">Pick a storm or a bough to plot its share of each plan against the country's context.</p>`;
  const sorted = [...sts].sort((a, b) => (a.c.region > b.c.region ? 1 : a.c.region < b.c.region ? -1 : a.c.name.localeCompare(b.c.name)));
  const it = items(), all = pool("All", S.year, false).map(p => stat(p));
  const mkey = { lead: sel ? `Shade: share of the plan on ${selText()}; darker is more.` : `Colour: the ${S.fw === "sdg" ? "SDG group" : "pillar"} that holds the largest share of the plan's responses.`,
    fot: "Future orientation (concept note): each response is read on four levels, 1 inactive (maintain, wait and see), 2 reactive (respond to a problem or crisis already there), 3 proactive (anticipate, prevent, prepare), 4 transformative (system change, reform, significant innovation); the country's value is the mean. Blue: above the mean of the countries shown; brown: below.",
    urg: "Perception of urgency (concept note): how urgently each response describes the risk it answers, from −1 no urgency through 0 routine to +1 crisis; the country's value is the mean. Blue: more urgent than the mean of the countries shown; brown: less.",
    opp: S.storm != null ? `Risk or opportunity: gold, the plan also sees an opportunity in ${esc(RISKS[S.storm])} (step K's reading of the plan); dark, it names it only as a risk; pale, it does not name it.` : "" }[lay];
  const sfold = (k, head, body) => `<details class="sfold" data-sfo="${k}" ${SFO.has(k) ? "open" : ""}><summary>${head}</summary><div class="sub">${body}</div></details>`;
  return `<div class="cstack"><div class="sub cmpmap"><div class="bh"><h3>Map</h3><p>Click a country to open it.</p></div>${map}<p class="note">${mkey}${S.storm == null ? " Pick a storm for the risk-or-opportunity layer." : ""}</p></div>
    ${sfold("ctx", `<h3>Context</h3><p>A plan's share on the selection against the country's context</p>`, `<div class="bh"><span></span><label class="fl"><span>Across</span><select data-f="xk">${xopts.map(([k, t]) => `<option value="${k}" ${S.xk === k ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label></div>${scatter}${ctxSources()}`)}</div>
    ${sfold("pf", `<h3>Portfolio</h3><p>Share of each plan by ${esc(it.level)}</p>`, `${it.pick ? `<p class="note">Click a column to filter.</p>` : ""}${heatHtml(sorted, it, { avg: [{ label: S.region === "All" ? "All countries" : S.region, sts }, ...(S.region === "All" ? [] : [{ label: "All countries", sts: all }])] })}`)}`;
}
function regionalStars() {
  const M = P.messages || {}, out = [], R = (M.regions || {})[S.region];
  if (R) out.push({ e: S.region, t: R.h, h: `<ul>${R.b.map(b => `<li>${esc(b)}</li>`).join("")}</ul>` });
  (M.cross || []).forEach(m => out.push({ e: "Asia-Pacific against the comparators", t: m.h, h: `<p><b class="num">${esc(m.k)}</b> ${esc(m.kl)}</p><p>${esc(m.t)}</p>` }));
  return out;
}

// ---------- Country explorer ----------
const PEERS = { region: "Same sub-region", dev: "Similar development level", income: "Same income group", stage: "Same income level, earlier plans", frontier: "Frontier", custom: "My own pick" };
const editions = c => c.plans.filter(p => isNat(p) && docOK(p) && natRows(p).length).sort((a, b) => a.start - b.start || a.end - b.end);
// a timeline keeps to one kind of document: development plans where the country has any, else its visions
const lineEds = c => { const e = editions(c), n = e.filter(p => p.doc_type === "ndp"); return n.length ? n : e; };
function curPlan(c) { const p = S.plan && PID[S.plan]; if (p && CTY[p.c] === c) return p; const e = editions(c); return LATEST(c) || e[e.length - 1] || null; }
function devDist(a, b) {   // development level: the RHDR value and income per person, on comparable scales
  const ga = gdpOf(a), gb = gdpOf(b); if (a.hd == null || b.hd == null || !ga || !gb) return Infinity;
  return Math.hypot((a.hd - b.hd) / 0.08, Math.log(ga[0] / gb[0]) / 0.5);
}
// the peer rule in one line, for the legends
function peerDef(c, peers) {
  const n = peers.length, who = peers.map(x => x.c.name).join(", ");
  const r = { dev: `the ${n} countries nearest ${c.name} on RHDR value and income per person (PPP), each with a latest plan of 30 responses or more`,
    region: `the countries of ${c.region} with a latest plan of 30 responses or more`, income: `the ${n} countries of the same income group nearest on RHDR value and income per person`,
    stage: `plans other countries wrote when their income per person was within about 30% of ${c.name}'s today`, frontier: S.lever && LVR[S.lever] ? `the 6 countries whose latest plans put the largest share of their responses on ${LVR[S.lever].lever}` : selOn() ? `the 6 countries whose latest plans put the largest share of their responses on ${selText()}` : "the 6 most forward-looking latest plans (highest future orientation)", custom: "the countries you picked" }[S.peers] || "";
  return `Peers (${PEERS[S.peers] ? PEERS[S.peers].toLowerCase() : ""}): ${r}${who ? ": " + who : ""}. ${S.peers === "frontier" && !selOn() && !S.lever ? " Pick a storm, branch or lever to rank on it instead." : ""} Change them with the "Compare with" filter.`;
}
function peersOf(c) {
  const ok = x => x !== c && LATEST(x) && natRows(LATEST(x)).length >= P.min_n, cand = CTY.filter(ok), g = gdpOf(c);
  const tag = x => `RHDR ${x.hd == null ? "–" : x.hd.toFixed(3)} · ${money((gdpOf(x) || [null])[0])}`;
  const near = xs => xs.map(x => ({ x, d: devDist(c, x) })).sort((a, b) => a.d - b.d).map(o => o.x);
  if (S.peers === "custom") return S.custom.map(s => SLUG[s]).filter(x => x && x !== c && LATEST(x)).map(x => ({ c: x, p: LATEST(x), why: "your pick" }));
  if (S.peers === "region") return near(cand.filter(x => x.region === c.region)).map(x => ({ c: x, p: LATEST(x), why: x.region }));
  if (S.peers === "income") return near(cand.filter(x => x.inc === c.inc)).slice(0, 8).map(x => ({ c: x, p: LATEST(x), why: INC[x.inc] + " · " + tag(x) }));
  if (S.peers === "frontier") {   // the countries furthest ahead on what is picked: the largest share of their latest plan on the lever, storm or branch; else the most forward-looking plans
    const lev = S.lever && LVR[S.lever], on = selOn();
    const sc = x => { const st = stat(LATEST(x)); return lev ? st.M.filter(r => r[5] === S.lever).length / (st.n || 1) : on ? st.att : st.fot; };
    return cand.map(x => ({ x, v: sc(x) })).filter(o => o.v != null && o.v > 0).sort((a, b) => b.v - a.v).slice(0, 6)
      .map(o => ({ c: o.x, p: LATEST(o.x), why: lev || on ? `${pct(o.v)} of its plan on ${lev ? LVR[S.lever].lever : selText()}` : `future orientation ${o.v.toFixed(2)}` }));
  }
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
    el.innerHTML = `<div class="fbar" id="ct-f"></div><details class="fold" id="ct-pick"></details><div id="ct-body" class="wrap" style="padding-right:0">
      <div class="band"><div class="bh"><h2>Risk or opportunity</h2><p id="ct-frp"></p></div><div id="ct-fr"></div></div>
      <div class="band"><div class="bh"><h2 id="ct-th">The tree</h2><p id="ct-tp"></p><div class="seg sm" id="ct-vsw"></div><div class="seg sm" id="ct-cmpsw"></div></div><div id="ct-thl"></div><div class="treegrid" id="ct-tg"><div class="treebox" id="ct-pbox"><div class="forest"><p class="pline" id="ct-pline"></p><svg id="ct-plant" role="img"></svg></div></div><div class="treebox" id="ct-obox"><svg id="ct-tree" role="img" aria-label="The plan's tree"></svg></div><aside class="side" id="ct-side" hidden></aside></div><div id="ct-cmpo"></div><p class="note" id="ct-tn"></p>
</div>
      <div class="band" id="ct-bud"></div><div id="ct-ind"></div>
      <details class="fold" id="ct-cmp"></details><details class="fold" id="ct-his"></details><details class="fold" id="ct-polf"></details></div>`;
  }
  $("#ct-f").innerHTML = fbar("country");
  const c = S.c && SLUG[S.c], p = c && curPlan(c);
  $("#ct-body").hidden = !p;
  if (!p) {   // no country is picked for the reader
    const byR = {}; CTY.filter(x => editions(x).length).forEach(x => (byR[x.region] = byR[x.region] || []).push(x));
    $("#ct-pick").hidden = false;
    fold("ct-pick", "pick", "Pick a country", `Use the Country filter above, or browse all ${CTY.filter(x => editions(x).length).length} here`, () =>
      Object.entries(byR).map(([r, cs]) => `<div class="sub"><span class="eyebrow">${esc(r)}</span><div class="peers">${cs.map(x => `<button type="button" class="peer" data-go="${x.slug}"><b>${esc(x.name)}</b><span>${esc(INC[x.inc] || "")}</span></button>`).join("")}</div></div>`).join(""));
    stars([]); return;
  }
  $("#ct-pick").hidden = true;
  const own = stat(p), peers = peersOf(c), psts = peers.map(x => stat(x.p)), eds = editions(c), pi = eds.indexOf(p), prevP = pi > 0 ? eds[pi - 1] : null;
  const card = q => ({ label: `${q.start}–${q.end}`, sts: [stat(q)], sub: q.title, go: c.slug, plan: q.id, me: q === p });
  const nd = eds.filter(q => q.doc_type === "ndp"), vi = eds.filter(q => q.doc_type === "vision"), tl = nd.slice(-6).map(card), tv = vi.map(card);
  const tlHtml = headEditions(c, nd.length ? nd : vi) + (tl.length ? `${tv.length ? `<span class="eyebrow">Development plans</span>` : ""}<div class="oaks">${tl.map(oakCard).join("")}</div>` + (nd.length > 6 ? `<p class="note">The last 6 of ${nd.length} development plans; all are in the Plan year filter.</p>` : "") : "")
    + (tv.length ? `<span class="eyebrow">Long-term visions${tl.length ? ", shown apart so they do not mix up the plan timeline" : ""}</span><div class="oaks vis">${tv.map((x, i) => oakCard(x, tl.length + i, null)).join("")}</div>` : "");
  const tlList = tl.concat(tv);
  // risk or opportunity: the plan's own reading, the peers' bars and the peers' and region's balance as dots
  const reg = pool(c.region, null).map(q => stat(q));
  $("#ct-frp").textContent = `${c.name}'s reading of each storm, against its peers.`;
  $("#ct-fr").innerHTML = headRisk(psts, own) + framingHtml(psts, [{ name: "Peers", sts: psts, col: "var(--gov)" }, { name: c.region, sts: reg, col: regCol(c.region) }], own, "peers")
    + `<div class="key"><span data-tip="${esc(peerDef(c, peers))}"><i style="background:var(--gov)"></i>Peers</span><span><i style="background:${regCol(c.region)}"></i>${esc(c.region)}</span><span>Bars: this plan's share of responses on the storm, on the risk side if it names it and on the opportunity side if it also sees one. Dots: the net for peers and region (opportunity bar less risk bar).</span></div><p class="note">${esc(peerDef(c, peers))}</p>`;
  $("#ct-th").textContent = selOn() ? "The tree: " + selText() : "The tree";
  // the country's own plant (its stems the RHDR families) by default; our oak on the toggle, and always under the SDG
  const plant = S.tv !== "oak" && S.fw === "rhdr";
  $("#ct-vsw").innerHTML = `<button type="button" data-set="tv=plant" aria-pressed="${plant}"${S.fw === "sdg" ? ` disabled title="The country plants grow on the RHDR tree; switch to RHDR to see them"` : ""}>${esc(c.name)}'s plant</button><button type="button" data-set="tv=oak" aria-pressed="${!plant}">Our oak</button>`;
  const cmp = !plant && S.cmp && live(psts).length ? oakCompare(own, psts) : null;
  $("#ct-cmpsw").hidden = plant;
  $("#ct-cmpsw").innerHTML = `<button type="button" data-set="cmp=false" aria-pressed="${!cmp}">This plan</button><button type="button" data-set="cmp=true" aria-pressed="${!!cmp}">Compare with peers</button>`;
  $("#ct-tp").textContent = plant ? "One stem a framework family, one leaf a response of this plan; gold where it sits on a lever" : `${FW[S.fw].name} · foliage is the share of this plan's responses`;
  $("#ct-thl").innerHTML = headTree(psts, own, psts);
  $("#ct-pbox").hidden = !plant; $("#ct-obox").hidden = plant;
  if (plant) { const k = Forest.draw($("#ct-plant"), c.slug, c.name, own.M, D, o => {
      if (o.v) { S.lever = S.lever === o.v ? null : o.v; S.page = 0; if (S.lever) S.open.add("pol"); redraw(); if (S.lever) goPolicies(); }
      else pickSel(o.h || (F[o.f] && F[o.f].subpillar_code), "rhdr"); });
    $("#ct-pline").textContent = k.line; }
  else tree($("#ct-tree"), [own], { cmp });
  $("#ct-cmpo").innerHTML = cmp ? oakCompareHtml(c, own, cmp) : "";
  side("ct", sideCountry(c, own, peers, psts));
  $("#ct-tn").textContent = plant ? "Stems stand in three stands (economy, people, governance) and ten clumps (the subpillars); Click a stem for its table, a node for that lever's policies." : `A bough is full where the plan gives it at least the all-country share; dots mark the rest. Click a bough or a cloud for its table.`;
  const it = items(), est = eds.map(q => stat(q));
  const tabHtml = planTable(c, est.filter(s => s.nat), p, psts);
  const all = pool("All", null).map(q => stat(q)).map(s => (s.c === c ? own : s));
  if (!all.includes(own)) all.push(own);
  $("#ct-ind").innerHTML = indexStrips(all, { sts: psts, label: "Peers" }, c.slug, new Set(peers.map(x => x.c.slug)));
  $("#ct-bud").innerHTML = budgetBand([own], own);
  // one click away
  const gaps = gapRows(own, psts, it), g0 = gaps.filter(g => g.k).sort((a, b) => Math.abs(b.d) - Math.abs(a.d))[0];
  fold("ct-cmp", "cmp", "Compare", `${peers.length} peers: ${esc(peers.slice(0, 4).map(x => x.c.name).join(", "))}${peers.length > 4 ? "…" : ""}${g0 ? ` · widest gap ${esc(g0.name)} ${ptsf(g0.d)}` : ""}`, () => countryCompare(c, own, peers, psts, gaps));
  const rank = leverRank([own]);
  fold("ct-polf", "pol", "Policies", `${own.M.length.toLocaleString()} responses${rank[0] ? " · most used lever: " + esc(LVR[rank[0].k].lever) : ""}`, () => `${headPolicies([own])}<div id="ct-pol">${policiesHtml([own], "ct")}</div>`);
  fold("ct-his", "his", "History", `${eds.length} national plan${eds.length === 1 ? "" : "s"}, ${eds[0].start}–${eds[eds.length - 1].end}`, () =>
    `<div class="sub"><div class="bh"><h3>The tree, plan by plan</h3><p>Click one to read it.</p></div><div id="ct-tl">${tlHtml}</div></div><div class="sub"><div class="bh"><h3>Plan by plan</h3><p>Click a row to open the branches under it.</p></div><div id="ct-tab">${tabHtml}</div></div><div class="sub"><div class="bh"><h3>What each plan puts its responses into</h3></div>${historyHtml(planPoints(lineEds(c)), { ref: () => HYEARS.map(y => ({ x0: y, sts: peers.map(x => planIn(x.c, y)).filter(Boolean).map(q => stat(q)) })).filter(x => live(x.sts).length >= 2), refName: "its peers' mean, where at least two had a plan in force" })}</div>${lineEds(c).length < eds.length ? `<p class="note">Development plans only; long-term visions are left out so the line does not mix the two. Tick Long-term visions under Sources to see them.</p>` : ""}`);
  if ($("#ct-tl")) minis($("#ct-tl"), tlList);
  const K = D.kmsg[c.slug];
  stars(K && K.plan === p.id ? K.messages.map(m => ({ e: `${c.name} · key message`, t: m.title, h: `<p>${esc(m.sentence || "")}</p>${m.card ? `<p>${esc(m.card)}</p>` : ""}${m.gap ? `<p class="muted"><b>Gap.</b> ${esc(m.gap)}</p>` : ""}${(m.evidence || []).length ? `<ul>${m.evidence.slice(0, 5).map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}<p class="note">Written by the model from this plan's responses; advantages are read from the plan, not from outside data.</p>` })) : []);
}
const andJoin = a => a.length < 2 ? (a[0] || "") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
// the plan-by-plan table: the country's plans across, the framework down (pillar, subpillar, framework family; SDG
// group, goal), each level opening the one under it; the last column is the peers' average, named as such
const PTO = { set: null };
function planTable(c, est, cur, psts) {
  if (!PTO.set) PTO.set = new Set(FW[S.fw].groups.map(g => "g:" + g.k));
  const fw = FW[S.fw], lv = { w: fw.w, den: "cw" }, fams = S.fw === "rhdr" ? { w: r => r.rl && G[r[6]] ? [[r[6], 1]] : [], den: "cw" } : null;
  const cols = est.map(s => ({ s, sh: shares(s, lv), fm: fams ? shares(s, fams) : {} }));
  const peer = { sh: meanMap(psts, s => shares(s, lv)), fm: fams ? meanMap(psts, s => shares(s, fams)) : {} };
  const rows = [];
  fw.groups.forEach(g => { const ls = fw.leaves.filter(l => l.g === g.k), gs = x => sum(ls.map(l => x.sh[l.k] || 0));
    rows.push({ key: "g:" + g.k, lvl: 0, name: g.name, col: g.col, v: x => gs(x), kids: ls.length });
    if (!PTO.set.has("g:" + g.k)) return;
    ls.forEach(l => { const fs = fams && !l.std ? D.groups.filter(x => x.subpillar_code === l.k) : [];
      rows.push({ key: "l:" + l.k, lvl: 1, name: l.short || l.name, col: g.col, v: x => x.sh[l.k] || 0, kids: fs.length });
      if (PTO.set.has("l:" + l.k)) fs.forEach(f => rows.push({ key: "f:" + f.group_id, lvl: 2, name: f.group, col: g.col, v: x => x.fm[f.group_id] || 0, kids: 0 })); }); });
  const mx = [0, 1, 2].map(k => Math.max(0.02, ...rows.filter(r => r.lvl === k).flatMap(r => cols.map(x => r.v(x)))));
  const cell = (r, v, thin) => `<td class="${thin ? "thin" : ""}" style="background:color-mix(in oklab, ${r.col} ${Math.round(Math.min(1, v / mx[r.lvl]) * 70)}%, var(--surface))">${v ? (100 * v).toFixed(v < 0.0995 ? 1 : 0) : "·"}</td>`;
  return `<div class="heat ptab2"><table><thead><tr><th class="eyebrow">% of the plan</th>${cols.map(x => `<th class="${x.s.p === cur ? "me" : ""}"><button type="button" data-go="${c.slug}" data-plan="${x.s.p.id}">${x.s.p.start}–${x.s.p.end}</button><small>${x.s.p.doc_type === "vision" ? "vision" : "plan"}${x.s.thin ? " · thin" : ""}</small></th>`).join("")}<th class="avg">Peers' average<small>${live(psts).length} latest plans</small></th></tr></thead><tbody>
    ${rows.map(r => `<tr class="lv${r.lvl}${r.kids ? " can" : ""}"${r.kids ? ` data-pto="${r.key}"` : ""}><th style="--c:${r.col}">${r.kids ? `<span class="tog">${PTO.set.has(r.key) ? "−" : "+"}</span>` : ""}${esc(r.name)}</th>${cols.map(x => cell(r, r.v(x), x.s.thin)).join("")}${cell(r, r.v(peer), false).replace("<td", '<td data-avg="1"')}</tr>`).join("")}
    </tbody></table></div>`;
}
document.addEventListener("click", e => { const t = e.target.closest && e.target.closest("[data-pto]"); if (!t) return; if (!PTO.set) PTO.set = new Set(); const k = t.dataset.pto; PTO.set.has(k) ? PTO.set.delete(k) : PTO.set.add(k); redraw(); });
function headEditions(c, eds) {   // what changed most between the last two plans of one kind
  const ok = eds.filter(q => natRows(q).length >= P.min_n); if (ok.length < 2) return "";
  const [a, b] = ok.slice(-2), v = q => { const m = S.storm != null ? stat(q).part : stat(q).comp; return m; }, A = v(a), B = v(b), same = S.sel && S.sel.fw === S.fw ? S.sel : null;
  const g = FW[S.fw].leaves.filter(l => !l.std && (!same || l.k === same.k || l.g === same.k)).map(l => ({ l, d: (B[l.k] || 0) - (A[l.k] || 0) })).sort((x, y) => Math.abs(y.d) - Math.abs(x.d))[0];
  return hl(say(leafName(g.l.k)));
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
  // the levers the peers use most, and which of them this plan has; with few peers' levers in a narrow selection, the
  // other countries' instead
  const g = gapLevers(own, psts, () => pool("All", null).map(q => stat(q)).filter(s => s.c !== c && !peers.some(x => x.c === s.c))), miss = g.list.filter(a => !a.has);
  const gap = !g.list.length ? `<p class="note">No lever is used in this selection.</p>` : `<div class="gapgrid"><div class="gapn"><div class="key"><span><i style="background:var(--gold)"></i>in this plan</span><span><i style="background:color-mix(in oklab, var(--gold) 40%, var(--surface));border:1.5px solid var(--gold)"></i>covered another way</span><span><i style="border:1.5px dashed var(--muted)"></i>not in this plan</span></div></div>${gapBranch(g)}</div><p class="note">Covered another way: the plan has no response on the lever, but has one on another lever of the same family of the tree (or on that family with no lever) that answers the same storms. This is read from the tree's structure only, with no model judgement; click to read the response. A lever shows when at least 2 of the ${esc(g.who)}, or a quarter of them if more, use it.</p>`;
  const w = gaps.filter(x => x.k).sort((a, b) => Math.abs(b.d) - Math.abs(a.d))[0];
  return (w && (w.a || w.b) ? hl(say(w.name)) : "") + `<div class="sub"><div class="bh"><h3>Compared with</h3><p>${esc(PEERS[S.peers])}. Change it in the filter bar, or leave a country out.</p></div>${chips}</div>
    <div class="sub"><div class="bh"><h3>Where the plan differs</h3><p>Share of the plan${selOn() ? " on " + esc(selText()) : ""}.</p></div>${bars}</div>
    <div class="sub"><div class="bh"><h3>What peers do that this plan does not</h3><p>Against ${g.risks.length ? esc(andJoin(g.risks)) : esc(selText() || "the storm picked")}</p></div>${gap}</div>`;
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
  const storms = ts ? RISKS.map((r, i) => [r, ts.storms[i], i]).sort((a, b) => b[1] - a[1]).slice(0, 6) : [], cs = S.storm != null ? S.storm : storms.length ? storms[0][2] : 0;
  const nat = []; BYPLAN.forEach((rs, i) => { if (isNat(PLN[i])) nat.push(...rs); });
  const onGoal = nat.filter(r => r.gl.length).length / (nat.length || 1), onLever = nat.filter(r => r[5]).length / (nat.length || 1);
  const fw = FW[S.fw], ladder = S.fw === "rhdr"
    ? [[3, "pillars", "Smarter Growth, People-first Approach, Making Change Happen"], [D.subpillars.length, "subpillars", `responses on the three general (standard) branches fit no family and are left off this page (${DROPPED.n.toLocaleString("en-GB")} in national plans and visions)`], [D.groups.length, "framework families", "the reviewers' families"], [D.families.length, "families", ""], [D.levers.length, "levers", "mechanisms backed by literature, in plan language"]]
    : [[5, "groups", "People, Planet, Prosperity, Peace, Partnership"], [17, "goals", "a response naming several goals gives each an equal part"], [169, "targets", "as tagged on each response"]];
  el.innerHTML = `<div class="band"><span class="eyebrow">Methodology</span><h2>From a plan's own words to one tree for all countries</h2><p class="muted">${CTY.length} countries, ${PLN.length} documents. The running example is ${th ? esc(th.name) + "'s " + esc(tp.title) + ` (${tp.start}–${tp.end})` : "one national plan"}.</p></div>
  <div class="band steps">
    <div class="step"><h2>The documents</h2><div class="sb"><div class="docs">${docs.map(([t, l, c]) => `<div class="doc" style="--c:${c}"><b class="num">${n(t)}</b><span>${l}</span><span class="muted small">${th ? esc(th.name) + ": " + nt(t) : ""}</span></div>`).join("")}</div>
      <p class="note">Each document is read for the period it covers, so a country has a series of plans over time.</p></div></div>
    <div class="step"><h2>The context</h2><div class="sb">
      <div class="cloudbox"><div class="tags">${storms.map(([r, v, i]) => `<button type="button" class="tag" data-storm="${i}" aria-pressed="${i === cs}"><b>${esc(r)}</b>${pct(v)} of the responses answer it</button>`).join("")}</div><div>${dotCloud("mdots", tr, r => r[9].includes(cs))}</div></div></div></div>
    <div class="step"><h2>The responses</h2><div class="sb">
      <div class="tags">${pickEx.map(r => `<span class="tag"><b>${esc(r[1])}</b><span class="muted">“${esc(String(r[15][1]).slice(0, 150))}${String(r[15][1]).length > 150 ? "…" : ""}”</span></span>`).join("")}</div></div></div>
    <div class="step"><h2>The framework</h2><div class="sb">
      <div class="ladder">${ladder.map(([v, l, d]) => `<div class="rung"><b class="num">${v}</b>${esc(l)}${d ? `<div class="note">${esc(d)}</div>` : ""}</div>`).join("")}</div></div></div>
    <div class="step"><h2>Placing the responses</h2><div class="sb">
      ${one ? `<div class="parts"><div class="part"><span class="eyebrow">Response</span><p><b>${esc(one[1])}</b></p><p class="small muted">“${esc(String(one[15][1]).slice(0, 180))}”</p></div>
        <div class="part"><span class="eyebrow">On the tree</span><p>${esc([PNAME[LEAF.rhdr[one.rl].g].name, LEAF.rhdr[one.rl].name, fam ? G[fam.group_id].group : "", fam ? fam.family : "", lv ? lv.lever : ""].filter(Boolean).join(" › "))}</p></div>
        <div class="part"><span class="eyebrow">Read as</span><p>${esc(oriOf(one))}${one[9].length ? "; answers " + esc(one[9].map(i => RISKS[i]).join(", ")) : ""}${one.gl.length ? "; SDG " + one.gl.join(", ") : ""}</p></div></div>` : ""}</div></div>
    <div class="step"><h2>The mother tree</h2><div class="sb"><div id="me-hl"></div><p class="muted small">Every country's latest national plan, each counted once. Click a bough or a storm to open the Regional overview on it.</p>
      <div class="treebox"><svg id="me-tree" role="img" aria-label="The mother tree"></svg></div></div></div>
  </div>`;
  const all = CTY.map(LATEST).filter(p => p && natRows(p).length >= P.min_n).map(p => stat(p, NOF));
  const mm = meanMap(all, s => s.comp), mk = FW[S.fw].leaves.map(l => l.k).sort((a, b) => (mm[b] || 0) - (mm[a] || 0))[0];
  $("#me-hl").innerHTML = hl(say(leafName(mk)));
  const go = f => k => { S.tab = "regional"; S.region = "All"; S.year = null; f(k); scrollTo(0, 0); };
  tree($("#me-tree"), all, { flt: NOF, onPick: go(k => { S.sel = null; pickSel(k); }), onStorm: go(k => { S.storm = null; pickStorm(k); }) });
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
  writeHash(); drawCharts();
  if (sq) { const i = $(`#tab-${S.tab} input[type=search]`); if (i) { i.focus(); i.setSelectionRange(caret, caret); } }
}
document.addEventListener("change", e => { const t = e.target; if (t.dataset.f !== "addpeer" || !t.value) return;
  const base = S.peers === "custom" ? S.custom : peersOf(SLUG[S.c]).map(x => x.c.slug); S.custom = base.concat(t.value); S.peers = "custom"; redraw(); });
addEventListener("hashchange", () => { readHash(); redraw(); });
S.xk = "storm";
readHash();
$("#foot").textContent = `Built ${D.built || ""}. ${CTY.length} countries, ${PLN.filter(isNat).length} national plans. Shares, not counts: each country counts once.`;
redraw();
if (!EMBED && "serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => {});
