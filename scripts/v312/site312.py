"""Phase 3.12 artifact page builder (English): results/phase_3_12/artifact/index.html from verified records only —
results/phase_3_12/models/dit_s0/coverage.json (data audit), results/phase_3_12/analysis/gateB/*.json (offline gate), gateA/dit_s0.json,
analysis/closed_<panel>.json (closed loop, scripts/v312/anal312.py), artifact/videos.json (published video parts: entries
{section, title, caption, parts[]}) and scripts/v311/site311.css. Every number is printed with its denominator and status.
  python3 scripts/v312/site312.py"""
import html, json, os, shutil, time
from pathlib import Path

A = Path("results/phase_3_12/analysis"); OUT = Path("results/phase_3_12/artifact"); OUT.mkdir(parents=True, exist_ok=True)
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
COV = J("results/phase_3_12/models/dit_s0/coverage.json"); GB = {f.stem: J(f) for f in sorted((A / "gateB").glob("*.json"))} if (A / "gateB").exists() else {}; GA = J(A / "gateA/dit_s0.json")
CQ = J(A / "closed_quarter.json"); CF = J(A / "closed_final.json"); VID = J(OUT / "videos.json") or []
e = html.escape
LABB = dict(l1_38b="Historical ensemble L1 (the anchor's; play roots F+Fd, 2.66 M ticks)", l1_38b_all="Ensemble L1 on the whole Phase 3.8 pool (7.18 M ticks)", l1_G2_s0="Ensemble L1 fine-tuned on Phase 3.11 play", det_s0="Deterministic Transformer (same tokens, data and budget)", dit_fo_s0="DiT, future mask only", dit_nohist_s0="DiT, no history tokens", dit_f10_s0="DiT, 10 % of the episodes", dit_f30_s0="DiT, 30 % of the episodes", dit_s0="DiT, multi-mask (ours)")
LABC = dict(anchor311="Anchor-MPC — historical controller of record (ensemble world model + MPC + route step)", ditmpc312="DiT-MPC — ours: DiT futures inside the same local planner", ditplan312="DiT-Plan — ours: direct diffusion planner", ditmpc312_mean="DiT-MPC scored by the sample mean", detmpc312="Deterministic Transformer inside the local planner", ditmpc312_fo="Future-mask-only DiT inside the local planner", ditmpc312_nohist="No-history DiT inside the local planner")


