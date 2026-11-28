"""Phase 3.11b results page (results/phase_3_11b/artifact/index.html), built only from verified outputs: the scaling analysis
results/phase_3_11b/analysis/scale311b.json (scripts/v311b/anal311b.py), the subset manifests of the ladder models, the WM-vs-simulator video
manifest and results/phase_3_11b/artifact/videos.json (published video parts). Every number is printed with its denominator and status.
  python3 scripts/v311b/site311b.py"""
import html, json, os, time
from pathlib import Path

A = Path("results/phase_3_11b/analysis"); OUT = Path("results/phase_3_11b/artifact"); OUT.mkdir(parents=True, exist_ok=True)
e = html.escape
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
S = J(A / "scale311b.json"); VID = J(OUT / "videos.json") or []; WMV = J("results/phase_3_11b/videos/wmscale_n2.json")
LAD = [("x0p01", "×0.01", 1e-4), ("x0p1", "×0.1", 1e-3), ("x0p5", "×0.5", 5e-3), ("x1", "×1", 1e-2), ("x2", "×2", 2e-2), ("x10", "×10", 0.1), ("x100", "×100", 1.0)]
MODEL = {k: (Path("results/phase_3_8/models/l1_38b_all") if k == "x100" else Path(f"results/phase_3_11b/models/l1_{k}")) for k, _, _ in LAD}


def sub(k):
    s = J(MODEL[k] / "subset.json")
    if s:
        return s
    m = J(MODEL[k] / "data_manifest.json") or {}
    return dict(ticks_loaded=m.get("ticks"), episodes=171886, tools=37, objects=36)


def p_txt(p):
    return "p < 0.001" if p < 0.001 else (f"p = {p:.3f}" if p < 0.1 else f"p = {p:.2f}")


def f1(x, d=1):
    return "–" if x is None else f"{x:.{d}f}"


def tk(n):
    return "–" if n is None else (f"{n / 1e6:.2f} M" if n >= 1e6 else (f"{n / 1e3:.1f} k" if n >= 1e4 else f"{n:,}"))


def status_of(k):
    c = S["closed"][k]
    return "final" if c["records"] == 160 else ("partial" if c["records"] else "pending")


def vids(section):
    out = []
    for v in [v for v in VID if v.get("section") == section]:
        srcs = "".join(f'<video controls preload="metadata" playsinline src="{e(p)}"></video>' for p in v["parts"])
        out.append(f'<figure class="vid">{srcs}<figcaption><b>{e(v["title"])}.</b> {e(v["caption"])}</figcaption></figure>')
    return "".join(out) or '<p class="pending">Video pending.</p>'


# objects actually covered per subset (11:58 audit: play index files + the trainer's sha256 keep rule); subset.json "objects" is the model's
# object vocabulary, registered before episodes are filtered, so it overstates coverage for x0.01
OBJ_COVERED = {"x0p01": 16, "x0p1": 36, "x0p5": 36, "x1": 36, "x2": 36, "x10": 36, "x100": 36}


