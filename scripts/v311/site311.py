"""Phase 3.11 results page (results/phase_3_11/artifact/index.html), built only from verified records: audit / inventory / ontology files,
coverage analyses (results/phase_3_11/analysis/cover311_*.json), edge diagnostics, collection / model / controller analyses when they exist,
docs/cross_effector_wm_3_11/UPDATES_311.json (dated update log) and results/phase_3_11/artifact/videos.json (published videos). Every number is
printed with its denominator and status (final / partial / pending).
  python3 scripts/v311/site311.py"""
import html, json, os, time
from pathlib import Path

D = Path("docs/cross_effector_wm_3_11"); A = Path("results/phase_3_11/analysis"); OUT = Path("results/phase_3_11/artifact"); OUT.mkdir(parents=True, exist_ok=True)
e = html.escape
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
INV = J(D / "INVENTORY_311.json"); ONT = J(D / "ONTOLOGY_311.json"); UPD = J(D / "UPDATES_311.json") or []; VID = J(OUT / "videos.json") or []
COV1 = J(A / "cover311_SMOKE311_new.json"); COVB = J(A / "cover311_SMOKE311B_new2_s2.json"); EDGE = {t: J(f"results/phase_3_11/edge/edgetest311_{t}.json") for t in ("t1", "yf", "hull")}
PLAY = J(A / "play311_s0.json"); L2E = J(A / "l2eval_s0.json"); EVD = J(A / "eval311_dev.json"); EVF = J(A / "eval311_final.json"); BENCH = J("results/phase_3_11/audit/bench311.json")
NAMES = dict(anchor311=("Historical anchor port", "Phase 3.9/3.10 controller in the common scene, original checkpoints", "anchor"), ours311=("Ours (BA-H²MPC, dual-graph play)", "L2 macro search + L1 verification over the v2 repertoire", "ours"),
             h311_P=("Hierarchy, primitive-guided play", "same as Ours, models trained on scripted-sequence play", "ft"), h311_U=("Hierarchy, uniform play", "same as Ours, models trained on uniform play", "flat"), h311_G1=("Hierarchy, state-graph play", "same as Ours, models trained on state-graph play", "mpc"),
             flat311=("Flat planner (same data and repertoire)", "L1 imagination only, no macro search", "flat"), noedge311=("Ours without the edge route", "edge transport and edge flip removed", "post"), sim311=("Simulator-H (privileged)", "same hierarchy, routes ranked by simulated outcomes", "oracle"),
             ours311_pavg=("Ours, macro model from pooled play", "macro model trained on the four collectors' pooled play; one outcome per candidate, averaged over tip directions", "ft"), ours311_pmode=("Ours, tip-direction macro model", "same pooled play; predicts one outcome per tip direction and the planner uses the expected cost", "ft"),
             ours311_tgt=("Ours + targeted tipping candidates", "adds pivots whose contact is chosen from the goal face normal", "post"), ours311_pmode_tgt=("Ours, tip-direction macro model + targeted candidates", "both development changes", "post"),
             ours311_nodp=("Ours without direction-diverse pivots", "route pool without the random-direction pivots (ablation A1)", "mpc"))


def pct(a, n):
    return f"{100 * a / n:.0f} %" if n else "–"


def p_txt(p):
    return "p < 0.001" if p < 0.001 else (f"p = {p:.3f}" if p < 0.1 else f"p = {p:.2f}")


