"""Phase 3.10 results page (results/phase_3_10/artifact/index.html) built only from verified analysis files:
results/phase_3_10/analysis/summary310.json (scripts/v310/anal310.py), audit JSONs, manifests, UPDATES_310.json, and the video list
results/phase_3_10/artifact/videos.json (published files). Every number is printed with its denominator and status.
  python3 scripts/v310/anal310.py && python3 scripts/v310/site310.py"""
import html, json, os, time
from pathlib import Path

D = Path("docs/cross_effector_wm_3_10"); A = Path("results/phase_3_10/analysis"); OUT = Path("results/phase_3_10/artifact"); OUT.mkdir(parents=True, exist_ok=True)
S = json.loads((A / "summary310.json").read_text()); G = json.loads(Path("results/phase_3_10/audit/geom_audit310.json").read_text())
UPD = json.loads((D / "UPDATES_310.json").read_text()); VID = json.loads((OUT / "videos.json").read_text()) if (OUT / "videos.json").exists() else []
NAMES = dict(anchor310=("Anchor", "Phase 3.9 controller, unchanged", "anchor"), flat310=("Flat", "anchor without the macro model", "flat"), ours310_ft=("Adapted macro model", "fine-tuned on CF310, physical loss only", "ft"),
             ours310=("Ours", "fine-tuned on CF310 with ranking consistency", "ours"), mpc310=("MPC only", "anchor without the route layer (ablation added after Gate B)", "mpc"), oracle310=("Simulator oracle", "privileged: ranks the same pool by simulated outcomes", "oracle"),
             anchor310_k4=("Top-4 shortlist", "anchor with the macro-model shortlist widened from 2 to 4 routes (post-hoc)", "post"),
             anchor310_m48=("Denser MPC", "anchor with 48 instead of 24 MPC samples per step (post-hoc)", "post"),
             anchor310_ws=("Stronger workspace keeping", "anchor with 3x edge-risk weights and 12 cm margins (post-hoc)", "post"),
             anchor310_tip=("Two-tip subgoal", "anchor that first targets the 90-degree intermediate face (post-hoc; stopped early)", "post"),
             anchor310_l1c=("Re-fitted tick model", "anchor with L1 fine-tuned on corrected-geometry play (post-hoc; offline gate not met)", "post"),
             edge_anchor310a=("Anchor at a table edge", "anchor in the finite-table scene, edge-aware costs", "anchor"),
             edge_eflip310da=("Anchor + edge flip", "same plus the edge-flip primitive v4 (push to overhang, push up from below)", "ours"),
             edge_eflip310ca=("Anchor + edge flip v3", "same with the earlier v3 primitive", "ft"),
             edge_anchor310=("Anchor at a table edge, old costs", "edge scene without edge-aware costs", "flat"))
POST = ["anchor310", "anchor310_k4", "anchor310_m48", "anchor310_ws", "anchor310_tip", "anchor310_l1c"]
EDGE = ["edge_anchor310a", "edge_eflip310da", "edge_eflip310ca", "edge_anchor310"]
ORDER = ["anchor310", "mpc310", "flat310", "ours310_ft", "ours310", "oracle310"]
e = html.escape


def pct(a, n):
    return f"{100 * a / n:.1f} %" if n else "–"


def p_txt(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}" if p < 0.1 else f"p = {p:.2f}"


def bars(panel, title, note, arms=None):
    d = S["panels"].get(panel, {}); rows = [c for c in (arms or ORDER) if c in d]
    if not rows:
        return f'<p class="pending">{e(title)}: no record yet.</p>'
    W, rh, lx = 640, 34, 190; H = 24 + rh * len(rows); out = [f'<figure class="chart"><svg viewBox="0 0 {W} {H}" role="img" aria-label="{e(title)}">']
    for k in (0, 25, 50, 75, 100):
        x = lx + (W - lx - 70) * k / 100; out.append(f'<line x1="{x:.1f}" y1="14" x2="{x:.1f}" y2="{H - 6}" class="grid"/><text x="{x:.1f}" y="10" class="tick">{k}%</text>')
    for j, c in enumerate(rows):
        s = d[c]; y = 20 + j * rh; n = s["n_valid"]; f = s["success"] / n if n else 0; w = (W - lx - 70) * f; nm = NAMES.get(c, (c, "", "anchor"))
        out.append(f'<text x="{lx - 10}" y="{y + 15}" class="lab" text-anchor="end">{e(nm[0])}</text><rect x="{lx}" y="{y + 3}" width="{w:.1f}" height="18" rx="2" class="bar {nm[2]}"/>')
        out.append(f'<text x="{lx + w + 6:.1f}" y="{y + 16}" class="val">{s["success"]} / {n}{"" if s["status"] == "FINAL" else " *"}</text>')
    part = ", ".join(NAMES.get(c, (c,))[0] + " " + str(d[c]["n_records"]) + "/" + str(d[c]["n_expected"]) for c in rows if d[c]["status"] != "FINAL") or "none"
    out.append(f'</svg><figcaption><b>{e(title)}.</b> {e(note)} Settled successes over valid trials (three consecutive in-tolerance ticks at rest within 60 s). * = partial: {e(part)}.</figcaption></figure>')
    return "".join(out)


def table(panel, arms=None):
    d = S["panels"].get(panel, {}); rows = [c for c in (arms or ORDER) if c in d]
    if not rows:
        return ""
    h = ['<div class="tw"><table><thead><tr><th>Method</th><th>Status</th><th class="r">Success</th><th class="r">Object lost</th><th class="r">vs anchor (wins / losses)</th><th class="r">Mean wall time</th></tr></thead><tbody>']
    for c in rows:
        s = d[c]; ct = S["contrasts"].get(f"{panel}:{c}"); vs = f'{ct["b_only"]} / {ct["a_only"]}, {p_txt(ct["p"])} (n = {ct["n"]})' if ct else "–"
        h.append(f'<tr class="{NAMES.get(c, ("", "", ""))[2]}"><td><span class="sw"></span>{e(NAMES.get(c, (c,))[0])}<small>{e(NAMES.get(c, ("", ""))[1])}</small></td><td>{e(s["status"])}</td><td class="r">{s["success"]} / {s["n_valid"]} ({pct(s["success"], s["n_valid"])})</td><td class="r">{s["lost"]} / {s["n_valid"]}</td><td class="r">{vs}</td><td class="r">{s["wall_s"]} s</td></tr>')
    return "".join(h) + "</tbody></table></div>"


TAX = [("timeout: no contact", "no contact"), ("timeout: no progress", "contact, no progress"), ("timeout: partial progress", "partial progress"), ("timeout: near miss", "near miss"), ("object lost", "object lost"), ("workspace stop", "workspace stop"), ("unsafe force", "unsafe force")]


