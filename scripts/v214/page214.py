"""Phase 2.14 report builder: docs/cross_effector_wm_2_14/RESULTS_214.md (authoritative Markdown from the summary JSONs) and the wrapper-free artifact
page results/phase_2_14/artifact/page.html + files.json (videos placed in their sections; every src/poster checked by qa214.py). A verdict written
after the data were seen lives in results/phase_2_14/verdict.json and is shown at the top when present.
  python scripts/v214/page214.py "<status line>" """
import json, re, subprocess, sys, time
from pathlib import Path

D = json.load(open("results/phase_2_14/DESIGN_214.json")); RES = Path("results/phase_2_14"); VD = RES / "videos"; OUT_MD = Path("docs/cross_effector_wm_2_14/RESULTS_214.md"); ART = RES / "artifact"
STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET"); COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
LAB = dict(U="U · uniform play", G0c="G0c · local continuation rule (Phase 2.13 kept method)", Gv="Gv · state-value transfer in the continuation rule", Gvs="Gvs · Gv with shuffled classes (control)", Gf="Gf · family-prior transfer in the pool", Gfs="Gfs · shuffled (control)", Gt2="Gt2 · cold start, same-object sources", Gt2s="Gt2s · shuffled (control)", Ua="Ua · random archive restore (control)", Gg="Gg · global frontier archive", Gn="Gn · novelty-only archive (control)", Gh="Gh · local chain + jump to the best fresh archived state (user variant, post hoc)", Gt="Gt · cold-start transfer", Gts="Gts · shuffled transfer (control)", G0="G0 · full local graph policy")


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def ci(x, pct=False):
    if x is None:
        return "—"
    u = " pp" if pct else ""; return f"{x[0]:+.2f}{u} [{x[1]:+.2f}, {x[2]:+.2f}] (n = {x[3]})"


