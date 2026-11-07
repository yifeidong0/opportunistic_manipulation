"""Phase 2.15 report builder: docs/cross_effector_wm_2_15/RESULTS_215.md (authoritative Markdown from the summary JSONs) and the wrapper-free artifact
page results/phase_2_15/artifact/page.html + files.json (videos placed in their sections; every src / poster checked by qa215.py). A verdict written
after the data were seen lives in results/phase_2_15/verdict.json and is shown at the top when present.
  python scripts/v215/page215.py "<status line>" """
import json, re, subprocess, sys, time
from pathlib import Path

import numpy as np

D = json.load(open("results/phase_2_15/DESIGN_215.json")); RES = Path("results/phase_2_15"); VD = RES / "videos"; OUT_MD = Path("docs/cross_effector_wm_2_15/RESULTS_215.md"); ART = RES / "artifact"
STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET"); COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
LAB = dict(G0c="G0c · local continuation rule without the wedge family (control)", G0cw="G0cw · local continuation rule + wedge family (ours, wave 1)", Gvw="Gvw · state-value transfer + wedge family (ours, wave 2, seed 2)", U="U · uniform play", Uw="Uw · uniform play + wedge family")
FIXL = dict(none="no fixture", i="straight wall (i)", ii="low step (ii)", iii="turned wall (iii)")
CTRL = dict(c10b_m0="c10b_m0 · frozen Phase 2.10b controller (previous models)", ours210="ours210 · frozen Phase 2.10 controller (2.10b protocol)", r1_m3h="r1_m3h · previous models + value pre-rank + hold (best previous, 64.9 %)", ours215c="ours215c · from-scratch world model (w215c) + V + wedge family + graph cache (this phase, main)", ours215c_nowedge="ablation · ours215c without the wedge family (face strata, partial: stopped at 12:15 for the diagnostic below)", ours215c_wedgeforce="diagnostic (post hoc) · ours215c with a wedge-dominated pool for support-face goals (80 %), no graph cache", ours215c_pom215="Phase 2.15b A1 · ours215c with the outcome model retrained from scratch on the 2.15 play", ours215c_wmonly="Phase 2.15b A1 · ours215c scored by the world model alone", ours215_w215a="archived · ours215 with the first world model w215 (252 trials before the switch of DECISIONS 8; not pooled)", ours215_nowedge_w215a="archived · no-wedge ablation with w215 (38 trials, not pooled)", ours215="ours215 · from-scratch world model + V + wedge family + graph cache (this phase)",
            ours215_nowedge="ablation · ours215 without the wedge family", ours215_nograph="ablation · ours215 without the graph cache", r1_wedge="ablation · previous models + wedge family only")


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def ci(x, pct=False):
    if x is None:
        return "—"
    u = " pp" if pct else ""; return f"{x[0]:+.2f}{u} [{x[1]:+.2f}, {x[2]:+.2f}] (n = {x[3]})"