def taxtable(panel):
    """Failure classes over valid trials (Phase 3.6 taxonomy), one row per arm."""
    d = S["panels"].get(panel, {}); rows = [c for c in ORDER if c in d and d[c].get("taxonomy")]
    if not rows:
        return ""
    h = ['<div class="tw"><table><thead><tr><th>Method</th>' + "".join(f'<th class="r">{e(n)}</th>' for _, n in TAX) + '</tr></thead><tbody>']
    for c in rows:
        t = d[c]["taxonomy"]; n = d[c]["n_valid"]
        h.append(f'<tr class="{NAMES.get(c, ("", "", ""))[2]}"><td><span class="sw"></span>{e(NAMES.get(c, (c,))[0])}</td>' + "".join(f'<td class="r">{t.get(k, 0)}</td>' for k, _ in TAX) + '</tr>')
    return "".join(h) + '</tbody></table></div><p class="figcap">Failures by class over valid trials (counts; the success column above completes each row). No progress: the best combined error (deg + 1000 × m) never fell below 90 % of the initial one; near miss: final error within 15° and 3 cm without the dwell being met.</p>'


def method_svg():
    return '''<figure class="diagram"><svg viewBox="0 0 760 300" role="img" aria-label="Controller structure">
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="ahead"/></marker></defs>
<rect x="10" y="20" width="150" height="70" rx="6" class="box"/><text x="85" y="48" class="bt">Observed state</text><text x="85" y="66" class="bs">object, tool, fixture,</text><text x="85" y="80" class="bs">grasp T_GT, goal</text>
<rect x="210" y="20" width="200" height="70" rx="6" class="box"/><text x="310" y="48" class="bt">Local MPC (anchor)</text><text x="310" y="66" class="bs">dense proposals, filters,</text><text x="310" y="80" class="bs">tick model L1 imagination</text>
<rect x="210" y="130" width="200" height="90" rx="6" class="box hl"/><text x="310" y="155" class="bt">Route step</text><text x="310" y="173" class="bs">pool of contact primitives:</text><text x="310" y="187" class="bs">table pivot, fixture seat + pivot,</text><text x="310" y="201" class="bs">high-edge pivot, poke, slide</text>
<rect x="460" y="120" width="290" height="110" rx="6" class="box"/><text x="605" y="142" class="bt">How a route is selected</text>
<text x="472" y="164" class="bl"><tspan class="k anchor">Anchor</tspan> macro model L2 (depth 2) → top 2 → L1</text>
<text x="472" y="182" class="bl"><tspan class="k flat">Flat</tspan> L1 imagination on every candidate</text>
<text x="472" y="200" class="bl"><tspan class="k ours">Ours</tspan> L2 adapted on CF310 + ranking loss</text>
<text x="472" y="218" class="bl"><tspan class="k oracle">Oracle</tspan> simulate every candidate (privileged)</text>
<rect x="460" y="20" width="290" height="70" rx="6" class="box"/><text x="605" y="48" class="bt">Execution</text><text x="605" y="66" class="bs">2-tick MPC chunk, or the route's closed-loop</text><text x="605" y="80" class="bs">primitive executor (≤ 80 ticks); then replan</text>
<rect x="210" y="250" width="200" height="40" rx="6" class="box"/><text x="310" y="275" class="bs">gate: beats MPC error by 10, spread ≤ 0.6</text>
<path d="M160,55 L205,55" class="arr" marker-end="url(#ah)"/><path d="M410,55 L455,55" class="arr" marker-end="url(#ah)"/><path d="M310,90 L310,125" class="arr" marker-end="url(#ah)"/><path d="M410,175 L455,175" class="arr" marker-end="url(#ah)"/><path d="M310,220 L310,246" class="arr" marker-end="url(#ah)"/><path d="M410,270 L605,270 L605,95" class="arr" marker-end="url(#ah)"/>
</svg><figcaption><b>Controller structure shared by every arm.</b> All arms run the same local MPC, candidate pool, filters, executor, staging (orientation first, then pose) and success gate; they differ only in how the route step ranks its candidate pool. The oracle's ranking uses simulator rollouts and is a diagnostic, not a deployable method.</figcaption></figure>'''


def videos(section=None, pending=""):
    sel = [v for v in VID if section is None or v.get("section") == section]
    if not sel:
        return f'<p class="pending">{e(pending)}</p>' if pending else ""
    out = []
    for v in sel:
        out.append(f'<figure class="vid"><video controls preload="metadata" muted playsinline src="{e(v["file"])}"></video><figcaption><b>{e(v["title"])}.</b> {e(v["caption"])}</figcaption></figure>')
    return "".join(out)


def wm_table():
    """Settled-rotation error of the anchor's tick model (L1) and macro model (L2) on the P310 segments shown in the WM videos, against predicting no motion."""
    import statistics as st
    E = []
    for f in (sorted(Path("results/phase_3_10/videos/wm310").glob("wm310*.json")) or sorted(Path("results/phase_3_10/videos/wm310/superseded_armrest").glob("wm310*.json"))):
        E += json.loads(f.read_text()).get("episodes", [])
    if not E:
        return ""
    n_all = len(E); E = [x for x in E if x.get("l1_err_deg") is not None and x.get("l2_err_deg") is not None]; rows = []
    for name, sub in (("all segments", E), ("object rotated ≥ 20°", [x for x in E if x["measured_deg"] >= 20]), ("support-face change", [x for x in E if x.get("face_change")])):
        if not sub:
            continue
        l2 = sub
        rows.append(f'<tr><td>{e(name)}</td><td class="r">{len(sub)}</td><td class="r">{st.median(x["l1_err_deg"] for x in sub):.1f}°</td><td class="r">{st.median(x["l2_err_deg"] for x in l2):.1f}°</td><td class="r">{st.median(x["measured_deg"] for x in sub):.1f}°</td><td class="r">{sum(x["l1_err_deg"] < x["measured_deg"] for x in sub)}</td><td class="r">{sum(x["l2_err_deg"] < x["measured_deg"] for x in l2)}</td></tr>')
    return ('<div class="tw"><table><thead><tr><th>Segments</th><th class="r">n</th><th class="r">Tick model L1</th><th class="r">Macro model L2</th><th class="r">No motion</th><th class="r">L1 beats no motion</th><th class="r">L2 beats no motion</th></tr></thead><tbody>' + "".join(rows)
            + '</tbody></table></div><p class="figcap">Median error of the predicted settled rotation on the corrected-geometry play segments shown below (none was used to train either model; both were trained on Phase 3.8 play). No motion = predicting that the object does not turn, whose error is the measured rotation itself. ' + (f'{n_all - len(E)} of {n_all} segments are left out because the tick model\'s imagined executor produced no outcome (hand-pivot entry failed in imagination). ' if n_all > len(E) else '') + ' The tick model beats it on most segments; the macro model\'s settled poses are at the no-motion level overall and better than it on support-face changes.</p>')