def f1(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def p_txt(p):
    return "p &lt; 0.001" if p is not None and p < 0.001 else (f"p = {p:.3f}" if p is not None else "–")


def vids(section):
    out = []
    for v in [v for v in VID if v.get("section") == section]:
        srcs = "".join(f'<video controls preload="metadata" playsinline src="{e(p)}"></video>' for p in v["parts"])
        out.append(f'<figure class="vid">{srcs}<figcaption><b>{e(v["title"])}.</b> {e(v["caption"])}</figcaption></figure>')
    return "".join(out) or '<p class="pending">Video pending.</p>'


def diag_block():
    D = J(A / "diag_quarter.json")
    if not D:
        return '<p class="pending">Diagnosis pending.</p>'
    p = D["pair"]; sa, sb = D["anchor"], D["arm_summary"]; st = "complete" if D.get("complete") else "PARTIAL"
    rows = [("new-intent decisions per scene", "decisions_per_scene", None, "{:.1f}"), ("intents chosen by the local predictor (total)", "local_intents", None, "{}"), ("route chunks (total)", "route_chunks", None, "{}"), ("share of decisions taken by the route step", "route_share", None, "{:.2f}"),
            ("optimism of the chosen local intent: realised best − predicted goal error, median (deg-equivalent)", "local_optimism_deg", "median", "{:.1f}"), ("… fraction of local intents that under-delivered", "local_optimism_deg", "frac_pos", "{:.2f}"), ("progress per local intent: error now − best in its window, mean", "local_progress_deg", "mean", "{:.1f}"),
            ("… fraction of local intents with no progress", "local_progress_deg", "frac_none", "{:.2f}"), ("progress per route chunk, mean", "route_progress_deg", "mean", "{:.1f}"), ("ticks per scene", "ticks_mean", None, "{:.0f}"), ("contact ticks per scene", "contact_ticks_mean", None, "{:.0f}"), ("planner time per decision (ms)", "plan_ms_mean", None, "{:.0f}"), ("DiT rollout calls per scene", "dit_rollout_calls_mean", None, "{:.1f}"), ("DiT rollout time per call (s)", "dit_rollout_s_mean", None, "{:.1f}")]
    def g(S, k, sub, fmt):
        v = S.get(k); v = v.get(sub) if (sub and isinstance(v, dict)) else v; return fmt.format(v) if isinstance(v, (int, float)) else "–"
    cls = sorted(set(sa["classes"]) | set(sb["classes"]))
    h = [f'<p class="prose"><b>{st}:</b> {D["paired_valid"]} valid pairs of {D["n_panel"]} scenes ({D["arm_records"]} DiT-MPC records). Same evaluator, seeds, candidate generator, route step and cost; only the local planner\'s predictor differs.</p>',
         '<table><thead><tr><th>both succeed</th><th>both fail</th><th>Anchor-MPC only</th><th>DiT-MPC only</th></tr></thead><tbody>', f'<tr><td>{p["both_success"]}</td><td>{p["both_fail"]}</td><td>{p["anchor_only"]}</td><td>{p["arm_only"]}</td></tr></tbody></table>',
         '<table><thead><tr><th>outcome class</th><th>Anchor-MPC</th><th>DiT-MPC</th></tr></thead><tbody>'] + [f'<tr><td>{e(k)}</td><td>{sa["classes"].get(k, 0)}</td><td>{sb["classes"].get(k, 0)}</td></tr>' for k in cls] + ['</tbody></table>',
         '<table><thead><tr><th>decision accounting</th><th>Anchor-MPC</th><th>DiT-MPC</th></tr></thead><tbody>'] + [f'<tr><td>{e(lab)}</td><td>{g(sa, k, sub, fmt)}</td><td>{g(sb, k, sub, fmt)}</td></tr>' for lab, k, sub, fmt in rows] + ['</tbody></table>',
         '<small>Classes: object lost = the object left the table or the loss gate fired; timeout with contact = the tick cap was reached after tool contact without reaching the goal; no contact = the tool never touched the object. Optimism = realised best goal error inside the executed intent window minus the predictor\'s predicted best (planner units: rotation in degrees + 600 × position error in metres); positive = the intent delivered less than predicted. Lost-object context (local intent vs route chunk): Anchor ' + e(json.dumps(D["lost_during"]["anchor"])) + ', DiT-MPC ' + e(json.dumps(D["lost_during"]["arm"])) + '.</small>']
    return "".join(h)


def data_table():
    if not COV:
        return '<p class="pending">Data audit pending.</p>'
    c = COV["coverage"]; h = ['<div class="tw"><table><thead><tr><th>Split (whole root lineages)</th><th class="r">Episodes</th><th class="r">Ticks</th><th class="r">From 3.8 / 3.11 play</th><th class="r">Support changes</th><th class="r">Object lost</th><th class="r">No contact</th><th class="r">Objects / tools</th><th class="r">With fixture</th><th class="r">Same-start sibling groups (≥ 3)</th></tr></thead><tbody>']
    for s, lab in (("train", "Training"), ("val", "Held-out lineages (val)"), ("ctx_holdout", "Held-out contexts")):
        v = c[s]; h.append(f'<tr><td>{lab}</td><td class="r">{v["episodes"]:,}</td><td class="r">{v["ticks"]:,}</td><td class="r">{v["by_src"]["3.8"]:,} / {v["by_src"]["3.11"]:,}</td><td class="r">{v["classes"]["support_change"]:,}</td><td class="r">{v["classes"]["lost"]:,}</td><td class="r">{v["classes"]["no_contact"]:,}</td><td class="r">{v["objects"]} / {v["tools"]}</td><td class="r">{v["with_fixture"]:,}</td><td class="r">{v["sibling_groups_ge3"]:,}</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def gateb_table():
    if not GB:
        return '<p class="pending">Offline gate pending.</p>'
    order = [k for k in ("l1_38b", "l1_38b_all", "l1_G2_s0", "det_s0", "dit_fo_s0", "dit_nohist_s0", "dit_f10_s0", "dit_f30_s0", "dit_s0") if k in GB]
    h = ['<div class="tw"><table><thead><tr><th>Model</th><th class="r">Held-out 3.8 lineages: support change, median / mean (°)</th><th class="r">3.8: elsewhere (°)</th><th class="r">Held-out 3.11 lineages: support change, median / mean (°)</th><th class="r">3.11: elsewhere (°)</th><th class="r">3.11: closest of N samples, support change (°)</th><th class="r">Support-change Brier (3.11)</th><th class="r">Landing face hit @1 / @N (3.11, support change)</th><th class="r">Same-start ranking ρ / top-1 regret (°) (3.11)</th><th class="r">Samples</th></tr></thead><tbody>']
    for k in order:
        s = GB[k]["summary"]; g = lambda a, b, d=1: f1(s.get(a, {}).get(b), d); r = s.get("rank_ho311", {})
        h.append(f'<tr class="{"hl" if k == "dit_s0" else ""}"><td>{e(LABB.get(k, k))}</td><td class="r">{g("ho38_face", "rot_median")} / {g("ho38_face", "rot_mean")}</td><td class="r">{g("ho38_noface", "rot_mean")}</td><td class="r">{g("ho311_face", "rot_median")} / {g("ho311_face", "rot_mean")}</td><td class="r">{g("ho311_noface", "rot_mean")}</td><td class="r">{g("ho311_face", "best_rot")}</td><td class="r">{g("ho311", "face_brier", 3)}</td><td class="r">{g("ho311_face", "land1", 2)} / {g("ho311_face", "landN", 2)}</td><td class="r">{f1(r.get("rho"), 2)} / {f1(r.get("regret"))}</td><td class="r">{GB[k].get("samples")}</td></tr>')
    nm = GB[order[0]]["summary"]
    h.append(f'<tr class="muted"><td>No motion (object stays where it is)</td><td class="r">{f1(nm["ho38_face"]["nm_rot_median"])} / {f1(nm["ho38_face"]["nm_rot_mean"])}</td><td class="r">{f1(nm["ho38_noface"]["nm_rot_mean"])}</td><td class="r">{f1(nm["ho311_face"]["nm_rot_median"])} / {f1(nm["ho311_face"]["nm_rot_mean"])}</td><td class="r">{f1(nm["ho311_noface"]["nm_rot_mean"])}</td><td class="r">–</td><td class="r">–</td><td class="r">–</td><td class="r">–</td><td class="r">–</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def gatea_block():
    if not GA:
        return '<p class="pending">Gate A pending.</p>'
    r = GA["reconstruction"]; v = GA["future_validity"]; a = GA["action_feasibility"]; m = GA.get("multimodality"); l = GA["latency"]
    s = (f'<ul class="prose"><li>Token round trip (clean held-out chunks): decoded rotation error ≤ {r["rot_deg_max"]:.2f}°, position ≤ {r["pos_mm_max"]:.2f} mm, approach pose ≤ {r["appr_mm_max"]:.2f} mm.</li>'
         f'<li>Sampled futures: no NaN = {"yes" if not v["nan"] else "NO"}; share of predicted COM positions below the support {100 * v["share_com_below_support"]:.2f} %; rotation determinant deviation ≤ {v["det_dev_max"]:.1e}.</li>'
         f'<li>Action-mask samples: {100 * a["share_feasible_samples"]:.0f} % of decoded actions pass the workspace / table checks; {100 * a["share_starts_with_feasible"]:.0f} % of starts have at least one; {100 * a["share_nontrivial"]:.0f} % move the tool &gt; 2 cm (median {a["motion_cm_median"]:.1f} cm).</li>')
    if m:
        s += f'<li>Known boundaries ({m["groups"]} held-out sibling groups whose branches include both a support change and none): 16 futures of a support-changing branch predict on average {m["distinct_faces_mean"]:.1f} distinct landing faces; {100 * m["share_ge2_faces"]:.0f} % of starts get ≥ 2; mean predicted P(support change) {m["p_face_change_mean"]:.2f} (truth 1.0).</li>'
    s += f'<li>Latency: one local-planner call ({l["candidates"]} candidates × {l["samples"]} futures × {l["steps"]} DDIM steps) {l["call_s"]:.1f} s on {l["threads"]} CPU thread(s); peak RSS {l["max_rss_gb"]:.1f} GB.</li></ul>'
    return s


def closed_table(C, n_ids):
    if not C:
        return '<p class="pending">Closed-loop records pending.</p>'
    h = ['<div class="tw"><table><thead><tr><th>Controller</th><th class="r">Scenes run</th><th class="r">Valid</th><th class="r">Settled success [Wilson 95 %]</th><th class="r">Support-change tasks</th><th class="r">Object lost</th><th class="r">Timeouts</th><th class="r">ID · unseen instance · unseen category</th><th class="r">Decisions</th><th class="r">Plan call (ms)</th><th class="r">DiT rollout (ms)</th></tr></thead><tbody>']
    for k, v in C["arms"].items():
        st = "final" if v["records"] == n_ids else "partial"
        h.append(f'<tr class="{"muted" if st != "final" else ""}"><td>{e(LABC.get(k, k))}</td><td class="r">{v["records"]} / {n_ids}</td><td class="r">{v["valid"]}</td><td class="r">{v["success"]} / {v["valid"]} ({f1(v["rate"])} %) [{f1(v["ci"][0])}, {f1(v["ci"][1])}]</td><td class="r">{v["face_success"]} / {v["face_valid"]}</td><td class="r">{v["lost"]}</td><td class="r">{v["timeout"]}</td><td class="r">{v["id"][0]}/{v["id"][1]} · {v["instance_ood"][0]}/{v["instance_ood"][1]} · {v["category_ood"][0]}/{v["category_ood"][1]}</td><td class="r">{f1(v["decisions"], 0)}</td><td class="r">{f1(v["plan_ms"], 0)}</td><td class="r">{f1(v["rollout_ms"], 0)}</td></tr>')
    h.append("</tbody></table></div>")
    if C["contrasts"]:
        h.append('<div class="tw"><table><thead><tr><th>Paired contrast (common valid scenes)</th><th class="r">Pairs</th><th class="r">Successes</th><th class="r">Discordant (first only / second only)</th><th class="r">Exact McNemar</th><th class="r">Holm</th><th class="r">Lost (first / second)</th></tr></thead><tbody>')
        for k, c in C["contrasts"].items():
            a_, b_ = k.split("_vs_"); h.append(f'<tr><td>{e(LABC.get(a_, a_).split(" — ")[0])} vs {e(LABC.get(b_, b_).split(" — ")[0])}</td><td class="r">{c["n"]}</td><td class="r">{c["x"]} vs {c["y"]}</td><td class="r">{c["x_only"]} / {c["y_only"]}</td><td class="r">{p_txt(c["p"])}</td><td class="r">{p_txt(c.get("p_holm")) if "p_holm" in c else "–"}</td><td class="r">{c["lost_x"]} / {c["lost_y"]}</td></tr>')
        h.append("</tbody></table></div>")
    return "".join(h)


def main():
    css = Path("scripts/v311/site311.css").read_text(); T = time.strftime("%Y-%m-%d %H:%M"); status = os.environ.get("STATUS_TEXT", "Partial — live progress page")
    summ = os.environ.get("SUMMARY_HTML") or Path("docs/cross_effector_wm_3_12/SUMMARY_312.html").read_text() if Path("docs/cross_effector_wm_3_12/SUMMARY_312.html").exists() else '<p class="pending">Summary pending until the gates are complete.</p>'
    body = [f'''<header class="prose" style="display:grid;gap:14px">
<span class="eyebrow">Opportunistic manipulation · Phase 3.12 · one interaction DiT as world model and planner</span>
<h1>Does a diffusion Transformer predict contact outcomes better than the ensemble — and does that help control?</h1>
<p class="sub">One geometry-conditioned diffusion Transformer, trained on goal-free play by denoising different subsets of an interaction-token sequence, used in two ways inside the historical controller: as a stochastic world model for its candidate ranking (DiT-MPC) and as a direct action generator (DiT-Plan). Paired against the controller of record on previously evaluated scenes. After the training curve plateaued, the phase was narrowed to a diagnosis: the offline gate and the 120-scene DiT-MPC smoke; DiT-Plan was run on one plumbing scene only.</p>
<span class="status">{e(status)} · updated {T}</span></header>''',
            f'''<section><h2>Summary</h2><div class="tldr">{summ}</div></section>''',
            '''<section><h2>Method at a glance</h2><div class="prose" style="display:grid;gap:10px">
<p><b>Baseline of record (Anchor-MPC).</b> The Phase 3.9/3.10 controller as evaluated in Phase 3.11: a 5-member ensemble tick world model (one 0.1 s tick per step) rolls out 24 candidate contact primitives over 40 ticks, a risk-averse cost (CVaR over the worst 40 % of members, member spread, table-edge risk) picks one, two ticks are executed and the loop replans; a route step with a macro model proposes longer primitives occasionally. Its 480-scene FINAL311 records are reused unchanged (a 6-scene prefix was reproduced bit-exactly).</p>
<p><b>Interaction tokens.</b> Each executed play primitive becomes a 47-token chunk in the object-centred interaction frame: context scalars (the frozen geometry feature builder of the ensemble), pooled point-set tokens of the object, the held tool, the 16 nearest tool–object pairs, support points and the fixture box, 16 pair-relation tokens, 4 history tokens (object motion and recorded contacts at −2…−8 ticks), an approach token (pre-contact tool pose), 8 action anchors (nominal tool motion), 8 future anchors (object pose and twist, tool pose, contacts, support direction, ended / lost flags), a goal token and grasp / fixture configuration tokens. Geometry enters only through the ensemble's point tables: no object or tool identity.</p>
<p><b>One DiT, three masks.</b> 8 blocks × 256 wide (10 M parameters), adaLN-Zero on the diffusion step, ε-prediction with a cosine schedule, 10 DDIM steps at inference. The <i>future</i> mask (65 % of steps) noises the future anchors — the stochastic world model; the <i>action-and-future</i> mask (25 %) noises approach, actions and futures given the achieved end pose as goal — the planner; the <i>configuration</i> mask (10 %) noises grasp and fixture given the transition. Trained from scratch on 143,520 lineage-disjoint chunks (6.2 M ticks) with class-balanced batches; held-out lineages are never trained on.</p>
<p><b>DiT-MPC.</b> Identical to Anchor-MPC except that the local planner's 5 ensemble members are replaced by 8 DiT futures per candidate (anchors interpolated to the 40 ticks the cost reads). Cost, filters, executor and route step unchanged, so a difference isolates the local future predictor.</p>
<p><b>DiT-Plan.</b> Same checkpoint: 24 goal-conditioned action samples per decision are decoded to a pre-contact pose and 8 tool waypoints, projected and screened by the frozen workspace, fixture-sweep and IK checks, scored by the frozen cost on DiT futures, and executed with the same 2-tick replanning. No historical proposal pool, no route step.</p>
<p><b>Panels.</b> Gate C: a hash-selected stratified quarter of FINAL311 (120 scenes: in-domain / unseen instance / unseen category × task family × fixture presence, seed 0). Gate D (all 480 scenes) was planned for viable arms and dropped with the scope decision. Both are previously evaluated panels: the result is a controlled comparison, not a new generalization claim.</p></div></section>''',
            f'''<section><h2>Data audit</h2>{data_table()}<small>Episodes of the Phase 3.8 play pool (10 collectors) and Phase 3.11 play (seed 0, four collectors) with a recorded primitive and a post-navigation phase. Held-out = whole root lineages (seg38 / seg311 rules) and the held-out contexts. The historical ensemble was trained on roots F+Fd of the 3.8 pool (all lineages) and never saw 3.11 play.</small></section>''',
            f'''<section><h2>Offline gate: physical prediction and same-start ranking on identical held-out chunks</h2>{gateb_table()}<small>Chunk = one executed primitive from its pre-contact tick to its recorded end; every model is given the recorded tick actions. Error = rotation between the predicted and recorded settled object pose (sample mean for the DiT; member mean for the ensemble). "Support change" = the recorded primitive changed the object's support face. Ranking: Spearman ρ between predicted and measured rotation magnitude within same-start sibling groups (≥ 3 branches) and the measured rotation lost by taking the predicted best. Note the data asymmetry: the two 3.8-pool ensembles saw the 3.8 held-out lineages in training; the DiT and the deterministic Transformer saw 3.11 training lineages.</small>
<p class="prose"><b>Gate B verdict: not met.</b> The pre-registered promotion rule (≥ 10 % lower support-change error without a > 10 % regression elsewhere, or ≥ +0.05 ranking ρ / ≥ 10 % lower regret, against the historical ensemble on the same chunks) fails on both held-out sources: support-change error is 34 % (3.8) and 22 % (3.11) higher for the DiT, errors elsewhere 15–25 % higher, ρ lower by 0.13 and 0.02, regret higher by 43 % and 25 %. The DiT wins only as a distribution — closest sample, likelihood, spread — which the frozen CVaR cost does not reward.</p>
<figure class="vid"><img src="figures/train_curve_dit_s0.png" alt="Training loss per mask kind and held-out validation error of the primary DiT" style="max-width:100%"><figcaption><b>Training curve of the primary DiT (dit_s0).</b> Left: ε-prediction loss per mask kind over 40,000 steps (resume after the memory kill at step 5,001). Middle and right: held-out validation every 2,000 steps (EMA weights, 512 chunks, future mask, 4 samples) — rotation and position error of the sample mean and of the closest sample, with the no-motion baseline dotted. Validation is flat from about 10k steps except support-change rotation (−2° over the last 20k); this plateau motivated narrowing the phase.</figcaption></figure>
<h3>Implementation sanity (Gate A)</h3>{gatea_block()}</section>''',
            f'''<section><h2>Qualitative: measured future beside the ensemble and DiT samples</h2>{vids("wm")}</section>''',
            f'''<section><h2>Closed loop: Gate C, 120-scene paired smoke panel</h2>{closed_table(CQ, 120)}<p class="prose">Valid = start not invalid under the Phase 3.11 rule. Success = settled task success at the trial's tick cap. One seed; the Phase 3.8 two-seed study measured 38–51 of 360 trials changing outcome between seeds. Pre-registered rules: viable for the full panel if stable, ≤ 2 net additional object losses and not more than 5 net paired successes below the anchor; promoted as an improvement only with ≥ +5 net paired successes and no increase in object loss.</p></section>''',
            f'''<section><h2>Paired failure diagnosis on the smoke panel</h2>{diag_block()}<p class="prose">Failure class, decision accounting and predicted-versus-realised goal error of every executed intent, paired with the Anchor records (<code>scripts/v312/diag312.py</code>, <code>results/phase_3_12/analysis/diag_quarter.md</code>).</p></section>''',
            f'''<section><h2>Closed loop: Gate D, full 480-scene panel</h2>{closed_table(CF, 480) if CF else '<p class="pending">Not run. The phase was narrowed to a diagnosis on 2026-11-23 at 18:36 (offline gate and the 120-scene smoke only); the full panel, the DiT-Plan quarter evaluation and the ablation trainings were dropped.</p>'}</section>''',
            f'''<section><h2>Same scenes, Anchor-MPC and DiT-MPC</h2>{vids("cmp")}</section>''',
            '''<section><h2>Limitations</h2><ul class="prose">
<li>One training seed per model and one evaluation seed; the smoke panel has 120 scenes, so only large effects are detectable there.</li>
<li>Latency: one DiT local-planner call costs ≈ 24 s on one CPU thread (8 futures × 10 DDIM steps × 24 candidates) against ≈ 0.7 s for the ensemble; the comparison holds the candidate and tick budgets fixed, not the compute.</li>
<li>The route step keeps the ensemble: a chunk-level model cannot drive the tick-stepped closed-loop imagination of the route planner. DiT-MPC therefore tests the local predictor only.</li>
<li>Data: 8.4 M simulated ticks, an order of magnitude below the smallest corpus of the Transformer-Transformer line this design borrows from; the planned deterministic / future-mask-only / no-history / 10 % / 30 % data trainings were dropped with the scope decision, so no scaling point exists for this model.</li>
<li>Most evaluation objects occur in the play pool (34 of 37 in the Phase 3.11b audit): the panels test familiar geometry, not new categories for the world model.</li></ul></section>''',
            f'''<section><h2>Reproduction and provenance</h2><div class="prose" style="display:grid;gap:8px"><p>Branch <code>nov_5_contact_graph_2_13</code> at <code>4e6b0a41</code> plus uncommitted Phase 3.11–3.12 files. Plan: <code>docs/cross_effector_wm_3_12/PLAN_312.md</code> (written before results); design decisions, method and results: <code>RESULTS_312.md</code>; ledger: <code>RUN_LOG_312.md</code>; Chinese report: <code>REPORT_312.md</code>.</p>
<p>Code: <code>src/opportunistic_play/phase312/</code> (chunks312 tokens, dit312 model, ditwm312 planner adapters) and <code>scripts/v312/</code> (train312, gateA312, gateB312, eval312, quarter312, anal312, wmvid312, vidspec312, site312). Arms: <code>docs/cross_effector_wm_3_12/CONTROLLERS_312.json</code>. Records: <code>results/phase_3_12/eval/&lt;panel&gt;/&lt;arm&gt;/</code>; Anchor-MPC: <code>results/phase_3_11/eval/final/anchor311/</code>.</p>
<p>Videos are kinematic replays of logged states (closed loop) or of model predictions (labelled PREDICTED), at 1.0× simulation time with 0.4 s white separators.</p></div></section>''']
    doc = f'<title>Interaction DiT World Model</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Source+Sans+3:wght@400;600&family=IBM+Plex+Mono:wght@400;500&display=swap">\n<style>\n{css}\nul.prose {{ margin:0; padding-left:20px; display:grid; gap:6px; }} tr.hl td {{ font-weight:600; }}\n</style>\n<main>\n' + "\n".join(body) + "\n</main>\n"
    t = OUT / "index.html"; tmp = t.with_suffix(".tmp"); tmp.write_text(doc); os.replace(tmp, t); print("wrote", t, len(doc))


if __name__ == "__main__":
    main()