def play_tables(S, arms, pairs, title, note):
    if not S:
        return f"### {title}\n_Not available yet._\n"
    A = S["arms"]; rows = ["| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | standing conversion | archive restores (in budget) | scenes wall-cut |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        if a not in A:
            continue
        x = A[a]; rows.append(f"| {LAB.get(a, a)} | {x['sessions']} ({x['partial']}) | {x['ticks']:,} | {x['edges']:,} | {x['mean_nodes']} | {x['mean_trans']} | {x['auc_nodes']} | {x['tool_tips']} ({x['sessions_with_tool_tip']}/{x['sessions']}) | {x['fixture_tips']} | {x['flat_to_standing']} | {x['conversion']} | {x['restores_in_budget']} | {x['scenes_wall_cut']}/{x['scenes']} |")
    pr = ["| contrast (paired by context × seed, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ nodes @5 % | @10 % | @20 % | @50 % | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat→standing | Δ ticks to 80 % of U's nodes |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in pairs:
        v = S["paired"].get(k)
        if not v or not v["n"]:
            continue
        pr.append(f"| {k} | {v['n']} | {ci(v['nodes'])} | {ci(v['transitions'])} | {ci(v['auc_nodes'])} | {ci(v.get('nodes@5%'))} | {ci(v.get('nodes@10%'))} | {ci(v.get('nodes@20%'))} | {ci(v.get('nodes@50%'))} | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {ci(v['flat_to_standing'])} | {ci(v['ticks_to_ref'])} |")
    return f"### {title}\n{note}\n\n" + "\n".join(rows) + "\n\n" + "\n".join(pr) + "\n"


def archive_table(S):
    if not S or not any(a in S["arms"] for a in ("Ua", "Gg")):
        return "_Not available yet._\n"
    rows = ["| arm | archive entries (sum) | nodes | restores | expansions | repeated expansions | dead ends | new nodes found | yield (new nodes / expansion) | mean selection entropy | archive picks / local picks / no-pool |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in ("Ua", "Gg", "Gn", "Gh"):
        if a in S["arms"]:
            x = S["arms"][a]["archive"]; rows.append(f"| {a} | {x['entries']} | {x['nodes']} | {x['restores']} | {x['expansions']} | {x['repeated']} | {x['dead_ends']} | {x['new_nodes']} | {round(x['new_nodes'] / x['expansions'], 3) if x['expansions'] else '—'} | {x['mean_entropy']} | {x['archive_picks']} / {x['local_picks']} / {x['no_pool']} |")
    sens = ["| contrast | Δ nodes, restores free | Δ nodes at 50 ticks per restore | at 200 ticks per restore | Δ node AUC at 50 | at 200 |", "|---|---|---|---|---|---|"]
    for k in ("Gg-G0c", "Gg-Ua", "Ua-U", "Gg-U", "Gn-Gg", "Gn-G0c", "Gh-G0c", "Gh-Gg"):
        v = S["paired"].get(k)
        if v and v["n"]:
            sens.append(f"| {k} | {ci(v['nodes'])} | {ci(v.get('nodes_cost50'))} | {ci(v.get('nodes_cost200'))} | {ci(v.get('auc_nodes_cost50'))} | {ci(v.get('auc_nodes_cost200'))} |")
    return "\n".join(rows) + "\n\n**Restore-cost sensitivity** (each archive restore charged as equivalent simulator ticks, curves recomputed):\n\n" + "\n".join(sens) + "\n"


def funnel_table(S):
    if not S or not any(a in S["arms"] for a in ("Gt", "Gts")):
        return "_Not available yet._\n"
    keys = ["retrieved", "instantiated", "ik", "selected", "displaced", "executed", "same_mode", "new_node", "flat_to_standing", "face_change", "window_decisions"]; rows = ["| arm | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys)]
    for a in ("Gt", "Gts"):
        if a in S["arms"]:
            F = S["arms"][a]["funnel"]; rows.append(f"| {a} | " + " | ".join(str(F.get(k, 0)) for k in keys) + " |")
    return "\n".join(rows) + "\n"


def pilot_table():
    P = load("results/phase_2_14/pilot/summary_pilot.json")
    if not P:
        return "_Pilot not available yet._\n"
    rows = ["| setting (window, ranking) | n pairs | Δ node AUC @20 % (keep rule) | Δ nodes @5 % | @10 % | @20 % | Δ final nodes | Δ face changes | funnel retrieved → executed → new node |", "|---|---|---|---|---|---|---|---|---|"]
    for k, v in P["settings"].items():
        f = v["funnel"]; rows.append(f"| {k} | {v['n']} | {v['auc20']:+.2f} | {v['n@0.05']:+.2f} | {v['n@0.1']:+.2f} | {v['n@0.2']:+.2f} | {v['nodes']:+.2f} | {v['tips']:+.2f} | {f.get('retrieved', 0)} → {f.get('executed', 0)} → {f.get('new_node', 0)} |")
    return "\n".join(rows) + f"\n\n**Kept setting: `{P['keep']}`** (rule declared in DESIGN transfer.pilot; development seeds 11–12 only).\n"


def pilot2_table():
    P = load("results/phase_2_14/pilot2/summary_pilot2.json")
    if not P:
        return "_Pilot-2 not available yet._\n"
    rows = ["| arm (vs G0c, development seeds 11–12, 6 contexts) | n pairs | Δ distinct nodes | Δ node AUC @20 % | Δ transitions | Δ face changes | funnel retrieved → IK → selected → executed → new node → face change |", "|---|---|---|---|---|---|---|"]
    for a, v in P["settings"].items():
        f = v["funnel"]; rows.append(f"| {LAB.get(a, a)} | {v['n']} | {ci(v['nodes'])} | {ci(v['auc20'])} | {ci(v['trans'])} | {ci(v['tips'])} | {f['retrieved']} → {f['ik']} → {f['selected']} → {f['executed']} → {f['new_node']} → {f['face_change']} |")
    return "\n".join(rows) + f"\n\n**Kept by the rules of DECISIONS 12:** {', '.join(k for k, v in P['keep'].items() if v) or 'none'}; not kept: {', '.join(k for k, v in P['keep'].items() if not v) or 'none'}.\n"


def old_bench_table():
    O = load("results/phase_2_14/old_bench.json")
    if not O:
        return "_Not available yet._\n"
    rows = ["| controller | valid trials | all | reorientation yaw | reorientation face | reposition | repose yaw | repose face | with fixture | without |", "|---|---|---|---|---|---|---|---|---|---|"]
    names = dict(c10b_m0="c10b_m0 · frozen Phase 2.10b controller", ours210="ours210 · frozen Phase 2.10 controller (2.10b protocol)", r1_m3h="r1_m3h · value-ranked proposals + hold (best post-hoc, full matrix completed in this phase)", r1_m3h__side="r1_m3h + side-contact filter (face strata only, stopped for futility)")
    f = lambda s, k: (f"{s[k]['k']}/{s[k]['n']} ({100 * s[k]['rate']:.1f} %)" if k in s else "—")
    for c, s in O["controllers"].items():
        rows.append(f"| {names.get(c, c)} | {s['valid']} | {f(s, 'all')} | {f(s, 'reorientation yaw')} | {f(s, 'reorientation face')} | {f(s, 'reposition')} | {f(s, 'repose yaw')} | {f(s, 'repose face')} | {f(s, 'nfix 1')} | {f(s, 'nfix 0')} |")
    pr = ""
    for k, v in O["paired"].items():
        pr += f"\nPaired on the overlapping valid face-stratum trials ({v['n']}): {k} {v['delta_pp'][0]:+.1f} pp [{v['delta_pp'][1]:+.1f}, {v['delta_pp'][2]:+.1f}], discordant {v['discordant'][0]} / {v['discordant'][1]}, McNemar p = {v['mcnemar_p']}; rates {100 * v['rates'][0]:.1f} / {100 * v['rates'][1]:.1f} %.\n"
    return "The 80 % target is not reached and, with the current primitives, cannot be: face-change goals (support-face reorientation and repose) succeed in 5–33 % of trials for every controller, because the generated contacts press the top face and the objects do not tip; 119 of 194 failures of the best controller are 'face change missed'. The frozen controllers were evaluated in Phase 2.10b; r1_m3h was previously run on a declared subset and is completed on the full matrix here; the side-contact filter was a targeted attempt on the face strata.\n\n" + "\n".join(rows) + "\n" + pr


def wm_table():
    W = load("results/phase_2_14/wm_err/ood.json") or load("results/phase_2_14/wm_err/ood_UG0c.json")
    if not W:
        return "_Not available yet._\n"
    T = W["table"]; models = [m for m in T]; classes = [c for c in ("tipped", "fell back", "slid", "stayed", "fixture contact", "all") if c in T[models[-1]]]
    rows = ["| class (n rollouts @30) | " + " | ".join(f"{m}: combined error @10 / @30 / @60" for m in models) + " |", "|---|" + "---|" * len(models)]
    for c in classes:
        n = T[models[-1]][c].get("30", {}).get("n", "")
        rows.append(f"| {c} ({n}) | " + " | ".join(" / ".join(f"{T[m].get(c, {}).get(str(t), {}).get('comb_mean', float('nan')):.3f}" for t in (10, 30, 60)) for m in models) + " |")
    return f"Held-out set: U play of the 9 OOD contexts (seed 1), {W.get('rollouts')} rollouts; combined error = rotation / 30° + position / 3 cm (the task tolerances); 'no motion' = predicting that the object stays.\n\n" + "\n".join(rows) + "\n"


def mpc_tables():
    Mm = load("results/phase_2_14/mpc_summary.json")
    if not Mm:
        return "_Not available yet._\n"
    rows = ["| controller | recorded / requested | valid | success (rate) | graph candidates executed / decisions | mean plan ms | mean wall s |", "|---|---|---|---|---|---|---|"]
    for c, v in Mm["controllers"].items():
        t = Mm["timing"][c]; rows.append(f"| {c} | {v['recorded']} / {v['requested']} | {v['valid']} | {v['success']} ({100 * v['rate']:.1f} %) | {v['graph_exec']} / {v['decisions']} | {t['plan_ms_mean']} | {t['wall_s_mean']} |")
    st = ["| stratum | " + " | ".join(Mm["controllers"]) + " |", "|---|" + "---|" * len(Mm["controllers"])]
    for s in ("all", "yaw", "face", "reposition", "repose", "face_repose", "flat", "tippable", "primary", "ood", "ood_tool", "ood_object_instance", "ood_object_category"):
        if s in Mm["by_stratum"]:
            st.append(f"| {s} | " + " | ".join(f"{Mm['by_stratum'][s][c]['k']}/{Mm['by_stratum'][s][c]['n']}" if c in Mm["by_stratum"][s] else "—" for c in Mm["controllers"]) + " |")
    pr = ["| contrast | stratum | n pairs | Δ success (pp, cluster bootstrap) | discordant (A only / B only) | McNemar p | rates A / B |", "|---|---|---|---|---|---|---|"]
    for k, v in Mm["paired"].items():
        for s in ("all", "face_repose", "face", "repose", "flat", "tippable", "primary", "ood"):
            if s in v:
                x = v[s]; pr.append(f"| {k} | {s} | {x['n']} | {ci(x['delta_pp'], pct=True)} | {x['discordant'][0]} / {x['discordant'][1]} | {x['mcnemar_p']} | {100 * x['rates'][0]:.1f} / {100 * x['rates'][1]:.1f} |")
    return "\n".join(rows) + "\n\n**Success by stratum (k/n, valid trials):**\n\n" + "\n".join(st) + "\n\n**Paired contrasts:**\n\n" + "\n".join(pr) + "\n"


def build_md():
    S = load("results/phase_2_14/summary_play.json"); T = load("results/phase_2_14/summary_transfer.json"); V = load("results/phase_2_14/verdict.json"); F = Path("results/phase_2_14/figures")
    md = f"""# Phase 2.14 results — global frontier archive, cold-start transfer, matched play → world model → graph-MPC

Updated {NOW}. **Status: {STATUS}.** Built by `scripts/v214/page214.py` from `results/phase_2_14/summary_*.json`, `mpc_summary.json`, `wm_err/ood.json` (commit {COMMIT}, design sha {D['sha256'][:12]}). Method: `METHOD_214.md`; decisions: `DECISIONS_214.md`; failures: `FAILURES_214.md`; handoff: `HANDOFF_214.md`.

## Verdict
{V['text'] if V else '_Written after every result of the phase is seen (pending)._'}

## What is being tested
1. **Gg, a global frontier archive**: every settled branch end of a session is stored as a full restorable simulator snapshot; the next decision starts from a prioritised historical snapshot instead of one of the current eight branch ends. Controls: **Ua** (same archive, uniform restore) isolates prioritisation from the restore privilege; **G0c** (Phase 2.13's kept local rule) and **U** (uniform play). Archive restoration is a simulator privilege: Gg / Ua results do not transfer to sequential real-robot execution; restores are counted and charged in a sensitivity analysis.
2. **Gt, cold-start transfer**: verified edges of the other contexts' G0c graphs compete (no guaranteed slot, 3-of-8 uniform floor) for the labelled set only during a frozen early window, ranked by a frozen advantage predictor; **Gts** shuffles the sources.
3. **Matched pipelines**: world models fine-tuned with identical recipes on U / G0c / Gg play; graph caches of the same arm replace the planner's own proposals; closed-loop MPC success measured in the simulator on a frozen manifest with balanced flat / tippable starts; cache-only and WM-only ablations.

Design: 18 primary contexts (6 tools × 6 objects × 3 fixtures, balanced sparse) + 9 OOD contexts (held-out tool category: scissors; held-out object instance: protein box; held-out category: toy bus), 12,000 charged ticks per context, 12 decisions per scene, K = 8 branches per decision, seeds 1–3 (development seeds 11–12 only for the pilot).

## Experiment 1 — global frontier archive (primary contrasts Gg − G0c and Gg − Ua)
![exploration](../../results/phase_2_14/figures/exploration.png)

{play_tables(S, ["U", "G0c", "Ua", "Gg", "Gn", "Gh", "G0"], ["Gg-G0c", "Gg-Ua", "G0c-U", "Ua-U", "Gg-U", "Gn-Gg", "Gn-Ua", "Gn-G0c", "Gn-U", "Gh-G0c", "Gh-Gg", "Gh-Gn", "Gh-U", "G0-U", "G0-G0c"], "Exploration at equal charged ticks (18 primary contexts × seeds 1–3)", "Curves at 5 / 10 / 20 / 50 / 100 % of the budget; AUC = mean of the curve; a session is truncated at the budget.")}

### Archive diagnostics
![archive](../../results/phase_2_14/figures/archive.png)
![restore_cost](../../results/phase_2_14/figures/restore_cost.png)

{archive_table(S)}

## Experiment 2 — cold-start transfer (Gt vs G0c vs Gts)
### Pilot (development seeds 11–12, 6 contexts; sources = G0c development graphs)
{pilot_table()}

### Confirmation panel (seeds 1–3, 18 primary contexts; sources = the other 17 contexts' G0c graphs of the same seed)
![coldstart](../../results/phase_2_14/figures/coldstart.png)

{play_tables(T, ["G0c", "Gt", "Gts"], ["Gt-G0c", "Gt-Gts", "Gts-G0c"], "Cold-start panel", "Primary metrics are the early curves (5 / 10 / 20 %) and ticks to reference coverage; final metrics expose negative transfer.")}

### Transfer funnel
![funnel](../../results/phase_2_14/figures/funnel.png)

{funnel_table(T)}

## Experiment 2b — transfer of statistics instead of actions (second study, user direction; DECISIONS 12–15)
Three directions, each with a shuffled control: **Gv** replaces the hand-written tipping / fixture terms of the continuation rule by P_src(useful | state class) estimated from the other contexts' graphs; **Gf** orders the proposal pool by P_src(useful | state class, proposal family); **Gt2** restricts cold-start sources to same-object contexts. Pilot on development seeds, then the kept arm on untouched seeds 21–23 against freshly run G0c and U.

### Pilot-2 (development seeds 11–12)
{pilot2_table()}

### Confirmation (untouched seeds 21–23, 18 primary contexts)
![conf2](../../results/phase_2_14/figures/conf2.png)

{play_tables(load("results/phase_2_14/summary_conf2.json"), ["U", "G0c", "Gv", "Gvs"], ["Gv-G0c", "Gv-Gvs", "Gvs-G0c", "G0c-U", "Gv-U"], "Confirmation of the kept statistics-transfer arm", "Seeds never used for any decision; G0c and U re-run on the same seeds under identical conditions.")}

### Unseen categories (held-out tool category, held-out object instance and category; untouched seeds 21–23; DECISIONS 22)
![ood2](../../results/phase_2_14/figures/ood2.png)

{play_tables(load("results/phase_2_14/summary_ood2.json"), ["U", "G0c", "Gv", "Gvs"], ["Gv-G0c", "Gv-Gvs", "Gvs-G0c", "G0c-U", "Gv-U"], "Statistics transfer on unseen categories (9 OOD contexts × 3 seeds = 27 pairs)", "The statistic is estimated on the 18 primary contexts (seen tools and objects) and applied to contexts with a tool or object never seen by any source graph.")}

## Experiment 3 — matched play data → world model → graph cache → MPC
### World models (identical recipe: c5w warm start, 600 steps, equal charged-tick data budgets)
![wm_err](../../results/phase_2_14/figures/wm_err.png)

{wm_table()}

### Closed-loop MPC (simulator-measured success, frozen manifest of 308 trials in 22 contexts)
![mpc](../../results/phase_2_14/figures/mpc.png)

{mpc_tables()}

## Extension — closed-loop success on the Phase 2.10b official benchmark (user request, target 80 %; DECISIONS 18, 19, 23)
{old_bench_table()}

## Failures and limitations
See `FAILURES_214.md` (five contexts have no valid MPC goal layouts; archive restoration is not real-robot executable; CPU-only training).

## Reproduction
`HANDOFF_214.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_14/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states, archive), `pilot/`, `transfer/`, `wm/`, `wm_err/`, `mpc/<ctrl>/<trial>.json`, `videos/`.
"""
    return md


CAP = {"wm_G0c": "The phase's best world model (fine-tuned on G0c play; lowest held-out error) against the simulator on held-out rollouts from the nine unseen contexts: left the logged rollout, right the model's free-running prediction from the same first state under the same actions, each panel outlined with the other, rotation error per tick. 54 rule-sampled clips (clips29 pipeline), about 10 minutes.",
       "mpc_pairs": "Same trials, two controllers: left the Phase 2.14 pipeline (M_Gg: Gg-tuned world model + Gg graph cache), right the best previous controller (Phase 2.10b r1_m3h, 64.9 % on its own benchmark), on the 2.14 manifest; one trial per context by the rule of DECISIONS 26 (diverse tools, objects, fixtures, unseen categories; successes and failures of either side). Exact kinematic replays at 0.6×, goal ring and sidebar, synchronised per slot. Curated, not a rate — the paired numbers are in the table above.",
       "gallery_play": "Overview: six same-scene comparisons (one per target object, selected by the rule of DECISIONS 16 so that Gh failures are included), U / G0c / Gg / Gh on identical scenes, replayed from logged simulator states at 4× with simulated contact forces; white frames separate the episodes. Curated examples, not rates.",
       "pair_gv": "Identical scene on an untouched seed: U, G0c, Gv (state-value transfer) and Gvs (shuffled control). Selected by the rule of DECISIONS 16; an example, not a rate.",
       "pair_play": "Identical scene, four strategies synchronised by charged tick (4×): U, G0c, Ua, Gg. Selected by the rule declared in DECISIONS before looking; a selected example, not a rate.",
       "pair_transfer": "Identical scene: G0c, Gt and Gts during the cold-start window. Selected by the declared rule; an example, not a rate.",
       "pair_gh": "Identical scene: U, G0c, Gg and the user variant Gh (local chaining, jump to the best never-expanded archived state). Selected by the rule of DECISIONS 13; an example, not a rate."}
PLACE = {"## What is being tested": ["gallery_play"], "## Experiment 3 —": ["wm_G0c"], "## Extension — closed-loop": ["mpc_pairs"], "## Experiment 1": ["pair_play", "pair_gh"], "## Experiment 2b": ["pair_gv"], "## Experiment 2": ["pair_transfer"]}


def build_artifact(md):
    files = {}; M = {p.name[:-5]: json.loads(p.read_text()) for p in VD.glob("*.mp4.json")} if VD.exists() else {}

    def vid_block(key):
        cand = sorted((k for k in M if k.startswith(key + "_") and (VD / k).exists()), key=len); name = cand[0] if cand else None
        if key in ("pair_gh", "pair_gv") and len(cand) > 1:
            return "\n".join(vid_one(k, key) for k in cand)
        if name is None:
            return f'<p class="muted">Video {key}: not rendered.</p>'
        return vid_one(name, key)

    def vid_one(name, key):
        web = VD / (name[:-4] + "_web.mp4"); src = web if web.exists() else VD / name; files[f"assets/{src.name}"] = str(src); poster = VD / (name[:-4] + ".jpg"); pj = ""
        if src.stat().st_size > 15e6:
            return f'<p class="muted">{name} ({src.stat().st_size / 1e6:.0f} MB) is in interesting_results/214 (too large for this page).</p>'
        if poster.exists():
            files[f"assets/{poster.name}"] = str(poster); pj = f' poster="assets/{poster.name}"'
        return f'<figure class="video"><video controls preload="metadata" playsinline{pj} src="assets/{src.name}"></video><figcaption><b>{name}</b> · {CAP.get(key, "")}</figcaption></figure>'

    def table(block):
        L = [l for l in block.strip().splitlines() if l.startswith("|")]; cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
        h = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cells(L[0])) + "</tr></thead><tbody>"
        for l in L[2:]:
            h += "<tr>" + "".join(f"<td>{c}</td>" for c in cells(l)) + "</tr>"
        return h + "</tbody></table></div>"
    out = []; buf = []; placed = set()
    for line in md.splitlines():
        if line.startswith("|"):
            buf.append(line); continue
        if buf:
            out.append(table("\n".join(buf))); buf = []
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            out.append(f"<h2>{line[3:]}</h2>")
            for key, vids in PLACE.items():
                if line.startswith(key) and key not in placed:
                    placed.add(key); out += [vid_block(v) for v in vids]
        elif line.startswith("### "):
            out.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("![") and "](" in line:
            src = Path(line.split("](")[1][:-1].replace("../../", ""))
            if src.exists():
                files[f"assets/figures/{src.name}"] = str(src); out.append(f'<figure><img src="assets/figures/{src.name}" alt="{src.stem}"></figure>')
        elif re.match(r"^\d+\. ", line):
            out.append(f"<p>{line}</p>")
        elif line.startswith("Updated "):
            out.append(f'<p class="muted">{line}</p>')
        elif line.strip():
            out.append(f"<p>{line}</p>")
    if buf:
        out.append(table("\n".join(buf)))
    body = "\n".join(out); parts = re.split(r"(<[^>]+>)", body)
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`]+?)`", r"<code>\1</code>", t); parts[j] = re.sub(r"(?<![\w/.])_([^_\n<>]{3,}?)_(?![\w])", r"<i>\1</i>", t)
    body = "".join(parts)
    page = f"""<title>Global Frontier Archive</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#f7f8fa; --paper:#ffffff; --fg:#1b2027; --mut:#5b6673; --line:#dbe0e7; --acc:#d35400; --acc-soft:#fbe9df; --warn-bg:#fff4d6; --warn-fg:#5b4300; --font-body:"Source Sans 3","Segoe UI",Roboto,system-ui,sans-serif; --font-mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#f0955a; --acc-soft:#3a2416; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }} }}
:root[data-theme="dark"] {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#f0955a; --acc-soft:#3a2416; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 17px/1.55 var(--font-body); margin: 0; }}
.wrap {{ max-width: 1180px; margin: 0 auto; padding-block: 28px 72px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
h1 {{ font-size: clamp(1.7rem, 3.2vw, 2.4rem); line-height: 1.15; margin: 0 0 6px; text-wrap: balance; }} h2 {{ font-size: 1.35rem; margin: 44px 0 10px; padding-top: 14px; border-top: 1px solid var(--line); text-wrap: balance; }} h3 {{ font-size: 1.05rem; margin: 26px 0 8px; }}
p, li {{ max-width: 76ch; }} .lede {{ font-size: 1.08rem; color: var(--mut); max-width: 76ch; }} .pill {{ display: inline-block; background: var(--warn-bg); color: var(--warn-fg); border-radius: 999px; padding: 4px 12px; font-size: .92rem; font-weight: 600; margin: 8px 0 18px; }} .muted {{ color: var(--mut); font-size: .92rem; }}
code {{ font: .88em var(--font-mono); background: var(--acc-soft); padding: 1px 5px; border-radius: 4px; }} .tw {{ overflow-x: auto; margin: 10px 0 14px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); }}
table {{ border-collapse: collapse; font-size: .86rem; min-width: 100%; font-variant-numeric: tabular-nums; }} th, td {{ border-bottom: 1px solid var(--line); padding: 6px 9px; text-align: left; vertical-align: top; }} th {{ background: var(--acc-soft); position: sticky; top: 0; }}
figure {{ margin: 16px 0; }} figure.video {{ background: var(--paper); border: 1px solid var(--line); border-radius: 8px; padding: 10px; }} img, video {{ max-width: 100%; height: auto; display: block; border-radius: 4px; }} figcaption {{ color: var(--mut); font-size: .9rem; margin-top: 8px; max-width: 100ch; }}
footer {{ margin-top: 48px; color: var(--mut); font-size: .88rem; border-top: 1px solid var(--line); padding-top: 12px; }}
</style>
<div class="wrap">
<h1>Global frontier archives, cold-start transfer and matched graph-MPC for tool-mediated manipulation</h1>
<p class="lede">Does restoring prioritised historical simulator states make goal-free play explore better than the best local rule, is cold-start graph transfer worth anything when it must compete fairly, and do matched play data, world models and graph caches raise closed-loop task success? A 12-hour simulation study (ManiSkill 3, xArm7 holding an everyday object as the tool) with a pre-frozen design, untouched seeds and categories, and every number traced to raw records.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · design sha {D['sha256'][:12]} · Phase 2.14 (branch nov_5_contact_graph_2_13)</footer>
</div>"""
    return page, files


def main():
    md = build_md(); OUT_MD.write_text(md); page, files = build_artifact(md); ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); print("wrote", OUT_MD, ART / "page.html", len(files), "artifact files")


if __name__ == "__main__":
    main()