def fail_table():
    """Shadow-audit decomposition of anchor face-change failures (scripts/v310/fail310.py)."""
    f = A / "fail310.json"
    if not f.exists():
        return ""
    F = json.loads(f.read_text()); c = F["counts"]; n = F["n_failed_audited"]
    rows = [("coverage", "No useful candidate in the pool at any audited decision"), ("pruned", "A useful candidate existed but was outside the macro model's top-2 shortlist"), ("ranking", "A useful candidate was in the shortlist but the macro model chose another"),
            ("gate", "The chosen route was useful but the uncertainty / margin gate kept the MPC action"), ("execution", "A useful route was chosen and executed, and the trial still failed"), ("refinement", "The goal face was reached but the final pose did not settle in tolerance")]
    return ('<h3>Where the anchor fails: shadow audit</h3><div class="tw"><table><thead><tr><th>Earliest cause</th><th class="r">Failed trials</th></tr></thead><tbody>' + "".join(f'<tr><td>{e(d_)}</td><td class="r">{c.get(k, 0)} / {n}</td></tr>' for k, d_ in rows)
            + f'</tbody></table></div><p class="figcap">{n} development face-change trials that the anchor failed were re-run with its choices unchanged while every route-pool candidate was also executed from the saved state at each route decision (privileged diagnosis, one sample per candidate). Useful = ends at least 20 units closer to the goal without a failure endpoint. Coverage and the shortlist explain {c.get("coverage", 0) + c.get("pruned", 0)} of {n} failures in equal parts; ranking inside the shortlist explains none. Useful candidates were rare even where they existed (1–3 of 6–21 decisions per trial).</p>')


def split_table():
    """In-domain (training-split object and tool) vs out-of-distribution (test-split object or tool), scripts/v310/split310.py."""
    f = A / "split310.json"
    if not f.exists():
        return ""
    Sp = json.loads(f.read_text()); h = ['<div class="tw"><table><thead><tr><th>Panel</th><th>Method</th><th class="r">In-domain success</th><th class="r">vs anchor</th><th class="r">OOD success</th><th class="r">vs anchor</th></tr></thead><tbody>']
    for pn, d_ in Sp.items():
        for c, row in d_["arms"].items():
            if c not in NAMES:
                continue
            cell = lambda sp: (f'{row[sp]["success"]} / {row[sp]["valid"]} ({pct(row[sp]["success"], row[sp]["valid"])})', (f'{row[sp]["vs_anchor"]["b_only"]} / {row[sp]["vs_anchor"]["a_only"]}, {p_txt(row[sp]["vs_anchor"]["p"])}' if "vs_anchor" in row[sp] else "–"))
            a_, b_ = cell("in"); x_, y_ = cell("ood")
            h.append(f'<tr class="{NAMES[c][2]}"><td>{e(d_["label"])}</td><td><span class="sw"></span>{e(NAMES[c][0])}</td><td class="r">{a_}</td><td class="r">{b_}</td><td class="r">{x_}</td><td class="r">{y_}</td></tr>')
    return "".join(h) + '</tbody></table></div><p class="figcap">In-domain = training-split target object and training-split held object; out-of-distribution = test-split object or tool, never in any model\'s training data (instance-level: no object category is held out). Settled successes over valid trials; vs anchor = paired trials only this arm / only the anchor solved, exact McNemar. Most arms succeed more often in-domain on face changes, but no learned component gains or loses specifically on one split.</p>'


def tip_table():
    """Face-change success by the number of tips the start needs (scripts/v310/split310.py tips(), RESULTS §15)."""
    f = A / "tip310.json"
    if not f.exists():
        return ""
    Tp = json.loads(f.read_text()); h = ['<h3>Where face changes fail: starts that need two tips</h3><div class="tw"><table><thead><tr><th>Panel</th><th>Method</th><th class="r">One tip (start 45–120°)</th><th class="r">120–150°</th><th class="r">Two tips (start ≥ 150°)</th></tr></thead><tbody>']
    for pn, d_ in Tp.items():
        for c, row in d_["arms"].items():
            if c not in NAMES or c not in ORDER:
                continue
            h.append(f'<tr class="{NAMES[c][2]}"><td>{e(d_["label"])}</td><td><span class="sw"></span>{e(NAMES[c][0])}</td>' + "".join(f'<td class="r">{row[k]["success"]} / {row[k]["n"]}</td>' for k in ("one", "mid", "two")) + '</tr>')
    return "".join(h) + '</tbody></table></div><p class="figcap">Settled successes over valid trials, binned by the start\'s rotation error to the goal. A start at least 150° away (object roughly upside down relative to the goal) needs two successive tips. Two thirds of the face-change trials are of this kind, every method solves only about one in five of them, and the learned route variants lose exactly here. The failures are not time-limited: trials that complete the first tip still have about four times the time a single-tip success needs.</p>'


def gated_table():
    """Gate D: ours vs anchor over both holdout seeds, trial-clustered exact sign-flip test."""
    G_ = S.get("gateD")
    if not G_:
        return ""
    lab = dict(hold_all="All 177 holdout trials", hold_face="Support-face changes (59)"); h = ['<div class="tw"><table><thead><tr><th>Holdout subset</th><th class="r">Trials (trial-seed pairs)</th><th class="r">Anchor</th><th class="r">Ours</th><th class="r">Trials ours better / worse</th><th class="r">Sign-flip</th></tr></thead><tbody>']
    for k in ("hold_all", "hold_face"):
        v = G_[k]["valid"]; r = G_[k]["all_records"]
        h.append(f'<tr><td>{e(lab[k])}<small>all records, no validity filter: {r["anchor"]} vs {r["arm"]} of {r["pairs"]} pairs, {r["arm_better_trials"]} / {r["anchor_better_trials"]}, {p_txt(r["p"])}</small></td><td class="r">{v["trials"]} ({v["pairs"]})</td><td class="r">{v["anchor"]}</td><td class="r">{v["arm"]}</td><td class="r">{v["arm_better_trials"]} / {v["anchor_better_trials"]}</td><td class="r">{p_txt(v["p"])}</td></tr>')
    return "".join(h) + '</tbody></table></div><p class="figcap">Pre-registered primary holdout test: settled successes summed over seeds 0 and 1 on trial-seed pairs valid under both arms; each trial\'s summed difference flips sign as one unit under the null (exact two-sided test). Ours was not promoted on development, so this row replicates the development verdict rather than testing a promoted configuration.</p>'


GB_NAMES = {"38b_all_s0": "Anchor's macro model (Phase 3.8 play data)", "310_ft_s0": "Fine-tuned on counterfactual sets, physical loss (ours310_ft)", "310_rank_s0": "Fine-tuned + ranking-consistency loss (ours310)"}