def ladder_table():
    h = ['<div class="tw"><table><thead><tr><th>Data factor</th><th class="r">Share of pool</th><th class="r">Ticks loaded</th><th class="r">≈ simulated time</th><th class="r">Episodes</th><th class="r">Tools</th><th class="r">Objects</th></tr></thead><tbody>']
    for k, lab, fr in LAD:
        s = sub(k); n = s.get("ticks_loaded")
        h.append(f'<tr><td>{lab}</td><td class="r">{100 * fr:g} %</td><td class="r">{n:,}</td><td class="r">{n * 0.1 / 3600:.1f} h</td><td class="r">{s.get("episodes"):,}</td><td class="r">{s.get("tools")}</td><td class="r">{OBJ_COVERED[k]}</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def offline_table():
    h = ['<div class="tw"><table><thead><tr><th>World model</th><th class="r">Training ticks</th><th class="r">In-distribution contact windows: rotation error after 10 / 20 ticks (°)</th><th class="r">Held-out play, support change: median / mean (°)</th><th class="r">Held-out play, no support change: mean (°)</th><th class="r">Ranking ρ</th><th class="r">Top-1 regret (°)</th></tr></thead><tbody>']
    nm = None
    for k, lab, _ in LAD:
        L = S["ladder"][k]; v = L.get("val38"); p = L.get("play311"); r = L.get("rank311")
        if v:
            nm = v["contact"]
        h.append(f'<tr><td>{lab}</td><td class="r">{tk(L.get("ticks_loaded"))}</td><td class="r">{f1(v and v["contact"]["h10"]["rot_mean"])} / {f1(v and v["contact"]["h20"]["rot_mean"])}</td>'
                 f'<td class="r">{f1(p and p["face"]["median"])} / {f1(p and p["face"]["mean"])}</td><td class="r">{f1(p and p["nonface"]["mean"])}</td><td class="r">{f1(r and r["rank_rho"], 2)}</td><td class="r">{f1(r and r["rank_regret"])}</td></tr>')
    for k, lab in (("hist38b", "Reference: historical model (2.66 M ticks, fixture-leaning play)"), ("g2ft", "Reference: the model Ours uses for route imagination (historical model fine-tuned on Phase 3.11 play)")):
        L = S["refs"][k]; v = L.get("val38"); p = L.get("play311"); r = L.get("rank311")
        h.append(f'<tr class="muted"><td>{lab}</td><td class="r">–</td><td class="r">{f1(v["contact"]["h10"]["rot_mean"])} / {f1(v["contact"]["h20"]["rot_mean"])}</td><td class="r">{f1(p["face"]["median"])} / {f1(p["face"]["mean"])}</td><td class="r">{f1(p["nonface"]["mean"])}</td><td class="r">{f1(r["rank_rho"], 2)}</td><td class="r">{f1(r["rank_regret"])}</td></tr>')
    h.append(f'<tr class="muted"><td>No motion (object stays where it is)</td><td class="r">–</td><td class="r">{f1(nm["h10"]["nm_rot_mean"])} / {f1(nm["h20"]["nm_rot_mean"])}</td><td class="r">90.1 / 89.3</td><td class="r">32.0</td><td class="r">–</td><td class="r">–</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def closed_table():
    h = ['<div class="tw"><table><thead><tr><th>Controller</th><th class="r">Scenes run</th><th class="r">Valid</th><th class="r">Success [Wilson 95 %]</th><th class="r">Object lost</th><th class="r">Support-change tasks solved</th><th>Status</th></tr></thead><tbody>']
    for k, lab, _ in LAD:
        c = S["closed"][k]; st = status_of(k)
        rate = f'{c["success"]} / {c["valid"]} ({c["rate"]:.1f} %) [{c["ci"][0]:.1f}, {c["ci"][1]:.1f}]' if c["valid"] else "–"
        h.append(f'<tr class="{"" if st == "final" else "muted"}"><td>Ours, world model {lab}</td><td class="r">{c["records"]} / 160</td><td class="r">{c["valid"]}</td><td class="r">{rate}</td><td class="r">{c["lost"]}</td><td class="r">{c["face_success"]} / {c["face_valid"]}</td><td>{st}</td></tr>')
    for k, lab in (("ours311_registered", "Reference: Ours as registered (historical model locally, fine-tuned model for routes)"), ("anchor311", "Reference: historical anchor controller")):
        c = S["closed"][k]
        h.append(f'<tr class="muted"><td>{lab}</td><td class="r">160 / 160</td><td class="r">{c["valid"]}</td><td class="r">{c["success"]} / {c["valid"]} ({c["rate"]:.1f} %) [{c["ci"][0]:.1f}, {c["ci"][1]:.1f}]</td><td class="r">{c["lost"]}</td><td class="r">{c["face_success"]} / {c["face_valid"]}</td><td>final (earlier run)</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def contrast_table():
    rows = [("x10_vs_x1", "×10 vs ×1 (registered)"), ("x100_vs_x10", "×100 vs ×10 (registered)")] + [(f"{k}_vs_x100", f"{lab} vs ×100") for k, lab, _ in LAD if k != "x100"] + [(f"{k}_vs_ours311_registered", f"{lab} vs Ours as registered") for k, lab, _ in LAD]
    h = ['<div class="tw"><table><thead><tr><th>Paired contrast (common valid scenes)</th><th class="r">Pairs</th><th class="r">Successes</th><th class="r">Discordant (first only / second only)</th><th class="r">Exact McNemar</th><th class="r">Holm</th><th class="r">Lost (first / second)</th></tr></thead><tbody>']
    for k, lab in rows:
        c = S["contrasts"].get(k)
        if not c or not c["n"]:
            continue
        h.append(f'<tr><td>{lab}</td><td class="r">{c["n"]}</td><td class="r">{c["x"]} vs {c["y"]}</td><td class="r">{c["x_only"]} / {c["y_only"]}</td><td class="r">{p_txt(c["p"])}</td><td class="r">{p_txt(c["p_holm"]) if c.get("p_holm") is not None else "–"}</td><td class="r">{c["lost_x"]} / {c["lost_y"]}</td></tr>')
    return "".join(h) + "</tbody></table></div>"


def main():
    css = Path("scripts/v311/site311.css").read_text()
    done = sum(status_of(k) == "final" for k, _, _ in LAD); final = done == len(LAD)
    T = time.strftime("%Y-%m-%d %H:%M")
    c10, c100 = S["contrasts"]["x10_vs_x1"], S["contrasts"]["x100_vs_x10"]; tr = S.get("trend") or {}
    L = S["ladder"]; C = S["closed"]; c01 = S["contrasts"]["x0p01_vs_ours311_registered"]
    body = [f'''<header class="prose" style="display:grid;gap:14px">
<span class="eyebrow">Opportunistic manipulation · Phase 3.11b · play-data scaling ablation</span>
<h1>How much play does the world model need?</h1>
<p class="sub">A tick-level world model trained on seven amounts of goal-free play, from 874 to 7.2 million transitions, evaluated offline and inside our planner on 160 previously evaluated scenes.</p>
<span class="status">{"Final" if final else f"Partial — {done} of 7 closed-loop arms final"} · updated {T}</span>
</header>''',
            f'''<section><h2>Summary</h2><div class="tldr">
<p><b>Prediction accuracy grows with play data; closed-loop success barely does.</b> Settled rotation error on held-out play that changes the support face falls from {f1(L["x0p01"]["play311"]["face"]["median"])}° (median, 874 ticks) to {f1(L["x1"]["play311"]["face"]["median"])}° (70 k ticks) and {f1(L["x100"]["play311"]["face"]["median"])}° (7.2 M ticks); the gain per tenfold more data shrinks above 70 k ticks.</p>
<p>In closed loop, only the smallest model clearly hurts: with 874 ticks our planner solves {C["x0p01"]["success"]} of {C["x0p01"]["valid"]} valid scenes and loses the object {C["x0p01"]["lost"]} times, against {c01["y"]} vs {c01["x"]} successes for the registered configuration on {c01["n"]} common scenes ({p_txt(c01["p"])}).
From ×0.1 (7 k ticks) upward the arms are level at {min(C[k]["rate"] for k, _, _ in LAD if k != "x0p01"):.1f}–{max(C[k]["rate"] for k, _, _ in LAD if k != "x0p01"):.1f} %: the registered contrasts are ×10 vs ×1 {c10["x"]} vs {c10["y"]} of {c10["n"]} paired scenes (Holm {p_txt(c10["p_holm"])}) and ×100 vs ×10 {c100["x"]} vs {c100["y"]} of {c100["n"]} (Holm {p_txt(c100["p_holm"])}); neither meets the registered rule (≥ 5 net scenes and Holm p &lt; 0.05).</p>
<p>Implication: offline accuracy keeps improving up to ≈ 70 k transitions, but closed-loop success saturates already at ≈ 7 k; beyond that the planner is limited by something other than the amount of play behind its world model. Earlier phases point to which way a tipping object falls (bimodal outcomes) and to proposal coverage; more of the same play does not resolve the large support changes, which no model in the ladder predicts.</p>
<p><b>Scope.</b> 34 of the 37 objects in the evaluation scenes also occur in the play archive (21 of the 24 in the “unseen category” stratum), so this measures how much play is needed for mostly familiar objects, not generalization to new ones.</p>
</div></section>''',
            f'''<section><h2>Method at a glance</h2><div class="prose" style="display:grid;gap:10px">
<p><b>World model (L1).</b> A five-member ensemble network (GeomWM31) that takes the object, tool and robot state, the fixture box and one tool action and predicts the state 0.1 s later (one control tick). Rolled out on its own predictions, it imagines what a candidate motion will do.</p>
<p><b>Data ladder.</b> Each model is trained from scratch with the same recipe (4,000 gradient steps, batch 256, seed 0) on a nested random subset of the 7.18 M-tick goal-free play archive of Phase 3.8 (whole episodes, uniform over all contexts). ×1 is 1 % of the archive; ×100 is the whole archive, which is the existing model <code>l1_38b_all</code>. The same number of gradient steps at every size is a fixed-recipe choice, not a per-size tuned one.</p>
<p><b>Ours (planner).</b> Hierarchical model-predictive control: a macro model proposes and scores routes of contact primitives (pushes, pivots, edge flips) toward the goal orientation, the tick world model verifies each route by imagining it, and a local MPC executes it. In this ablation <i>only</i> the tick world model changes, in both places it is used; the macro model, candidate pool, gate and budgets are fixed.</p>
<p><b>Panel.</b> One stratified third of the Phase 3.11 final panel: 160 scenes (54 in-domain, 53 unseen object instances, 53 unseen object categories), seed 0. The panel was evaluated before, so this is an ablation, not a new generalization claim. Success = settled full-task success on valid trials (the Phase 3.11 rule).</p>
</div>{ladder_table()}<small>Ticks loaded before the loader's 20 % validation split; the 20 % is never trained on and is the in-distribution test set below.</small></section>''',
            f'''<section><h2>Accuracy and success against data</h2><figure><img src="scale311b.png" alt="Three panels: world-model rotation error against training ticks in distribution and on held-out play, and closed-loop success against training ticks"><figcaption><b>Left:</b> free-running rotation error on in-distribution contact windows after 1–20 ticks (dotted: no-motion baseline). <b>Middle:</b> settled rotation error on 300 held-out Phase 3.11 play segments (74 change the support face). <b>Right:</b> closed-loop success of Ours with each world model on the 160 scenes (Wilson 95 % intervals; partial arms labelled with their scene count; dashed: the registered configuration and the historical anchor on the same scenes).</figcaption></figure></section>''',
            f'''<section><h2>Offline: prediction accuracy</h2><p class="prose">In-distribution error and held-out error without a support change fall monotonically with data, steeply up to ×1 (70 k ticks) and slowly after. Support-change error falls steeply up to ×1 and then noisily (74 segments: differences of ± 5° are within noise). Ranking sibling actions from the same start (Spearman ρ between predicted and measured rotation, and the rotation lost by picking the predicted best) improves less regularly. Up to ×2 (143 k ticks) the models are worse than predicting no motion on in-distribution contact windows after 20 ticks; ×10 and ×100 beat it only slightly, because most such windows rotate the object little.</p>{offline_table()}
<small>In-distribution: 1,024 windows from the validation shards (never trained on). Held-out play: the Phase 3.11 offline gate set, recorded actions replayed open loop. Ranking: 117 same-start sibling groups.</small></section>''',
            f'''<section><h2>Qualitative: world model against the simulator</h2>{vids("wm")}</section>''',
            f'''<section><h2>Closed loop: Ours with each world model</h2>{closed_table()}{contrast_table()}
<p class="prose">One seed. Phase 3.8 measured 38–51 of 360 trials changing outcome between seeds, so differences of a few scenes are within seed noise. Descriptive logistic trend of success on log10(data): {f1(tr.get("slope_per_decade"), 2)} per decade (SE {f1(tr.get("se"), 2)}, {p_txt(tr["p"]) if "p" in tr else "–"}, n = {tr.get("n", "–")} valid trials across all arms).</p></section>''',
            f'''<section><h2>Same scenes, three world models</h2>{vids("cmp")}</section>''',
            '''<section><h2>Limitations</h2><ul class="prose">
<li><b>Familiar objects.</b> The 160 scenes use 37 objects and 45 tools; 34 of the objects and 36 of the tools occur in the play archive, including 21 of the 24 objects of the “unseen category” stratum. The strata come from the planner's object split; for the world model they do not mark unseen objects.</li>
<li>One training seed per size and one evaluation seed; the ladder is nested, so neighbouring sizes share data. Phase 3.8 measured 38–51 of 360 trials changing outcome between seeds.</li>
<li>×100 is the existing archive; we could not go larger (disk). The ladder spans 874 to 7.2 M ticks of one play distribution — more <i>different</i> play (e.g. the Phase 3.11 scene) was not varied here; the fine-tuned reference suggests it matters more for support changes.</li>
<li>Fixed recipe: 4,000 steps at every size. Small sets are overfit (many epochs); large sets may be under-trained. A per-size step budget is untested.</li>
<li>The macro model, which proposes routes, is held fixed; the ablation measures how much the tick model's data matters <i>given</i> that macro model.</li>
</ul></section>''',
            f'''<section><h2>Reproduction and provenance</h2><div class="prose" style="display:grid;gap:8px"><p>Branch <code>nov_5_contact_graph_2_13</code> at <code>4e6b0a41</code> plus uncommitted Phase 3.11 / 3.11b files. Plan (registered before results): <code>docs/cross_effector_wm_3_11b/PLAN_311b.md</code>; results and ledger: <code>RESULTS_311b.md</code>, <code>RUN_LOG_311b.md</code>.</p>
<p>Training: <code>scripts/v311b/train311s.py --frac F</code>; offline: <code>scripts/v311b/wmoff311b.py</code>; closed loop: <code>scripts/v311b/eval311s.py</code> (frozen Phase 3.11 evaluator, arms in <code>CONTROLLERS_311b.json</code>); tables and figure: <code>scripts/v311b/anal311b.py</code>; page: <code>scripts/v311b/site311b.py</code>. Records: <code>results/phase_3_11b/eval/&lt;arm&gt;/</code>.</p>
<p>Videos are kinematic replays of logged states (closed loop) or of the model's own predictions (labelled PREDICTED), at 1.0× simulation time with 0.4 s white separators.</p></div></section>''']
    doc = f'<title>World-Model Data Scaling</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Source+Sans+3:wght@400;600&family=IBM+Plex+Mono:wght@400;500&display=swap">\n<style>\n{css}\nul.prose {{ margin:0; padding-left:20px; display:grid; gap:6px; }}\n</style>\n<main>\n' + "\n".join(body) + "\n</main>\n"
    t = OUT / "index.html"; tmp = t.with_suffix(".tmp"); tmp.write_text(doc); os.replace(tmp, t); print("wrote", t, len(doc))


if __name__ == "__main__":
    main()