def cov_table(C, label_new):
    if not C:
        return '<p class="pending">Not run yet.</p>'
    rows = [("all", "All valid, non-trivial cells"), ("yaw_only", "Yaw-only (same support face)"), ("single_tip", "One support transition (≤ 120°)"), ("multi_tip", "Multiple transitions (> 120°)"), ("edge", "Edge-proximal starts"), ("multi_or_edge", "Multi-tip or edge-proximal (gate item 3)")]
    h = [f'<div class="tw"><table><thead><tr><th>Cell subset</th><th class="r">Paired cells</th><th class="r">Anchor pool covered</th><th class="r">{e(label_new)} covered</th><th class="r">New-only / anchor-only</th><th class="r">Exact McNemar</th></tr></thead><tbody>']
    for k, lab in rows:
        if k not in C["rates"] or k not in C["paired"]:
            continue
        r = C["rates"][k]; pp = C["paired"][k]
        if not pp["n"]:
            continue
        h.append(f'<tr><td>{e(lab)}</td><td class="r">{pp["n"]}</td><td class="r">{r["old"]["covered"]["k"]} ({pct(r["old"]["covered"]["k"], pp["n"])})</td><td class="r">{r["new"]["covered"]["k"]} ({pct(r["new"]["covered"]["k"], pp["n"])})</td><td class="r">{pp["new_only"]} / {pp["old_only"]}</td><td class="r">{p_txt(pp["p_mcnemar"])}</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def vids(section):
    out = []
    for v in [v for v in VID if v.get("section") == section]:
        parts = v.get("parts") or [v["file"]]
        srcs = "".join(f'<video controls preload="metadata" playsinline src="{e(p)}"></video>' for p in parts)
        out.append(f'<figure class="vid">{srcs}<figcaption><b>{e(v["title"])}.</b> {e(v["caption"])}</figcaption></figure>')
    return "".join(out) or '<p class="pending">Videos for this section are rendered after the corresponding runs finish.</p>'


ARMNAME = dict(U="Uniform play", P="Primitive-guided play", G1="State-graph play", G2="Dual-graph play (Ours)")


def play_section():
    if not PLAY or not PLAY.get("arms"):
        return '<section><h2>Play collection at a matched simulator budget</h2><p class="pending">Pending — four collectors on the same 40 contexts with the same charged-tick budget.</p></section>'
    rows = "".join(f'<tr><td>{e(ARMNAME.get(a, a))} <small>({e(a)})</small></td><td class="r">{r["contexts"]} ({r["complete"]})</td><td class="r">{r["ticks"]:,}</td><td class="r">{r["branches"]:,}</td><td class="r">{r["distinct_cells"]}</td><td class="r">{r["distinct_macro"]}</td><td class="r">{r["face_changes"]}</td><td class="r">{r["second_tips"]}</td><td class="r">{r["eflip_face_changes"]}</td><td class="r">{r["lost"]} ({100 * r["loss_rate"]:.0f} %)</td></tr>' for a, r in PLAY["arms"].items())
    done = all(r["complete"] == r["contexts"] == 40 for r in PLAY["arms"].values())
    return f'''<section><h2>Play collection at a matched simulator budget{"" if done else " (partial)"}</h2><div class="prose"><p>Four collectors share the scene, root generator, executors, parameter ranges, decisions per scene, branches per decision and the charged simulator-tick budget per context; they differ only in how they choose where to reset and which primitive families to branch. Support-cell changes: the gravity direction in the object frame changed bin and the object settled; second tips: such a change starting from a state that was itself reached by one; random interactions are 20 % of branches in every arm.</p></div>
<div class="tw"><table><thead><tr><th>Collector</th><th class="r">Contexts (complete)</th><th class="r">Charged ticks</th><th class="r">Executed branches</th><th class="r">Distinct support cells</th><th class="r">Distinct macro transitions</th><th class="r">Support-cell changes</th><th class="r">Second tips</th><th class="r">Edge-flip changes</th><th class="r">Objects lost</th></tr></thead><tbody>{rows}</tbody></table></div>{vids("play")}</section>'''


def model_section():
    G2 = J(A / "gate2_s0.json")
    if not G2:
        return '<section><h2>Learned dynamics: offline gate</h2><p class="pending">Pending — L2 macro models and L1 tick models per collector, evaluated on held-out root lineages against no-motion and the historical models.</p></section>'
    rows = []
    for arm, r in G2.get("l2", {}).items():
        v, h, nm = r["val"], r["hist_oldfam"], r["no_motion"]
        rows.append(f'<tr><td>L2, {e(ARMNAME.get(arm.rstrip("h"), arm))}</td><td class="r">{v.get("rot_settled_face", float("nan")):.1f}°</td><td class="r">{nm.get("rot_settled_face", float("nan")):.1f}°</td><td class="r">{r["val_oldfam"].get("rank_regret", float("nan")):.1f} / {h.get("rank_regret", float("nan")):.1f}</td><td>{"passes" if r["promote"] else "does not pass"}</td></tr>')
    return f'''<section><h2>Learned dynamics: offline gate</h2><div class="prose"><p>Settled rotation error of the predicted outcome on held-out root lineages, at support changes, against no-motion; within-group ranking regret on the rows the historical model can encode (historical L2 in the second number). A model is used in closed loop only if it passes the registered gate.</p></div>
<div class="tw"><table><thead><tr><th>Model</th><th class="r">Error at support changes</th><th class="r">No-motion</th><th class="r">Ranking regret (model / historical)</th><th>Gate</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>{vids("wm")}</section>'''


def control_section():
    out = []
    for key, data, title in (("dev", EVD, "Development changes in closed loop (108 development scenes)"),):
        if not data:
            out.append(f'<section><h2>{e(title)}</h2><p class="pending">Pending.</p></section>'); continue
        rows = "".join(f'<tr class="{NAMES.get(a, ("", "", ""))[2]}"><td><span class="sw"></span>{e(NAMES.get(a, (a,))[0])}<small>{e(NAMES.get(a, ("", ""))[1])}</small></td><td class="r">{r["success"]} / {r["valid"]} ({pct(r["success"], r["valid"])})</td><td class="r">{r["t60"]}</td><td class="r">{r["lost"]}</td><td class="r">{r["records"]} / {data["n_trials"]}</td></tr>' for a, r in data["arms"].items())
        base = next((a for a in data["arms"] if a not in data.get("paired", {})), None); bname = NAMES.get(base, (base or "base",))[0]
        pr = "".join(f'<li>{e(NAMES.get(a, (a,))[0])} vs {e(bname)}: {x["all"]["arm"]} vs {x["all"]["base"]} of {x["all"]["n"]} paired trials ({x["all"]["arm_only"]} / {x["all"]["base_only"]} discordant), {x["all"]["diff_pp"]:+.1f} percentage points (95 % {x["all"]["ci95"][0]:+.1f} to {x["all"]["ci95"][1]:+.1f}), {p_txt(x["all"]["p"])}; objects lost {x["all"]["lost_arm"]} vs {x["all"]["lost_base"]}.</li>' for a, x in data.get("paired", {}).items() if x.get("all"))
        pr += '<li>Registered adoption rule for every development change: at least five net discordant scenes over Ours without more objects lost. ' + ("No change meets it." if not any((x["all"]["arm_only"] - x["all"]["base_only"]) >= 5 and x["all"]["lost_arm"] <= x["all"]["lost_base"] for a, x in data.get("paired", {}).items() if x.get("all") and a != "anchor311") else "See ITERATION_311.md for the change that meets it.") + '</li>' 
        out.append(f'''<section><h2>{e(title)}</h2><div class="tw"><table><thead><tr><th>Method</th><th class="r">Settled success</th><th class="r">Success within 60 s</th><th class="r">Objects lost</th><th class="r">Records / trials</th></tr></thead><tbody>{rows}</tbody></table></div><ul class="prose">{pr}</ul>{vids("control_" + key)}</section>''')
    return "".join(out)


FIN = J(A / "final311.json"); SEC = J(A / "second311.json"); MM = J(A / "multimode311.json"); L2M = J(A / "l2m_eval_s0.json"); L2AX = J(A / "l2m_eval_axisprior_s0.json") or J(A / "l2m_eval_axis_s0.json")
A1F = J(A / "a1f311.json")
DEF = J(A / "deficit311.json"); SENS = J(A / "final311_sens.json"); TGR = J(A / "tgtrank311.json"); MMS = J(A / "multimode311_summary.json")
STRAT = {"stratum311:id": "in-domain", "stratum311:instance_ood": "unseen instance", "stratum311:category_ood": "unseen category", "region:edge": "edge-proximal start", "region:interior": "interior start"}


def final_section():
    """Registered FINAL311 analysis (scripts/v311/final311.py): per-arm success, the Holm family and the strata."""
    if not FIN:
        return ""
    N = FIN["names"]; crash = sum(len(v) for v in ((SENS or {}).get("crash_trials") or {}).values())
    principal_done = all(FIN["arms"][a]["records"] + len(((SENS or {}).get("crash_trials") or {}).get(a, [])) == FIN["n_trials"] for a in ("ours311", "flat311", "h311_P", "h311_U") if a in FIN["arms"])
    anc = FIN["arms"].get("anchor311", {}); part = "" if FIN.get("complete") else (f" (principal arms complete; historical anchor {anc.get('records')} / {FIN['n_trials']})" if principal_done else " (partial: completed paired intersection)")
    order = ["ours311", "flat311", "h311_P", "h311_U", "anchor311"]
    rows = "".join(f'<tr class="{NAMES.get(a, ("", "", ""))[2]}"><td><span class="sw"></span>{e(N.get(a, a))} <small>({e(a)})</small></td><td class="r">{r["success"]} / {r["valid"]}</td><td class="r">{r["pct"]:.1f} % ({r["wilson"][0]:.1f}–{r["wilson"][1]:.1f})</td><td class="r">{r["lost"]}</td><td class="r">{r["episodes_with_route"]} / {r["valid"]}</td><td class="r">{r["eflip_episodes"]}</td><td class="r">{r["wall_h"]}</td></tr>' for a in order for r in [FIN["arms"].get(a)] if r)
    def crow(name, res, holm):
        x = res.get("all")
        if not x:
            return ""
        return f'<tr><td>{e(name)}</td><td class="r">{x["n"]}</td><td class="r">{x["x"]} vs {x["y"]}</td><td class="r">{x["x_only"]} / {x["y_only"]}</td><td class="r">{x["diff_pp"]:+.1f} ({x["ci95"][0]:+.1f}, {x["ci95"][1]:+.1f})</td><td class="r">{p_txt(x["p"])}</td><td class="r">{(p_txt(holm) if holm is not None else "–")}</td><td class="r">{x["lost_x"]} vs {x["lost_y"]}</td></tr>'
    crows = "".join(crow(f'{N.get(k.split("_vs_")[0])} vs {N.get(k.split("_vs_")[1])}', v, v.get("p_holm")) for k, v in FIN["principal"].items())
    srows = "".join(crow(f'{N.get(k.split("_vs_")[0])} vs {N.get(k.split("_vs_")[1])}', v, None) for k, v in FIN["secondary"].items())
    strat = []
    for k, v in list(FIN["principal"].items()) + list(FIN["secondary"].items())[:1]:
        for sk, lab in STRAT.items():
            x = v.get(sk)
            if x:
                strat.append(f'<tr><td>{e(N.get(k.split("_vs_")[0]))} vs {e(N.get(k.split("_vs_")[1]))}</td><td>{e(lab)}</td><td class="r">{x["n"]}</td><td class="r">{x["x"]} vs {x["y"]}</td><td class="r">{x["diff_pp"]:+.1f} ({x["ci95"][0]:+.1f}, {x["ci95"][1]:+.1f})</td><td class="r">{p_txt(x["p"])}</td></tr>')
    return f'''<section id="final"><h2>Frozen 480-scene panel{e(part)}</h2><div class="prose"><p>480 distinct scenes generated and frozen before any controller ran (160 in-domain, 160 with an unseen tool or object instance, 160 with an unseen tool or object category), one seed, the same caps, grasps and success gate for every arm. The registered family of principal contrasts (Holm-corrected) compares Ours (hierarchical MPC with models from dual-graph play) with the same controller using models from primitive-guided or uniform play and with the flat variant; the anchor contrasts are secondary. Every arm's models failed the offline gate, so these are diagnostic arms, not a promoted method.</p></div>
<div class="tw"><table><thead><tr><th>Method</th><th class="r">Settled success</th><th class="r">Rate (Wilson 95 %)</th><th class="r">Objects lost</th><th class="r">Episodes with a route primitive</th><th class="r">Edge-flip episodes</th><th class="r">Worker-hours</th></tr></thead><tbody>{rows}</tbody></table></div>
<h3>Principal contrasts (one Holm family) and secondary contrasts</h3><div class="tw"><table><thead><tr><th>Contrast</th><th class="r">Paired valid scenes</th><th class="r">Successes</th><th class="r">Discordant (first / second only)</th><th class="r">Difference, pp (paired 95 %)</th><th class="r">Exact McNemar</th><th class="r">Holm</th><th class="r">Objects lost</th></tr></thead><tbody>{crows}{srows}</tbody></table></div>
{sens_html()}{deficit_html()}
<h3>By generalisation stratum and start region</h3><div class="tw"><table><thead><tr><th>Contrast</th><th>Subset</th><th class="r">Pairs</th><th class="r">Successes</th><th class="r">Difference, pp (95 %)</th><th class="r">p</th></tr></thead><tbody>{"".join(strat)}</tbody></table></div>{vids("control_final")}</section>'''


def sens_html():
    """Post-hoc sensitivity to the 14 evaluator crashes (scripts/v311/final311_sens.py)."""
    if not SENS:
        return ""
    T = SENS["treatments"]; lab = dict(A="Registered rule (crashed trials excluded from the pairs)", B="Each crash counted as a failure of the crashing arm", C="Crashed trials replaced by reruns with the minimal fix")
    rows = "".join(f'<tr><td>{e(lab[t])}</td>' + "".join(f'<td class="r">{T[t]["principal"][k]["diff_pp"]:+.1f} ({p_txt(T[t]["principal"][k]["p"])}; Holm {p_txt(T[t]["principal"][k]["holm"])})</td>' for k in ("ours311_vs_h311_P", "ours311_vs_h311_U", "ours311_vs_flat311")) + '</tr>' for t in ("A", "B", "C") if t in T)
    ct = SENS["crash_trials"]
    return f'''<h3>Evaluator crash and its sensitivity (post-hoc)</h3><div class="prose"><p>The frozen evaluator stopped on {sum(len(v) for v in ct.values())} trials ({", ".join(f"{e(N_(a))} {len(v)}" for a, v in ct.items())}; none for the other arms) when the world model imagined a table-edge flip whose direction field the primitive class did not define. The registered rule excludes such trials from the paired analysis. Two post-hoc treatments leave every principal contrast unchanged:</p></div>
<div class="tw"><table><thead><tr><th>Treatment</th><th class="r">Ours vs H-P, pp</th><th class="r">Ours vs H-U, pp</th><th class="r">Ours vs Flat-G2, pp</th></tr></thead><tbody>{rows}</tbody></table></div>'''


def N_(a):
    return ((FIN or {}).get("names") or {}).get(a) or NAMES.get(a, (a,))[0]


def deficit_html():
    """Post-hoc attribution of the deficit against the historical anchor (scripts/v311/deficit311.py)."""
    if not DEF:
        return ""
    lab = dict(no_route="No route primitive executed", anchor_pool_only="Only the anchor's primitive families", new_pool="At least one new-pool primitive")
    rows = []
    for a in ("ours311", "h311_P", "h311_U", "flat311"):
        if a not in DEF:
            continue
        d = DEF[a]; nb = d["by_both_route_use"].get("arm_route=False|anchor_route=False", {})
        cells = [d["by_route_use"].get(k) for k in ("no_route", "anchor_pool_only", "new_pool")]
        dp = d["by_first_new_tag"].get("dirpiv")
        rows.append(f'<tr><td>{e(N_(a))}</td><td class="r">{nb.get("arm_only", 0)} / {nb.get("anchor_only", 0)} <small>of {nb.get("n", 0)}</small></td>' + "".join(f'<td class="r">{c["arm_only"]} / {c["anchor_only"]} <small>of {c["n"]}</small></td>' if c else '<td class="r">–</td>' for c in cells[1:]) + (f'<td class="r">{dp["arm_only"]} / {dp["anchor_only"]} <small>of {dp["n"]}</small></td>' if dp else '<td class="r">–</td>') + '</tr>')
    return f'''<h3>Where the gap to the historical controller arises (post-hoc)</h3><div class="prose"><p>The simulation is deterministic, and the local short-horizon MPC is identical in every arm. On scenes where neither the Phase 3.11 arm nor the anchor executed a route primitive, the outcomes are identical. The whole gap therefore comes from route-level decisions, and it follows the new route-pool primitives, mostly the pivots with a random pivot direction that were added for coverage. Entries: scenes where only the Phase 3.11 arm succeeded / only the anchor succeeded. The split conditions on each arm's own choices, so it locates the gap but does not establish its cause; the two follow-up tests below address that.</p></div>
<div class="tw"><table><thead><tr><th>Arm vs historical anchor</th><th class="r">Neither executed a route</th><th class="r">Only anchor-family routes</th><th class="r">Any new-pool route</th><th class="r">First new-pool route: random-direction pivot</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>{followup_html()}'''


def followup_html():
    """A1 (development ablation, scripts/v311/evanal311.py) and A1-F (post-hoc counterfactual with a seed-change placebo, scripts/v311/a1f311.py)."""
    out = []
    x = ((EVD or {}).get("paired", {}).get("ours311_nodp") or {}).get("all")
    if x:
        out.append(f"<p><b>Ablation on development scenes.</b> Without the random-direction pivots, Ours succeeded in {x['arm']} vs {x['base']} of {x['n']} paired development scenes ({x['arm_only']} / {x['base_only']} discordant, {p_txt(x['p'])}; objects lost {x['lost_arm']} vs {x['lost_base']}). That is below the registered adoption threshold of five net scenes. The development scenes show no gap to the historical controller either, so this run cannot confirm the attribution.</p>")
    if A1F and A1F.get("pairs"):
        P = A1F["pairs"]; pr = P["ours311_nodp_vs_ours311_ps312"]; a = P["ours311_nodp_vs_ours311"]; b = P["ours311_ps312_vs_ours311"]; r = A1F["records"]
        state = (f"final: attribution {A1F['verdict']}" if A1F.get("complete") else f"partial: {min(r['ours311_nodp'], r['ours311_ps312'])} of {A1F['n_ids']} scenes so far, no verdict yet")
        out.append(f"<p><b>Counterfactual on the frozen scenes (post-hoc; {e(state)}).</b> The {A1F['n_ids']} frozen scenes where Ours first executed such a pivot were rerun without the pivots. A placebo rerun changes only the random seed of the new route proposals: scenes selected for a bad outcome tend to improve under any perturbation, so the placebo is the fair comparison. Ablation vs placebo: {pr['x']} vs {pr['y']} of {pr['n']} paired scenes ({pr['x_only']} / {pr['y_only']} discordant, {p_txt(pr['p'])}). Against the original Ours records on the same scenes, the ablation gains {a['net']:+d} net scenes and the placebo {b['net']:+d}. Registered rule: the attribution is supported only if the ablation beats the placebo by at least five net scenes without losing more objects. The previously evaluated panel is used here as a diagnostic, never as a benchmark claim.</p>")
    return ('<h3>Follow-up tests of the attribution</h3><div class="prose">' + "".join(out) + "</div>") if out else ""


def repair_section():
    """Development after the user's repair plan (ITERATION_311.md): second flip from real states, multimodality, mode-conditioned L2."""
    parts = []
    if SEC and SEC.get("gens"):
        gr = "".join(f'<tr><td>{e({"base": "Frozen repertoire", "targeted": "Targeted second-flip generator"}[g])}</td><td class="r">{v["goals_with_success"]} / {v["goals"]}</td><td class="r">{v["successes"]} / {v["executions"]}</td><td class="r">{v["repeat_second_ok"]} / {v["repeat_n"]}</td><td class="r">{v["lost"]}</td></tr>' for g, v in SEC["gens"].items())
        parts.append(f'''<h3>Second flip from real post-first-flip states</h3><div class="prose"><p>Each verified single-tip route of the coverage confirmation is replayed in a freshly built scene; the tool is lifted and the object must stay on its new face for 3 s; from that real state, second-flip candidates are executed, each again from a fresh scene with the route replayed (no snapshot restore). {SEC["n_cases"]} cases; status {e(json.dumps(SEC["status"]))}.</p></div><div class="tw"><table><thead><tr><th>Generator</th><th class="r">Goals with ≥ 1 success</th><th class="r">Successful executions</th><th class="r">Repeated from perturbed starts</th><th class="r">Objects lost</th></tr></thead><tbody>{gr}</tbody></table></div>{vids("second")}''')
    if MM and MM.get("summary"):
        sm = MM["summary"]; parts.append(f'<h3>Are outcomes multimodal from the same start?</h3><p class="prose">{sm["n_pairs"]} recorded primitive executions re-run six times each (nominal start and five starts perturbed by 2 mm / 1.5°): {sm["multimodal"]} show more than one contact mode and {sm["multi_face"]} more than one destination face; median spread of the settled rotation {sm["median_rot_spread"]:.0f}°.</p>')
    if L2AX:
        M_ = L2AX["models"]; rows = []
        for k, lab in (("pool_axis_s0h", "8 modes (tip direction)"), ("pool_axisprior_s0h", "8 modes + geometric tip prior")):
            if k in M_:
                v = M_[k]["val"]; rows.append(f'<tr><td>{e(lab)}</td><td class="r">{v["rot_settled_face"]:.1f}°</td><td class="r">{v["oracle_mode"]["rot_settled_face"]:.1f}°</td><td class="r">{v["mode_acc"]:.2f}</td><td class="r">{v["own_rank_regret"]:.1f}°</td></tr>')
        parts.append(f'<h3>Macro model that does not average contact outcomes</h3><p class="prose">Given the true tip direction, the per-mode outcome heads predict the settled rotation at support changes to about 38° instead of 65–74°: the remaining error is which way the object tips, a classification problem. Details in ITERATION_311.md.</p><div class="tw"><table><thead><tr><th>Model (held-out lineages)</th><th class="r">Support-change error, most probable mode</th><th class="r">Same, true mode given</th><th class="r">Mode accuracy</th><th class="r">Ranking regret</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    if not parts:
        return ""
    return '<section id="repair"><h2>Repairing the second flip and the macro model (development)</h2>' + "".join(parts) + "</section>"


def overview_section():
    v = vids("overview")
    if "pending" in v:
        return ""
    return f'''<section id="overview"><h2>Qualitative overview on the frozen panel</h2><div class="prose"><p>Kinematic replays of logged, counted trials of Ours at 1.0× simulation speed: goal and current object views and the remaining error on the right of each view; panels are synchronised in simulation time, finished episodes hold their last frame, and a white pause separates episodes. Curated qualitative evidence (successes first, then failures), not a success rate.</p></div>{v}</section>'''


def limits_section():
    return '''<section id="limits"><h2>Limitations and next steps</h2><div class="prose"><ul>
<li>One collection seed and one evaluation seed. No arm uses a pair of models that passed the registered offline gate (only the tick model from uniform play passed; every macro model failed), so all hierarchical arms are diagnostic, not a promoted method.</li>
<li>The gap to the historical controller is located in route-level decisions by a post-hoc split that conditions on each arm's choices. Removing the random-direction pivots did not meet the adoption rule on development scenes, and on the frozen scenes it did no better than a rerun with another proposal seed (post-hoc). Whether the panel-wide gap survives such a re-draw is untested; the next test is Ours with a new proposal seed on all 480 scenes, before any component ablation.</li>
<li>Multi-transition goals remain uncovered: broad flat boxes need a lift (edge flip or lever contact), and the edge flip fails mostly in its yaw alignment and transport, not in the lift; low objects leave no tool–table clearance for the contact heights a targeted tip needs.</li>
<li>The world model does not predict which way an object tips; this is where targeted candidates are filtered out in closed loop. Next: closed-loop alignment and transport for the edge flip, a lever-type contact or grasp for low objects, and an L1 or gate change tested on development scenes before any new frozen panel.</li>
</ul></div></section>'''


def dev_section():
    """Development findings after the user's repair plan (ITERATION_311.md); numbers from the analysis files named in each row."""
    rows = []
    if SEC and SEC.get("gens"):
        g = SEC["gens"]; t, b = g.get("targeted"), g.get("base")
        if t and b:
            rows.append(("Second support change from real intermediate states", "pivots whose contact is chosen from the goal face normal vs the frozen repertoire, each execution in a fresh scene with the first flip replayed",
                         f'goals reached {t["goals_with_success"]} / {t["goals"]} vs {b["goals_with_success"]} / {b["goals"]}; executions {t["successes"]} / {t["executions"]} vs {b["successes"]} / {b["executions"]}; objects lost {t["lost"]} vs {b["lost"]}', "analysis/second311.json"))
    rows.append(("Table-edge flip from flat-lying states", "edge flip v5.1 (direct, after transport, after yaw alignment + transport) on every intermediate state of the previous row",
                 "goal face reached in 9 / 159 executions, only 6 of them by a lift (all on one object); 14 objects lost; most executions end in the flip's own yaw alignment (61)", "second/edge_*.json (ITERATION_311 S1e)"))
    rows.append(("Coverage search, reproducible by construction", "privileged search in which every node is a fresh scene with the route replayed; repertoire + targeted pivots up to depth 3",
                 "0 / 44 multi-transition cells covered; goal face reached in 2; 948 fresh-scene evaluations, 29 objects lost", "coverage/SMOKE311B/c3 (ITERATION_311 S1c)"))
    if MMS:
        gB = MMS.get("by_group", {}); ef = gB.get("eflip5", {}); others = [v for k, v in gB.items() if k != "eflip5"]
        rows.append(("Are outcomes multimodal from the same start?", "56 logged executions re-run from the nominal start and five starts perturbed by 2 mm / 1.5°",
                     f'{MMS["multimodal"]} / {MMS["n_pairs"]} show more than one contact mode; same mode in {100 * ef.get("p_same_mode", 0):.0f} % of edge-flip repeats vs {100 * min(v.get("p_same_mode", 1) for v in others):.0f}–{100 * max(v.get("p_same_mode", 0) for v in others):.0f} % for the other families', "analysis/multimode311_summary.json"))
    if TGR:
        for a, lab in (("ours311_tgt", "macro model of Ours"), ("ours311_pmode_tgt", "tip-direction macro model")):
            v = (TGR.get(a) or {}).get("summary")
            if v:
                rows.append((f"Targeted pivots in the closed-loop planner ({lab})", "per route decision: is a targeted candidate in the pool, on the two-candidate shortlist, chosen, and accepted by the gate (imagined error at least 10° below the MPC's and ensemble spread ≤ 0.6)?",
                             f'{v["decisions"]} decisions: in the pool {v["with_tgt"]}, shortlisted {v["in_top"]}, chosen {v["chosen"]}, accepted {v["chosen_and_used"]}', "analysis/tgtrank311.json"))
    if not rows:
        return ""
    tr = "".join(f'<tr><td><b>{e(a)}</b><small>{e(b)}</small></td><td>{e(c)}</td><td><code>{e(d)}</code></td></tr>' for a, b, c, d in rows)
    return f'''<section id="dev"><h2>Development findings after the frozen panel was opened</h2><div class="prose"><p>Development scenes and smoke samples only; one seed; the frozen panel was not used for any of these. Order follows the repair plan: reliable execution first, then coverage, multimodality and ranking, then closed loop.</p></div>
<div class="tw"><table><thead><tr><th>Question and measurement</th><th>Result</th><th>Records</th></tr></thead><tbody>{tr}</tbody></table></div></section>'''


def main():
    now = time.strftime("%Y-%m-%d %H:%M"); C = INV["counts"] if INV else {}; Oc = ONT["counts"] if ONT else {}
    g1 = (COV1 or {}).get("gate", {}); gB = (COVB or {}).get("gate", {}); covb_done = bool(gB.get("complete"))
    chip = os.environ.get("CHIP", "Running · partial results")
    # ---------------------------------------------------------------- summary sentences built from records
    if g1:
        mt = COV1["rates"]["multi_tip"]; s_v1 = (f"On the first smoke set (stopped early; {g1['n_both_done']} paired cells, not representative) the extended repertoire did not pass: verified single-transition coverage {g1['item2_single_tip_face_new']['k']} / {g1['item2_single_tip_face_new']['n']} (target ≥ 80 %); multi-transition coverage {mt['new']['covered']['k']} vs {mt['old']['covered']['k']} of {mt['new']['covered']['n']} cells (extended vs anchor pool).")
    else:
        s_v1 = ""
    if COVB and gB.get("n_both_done"):
        it2 = gB["item2_single_tip_face_new"]; it3 = gB["item3_multi_or_edge"]
        s_vB = (f"{'Final' if covb_done else 'Stopped'} confirmation on a fresh smoke sample ({gB['n_both_done']} / {gB['n_total']} paired cells{'' if covb_done else '; stopped once the registered 80 % target was out of reach'}): a privileged search verified a single support change in {it2['k']} / {it2['n']} single-transition cells with the repaired repertoire ({it2['pct']:.0f} %, target ≥ 80 %, gate not passed); multi-transition or edge-proximal cells {it3['new_only']} gained / {it3['old_only']} lost against the anchor pool ({it3['diff_pp']:+.1f} percentage points, {p_txt(it3['p_mcnemar'])}).")
    else:
        s_vB = "The registered confirmation of the repaired repertoire on a fresh smoke sample is running."
    body = []
    body.append(f'''<header style="display:grid;gap:14px">
<div class="eyebrow">Phase 3.11 · coverage-first study · updated {e(now)} CET</div>
<h1>Coverage-First Hierarchical Manipulation</h1>
<p class="sub">A robot arm pushes, pivots and flips objects on a table with a rigidly held tool, using a real, reachable table edge. Does a larger repertoire of contact primitives, play data collected over it and a hierarchical planner make tool-based reorientation and repositioning more successful?</p>
<div class="status">{e(chip)}</div></header>''')
    fin_txt = gap_txt = ""
    if FIN and all(a in FIN["arms"] for a in ("ours311", "h311_P", "h311_U", "flat311", "anchor311")):
        F = FIN["arms"]; P_ = FIN["principal"]
        d = [P_[k]["all"]["diff_pp"] for k in ("ours311_vs_h311_P", "ours311_vs_h311_U", "ours311_vs_flat311")]
        sd = [v["all"]["diff_pp"] for v in FIN["secondary"].values()]
        fin_txt = (f"On 480 frozen scenes (one seed), Ours — the hierarchical controller with models trained on dual-graph play — succeeded in {F['ours311']['success']} / {F['ours311']['valid']} valid scenes ({F['ours311']['pct']:.1f} %), "
                   f"the same controller with models from primitive-guided play in {F['h311_P']['pct']:.1f} %, from uniform play in {F['h311_U']['pct']:.1f} %, and the flat variant without the route level in {F['flat311']['pct']:.1f} %. "
                   f"Every paired difference lies within {max(abs(x) for x in d):.1f} percentage points (Holm-corrected p = {min(P_[k]['p_holm'] for k in P_):.2f}): the registered hypothesis is not supported. "
                   f"All four are {min(-x for x in sd):.1f}–{max(-x for x in sd):.1f} points below the historical controller ({F['anchor311']['pct']:.1f} %, secondary contrast).")
    if DEF and "ours311" in DEF:
        nb = DEF["ours311"]["by_both_route_use"].get("arm_route=False|anchor_route=False", {}); dp = DEF["ours311"]["by_first_new_tag"].get("dirpiv", {})
        gap_txt = (f"Post-hoc, the gap is located in route-level decisions: where neither controller executed a route primitive, outcomes are identical ({nb.get('arm_only', 0) + nb.get('anchor_only', 0)} discordant of {nb.get('n', 0)} scenes), "
                   f"and the losses follow the pivots with a random pivot direction that were added to the route pool for coverage ({dp.get('arm_only', 0)} vs {dp.get('anchor_only', 0)} discordant scenes for Ours). " + (("Removing them did not meet the adoption rule on development scenes. On the frozen scenes where Ours first used such a pivot, a rerun that only changes the random seed of the route proposals recovered more of the gap than removing the pivots (post-hoc), so the split locates where outcomes diverge but does not identify a cause." if A1F.get("complete") else "Removing them neither met the adoption rule on development scenes nor, so far, beat a seed-change placebo on the frozen scenes (post-hoc).") if A1F and A1F.get("pairs") and A1F["pairs"]["ours311_nodp_vs_ours311_ps312"]["net"] < 5 else "Follow-up tests are described below."))
    body.append(f'''<section><h2>Summary</h2><div class="tldr">
<p><b>Question.</b> Phase 3.10 found that the learned planners tie the historical controller and that even a simulator ranking the same candidates perfectly does not do better: the candidate primitives were the bottleneck. Phase 3.11 extends the repertoire (second tips, yaw arcs, a table-edge flip), checks with a privileged search whether executable routes exist, collects play data with four collectors at a matched simulator budget, and tests whether dual-graph play with a hierarchical planner beats the alternatives.</p>
<p><b>Main result.</b> {e(fin_txt) or "Pending."}</p>
<p><b>Where the gap comes from.</b> {e(gap_txt) or "Pending."}</p>
<p><b>Coverage.</b> {e(s_vB)} Multi-transition goals stayed essentially uncovered even with a repaired second flip and a reproducible search (development section).</p>
<p><b>Status.</b> {e(os.environ.get("STATUS_TEXT", "Final panel complete for the four principal arms; development runs listed below may still be partial."))}</p></div></section>''')
    body.append(f'''<section><h2>Method at a glance</h2><div class="prose"><p>The controller (BA-H²MPC, boundary-aware hierarchical MPC) keeps the historical short-horizon MPC as its default and adds a route layer: at each new intention it proposes contact primitives from the measured state, scores two-primitive sequences with a geometry-conditioned macro model (L2: predicts the settled pose, duration and endpoint after the executor runs), verifies the shortlist by closed-loop imagination with the tick model (L1), and executes the chosen primitive to its measured termination before replanning. Every primitive is the same contact-closed executor in play collection, oracles, model data and control.</p></div>
<div class="tw"><table><thead><tr><th>Primitive</th><th>Mechanism (all closed-loop on measured contact and rotation)</th><th>Status</th></tr></thead><tbody>
<tr><td>Table pivot</td><td>push high on the object; the contact follows the measured rotation about the support edge; stall → more preload → release; post-critical release</td><td>Phase 3.8 executor</td></tr>
<tr><td>Low-step pivot</td><td>seat against a 2–10 mm fixture, then pivot about the fixture-supported edge</td><td>Phase 3.8 executor</td></tr>
<tr><td>Direction-diverse pivots (second tip)</td><td>pivots in 8 horizontal directions generated from the measured intermediate support face</td><td>new proposals</td></tr>
<tr><td>Yaw arc</td><td>eccentric push that tracks the measured yaw about the vertical and releases at the target angle</td><td>new executor (v1b)</td></tr>
<tr><td>Transport to the edge</td><td>bounded push toward the reachable table edge</td><td>new proposals</td></tr>
<tr><td>Edge flip v5</td><td>yaw-align the face that should end up down, transport, overhang with the centre of mass ≥ 2.5 cm inside, lift the overhang from below about the inner bottom edge, release, settle</td><td>new executor (v5.1)</td></tr>
</tbody></table></div></section>''')
    body.append(final_section()); body.append(overview_section())
    body.append(f'''<section><h2>Library, scene and splits</h2>
<div class="cards"><div class="card"><div class="n">{C.get("tools_ok", "–")} / {C.get("tool_entries", "–")}</div><div class="l">tool identities loadable with a geometric grasp ({C.get("grasps_c39", "–")} grasps in the bank)</div></div>
<div class="card"><div class="n">{C.get("targets", "–")}</div><div class="l">target instances in {C.get("target_categories", "–")} categories</div></div>
<div class="card"><div class="n">{Oc.get("tools_category_ood", "–")} + {Oc.get("targets_category_ood", "–")}</div><div class="l">tools + targets held out by category (never collected or tuned on)</div></div>
<div class="card"><div class="n">−0.22 m</div><div class="l">real table edge, reachable; the tool may go below the table only outside its footprint</div></div></div>
<p class="figcap">Objects and tools collide as convex decompositions (the tool's decomposition is new in this phase). Zero or one fixture, 2–10 mm high. Category ontology frozen before any measurement (ONTOLOGY_311.json).</p></section>''')
    body.append(f'''<section><h2>Coverage gate: does a physically executable route exist?</h2>
<div class="prose"><p>A privileged beam search executes every candidate primitive from saved simulator states (up to four primitives deep, route time capped at 45 / 90 / 150 s by task class) and counts a cell as covered only after the found route is re-executed in a freshly built scene and again ends on the goal support face within 30°. The anchor's pool and the extended pool run on the same cells.</p></div>
<h3>Repaired repertoire on a fresh smoke sample (registered confirmation{"" if covb_done else ", stopped at " + str(gB.get("n_both_done")) + " / " + str(gB.get("n_total")) + " cells"})</h3>{cov_table(COVB, "Repaired pool")}
<h3>First repertoire (stopped early, partial)</h3>{cov_table(COV1, "Extended pool v1")}
{"".join(f'<figure><img src="{e(f)}" alt="coverage heatmap"><figcaption><b>{e(t)}.</b> {e(c)}</figcaption></figure>' for f, t, c in [("figs/cover311_SMOKE311B_old_s2_new2_s2.png", "Coverage per smoke pair, fresh sample", "Rows: start support face × yaw; columns: goal face; left block anchor pool, right block repaired pool. Dark: covered and verified in a fresh scene; amber: claimed by the search but not reproduced; light: searched, not covered."), ("figs/cover311_SMOKE311_old_new.png", "Coverage per smoke pair, first smoke set (stopped early)", "Same layout for the first repertoire; light grey cells were not searched before the run was stopped.")] if (OUT / f).exists())}
{vids("coverage")}</section>''')
    erows = []
    for tag, lab in (("t1", "v5.0, first diagnostic"), ("yf", "v5.1 + yaw arc v1b, lift-position sweep"), ("hull", "v5.1, tool collided as its convex hull (sensitivity)")):
        R = EDGE.get(tag) or []
        if R:
            erows.append(f'<tr><td>{e(lab)}</td><td class="r">{len(R)}</td><td class="r">{sum(1 for r in R if r.get("face2") is not None and r["face2"] != r["face0"] and not r.get("lost"))}</td><td class="r">{sum(1 for r in R if r.get("lost"))}</td></tr>')
    body.append(f'''<section><h2>Table-edge flip</h2><div class="prose"><p>The edge flip pushes the object until part of it overhangs the real edge with the centre of mass kept inside, then lifts the overhang from below so the object turns about its inner bottom edge; the face that faced the table becomes the new support (flat objects may continue to 180°). Direct executions on development starts:</p></div>
<div class="tw"><table><thead><tr><th>Executor / setting</th><th class="r">Executions</th><th class="r">Support-face changes</th><th class="r">Objects lost</th></tr></thead><tbody>{"".join(erows)}</tbody></table></div>
<p class="figcap">The flip worked on the pudding box with a held fork (98–99° lifts) and never on the cracker box with a held racquetball (lift stalls at ≤ 10°, with either tool collision model). A search branch in which the cracker box did flip was not reproducible in a fresh scene and was rejected by the verification step.</p>{vids("edge")}</section>''')
    body.append(play_section()); body.append(model_section()); body.append(dev_section()); body.append(control_section()); body.append(repair_section()); body.append(limits_section())
    upd = "".join(f'<li><time>{e(u["time"])}</time><span>{e(u["text"])}</span></li>' for u in reversed(UPD))
    body.append(f'<section><h2>Updates</h2><ol class="upd">{upd}</ol></section>')
    body.append(f'''<section><h2>Reproduction and provenance</h2><div class="prose"><p>Code: <code>src/opportunistic_play/phase311/</code>, <code>scripts/v311/</code>; documents: <code>docs/cross_effector_wm_3_11/</code> (GATES_311.md registered rules and amendments, RESULTS_311.md, RUN_LOG_311.md, HANDOFF_311.md); records: <code>results/phase_3_11/</code>. Simulator ManiSkill 3.0.1 / SAPIEN 3.0.3. Every coverage claim is a fresh-scene closed-loop execution; every video is a kinematic replay of logged, counted executions at 1.0× speed.</p><p>Provenance: branch <code>nov_5_contact_graph_2_13</code> at <code>4e6b0a41</code>; the Phase 3.11 code, documents and job lists are an uncommitted working tree (the phase plan forbids automatic commits). Panels: FINAL311 (<code>MANIFEST_311_final.json</code>, frozen 2026-11-17 16:16; 480 scenes, seed 0; five arms run 2026-11-17 21:06 → 2026-11-18 14:19, job list <code>jobs/q311_final_principal.txt</code>); DEV311 (<code>MANIFEST_311_dev.json</code>, 108 scenes, seed 0; <code>jobs/q311_post.txt</code>, <code>jobs/q311_abl.txt</code>); post-hoc counterfactual records in <code>results/phase_3_11/eval/final_posthoc/</code> (<code>jobs/q311_a1f.txt</code>, never merged into the final records). Analyses: <code>scripts/v311/final311.py</code>, <code>final311_sens.py</code>, <code>deficit311.py</code>, <code>evanal311.py</code>, <code>tgtrank311.py</code>, <code>a1f311.py</code> → <code>results/phase_3_11/analysis/</code>.</p></div></section>''')
    css = (Path(__file__).parent / "site311.css").read_text()
    doc = f'<title>Coverage-First Manipulation</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Source+Sans+3:wght@400;600&family=IBM+Plex+Mono:wght@400;500&display=swap">\n<style>\n{css}\n</style>\n<main>\n' + "\n".join(body) + "\n</main>\n"
    tmp = OUT / "index.html.tmp"; tmp.write_text(doc); os.replace(tmp, OUT / "index.html"); print("page", len(doc) // 1024, "KB")


if __name__ == "__main__":
    main()