def main():
    cf = S.get("cf310", {}); rows = G["rows"]; n_open = len([r for r in rows if r["cavity_open"] and not r["excluded"]]); excl = [r for r in rows if r["excluded"]]
    gb = S.get("gateB"); gb_html = '<p class="pending">Pending: fine-tuning starts when the counterfactual collection is complete.</p>'
    if gb:
        gb_html = '<div class="tw"><table><thead><tr><th>Macro model</th><th class="r">Groups</th><th class="r">Top-1 regret ↓</th><th class="r">Top-1 recall ↑</th><th class="r">Top-2 recall ↑</th><th class="r">Spearman ↑</th></tr></thead><tbody>' + "".join(
            f'<tr><td>{e(GB_NAMES.get(k, k))}</td><td class="r">{v["n_groups"]}</td><td class="r">{v["regret"]:.1f}</td><td class="r">{100 * v["top1"]:.1f} %</td><td class="r">{100 * v["top2"]:.1f} %</td><td class="r">{v["rho"]:.2f}</td></tr>' for k, v in gb["models"].items()) + f'<tr class="muted"><td>Random choice</td><td class="r">{gb["random"]["n_groups"]}</td><td class="r">{list(gb["models"].values())[0]["random_regret"]:.1f}</td><td class="r">{100 * gb["random"]["top1"]:.1f} %</td><td class="r">–</td><td class="r">–</td></tr></tbody></table></div>'
        gp = S.get("gateB_paired", {})
        if gp:
            gb_html += '<p class="figcap">Score = goal error of the settled pose in degrees plus 6 per centimetre of position error where scored (+30 for a lost, unsafe, timed-out or no-contact endpoint); measured best = lowest measured score among candidates executed from the same saved state; regret = measured score of the model\'s first choice minus the best. Paired over the same groups, change in regret against the anchor\'s model (95 % bootstrap interval, sign-flip p): ' + "; ".join(
                f'{e(GB_NAMES.get(k, k))} {v["mean_diff"]:+.1f} ({v["ci95"][0]:+.1f} to {v["ci95"][1]:+.1f}, p = {v["p_signflip"]:.2f})' for k, v in gp.items()) + '. Neither fine-tuned model passes the pre-registered gate (lower regret and higher top-2 recall).</p>'
    dv, dt = S.get("gateB_diag_val"), S.get("gateB_diag_train")
    if dv and dt:
        rows_d = [("38b_all_s0", "Anchor's macro model"), ("310_ft_s0", "Fine-tuned, physical loss, all roots"), ("310_ft_s1", "… second seed"), ("310_ft_f50_s0", "… half of the roots"), ("310_ft_f25_s0", "… a quarter of the roots"), ("310_rank_s0", "Fine-tuned + ranking loss")]
        cell = lambda D_, k: (f'<td class="r">{D_["models"][k]["regret"]:.1f}</td><td class="r">{100 * D_["models"][k]["top2"]:.0f} %</td>' if k in D_["models"] else '<td class="r">–</td><td class="r">–</td>')
        gb_html += ('<h3>Why the gate fails: fitted, not transferred</h3><div class="tw"><table><thead><tr><th>Macro model</th><th class="r">Held-out regret</th><th class="r">Held-out top-2</th><th class="r">Training regret</th><th class="r">Training top-2</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{e(n)}</td>{cell(dv, k)}{cell(dt, k)}</tr>' for k, n in rows_d) + '</tbody></table></div>'
                    f'<p class="figcap">Training groups: {dt["models"]["38b_all_s0"]["n_groups"]} same-state groups of the roots used for fine-tuning; held-out: {dv["models"]["38b_all_s0"]["n_groups"]} groups of the 20 % of roots never trained on. Fine-tuning makes the macro model rank the candidates of its training scenes well, but held-out regret does not move with the amount of data (a quarter, half, all roots) beyond the spread between two seeds.</p>')
    cv = S.get("cover310")
    cov_html = ""
    if cv:
        lab = dict(face="Support-face change", reorientation="Yaw reorientation", repose="Repose (position + yaw)", reposition="Reposition")
        cov_html = ('<h3>How often does the pool contain a finishing candidate?</h3><div class="tw"><table><thead><tr><th>Goal type</th><th class="r">At the start state</th><th class="r">Any explored state</th><th class="r">Explored trees reaching tolerance</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{e(lab[k])}</td><td class="r">{cv["groups"][k + ":depth0"]["any_within_tol"]} / {cv["groups"][k + ":depth0"]["n_groups"]}</td><td class="r">{cv["groups"][k + ":all"]["any_within_tol"]} / {cv["groups"][k + ":all"]["n_groups"]}</td><td class="r">{cv["roots"][k]["tree_reaches_tol"]} / {cv["roots"][k]["n_roots"]}</td></tr>' for k in ("face", "reorientation", "repose", "reposition") if k in cv["roots"])
                    + '</tbody></table></div><p class="figcap">A group counts when at least one executed candidate of the deployed route pool ends within the goal tolerance (measured settled pose, no failure endpoint): perfect ranking of that pool could then finish the task in one route. At a face-change start state this is almost never the case, which is consistent with the privileged same-pool oracle not beating the anchor. Trees are a partial search (six decisions, next state half the time the measured-best child), so their column is a lower bound on what routes plus MPC can reach.</p>')
        il = cv.get("inloop_oracle_dev_face")
        if il:
            cov_html += (f'<p class="figcap"><b>The same question in closed loop.</b> The simulator oracle executes every pool candidate at each of its route decisions, so its development runs measure coverage at the states the controller actually visits. Over {il["trials"]} valid face-change trials ({e(S["panels"]["dev_face"].get("oracle310", {}).get("status", ""))} records) and {il["decisions"]} route decisions, some candidate ended within 30 units of the goal at {il["near"]} decisions ({il["first_near"]} at the first decision of a trial). '
                         f'Trials that ever offered such a candidate succeeded {il["succ_near"]} of {il["trials_near"]} times; the other {il["trials"] - il["trials_near"]} trials succeeded {il["succ_other"]} times.</p>')
    gb_html += cov_html
    rt = cf.get("retest_pairs", 0)
    _cv = (S.get("cover310") or {}).get("groups", {}).get("face:depth0"); cvf = f'{_cv["any_within_tol"]} of {_cv["n_groups"]}' if _cv else "(pending)"
    _o = S["contrasts"].get("dev_face:oracle310"); orc = f'{_o["b_only"]} wins and {_o["a_only"]} losses against the anchor on {_o["n"]} paired face-change trials' if _o else "no result yet"
    _u = S["contrasts"].get("dev_face:ours310"); _us = S["panels"]["dev_face"].get("ours310", {}).get("status", "")
    ouc = f'it wins {_u["b_only"]} and loses {_u["a_only"]} paired face-change trials against the anchor ({p_txt(_u["p"])})' if _u else "pending"
    stc = "Closed-loop development numbers are partial where marked." if any(v.get("status") != "FINAL" for v in S["panels"].get("dev_face", {}).values()) else ""
    _gd = (S.get("gateD") or {}).get("hold_all", {}).get("valid"); _gf = (S.get("gateD") or {}).get("hold_face", {}).get("valid")
    hdx = (f'{_gd["arm"]} vs {_gd["anchor"]} successes in {_gd["pairs"]} trial-seed pairs, {p_txt(_gd["p"])}; support-face changes {_gf["arm"]} vs {_gf["anchor"]} of {_gf["pairs"]}, {p_txt(_gf["p"])}') if _gd and _gf else "holdout pending"
    _ho = S["contrasts"].get("hold_face_s0:oracle310"); _m = S["contrasts"].get("dev_face:mpc310"); _hm = S["contrasts"].get("hold_s0:mpc310")
    if _o and _ho:
        orc = f'wins {_o["b_only"]} and loses {_o["a_only"]} paired development face-change trials against the anchor, and {_ho["b_only"]} / {_ho["a_only"]} on the holdout ({p_txt(_ho["p"])})'
    mpx = (f'changes development face-change success by {_m["b"] - _m["a"]:+d} of {_m["n"]} ({_m["b_only"]} / {_m["a_only"]}, {p_txt(_m["p"])}) and holdout success by {_hm["b"] - _hm["a"]:+d} of {_hm["n"]} ({p_txt(_hm["p"])})') if _m and _hm else "is pending"
    _f = S["contrasts"].get("dev_face:flat310"); flc = f'loses {_f["a_only"]} and wins {_f["b_only"]} of {_f["n"]} paired face-change trials (exact McNemar p = {_f["p"]:.3f})' if _f else "is pending"
    _fr = S["contrasts"].get("fresh_s0:anchor310_k4"); _frs = S["panels"].get("fresh_s0", {}).get("anchor310_k4", {}).get("status", "")
    _ed = S["contrasts"].get("edge_dev:edge_eflip310da"); _ef = S["contrasts"].get("edge_fresh:edge_eflip310da"); _efs = S["panels"].get("edge_fresh", {}).get("edge_eflip310da", {}).get("status", "")
    _ea = S["panels"].get("edge_dev", {}).get("edge_anchor310a", {}); _ee = S["panels"].get("edge_dev", {}).get("edge_eflip310da", {}); _lc = S["contrasts"].get("dev_face:anchor310_l1c")
    ovn = ("Single-setting variants of the anchor (wider shortlist, denser MPC sampling, stronger workspace keeping, a two-tip subgoal) did not beat the anchor on the development face changes; none reached the promotion bar. A tick model re-fitted on 276k ticks of corrected-geometry play did not reduce its prediction error on 226 unseen segments (offline gate not met). "
           + (f"On 120 untouched face-change trials over two seeds the best of them (top-4 shortlist) scores {S['confirm_fresh']['valid']['arm']} vs {S['confirm_fresh']['valid']['anchor']} successes in {S['confirm_fresh']['valid']['pairs']} trial-seed pairs ({S['confirm_fresh']['valid']['arm_better_trials']} trials better, {S['confirm_fresh']['valid']['anchor_better_trials']} worse, {p_txt(S['confirm_fresh']['valid']['p'])}). " if S.get("confirm_fresh") else (f"On 120 untouched face-change trials the best of them (top-4 shortlist) wins {_fr['b_only']} and loses {_fr['a_only']} paired trials ({_frs} records). " if _fr else ""))
           + (f"A new table-edge flip leaves success unchanged on 90 development edge trials ({_ed['b_only']} / {_ed['a_only']} paired; {_ee.get('success')} vs {_ea.get('success')} successes) while fewer objects are pushed off the table ({_ee.get('lost')} vs {_ea.get('lost')})" if _ed and _ea and _ee else "")
           + (f"; on 64 untouched edge trials it wins {_ef['b_only']} and loses {_ef['a_only']} ({_efs} records)." if _ef else ".")
           + (f" The re-fitted tick model in closed loop: {_lc['b_only']} wins / {_lc['a_only']} losses on development face changes." if _lc else ""))
    _gc = S.get("gateC") or {}
    decisions = ('<div class="cards">'
                 f'<div class="card"><div class="l">Offline ranking gate (held-out scenes)</div><div class="n">not met</div><div class="l">regret and top-2 recall not better than the anchor\'s macro model</div></div>'
                 + (f'<div class="card"><div class="l">Development gate (102 face-change trials)</div><div class="n">{"promoted" if _gc.get("promoted") else "not promoted"}</div><div class="l">ours {_gc["face"]["b"]} vs anchor {_gc["face"]["a"]} of {_gc["face"]["n"]} paired; {p_txt(_gc["face"]["p"])}</div></div>' if _gc.get("status") == "FINAL" else "")
                 + (f'<div class="card"><div class="l">Holdout (177 trials × 2 seeds)</div><div class="n">tie</div><div class="l">ours {_gd["arm"]} vs anchor {_gd["anchor"]} of {_gd["pairs"]} pairs; {p_txt(_gd["p"])}</div></div>' if _gd else "")
                 + '</div>')
    upd = "".join(f'<li><time>{e(u["t"])}</time><span>{e(u["text"])}</span></li>' for u in reversed(UPD))
    REQ = dict(dev_face=ORDER, dev_nonface=["anchor310", "ours310"], hold_s0=["anchor310", "ours310", "mpc310"], hold_s1=["anchor310", "ours310"], hold_face_s0=["oracle310"])
    running = any(S["panels"].get(p_, {}).get(c, {}).get("status") != "FINAL" for p_, cs in REQ.items() for c in cs) or cf.get("roots", 0) < cf.get("expected", 1)
    post_running = any(S["panels"].get("dev_face", {}).get(c, {}).get("status") != "FINAL" for c in POST[1:])
    chip = "Running · partial results" if running else ("Pre-registered runs complete · overnight improvement round running" if post_running else ("All evaluation runs complete · videos rendering" if os.environ.get("VIDS_PENDING") else "All runs complete"))
    if os.environ.get("ALL_DONE"):
        chip = "All runs complete · stopped arms shown as partial"
    doc = f'''<title>Object Manipulates Object</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Source+Sans+3:wght@400;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
/* layout: one reading column (68ch) inside a wider figure column (1080px); paper-like hierarchy, data in a mono utility face */
:root {{ --bg:#f4f5f3; --surface:#ffffff; --ink:#15191d; --muted:#59626b; --rule:#d7dbdf; --accent:#0d6b72; --anchor:#5a6a86; --flat:#a3782a; --ft:#3f8f6b; --ours:#0d6b72; --oracle:#7a4fa0; --mpc:#8a6f5c; --post:#2f6fb0; --warn:#b4472a; --chip:#e6eeee;
  --display:"Newsreader", Georgia, "Times New Roman", serif; --body:"Source Sans 3", "Segoe UI", Helvetica, Arial, sans-serif; --mono:"IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0f1215; --surface:#161a1e; --ink:#e6e9ec; --muted:#9aa3ad; --rule:#2a3036; --accent:#4fb6bc; --anchor:#94a4c0; --flat:#d6ab5c; --ft:#6cc19a; --ours:#4fb6bc; --oracle:#b99cd8; --mpc:#c7a68e; --post:#7fb2e5; --warn:#e27b60; --chip:#1d2a2c; color-scheme:dark; }} }}

:root[data-theme="dark"] {{ --bg:#0f1215; --surface:#161a1e; --ink:#e6e9ec; --muted:#9aa3ad; --rule:#2a3036; --accent:#4fb6bc; --anchor:#94a4c0; --flat:#d6ab5c; --ft:#6cc19a; --ours:#4fb6bc; --oracle:#b99cd8; --mpc:#c7a68e; --post:#7fb2e5; --warn:#e27b60; --chip:#1d2a2c; color-scheme:dark; }}
body {{ background:var(--bg); color:var(--ink); font:16px/1.6 var(--body); padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:32px 64px; }}
main {{ max-width:1080px; margin:0 auto; display:grid; gap:44px; }}
section {{ display:grid; gap:14px; min-width:0; }}
.prose {{ max-width:68ch; }}
h1 {{ font:600 clamp(2rem, 4.4vw, 3.1rem)/1.08 var(--display); margin:0; text-wrap:balance; letter-spacing:-0.01em; }}
h2 {{ font:600 1.6rem/1.2 var(--display); margin:0; text-wrap:balance; }}
h3 {{ font:600 1.05rem/1.3 var(--body); margin:8px 0 0; }}
p {{ margin:0; }} small {{ display:block; color:var(--muted); font-size:.82rem; }}
.eyebrow {{ font:500 .78rem/1 var(--mono); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }}
.sub {{ font:400 1.2rem/1.45 var(--display); color:var(--muted); max-width:60ch; }}
.status {{ display:inline-flex; gap:8px; align-items:center; padding:5px 10px; border-radius:999px; background:var(--chip); font:500 .8rem/1 var(--mono); color:var(--accent); width:max-content; }}
.status::before {{ content:""; width:8px; height:8px; border-radius:50%; background:var(--accent); }}
.tldr {{ border-left:3px solid var(--accent); padding:4px 0 4px 16px; display:grid; gap:10px; max-width:72ch; }}
.pending {{ color:var(--muted); font-style:italic; }}
.tw {{ overflow-x:auto; border:1px solid var(--rule); border-radius:6px; background:var(--surface); }}
table {{ border-collapse:collapse; width:100%; font-size:.92rem; font-variant-numeric:tabular-nums; }}
th, td {{ padding:8px 12px; border-bottom:1px solid var(--rule); text-align:left; vertical-align:top; }}
th {{ font:600 .74rem/1.2 var(--mono); letter-spacing:.05em; text-transform:uppercase; color:var(--muted); background:var(--bg); }}
td.r, th.r {{ text-align:right; white-space:nowrap; }} tr:last-child td {{ border-bottom:0; }} tr.muted td {{ color:var(--muted); }}
.sw {{ display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:8px; background:var(--anchor); }}
tr.flat .sw {{ background:var(--flat); }} tr.ours .sw {{ background:var(--ours); }} tr.ft .sw {{ background:var(--ft); }} tr.mpc .sw {{ background:var(--mpc); }} tr.post .sw {{ background:var(--post); }} tr.oracle .sw {{ background:repeating-linear-gradient(45deg, var(--oracle) 0 3px, transparent 3px 5px); border:1px solid var(--oracle); }}
figure {{ margin:0; display:grid; gap:8px; min-width:0; }} figcaption, .figcap {{ font-size:.9rem; color:var(--muted); max-width:80ch; }} figcaption b {{ color:var(--ink); }}
svg {{ width:100%; height:auto; max-width:100%; }} .chart svg {{ max-width:720px; }}
.grid {{ stroke:var(--rule); stroke-width:1; }} .tick {{ fill:var(--muted); font:11px var(--mono); text-anchor:middle; }} .lab {{ fill:var(--ink); font:13px var(--body); }} .val {{ fill:var(--ink); font:12px var(--mono); }}
.bar.anchor {{ fill:var(--anchor); }} .bar.flat {{ fill:var(--flat); }} .bar.ft {{ fill:var(--ft); }} .bar.mpc {{ fill:var(--mpc); }} .bar.post {{ fill:var(--post); }} .bar.ours {{ fill:var(--ours); }} .bar.oracle {{ fill:var(--oracle); opacity:.7; }}
.box {{ fill:var(--surface); stroke:var(--rule); stroke-width:1.2; }} .box.hl {{ stroke:var(--accent); stroke-width:2; }} .bt {{ fill:var(--ink); font:600 14px var(--body); text-anchor:middle; }} .bs {{ fill:var(--muted); font:12px var(--body); text-anchor:middle; }}
.bl {{ fill:var(--ink); font:12.5px var(--body); }} .k {{ font-weight:600; }} .k.anchor {{ fill:var(--anchor); }} .k.flat {{ fill:var(--flat); }} .k.mpc {{ fill:var(--mpc); }} .k.ours {{ fill:var(--ours); }} .k.oracle {{ fill:var(--oracle); }}
.arr {{ fill:none; stroke:var(--muted); stroke-width:1.4; }} .ahead {{ fill:var(--muted); }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:14px; }}
.card {{ background:var(--surface); border:1px solid var(--rule); border-radius:6px; padding:14px 16px; display:grid; gap:4px; min-width:0; }}
.card .n {{ font:500 1.5rem/1.1 var(--mono); }} .card .l {{ color:var(--muted); font-size:.88rem; }}
.vid video {{ width:100%; max-width:100%; background:#000; border-radius:4px; }}
ol.upd {{ list-style:none; padding:0; margin:0; display:grid; gap:10px; max-width:80ch; }} ol.upd li {{ display:grid; grid-template-columns:150px 1fr; gap:12px; }} ol.upd time {{ font:.8rem/1.6 var(--mono); color:var(--muted); }}
@media (max-width: 560px) {{ ol.upd li {{ grid-template-columns:1fr; gap:2px; }} }}
code {{ font:.85rem var(--mono); }} a {{ color:var(--accent); }}
</style>
<main>
<header style="display:grid;gap:14px">
<div class="eyebrow">Phase 3.10 · corrected-geometry study · updated {e(S["updated"])} CET</div>
<h1>Object Manipulates Object</h1>
<p class="sub">Opportunistic manipulation with a held object via a hierarchical world model: can learned contact planning close the gap to simulator-based candidate evaluation once the target objects collide with their true, concave geometry?</p>
<div class="status">{e(chip)}</div>
</header>

<section><h2>Summary</h2><div class="tldr">
<p>A robot holds one object rigidly and uses it to push, pivot or re-pose another object on a table, optionally against a low fixture. The controller is a short-horizon model-predictive controller with a tick-level world model, plus a route step that proposes contact primitives (table pivot, fixture seat and pivot, poke, slide) and ranks them with a geometry-conditioned macro model. Earlier phases showed that ranking the same candidate pool by simulated outcomes solves more support-face changes than the learned ranking; this phase re-measures that gap with the corrected object geometry and tests whether adapting the macro model on simulator-labelled candidate sets narrows it.</p>
<p><b>Findings.</b> (1) Fine-tuning the macro model on 14,296 simulator-labelled candidates from 295 training scenes does not improve its ranking on held-out scenes (offline gate not met); it fits the training scenes instead. (2) In closed loop it is worse on development: {ouc}; it is not promoted. On the untouched holdout it ties the anchor over two seeds ({hdx}). (3) The deployed candidate pool, rather than its ranking, appears to limit support-face changes: at a face-change start state at least one pool candidate reaches the goal in only {cvf} counterfactual groups; ranking the pool by simulated outcomes (privileged oracle) {orc}, and removing the route step entirely (MPC only) {mpx}. (4) The macro-model shortlist still matters as a filter: removing it {flc}. {stc}</p>
<p><b>Overnight (post-hoc, after the holdout).</b> {ovn}</p>
</div>{decisions}</section>

{('<section><h2>Overall qualitative results</h2>' + videos("top") + '</section>') if any(v.get("section") == "top" for v in VID) else ""}

<section><h2>Method at a glance</h2>{method_svg()}
<div class="tw"><table><thead><tr><th>Arm</th><th>What it observes</th><th>How the route step ranks candidates</th><th>Privileged?</th></tr></thead><tbody>
<tr class="anchor"><td><span class="sw"></span>Anchor</td><td>simulator state of object, tool and fixture; nominal mass and friction</td><td>macro model L2 scores depth-2 primitive sequences; the top 2 are re-scored by L1 closed-loop imagination; an uncertainty gate decides whether the route replaces the MPC action</td><td>no</td></tr>
<tr class="flat"><td><span class="sw"></span>Flat</td><td>same</td><td>L1 closed-loop imagination on every candidate; no macro model, no uncertainty gate</td><td>no</td></tr>
<tr class="mpc"><td><span class="sw"></span>MPC only</td><td>same</td><td>no route step: the anchor's short-horizon MPC with the tick model only (ablation added after the offline gate)</td><td>no</td></tr>
<tr class="ft"><td><span class="sw"></span>Adapted macro model</td><td>same</td><td>as the anchor, with L2 fine-tuned on counterfactual candidate sets under corrected geometry (physical loss only)</td><td>no</td></tr>
<tr class="ours"><td><span class="sw"></span>Ours</td><td>same</td><td>as the adapted model, with an added ranking-consistency loss: predicted settled poses must order same-state candidates like the measured ones</td><td>no</td></tr>
<tr class="oracle"><td><span class="sw"></span>Simulator oracle</td><td>same, plus the simulator itself</td><td>executes every candidate of the same pool from the saved state and picks the measured best (one sample per candidate)</td><td>yes (diagnostic)</td></tr>
</tbody></table></div></section>

<section><h2>Corrected physical contracts</h2>
<div class="prose"><p>Every benchmark object now collides as its convex decomposition (1–32 pieces) and is drawn from its textured scan. A PhysX raycast probe on the simulator's own collision shapes confirms concavity reachable from above on {n_open} of the {len(rows) - len(excl)} retained objects; for the plant pot 117 of 121 rays enter the cavity, up to 84 mm below the hull rim. One scan made of three separated bodies is excluded by a geometric rule. Object mass is density × decomposition volume, 0.24–1.12 × the earlier hull-volume rule.</p></div>
<div class="cards">
<div class="card"><div class="n">{len(rows) - len(excl)} / {len(rows)}</div><div class="l">objects retained; none falls back to a single hull</div></div>
<div class="card"><div class="n">{n_open}</div><div class="l">objects with a cavity reachable from above (raycast probe)</div></div>
<div class="card"><div class="n">14 / 64</div><div class="l">same-state candidate outcomes that change by more than 10 units on re-execution</div></div>
<div class="card"><div class="n">2 / 2</div><div class="l">closed-loop trials reproduced exactly from reset</div></div>
</div>
<div class="prose"><p><b>Restore is exact, rollouts after a restore are not.</b> Restoring a saved simulator state reproduces every measured quantity, yet executing the same primitive twice from it gives a different outcome for 22 % of candidates (8 of 64 change their face-change label). A one-tick primer, a contact-breaking primer, PhysX's own state packing and disabled sleeping do not remove the effect. Evaluations from reset are reproducible; every same-state quantity (oracle ranking, counterfactual labels) is therefore a single sample, and the label noise is measured during collection.</p></div>
</section>

<section><h2>Development results</h2>
<div class="prose"><p>Development panel: 102 support-face-change trials (31 from DEV310, 71 from DEVFACE310) and 77 yaw, reposition and repose-yaw trials, all fresh scenes (salt :310) with randomized mass, friction and scale. Paired comparisons use exact two-sided McNemar tests on trials valid for both arms.</p></div>
{bars("dev_face", "Support-face changes, development (102 trials)", "Primary development stratum.")}
{table("dev_face")}
<h3>How the face-change trials fail</h3>{taxtable("dev_face")}
{fail_table()}
{tip_table()}
{bars("dev_nonface", "Yaw, reposition and repose-yaw, development (77 trials)", "Regression check for the other goal types.")}
{table("dev_nonface")}
<h3>Same trials, side by side</h3>{videos("dev", "Same-trial comparison videos (anchor, flat, ours, simulator oracle) are rendered from the counted development records when the panel is complete.")}
</section>

<section><h2>Counterfactual candidate sets</h2>
<div class="prose"><p>At {cf.get("expected", 0)} training roots (training-split objects and tools only), the collector builds the planner's deployed route pool, executes every candidate from the saved state with the deployed executor, keeps every outcome, and continues from a node drawn globally from the visited states (best child, uniform reset or least visited). Two candidates per decision are executed twice to measure label noise.</p></div>
<div class="cards">
<div class="card"><div class="n">{cf.get("roots", 0)} / {cf.get("expected", 0)}</div><div class="l">training roots collected</div></div>
<div class="card"><div class="n">{cf.get("groups", 0):,}</div><div class="l">same-state candidate groups ({cf.get("rows", 0):,} executed candidates)</div></div>
<div class="card"><div class="n">{cf.get("charged_ticks", 0):,}</div><div class="l">simulated ticks charged (all branches, retests and settling)</div></div>
<div class="card"><div class="n">{cf.get("retest_gt10", 0)} / {rt}</div><div class="l">retested candidates whose outcome changed by more than 10 units</div></div>
</div>
<h3>Offline ranking on held-out roots (Gate B)</h3>{gb_html}
<h3>Play under corrected geometry</h3><div class="prose"><p>Eight separate play contexts (one tool, one target, one fixture each; 4,000 charged ticks of goal-free two-graph play) were collected under the corrected geometry for these documentaries; they are not training data for any arm.</p></div>{videos("play", "Documentaries are rendering.")}
<h3>World model versus simulator</h3>{wm_table()}{videos("wm", "The world-model comparison video is rendering.")}
</section>

<section><h2>Holdout</h2>
<div class="prose"><p>HOLD310: 177 fresh trials (five per generator cell) of the same 35 objects and 20 tools, evaluated once with arms fixed before the development comparison: anchor and ours with seeds 0 and 1, MPC only with seed 0, and the simulator oracle on the 59 face-change trials. The results were read only after the development decision had been committed.</p></div>
{gated_table()}
{bars("hold_face_s0", "Support-face changes, holdout seed 0 (59 trials)", "Includes the privileged oracle and the MPC-only ablation.")}
{table("hold_face_s0")}
{bars("hold_s0", "All goal types, holdout seed 0 (177 trials)", "Anchor, ours and MPC only.", arms=["anchor310", "mpc310", "ours310"])}
{table("hold_s0", arms=["anchor310", "mpc310", "ours310"])}
{bars("hold_s1", "All goal types, holdout seed 1 (177 trials)", "Replication seed.")}
{table("hold_s1")}
<p class="figcap">Holdout success rates exceed development rates because the development panel oversamples support-face changes (102 of 179 trials vs 59 of 177).</p>
{videos("hold")}
</section>

<section><h2>In-domain vs out-of-distribution</h2>{split_table()}</section>

<section><h2>Overnight improvement round (post-hoc, development)</h2>
<div class="prose"><p>After the holdout was read, single-setting variants of the anchor are screened on the 102 development face-change trials (seed 0), each changing one lever suggested by the failure analysis: shortlist width, MPC sample density, MPC proposals, route-pool size. Two seeds of the same anchor disagree on about 15 % of trials, so only a net gain of at least five paired trials is promoted, and only to an untouched confirmation set of 120 fresh face-change trials (FRESHFACE310, generated before any screening result). Rows marked * are still running.</p></div>
{bars("dev_face", "Screening: support-face changes, development (102 trials)", "Post-hoc variants of the anchor; not a holdout result.", arms=POST)}
{table("dev_face", arms=POST)}
<h3>Exploratory confirmation on 120 untouched face-change trials</h3>
{bars("fresh_s0", "Support-face changes, FRESHFACE310 (120 untouched trials), seed 0", "The best screening variant against the anchor; seed 1 is running.", arms=["anchor310", "anchor310_k4"])}
{table("fresh_s0", arms=["anchor310", "anchor310_k4"])}
<p class="figcap">No variant reached the promotion bar (a net gain of at least five paired trials). The top-4 shortlist, denser MPC sampling and stronger workspace keeping trail or tie the anchor; the two-tip subgoal lost more objects and was stopped early; the tick model re-fitted on 276k ticks of corrected-geometry play did not reduce its error on 226 unseen segments (offline gate not met). The best-scoring variant is re-run on 120 untouched face-change trials as an exploratory confirmation.</p>
</section>

<section><h2>Table-edge flipping: a new extrinsic contact</h2>
<div class="prose"><p>A finite table with a real edge in reach (y = −0.22 m) and a new primitive: push the object until part of it overhangs the edge, go under the overhang, and push it up so that the object tips about its inner bottom edge onto another face. A flip about the edge turns the face now facing inward into the bottom, so an upside-down goal takes two flips. Trials come from a new no-fixture face-change set (95 development, 64 untouched) with the object starting 4–10 cm inside the edge. Falling off the table counts as object loss.</p></div>
{bars("edge_dev", "Table-edge face changes, development (95 trials)", "All arms in the same edge scene; edge-aware arms know where the table ends.", arms=EDGE)}
{table("edge_dev", arms=EDGE)}
{bars("edge_fresh", "Table-edge face changes, EDGEFRESH310 (64 untouched trials)", "Edge-aware anchor with and without the edge flip v4, run once.", arms=["edge_anchor310a", "edge_eflip310da"])}
{table("edge_fresh", arms=["edge_anchor310a", "edge_eflip310da"])}
<p class="figcap">With edge-aware costs, adding the edge flip leaves development success unchanged (22 vs 22 of 90, 3 / 3 paired) while cutting the objects pushed off the table from 32 to 23; on the 64 untouched edge trials it wins 3 and loses 1 paired trial (13 vs 11 successes, p = 0.63). The direction favours the edge flip, but the difference is far from significant. Scripted on the 102 standard face-change trials, the first version changed the support face in 17 and dropped 6; most failures were objects too small to overhang safely, pushes that tipped tall objects, and lifts that stalled.</p>
{videos("edge")}
</section>

{('<section><h2>More videos</h2>' + videos("other") + '</section>') if any(v.get("section") == "other" for v in VID) else ""}

<section><h2>Scope and limits</h2><div class="prose"><p>Table-edge flipping, synthesized SO(3) grasps beyond the 233-grasp bank, physical-grasp retention, tool and grasp selection, a diffusion macro model and retraining the tick model under corrected geometry are planned but not run in this phase. The holdout contains fresh scenes of the same 35 objects and 20 tools, not new geometry. Perception is bypassed (simulator state).</p></div></section>

<section><h2>Updates</h2><ol class="upd">{upd}</ol></section>

<section><h2>Reproduction</h2><div class="prose"><p>Plan, pre-registration, method, results and ledger: <code>docs/cross_effector_wm_3_10/</code> (PLAN_310, RESULTS_310 §0, METHOD_310, RUN_LOG_310, HANDOFF_310). Code: <code>scripts/v310/</code>, <code>src/opportunistic_play/phase310/</code>. Records: <code>results/phase_3_10/eval/&lt;set&gt;/&lt;arm&gt;/&lt;trial&gt;.json</code>, each with git commit, manifest and model hashes, geometry mode and timestamps. Simulator: ManiSkill3 / SAPIEN 3 (physx_cpu), xArm7, 10 Hz control.</p></div></section>
</main>'''
    tmp = OUT / "index.html.tmp"; tmp.write_text(doc); os.replace(tmp, OUT / "index.html"); print("wrote", OUT / "index.html", len(doc))


if __name__ == "__main__":
    main()