def boot(vals, n=4000, seed=0):
    v = np.asarray([x for x in vals if x is not None], float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def play_tables(S, arms, pairs):
    if not S:
        return "_Not available yet._\n"
    A = S["arms"]; rows = ["| arm | sessions (partial) | charged ticks | branches | distinct nodes (mean) | transitions (mean) | node-curve AUC | tool-induced settled face changes (sessions ≥ 1) | with fixture contact | flat → standing/edge | wedge branches | wedge: tip onsets / face changes / flat → standing |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        if a not in A:
            continue
        x = A[a]; rows.append(f"| {LAB.get(a, a)} | {x['sessions']} ({x['partial']}) | {x['ticks']:,} | {x['edges']:,} | {x['mean_nodes']} | {x['mean_trans']} | {x['auc_nodes']} | {x['tool_tips']} ({x['sessions_with_tool_tip']}/{x['sessions']}) | {x['fixture_tips']} | {x['flat_to_standing']} | {x.get('wedge_edges', 0)} | {x.get('wedge_onsets', 0)} / {x.get('wedge_tips', 0)} / {x.get('wedge_f2s', 0)} |")
    pr = ["| contrast (paired by context, cluster bootstrap, 95 %) | n | Δ distinct nodes | Δ transitions | Δ node AUC | Δ face changes | wins/ties/losses | Δ fixture-assisted | Δ flat → standing | Δ tip onsets |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in pairs:
        v = S["paired"].get(k)
        if not v or not v["n"]:
            continue
        pr.append(f"| {k} | {v['n']} | {ci(v['nodes'])} | {ci(v['transitions'])} | {ci(v['auc_nodes'])} | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {ci(v['flat_to_standing'])} | {ci(v['onsets'])} |")
    return "\n".join(rows) + "\n\n" + "\n".join(pr) + "\n"


def by_fixture(S, x="G0cw", y="G0c"):
    """Paired contrast per fixture family (sessions of the summary JSON; the same (context, seed) under both arms)."""
    if not S:
        return "_Not available yet._\n"
    ses = S["sessions"]; rows = ["| fixture family | n pairs | face changes: ours / control | Δ face changes | flat → standing: ours / control | Δ flat → standing | Δ distinct nodes | wedge branches (ours) | wedge onsets / face changes |", "|---|---|---|---|---|---|---|---|---|"]
    for fam in ("none", "i", "ii", "iii"):
        P = []
        for k, v in ses.items():
            arm, seed, ctx = k.split("|")
            if arm != y or D["contexts"].get(ctx, {}).get("fixture") != fam or v["status"] != "COMPLETE":
                continue
            w = ses.get(f"{x}|{seed}|{ctx}")
            if w and w["status"] == "COMPLETE":
                P.append((w, v))
        if not P:
            rows.append(f"| {FIXL[fam]} | 0 | — | — | — | — | — | — | — |"); continue
        st = lambda key: (sum(w[key] for w, _ in P), sum(v[key] for _, v in P))
        rows.append(f"| {FIXL[fam]} | {len(P)} | {st('tool_tips')[0]} / {st('tool_tips')[1]} | {ci(boot([w['tool_tips'] - v['tool_tips'] for w, v in P]))} | {st('flat_to_standing')[0]} / {st('flat_to_standing')[1]} | {ci(boot([w['flat_to_standing'] - v['flat_to_standing'] for w, v in P]))} | {ci(boot([w['nodes'] - v['nodes'] for w, v in P]))} | {sum(w.get('wedge_edges', 0) for w, _ in P)} | {sum(w.get('wedge_onsets', 0) for w, _ in P)} / {sum(w.get('wedge_tips', 0) for w, _ in P)} |")
    return "\n".join(rows) + "\n"


def abandon_table():
    """Scenes that ended at their first decision because the proposal pool was empty (no feasible candidate), per arm and fixture family, from index.json."""
    ROOT = RES / "play"; rows = ["| fixture family | arm | contexts | scenes | abandoned at the first decision (empty pool) | decisions | mean charged ticks per scene |", "|---|---|---|---|---|---|---|"]
    for fam in ("none", "i", "ii", "iii"):
        for arm in ("G0cw", "G0c"):
            n0 = ns = nd = ctxs = 0
            for c in D["primary"]:
                f = ROOT / arm / "s1" / c / "index.json"
                if D["contexts"][c]["fixture"] != fam or not f.exists():
                    continue
                I = json.loads(f.read_text()); ctxs += 1
                for sc in I["scenes"]:
                    ns += 1; n0 += int(sc["stat"]["decisions"] == 0 and sc["stat"].get("no_pool", 0) > 0); nd += sc["stat"]["decisions"]
            if ctxs:
                rows.append(f"| {FIXL[fam]} | {arm} | {ctxs} | {ns} | {n0} ({100 * n0 / max(ns, 1):.0f} %) | {nd} | {16000 * ctxs / max(ns, 1):.0f} |")
    return "\n".join(rows) + "\n"


def smoke_table():
    return """| smoke scene (seed 97, 12 decisions, 1 scene) | arm | labelled branches | wedge branches | wedge tip onsets (≥ 25°) | settled face changes from flat by a wedge branch | peak tilt of wedge branches mean / max |
|---|---|---|---|---|---|---|
| pudding box, banana, low step | Uw | 84 | 11 | 7 | 1 | 40° / 92° |
| foam brick, sugar box, straight wall | Uw | 90 | 16 | 0 | 0 | 2° / 4° |
| Wrigley box, large marker, turned wall | Uw | 93 | 0 | — | — | — |
"""


def wm_table():
    W = load("results/phase_2_15/wm_err/ood_w215c.json") or load("results/phase_2_15/wm_err/ood.json")
    if not W:
        return "_Not available yet._\n"
    T = W["table"]; models = [m for m in T]; classes = [c for c in ("tipped", "fell back", "slid", "stayed", "fixture contact", "all") if c in T[models[-1]]]
    rows = ["| class (n rollouts @30) | " + " | ".join(f"{m}: combined error @10 / @30 / @60" for m in models) + " |", "|---|" + "---|" * len(models)]
    for c in classes:
        n = T[models[-1]][c].get("30", {}).get("n", "")
        rows.append(f"| {c} ({n}) | " + " | ".join(" / ".join(f"{T[m].get(c, {}).get(str(t), {}).get('comb_mean', float('nan')):.3f}" for t in (10, 30, 60)) for m in models) + " |")
    return f"Held-out set: uniform play of the nine Phase 2.14 unseen-category contexts (seed 1; never used for training by any model), {W.get('rollouts')} rollouts; combined error = rotation / 30° + position / 3 cm (the task tolerances); 'no motion' = predicting that the object stays. c5w is the world model behind the previous best controller's family (the controller itself uses c10b, a 2.10b fine-tune of it); w215 is trained from scratch on the 2.15 play only (6,000 steps) and w215c is the same run continued for 6,000 more steps (the model of the main controller after the switch of DECISIONS 8). G0c214 (Phase 2.14's fine-tune) is in `wm_err/ood.json`.\n\n" + "\n".join(rows) + "\n"


def wm_train_table():
    """Training-time metrics of the from-scratch models next to the previous models' own (each world model on its own validation split -> not a
    matched comparison; the matched one is the held-out table below). V: held-out objects shared by both recipes."""
    out = []
    W = {"w215 (from scratch, 2.15 play, 6,000 steps)": "results/phase_2_15/wm/w215", "c10b (Phase 2.10b, previous controller's model)": "results/oplay210b/wm/c10b", "c5w (Phase 2.10, family of the best previous models)": "results/oplay210/wm/c5w"}
    rows = ["| world model | own validation split: rotation error mean / median / p90 at 1 step (deg) | at 5 steps | at 15 steps | position error mean at 1 / 5 / 15 steps (cm) |", "|---|---|---|---|---|"]
    for name, p in W.items():
        m = load(Path(p) / "metrics.json")
        if m and "all" in m:
            A = m["all"]; g = lambda k: f"{A[k]['mean']:.2f} / {A[k]['median']:.2f} / {A[k].get('p90', float('nan')):.2f}"
            rows.append(f"| {name} | {g('rot_h1')} | {g('rot_h5')} | {g('rot_h15')} | {A['pos_h1']['mean']:.2f} / {A['pos_h5']['mean']:.2f} / {A['pos_h15']['mean']:.2f} |")
    out.append("\n".join(rows))
    V = {"v215 (2.15 play)": "results/phase_2_15/value/v215", "v1 (Phase 2.10b)": "results/oplay210b/value/v1"}
    vr = ["| reachability model V | training samples | held-out samples (objects) | AUC h1 / h2 / h4 | Brier h1 / h2 / h4 | ECE h1 |", "|---|---|---|---|---|---|"]
    for name, p in V.items():
        e = load(Path(p) / "value_eval.json")
        if e and "value" in e:
            a = e["value"]["all"]; g = lambda k: " / ".join(f"{a[h][k]:.3f}" for h in ("h1", "h2", "h4") if h in a)
            vr.append(f"| {name} | {e['n_train']:,} | {e['n_heldout']:,} ({e['heldout_objects']}) | {g('auc')} | {g('brier')} | {a['h1']['ece']:.3f} |")
    out.append("\n".join(vr))
    return "Each world model is scored on its own validation split (different data), so this table shows that the from-scratch model trains to the same error range as the previous models, not which is better; the matched comparison is the held-out table below. V is scored on the same four held-out objects under both recipes.\n\n" + "\n\n".join(out) + "\n"


def bench_table():
    O = load("results/phase_2_15/bench.json")
    if not O:
        return "_Not available yet._\n"
    rows = ["| controller | valid trials | all | reorientation yaw | reorientation face | reposition | repose yaw | repose face | with fixture | without |", "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda s, k: (f"{s[k]['k']}/{s[k]['n']} ({100 * s[k]['rate']:.1f} %)" if k in s else "—")
    for c, s in O["controllers"].items():
        rows.append(f"| {CTRL.get(c, c)} | {s['valid']} | {f(s, 'all')} | {f(s, 'reorientation yaw')} | {f(s, 'reorientation face')} | {f(s, 'reposition')} | {f(s, 'repose yaw')} | {f(s, 'repose face')} | {f(s, 'nfix 1')} | {f(s, 'nfix 0')} |")
    pr = ["| contrast (same trials, valid for both) | n | Δ success (pp, cluster bootstrap by context) | discordant (A only / B only) | McNemar p | rates A / B | face strata Δ (n) | face strata with a fixture Δ (n) | repose Δ (n) | with fixture Δ (n) | without fixture Δ (n) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in O["paired"].items():
        g = lambda s: (f"{v[s]['delta_pp']:+.1f} ({v[s]['n']})" if s in v else "—")
        d = v['delta_pp']; pr.append(f"| {k} | {v['n']} | {d[0]:+.1f} pp [{d[1]:+.1f}, {d[2]:+.1f}] | {v['discordant'][0]} / {v['discordant'][1]} | {v['mcnemar_p']} | {100 * v['rates'][0]:.1f} / {100 * v['rates'][1]:.1f} | {g('face')} | {g('face_fixture')} | {g('repose')} | {g('fixture')} | {g('nofixture')} |")
    return "\n".join(rows) + "\n\n**Paired contrasts** (a trial counts when both controllers ran it validly; the previous controllers' records are the Phase 2.10b / 2.14 ones on the same manifest):\n\n" + "\n".join(pr) + "\n"


def funnel_table():
    """Proposal funnel on the face-strata trials (records' funnel field): decisions, executed proposals by family, wedge proposed vs executed, families of the executed proposals in successful trials."""
    import glob
    from collections import Counter
    M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    rows = ["| controller (face strata, valid trials so far) | trials | decisions | executed by family (top 6) | wedge proposed → executed (push / arc) | successful trials | executed families in successful trials |", "|---|---|---|---|---|---|---|"]
    for ctrl in ("ours215c", "ours215c_nowedge", "r1_wedge", "ours215c_wedgeforce", "ours215c_pom215", "ours215c_wmonly"):
        ex = Counter(); ok = Counter(); wk = Counter(); n = dec = ns = 0
        for f in glob.glob(f"results/phase_2_15/mpc/{ctrl}/official_t600/*.json"):
            r = json.loads(Path(f).read_text()); t = T.get(r["id"], {})
            if r.get("invalid_start") or t.get("stratum") != "face":
                continue
            n += 1; fu = r.get("funnel", {}); ex.update(fu.get("executed_by_source", {})); dec += fu.get("decisions", 0); wk["push"] += fu.get("wedge_push", 0); wk["arc"] += fu.get("wedge_arc", 0)
            if r["success"]:
                ns += 1; ok.update(fu.get("executed_by_source", {}))
        if n:
            rows.append(f"| {CTRL.get(ctrl, ctrl)} | {n} | {dec:,} | {', '.join(f'{k} {v}' for k, v in ex.most_common(6))} | {wk['push']:,} / {wk['arc']:,} → {ex.get('wedge_push', 0)} / {ex.get('wedge_arc', 0)} | {ns} | {', '.join(f'{k} {v}' for k, v in ok.most_common(5)) or '—'} |")
    return "\n".join(rows) + "\n" if len(rows) > 2 else "_Not available yet._\n"


def progress_line():
    M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); n = sum(len(c["trials"]) for c in M["cells"].values()); out = []
    for c in ("ours215c", "ours215c_nowedge", "r1_wedge", "ours215c_wedgeforce", "ours215c_pom215", "ours215c_wmonly"):
        d = RES / "mpc" / c / "official_t600"; k = len(list(d.glob("*.json"))) if d.exists() else 0
        if k:
            out.append(f"{c}: {k}/{n} trials recorded")
    return "; ".join(out) if out else "no benchmark trial recorded yet"


def build_md():
    S = load("results/phase_2_15/summary_play.json"); V = load("results/phase_2_15/verdict.json")
    md = f"""# Phase 2.15 results — environment-constraint tipping primitive and a from-scratch pipeline on the Phase 2.10b official benchmark

Updated {NOW}. **Status: {STATUS}.** Built by `scripts/v215/page215.py` from `results/phase_2_15/summary_play.json`, `wm_err/ood.json`, `bench.json` (commit {COMMIT}, design sha {D['sha256'][:12]}). Plan: `PLAN_215.md`; decisions: `DECISIONS_215.md`; failures: `FAILURES_215.md`; handoff: `HANDOFF_215.md`. Benchmark progress: {progress_line()}.

## Verdict
{V['text'] if V else '_Written after every result of the phase is seen (pending)._'}

## What is being tested
**The primitive.** A held tool pushes the target object's side into a nearby fixture (a step or a wall) so that the constraint, not the tool, turns the object: the fixture blocks the object's far bottom edge, the push above the centre of mass produces a moment about that edge, and the push depth sets how far the object rotates. It is expressed in the generic contact-screw parameterisation of Phase 2.2 (`play/wedge215.py`): **wedge push** (object not yet against the fixture: a horizontal push on the face looking away from the fixture, in the upper half of the object, 4–16 cm past the constraint) and **wedge arc** (object against the fixture: a rotation-following contact about the fixture edge, 30–100°, sign chosen so that the centre of mass moves over the constrained edge). It is drawn only when a fixture is within 25 cm; it is one more family in the proposal mixture (play: 40 % of the pool when a fixture is in reach; planner: 30 % of the proposals when the goal needs a support-face change). Nothing branches on object, tool or fixture names.

**H1 (play):** with the wedge family, goal-free play produces more tool-induced settled face changes, in particular from flat rest states, than the same play without it (paired, same scenes). **H2 (benchmark):** a pipeline rebuilt from scratch — wedge-biased play → world model trained from scratch → reachability model V → planner with V pre-rank, hold, graph cache and the wedge quota — raises closed-loop success on the Phase 2.10b official matrix over the best previous controller (r1_m3h, 64.9 %), in particular on the support-face strata (30.7 % and 9.2 %). User target: 80 %.

**Design** (`DESIGN_215.json`, frozen 06:43 before any run): 60 play contexts = the 15 training tools × 4 training objects each (21 objects of the Phase 2.8 split v3), fixture families none / straight wall / low step / turned wall cycled (15 contexts each), 16,000 charged simulator ticks per context, 12 decisions per scene, K = 8 labelled branches per decision. Wave 1: G0cw (Phase 2.13 local continuation rule + wedge family, seed 1). Control for H1: G0c (same rule, no wedge family, seed 1) on the 45 fixture contexts. Wave 2: Gvw (Phase 2.14 state-value transfer from the wave-1 graphs + wedge family, seed 2). World model: Phase 2.8 architecture (`train28`), 6,000 steps from scratch on the GPU, no warm start; V: Phase 2.10b recipe on the same play; graph cache: wave-1 graphs. Outcome model: Phase 2.8c `pom/p`, reused and declared. Evaluation: the 1,080-trial official matrix (20 tools × 36 objects, fixture / no fixture, five goal strata), 600 actions, same validity rules as Phase 2.10b.

## Experiment 0 — smoke test of the primitive (one scene each, before the design was frozen)
{smoke_table()}
Reading: on a low step the family does what was asked (the step blocks the bottom edge, the push above the centre of mass turns the object to standing, deeper push = more rotation); against a wall of the object's own height there is no edge to pivot over, so pressing cannot tip it — walls remain the domain of the existing brace / pivot families; the turned-wall arc stage found no candidate under the strict contact filter (loosened afterwards to −0.3 on the face-normal test).

## Experiment 1 — the wedge family in goal-free play (H1; paired G0cw − G0c on the same scenes)
{play_tables(S, ["G0c", "G0cw", "Gvw"], ["G0cw-G0c"])}
### By fixture family
{by_fixture(S)}
### Scene starts without a feasible proposal
Scene starts are identical for the two arms (same context seed → same fixture layout, object pose and tool); a scene ends at once when no proposal of the pool passes the feasibility filters (reach, collision, contact). Without the wedge family about a fifth of the fixture-context scenes end this way; with it almost none do — the family supplies feasible contacts (on the face away from the fixture) in starts where the other families find none. The charged-tick budget is the same, so the control spends it on more, shorter scenes.

{abandon_table()}

## Experiment 2 — models trained from scratch on the 2.15 play
{wm_train_table()}
### Held-out world-model error (free-running, by what really happened)
{wm_table()}

## Experiment 3 — closed-loop success on the Phase 2.10b official benchmark (H2)
{bench_table()}
### Proposal funnel on the support-face strata (why the primitive does or does not act in MPC)
The planner draws 30 % of its proposals from the wedge family when the goal needs a support-face change and a fixture is within 25 cm (120 of the 360 face-strata trials have no fixture, so the family cannot act there); whether one is executed depends on the ranking (V pre-rank, then outcome-model / world-model scoring). Proposed counts are summed over all decisions of the trial; executed counts are the proposals actually run.

{funnel_table()}

## Failures and limitations
See `FAILURES_215.md`. The wedge family needs a step-like edge: walls of the object's height block but do not tip it. The outcome model is the Phase 2.8c one (not retrained). One seed per wave; the H1 control covers the 45 fixture contexts of wave 1 only.

## Reproduction
`HANDOFF_215.md` lists one resume command per stage; every session, trial and model is rebuilt from files on disk. Records: `results/phase_2_15/play/<arm>/s<seed>/<ctx>/` (index, graph, rec, trace, dlog, ticks, states), `wm/w215`, `value/`, `mpc/<ctrl>/official_t600/<trial>.json`, `videos/`.
"""
    return md


CAP = {"gallery_wedge": "Overview: same-scene comparisons, one per fixture family, of play with and without the wedge family (G0cw left, G0c right) on identical scenes, replayed from logged simulator states with simulated contact forces; white frames separate the episodes. Selected by the rule of DECISIONS 4; curated examples, not rates — the paired counts are in the tables.",
       "pair_wedge": "Identical scene, two strategies synchronised by charged tick: G0cw (local rule + wedge family) and G0c (same rule without it). The sidebar names the proposing family of every branch (wedge_push / wedge_arc for the new family). Selected by the declared rule; an example, not a rate.",
       "mpc_pairs": "Same trials of the official benchmark, two controllers: left this phase's from-scratch pipeline (ours215c), right the best previous controller (r1_m3h). One trial per held tool (20 slots) by the rule of DECISIONS 5, applied over the complete 1,080-trial run (the early version of DECISIONS 5b is superseded). The rule alternates which controller succeeds, so the counts of wins in the video (10 ours, 10 previous) are a property of the rule, not a rate. Exact kinematic replays at 0.6×, goal ring and sidebar, synchronised per slot.", "mosaic": "Overall 3×3 rollout mosaic of this phase's controller (ours215c) on the official benchmark, slim style. Rows: reorientation / reposition / repose; columns: in-domain (training object and tool, no or in-domain fixture) / one held-out axis (object, tool or OOD fixture) / all held out. Each panel shows 6 successes that finished by tick 400 and then 2 failures (first 200 ticks), by trial id (the 2.10b mosaic rule); exact kinematic replays at 0.6×, panels synchronised per slot and holding their last frame, 0.4 s white between slots; thin arrows = simulated normal forces (tool orange, fixture green). Curated by a declared rule, never a success rate.",
       "wm_w215": "The from-scratch world model (w215) against the simulator on held-out rollouts from the nine unseen contexts of Phase 2.14: left the logged rollout, right the model's free-running prediction from the same first state under the same actions, each panel outlined with the other, rotation error per tick. 74 rule-sampled clips (clips29 pipeline; the renderer was stopped by its memory cap after 74 of 84, FAILURES_215), outcomes tip 20 / fell back 18 / slid 18 / tip with fixture contact 18; about 5 minutes."}
PLACE = {"## What is being tested": ["mosaic", "gallery_wedge"], "## Experiment 1": ["pair_wedge"], "## Experiment 2": ["wm_w215"], "## Experiment 3": ["mpc_pairs"]}


def build_artifact(md):
    files = {}; M = {p.name[:-5]: json.loads(p.read_text()) for p in VD.glob("*.mp4.json")} if VD.exists() else {}

    def vid_block(key):
        cand = sorted((k for k in M if k.startswith(key + "_") and (VD / k).exists()), key=lambda k: (len(k), k)); name = cand[0] if cand else None
        if key == "pair_wedge" and len(cand) > 1:
            return "\n".join(vid_one(k, key) for k in cand)
        if name is None:
            return f'<p class="muted">Video {key}: not rendered.</p>'
        return vid_one(name, key)

    def vid_one(name, key):
        web = VD / (name[:-4] + "_web.mp4"); src = web if web.exists() else VD / name; files[f"assets/{src.name}"] = str(src); poster = VD / (name[:-4] + ".jpg"); pj = ""
        if src.stat().st_size > 15e6:
            return f'<p class="muted">{name} ({src.stat().st_size / 1e6:.0f} MB) is in interesting_results/215 (too large for this page).</p>'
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
        elif line.startswith("- "):
            out.append(f"<p>{line[2:]}</p>")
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
    page = f"""<title>Constraint Tipping Pipeline</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#f7f8fa; --paper:#ffffff; --fg:#1b2027; --mut:#5b6673; --line:#dbe0e7; --acc:#1f6f8b; --acc-soft:#e0eef3; --warn-bg:#fff4d6; --warn-fg:#5b4300; --font-body:"Source Sans 3","Segoe UI",Roboto,system-ui,sans-serif; --font-mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#6fb7d2; --acc-soft:#17313a; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }} }}
:root[data-theme="dark"] {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#6fb7d2; --acc-soft:#17313a; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }}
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
<h1>Pushing objects into steps and walls so that the constraint turns them: a tipping primitive and a from-scratch play → world model → MPC pipeline</h1>
<p class="lede">Can a held everyday object re-orient a target by pushing its side into a fixture — step or wall — so that the environment, not the tool, supplies the tipping moment, with the push depth setting the angle? And does a pipeline rebuilt from scratch around that primitive (goal-free play, world model, reachability model, graph cache) raise closed-loop success on the 1,080-trial Phase 2.10b benchmark over the best previous controller? A 12-hour simulation study (ManiSkill 3, xArm7) with a pre-frozen design and every number traced to raw records.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · design sha {D['sha256'][:12]} · Phase 2.15 (branch nov_5_contact_graph_2_13)</footer>
</div>"""
    return page, files


def main():
    md = build_md(); OUT_MD.write_text(md); page, files = build_artifact(md); ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); print("wrote", OUT_MD, ART / "page.html", len(files), "artifact files")


if __name__ == "__main__":
    main()
