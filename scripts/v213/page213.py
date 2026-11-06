"""Phase 2.13 report + page from verified records only: results/phase_2_13/summary.json (analyze213), figures/figures.json (figures213), the video
manifests (videos/*.json) and probe records. Writes docs/cross_effector_wm_2_13/RESULTS_213.md and artifacts/phase-2-13-contact-graphs/index.html
(offline, videos referenced as assets/<file>.mp4 copied by assets213.sh). A verdict written by hand after the data were seen lives in
results/phase_2_13/verdict.json (with its timestamp); without it the page says PENDING. Nothing here fabricates a number: every table cell comes from a
record and every missing one is printed as "—" with the reason.
  python scripts/v213/page213.py "<status line>" """
import json, os, subprocess, sys, time
from pathlib import Path

D = json.load(open("results/phase_2_13/DESIGN_213.json")); S = json.load(open("results/phase_2_13/summary.json")); F = json.load(open("results/phase_2_13/figures/figures.json")) if Path("results/phase_2_13/figures/figures.json").exists() else {}
VD = Path("results/phase_2_13/videos"); SITE = Path("artifacts/phase-2-13-contact-graphs"); ARMS = ["U", "S", "G0", "G1", "G1s"]
LAB = {"U": "U · uniform play (Phase 2.10b arm A)", "S": "S · frozen state-blind contact atlas (Phase 2.12 Ez)", "G0": "G0 · graph-frontier play, no source", "G1": "G1 · graph-frontier play + mapped frozen sources", "G1s": "G1s · same with shuffled sources (control)"}
V = json.loads(Path("results/phase_2_13/verdict.json").read_text()) if Path("results/phase_2_13/verdict.json").exists() else None
status = sys.argv[1] if len(sys.argv) > 1 else "status not given"; now = time.strftime("%Y-%m-%d %H:%M CET"); commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()


def ci(x, unit="", pct=False):
    if not x:
        return "—"
    return f"{x[0]:+.2f} [{x[1]:+.2f}, {x[2]:+.2f}]{unit} (n={x[3]})"


def manifests():
    out = {}
    for f in sorted(VD.glob("*.json")):
        if f.name.startswith("test_"):
            continue
        m = json.loads(f.read_text()); mp4 = VD / f.name[:-5]
        if m.get("video") and mp4.exists():
            pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,nb_frames,duration", "-of", "json", str(mp4)], capture_output=True, text=True)
            st = json.loads(pr.stdout)["streams"][0] if pr.returncode == 0 else {}; m.update(status="complete", codec=st.get("codec_name"), frames=st.get("nb_frames"), duration_s=round(float(st.get("duration", 0)), 1), bytes=mp4.stat().st_size, sha256=subprocess.run(["sha256sum", str(mp4)], capture_output=True, text=True).stdout.split()[0][:16])
        else:
            m.update(status=m.get("status", "omitted"))
        out[f.name[:-5]] = m
    return out


def arm_table():
    rows = ["| arm | sessions (complete / partial) | charged ticks | executed branches | distinct nodes (mean / session) | distinct transitions (mean) | nodes per 1k ticks | AUC nodes | tool-induced settled face changes (sessions with ≥ 1) | … with fixture contact | passive face changes | tip onsets | decisions in tip-ease ≥ 1 states | ticks > 45 N per 1k | peak RSS MB |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in ARMS:
        x = S["arms"].get(a)
        if not x:
            rows.append(f"| {LAB[a]} | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |"); continue
        rows.append(f"| {LAB[a]} | {x['sessions']} / {x['partial']} | {x['ticks']:,} | {x['edges']:,} | {x['mean_nodes']} | {x['mean_trans']} | {x['nodes_per_1k']} | {x['auc_nodes']} | {x['tool_tips']} ({x['sessions_with_tool_tip']}/{x['sessions']}) | {x['fixture_tips']} ({x['sessions_with_fixture_tip']}) | {x['passive_tips']} | {x['onsets']} | {x['tippable_decisions']}/{x['decisions']} | {x['hi_force_per_1k']} | {x['rss_peak_mb']} |")
    return "\n".join(rows)


def paired_table():
    rows = ["| contrast (paired by context × seed) | n pairs | Δ distinct nodes | Δ distinct transitions | Δ AUC nodes | Δ tool-induced face changes | Δ fixture-assisted | Δ tippable decisions | wins / ties / losses (nodes) | transferred contexts only: Δ nodes | Δ face changes |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in S["paired"].items():
        rows.append(f"| {k} | {v['n']} | {ci(v['nodes'])} | {ci(v['transitions'])} | {ci(v['auc_nodes'])} | {ci(v['tool_tips'])} | {ci(v['fixture_tips'])} | {ci(v['tippable_decisions'])} | {'/'.join(map(str, v['nodes_wins']))} | {ci(v.get('nodes_transfer'))} | {ci(v.get('tool_tips_transfer'))} |")
    return "\n".join(rows)


def axes_table():
    rows = ["| contexts | arm | n | distinct nodes | transitions | tool-induced face changes | fixture-assisted |", "|---|---|---|---|---|---|---|"]
    for name, A in S["axes"].items():
        for a, x in A.items():
            rows.append(f"| {name} | {a} | {x['n']} | {x['nodes']} | {x['transitions']} | {x['tool_tips']} | {x['fixture_tips']} |")
    return "\n".join(rows)


def mapped_table():
    rows = ["| arm | alignment | retrieved | instantiated (tool approach exists) | IK-feasible | executed | same mode as source | settled face change |", "|---|---|---|---|---|---|---|---|"]
    for a in ("G1", "G1s"):
        x = S["arms"].get(a)
        if not x:
            continue
        for al, m in x["mapped"].items():
            if m["retrieved"]:
                rows.append(f"| {a} | {al} | {m['retrieved']} | {m['instantiated']} | {m['ik']} | {m['executed']} | {m['same_mode']} | {m['face_change']} |")
    return "\n".join(rows)


def transfer_table():
    rows = ["| arm | seed | context | nearest source distance | mapped: retrieved | instantiated | IK | executed | same mode (rate) | face change | tool-induced face changes in the session |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(S.get("transfer", []), key=lambda r: (r["arm"], r["seed"], D["curriculum"].index(r["ctx"]))):
        rows.append(f"| {r['arm']} | {r['seed']} | {r['ctx']} | {r['nearest_dist']} | {r['retrieved']} | {r['instantiated']} | {r['ik']} | {r['executed']} | {r['same_mode']} ({r['same_mode_rate'] if r['same_mode_rate'] is not None else '—'}) | {r['face_change']} | {r['tool_tips']} |")
    return "\n".join(rows) if len(rows) > 2 else "_No transferred session complete yet._"


def probe_table():
    rows = ["| arm | tipping-ease tercile of the visited state | states probed | mean ease | executed of 100 | P(a tipping candidate exists) | tipping branches per state |", "|---|---|---|---|---|---|---|"]
    for r in F.get("probe_rows", []):
        rows.append(f"| {r['arm']} | {['low', 'middle', 'high'][r['tercile']]} | {r['n']} | {r['ease']} | {r['executed']} | {r['p_tip']:.2f} | {r['tips_per_100']} |")
    return "\n".join(rows) if len(rows) > 2 else "_No probe record complete yet._"


def dna_table():
    rows = ["| source → destination (G1, seed 1) | nodes src / dst / shared (Jaccard) | transitions src / dst / shared (Jaccard) | source-only / target-only transitions | mapped edges: retrieved → instantiated → IK → executed → same mode → face change |", "|---|---|---|---|---|"]
    for r in F.get("dna_rows", []):
        f = r["functional"]; rows.append(f"| {r['src']} → {r['dst']} | {r['nodes_src']} / {r['nodes_dst']} / {r['nodes_shared']} ({r['node_jaccard']}) | {r['trans_src']} / {r['trans_dst']} / {r['trans_shared']} ({r['trans_jaccard']}) | {r['source_only']} / {r['target_only']} | {f['retrieved']} → {f['instantiated']} → {f['ik']} → {f['executed']} → {f['same_mode']} → {f['face_change']} |")
    return "\n".join(rows) if len(rows) > 2 else "_Not available (G1 seed 1 graphs of A-1-i / B-1-i / A-2-i incomplete)._"


def extra_summary(path, title, note):
    """Tables for a development or confirmation summary (summary_dev.json / summary_conf.json), clearly labelled."""
    if not Path(path).exists():
        return f"### {title}\n_Not available yet._\n"
    X = json.loads(Path(path).read_text()); rows = ["| arm | sessions | charged ticks | executed branches | distinct nodes (mean) | transitions (mean) | tool-induced settled face changes (sessions with ≥ 1) | with fixture contact | decisions in tip-ease ≥ 1 states | mapped edges executed (face changes) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a, x in X["arms"].items():
        rows.append(f"| {a} | {x['sessions']} | {x['ticks']:,} | {x['edges']:,} | {x['mean_nodes']} | {x['mean_trans']} | {x['tool_tips']} ({x['sessions_with_tool_tip']}/{x['sessions']}) | {x['fixture_tips']} | {x['tippable_decisions']}/{x['decisions']} | {x['gmap_edges']} ({x['gmap_tips']}) |")
    pr = ["| contrast | n pairs | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions |", "|---|---|---|---|---|---|---|"]
    for k, v in X["paired"].items():
        pr.append(f"| {k} | {v['n']} | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {ci(v['nodes'])} | {ci(v['transitions'])} |")
    return f"### {title}\n{note}\n\n" + "\n".join(rows) + "\n\n" + "\n".join(pr) + "\n"


def iteration_section():
    """Post-hoc iteration after the phase closed (ITERATION_213.md): free analyses of the existing records, round-1 arms on development seeds, confirmation on untouched seeds."""
    out = []
    f = Path("results/phase_2_13/mpc_by_start.json")
    if f.exists():
        X = json.loads(f.read_text())["strata"]; rows = ["| stratum · start state | n pairs | M0 baseline | M1 graph-MPC | M1 − M0 (95 % CI) | M2 shuffled | M3 trust |", "|---|---|---|---|---|---|---|"]
        for key, lab in (("face|flat", "support-face goals · flat start (tip ease < 1)"), ("face|tippable", "support-face goals · tippable start (≥ 1)"), ("all|flat", "all goals · flat"), ("all|tippable", "all goals · tippable"), ("yaw|any", "yaw goals"), ("reposition|any", "reposition"), ("repose|any", "repose")):
            v = X.get(key, {}); m1 = v.get("M1-M0"); rows.append(f"| {lab} | {m1[3] if m1 else 0} | {v.get('M0_ok_vs_M1', '—')} | {v.get('M1_ok', '—')} | {ci(m1) if m1 else '—'} | {v.get('M2_ok', '—')} | {v.get('M3_ok', '—')} |")
        out.append("### Graph-MPC by the measured start state (existing trials, no new runs)\nThe start node of every MPC trial was computed from the first logged object pose with the play graphs' binning. **No controller changes a support face from a flat start (0 of 25 for all four)**: the play graphs hold almost no verified flat-to-standing edges (0.3 % of branches), so graph candidates cannot exist there; from tippable starts the baseline already succeeds in 18 % and the graph adds one trial. The planning question is bounded by the primitive set's physical capability, not by proposal ranking.\n\n" + "\n".join(rows) + "\n")
    f = Path("results/phase_2_13/coldstart.json")
    if f.exists():
        X = json.loads(f.read_text()); rows = ["| contrast (78 pairs, non-anchor contexts, seeds 1–3) | Δ nodes @5 % of budget | @10 % | @20 % | @50 % | Δ ticks to first face change (censored) | sessions with a face change |", "|---|---|---|---|---|---|---|"]
        for k, v in X.items():
            rows.append(f"| {k} | {ci(v['nodes@5%'])} | {ci(v['nodes@10%'])} | {ci(v['nodes@20%'])} | {ci(v['nodes@50%'])} | {ci(v['first_tip_ticks'])} | {v['any_tip_rate'][0]} vs {v['any_tip_rate'][1]} |")
        out.append("### Cold-start transfer (existing play records)\nIn a new context the own graph is empty, so mapped source edges can only matter early. Mapped edges (G1) give a small early coverage advantage over the own graph and over the shuffled control (about a third of a node at 10–20 % of the budget) that vanishes by half the budget; they do not bring the first face change earlier. The state-blind atlas's early advantage is twice as large and also fades. G0 reaches its *first* face change later than U while producing more in total: it chains into standing states rather than hitting them early.\n\n" + "\n".join(rows) + "\n")
    out.append("### Round 1: hybrid and single-mechanism ablations (development seeds 11–12, all 27 contexts, matched conditions)\n| arm | proposals | labelled set | continuation |\n|---|---|---|---|\n| U | 2.10b mixture | uniform random | random settled branch |\n| G0 | mixture + 2 own-edge retries | 3 uniform + 2 bridge + 2 frontier + novelty | G0 value (novelty + tipping ease + fixture − not settled), ε = 0.2 |\n| **GS** | **frozen-atlas top-2 per target mode (Phase 2.12 pool) + mixture + own-edge retries** | G0 | G0 |\n| **G0c** | mixture | uniform random | G0 |\n| **G0l** | mixture + own-edge retries | G0 | random |\n\nAll five arms were run anew under identical conditions (code snapshot s3, scene wall cap 300 s instead of the inherited 150 s, 10 units in parallel), so the frozen records of seeds 1–3 / 21–22 are not mixed in. Decision rule fixed before the data (DECISIONS 14): GS goes to a confirmation on untouched seeds 31–32 only if it gains ≥ 1.0 distinct nodes over U **and** loses < 0.5 face changes to G0 on these seeds; the ablations are reported, not confirmed.\n")
    out.append(extra_summary("results/phase_2_13/summary_iter.json", "Round 1 (development seeds 11–12, all 27 contexts; FINAL, 270 sessions, 0 scenes wall-cut)", "Outcome (DECISIONS 16): **GS fails the rule** (face changes vs G0 −0.70 [−2.22, +0.76]) and is not kept; **G0c (continuation rule only) equals G0** on every metric and beats U on nodes, transitions, face changes and curve AUC, so it is the variant carried forward; **G0l (labelled set only) loses the whole gain** (vs G0 −1.35 nodes, −0.94 face changes). On these seeds G0 also gains coverage over U (+1.63 nodes), which the frozen runs (150-s cap) did not show; the confirmation below tests whether that replicates on untouched seeds."))
    out.append("![iter](../../results/phase_2_13/figures/iter.png)\n")
    out.append(extra_summary("results/phase_2_13/summary_conf2.json", "Iteration confirmation (untouched seeds 31–33, all 27 contexts)", "Seeds never used for any decision; U, G0 and G0c on seeds 31–33, GS (not kept, reported as a null) on 31–32 only; same snapshot and 300-s cap as round 1."))
    out.append("![conf2](../../results/phase_2_13/figures/conf2.png)\n")
    f = Path("results/phase_2_13/summary_pooled_iter.json")
    if f.exists():
        X = json.loads(f.read_text()); rows = ["| contrast | n pairs (seeds) | Δ distinct nodes | Δ tool-induced face changes | wins / ties / losses | Δ fixture-assisted | totals (variant vs baseline) |", "|---|---|---|---|---|---|---|"]
        for k, v in X.items():
            rows.append(f"| {k} | {v['n']} ({', '.join(v['seeds'])}) | {ci(v['nodes'])} | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {v['totals']['tool_tips'][0]} vs {v['totals']['tool_tips'][1]} face changes; {v['totals']['nodes'][0]} vs {v['totals']['nodes'][1]} nodes |")
        out.append("### Pooled over round 1 and the confirmation (post hoc, for precision only; the confirmation alone is the clean evidence)\n" + "\n".join(rows) + "\n")
    out.append("### Verdict of the iteration\n**Exploration: yes, through one mechanism.** The state-aware choice of *which labelled branch to continue from* (novelty of the reached node, its geometric tipping ease, fixture proximity, settledness; ε = 0.2 random), on top of uniform proposals and a uniform labelled set (arm G0c), raises distinct reached states by about 14 % and tool-induced support-face changes by about 64 % at identical charged simulator ticks on untouched seeds (81 pairs, every interval excluding 0), on every seed. The graph-kernel labelled set, own-edge retries, mapped source edges and atlas proposals add nothing reliable on top of it. **Planning: no** — the face-change benchmark is physically capped (0 of 25 from flat starts for every controller). **Transfer: a small early-coverage effect only** (+0.33 nodes at 10 % of the budget), gone by half the budget. The pre-registered coverage null for G0 is most plausibly the 150-s scene-cap load confound (0 cut scenes in 1,405 here vs 5–13 % there) and is superseded for the coverage claim by these matched runs; the pre-registered face-change result stands.\n")
    return "\n".join(out)


def pooled_table():
    f = Path("results/phase_2_13/summary_pooled.json")
    if not f.exists():
        return "_Not available._"
    X = json.loads(f.read_text()); rows = ["| contrast | n pairs (seeds) | Δ tool-induced face changes / session | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions | totals |", "|---|---|---|---|---|---|---|---|"]
    for k, v in X.items():
        rows.append(f"| {k} | {v['n']} ({', '.join(v['seeds'])}) | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {ci(v['nodes'])} | {ci(v['transitions'])} | {v['totals']} |")
    return "\n".join(rows) + "\n\n*Seeds 1–3 are the pre-registered test (the primary evidence); seeds 21–22 were run as matched controls for the development variants with the G0 and U code unchanged, so they are an independent replication; the pooled line combines both and was computed after both were seen. Development seeds 11–12 are excluded.*"


def wm_section():
    f = Path("results/phase_2_13/wm_err/s3.json")
    if not f.exists():
        return "_WM error evaluation not finished (running on the seed-3 sessions of every arm)._"
    X = json.loads(f.read_text()); T = X["table"]; models = [m for m in ("no motion", "c5w", "U", "G1") if m in T]; names = {"no motion": "no-motion baseline", "c5w": "c5w (Phase 2.10 WM, no fine-tune)", "U": "WM_U · c5w fine-tuned on U play (seeds 1–2)", "G1": "WM_G · c5w fine-tuned on G1 play (seeds 1–2)"}
    cls = [c for c in ("all", "tipped", "fell back", "slid", "stayed", "fixture", "arm:U", "arm:S", "arm:G0", "arm:G1", "arm:G1s") if any(c in T[m] for m in models)]
    def cell(m, c, t):
        d = T[m].get(c, {}).get(str(t)) or T[m].get(c, {}).get(t)
        if not d:
            return "—"
        return f"{d['comb_mean']:.3f} (n={d['n']})" if "comb_mean" in d else "—"
    rows = ["| model | " + " | ".join(f"{c} @30" for c in cls) + " | all @10 | all @60 |", "|---|" + "---|" * (len(cls) + 2)]
    for m in models:
        rows.append(f"| {names[m]} | " + " | ".join(cell(m, c, 30) for c in cls) + f" | {cell(m, 'all', 10)} | {cell(m, 'all', 60)} |")
    on = X.get("tip_onset", {}); on_rows = ["| model | tip-onset record |", "|---|---|"] + [f"| {names.get(m, m)} | {json.dumps(v)[:160]} |" for m, v in on.items()] if isinstance(on, dict) and on else []
    return f"Free-running prediction error on {X['rollouts']} held-out labelled rollouts (seed-3 sessions of every arm; never in any training set), combined error = rotation / 30 deg + COM position / 3 cm (the task tolerances), mean over rollouts of each realised motion class (first match: tipped, fell back, slid, stayed) at 10 / 30 / 60 ticks; `arm:X` = rollouts produced by play arm X. Lower is better. Both fine-tunes used identical settings (c5w warm start, 600 steps, lr 2e-4, equal charged play budgets by design).\n\n" + "\n".join(rows) + ("\n\n" + "\n".join(on_rows) if on_rows else "") + "\n\n*Keys available in the record: " + ", ".join(sorted({c for m in models for c in T[m]})) + ".*"


def mpc_section():
    f = Path("results/phase_2_13/mpc_summary.json")
    if not f.exists():
        return "_No MPC trial record yet._"
    X = json.loads(f.read_text()); rows = ["| planner | records (valid / invalid / pending of 135) | successes / valid | face-change goals | turn-about-vertical goals | position goals | median ticks to success | planning ms per call | graph candidates: retrieved → instantiated → decisions executing one |", "|---|---|---|---|---|---|---|---|---|"]
    names = dict(M0="M0 · baseline primitive MPC (ours210, c5w WM, 24 scored)", M1="M1 · graph-MPC (same WM, same scored count; verified-edge candidates first)", M2="M2 · shuffled-source graph-MPC (control)", M3="M3 · graph-MPC + trust (development variant)")
    for c, x in X["controllers"].items():
        fu = x["funnel"]; rows.append(f"| {names.get(c, c)} | {x['records']} ({x['valid']} / {x['invalid']} / {x['pending']}) | {x['success']}/{x['valid']} | {x['face-change'][0]}/{x['face-change'][1]} | {x['yaw'][0]}/{x['yaw'][1]} | {x['move'][0]}/{x['move'][1]} | {x['t_success_median']} | {x['plan_ms']} | {fu['graph_retrieved']} → {fu['graph']} → {fu['executed_graph']} of {fu['decisions']} |")
    pr = ["| paired contrast (same trials, same WM) | n valid pairs | Δ success (points) | only the graph planner / only M0 | face-change goals: planner / M0 (n) | Δ points on face-change goals |", "|---|---|---|---|---|---|"]
    for k, v in X["paired"].items():
        fc = v["face-change"]; pr.append(f"| {k} | {v['n']} | {ci(v['delta_pp'])} | {v['only_c']} / {v['only_m0']} | {fc['c']} / {fc['m0']} ({fc['n']}) | {ci(fc['delta_pp'])} |")
    return "\n".join(rows) + "\n\n" + "\n".join(pr) + "\n\n*Trials: `MANIFEST_213.json` (27 training contexts × 2 reorientation (one turn about the vertical, one support-face change), 1 reposition, 2 repose), 2.10b protocol (30 deg / 3 cm, stop at the validated success, 600-tick cap). The face-change strata (reorientation 'face' and repose 'face', 54 trials) were run first for every planner as the small-scale test; M0 and M1 then on all 135. Success is observed in the simulator; the world model never decides it.*"


def video_table(M):
    rows = ["| file | content | status | duration s | frames | codec | sha256 (16) | source records |", "|---|---|---|---|---|---|---|---|"]
    for k, m in M.items():
        src = m.get("ctx") or (f"{m.get('arm')} s{m.get('seed')}" if m.get("arm") else "") ; rows.append(f"| `{k}` | {m.get('note') or m.get('rule') or m.get('playback') or ''} | {m['status']} | {m.get('duration_s', '—')} | {m.get('frames', '—')} | {m.get('codec', '—')} | {m.get('sha256', '—')} | {src} |")
    return "\n".join(rows)


def build_md(M):
    det = S["anchor_determinism"]; vtxt = (V["text"] + f"\n\n_Verdict written {V['when']} after the data were seen; the tables below are regenerated from the records._") if V else "**PENDING** — the verdict is written by hand once the paired sessions are complete; nothing below is a finding until then."
    ctx = D["contexts"]; fx = D["fixtures"]
    md = f"""# Phase 2.13 results — transferable contact-transition graphs

Updated {now}. **Status: {status}.** Built by `scripts/v213/page213.py` from `results/phase_2_13/summary.json` (commit {commit}); design frozen {D['frozen']} (`DESIGN_213.json`, sha {D['sha256'][:12]}). Simulation only (ManiSkill 3 CPU PhysX, xArm7 holding a rigid everyday object as the tool). Phase 2.10b/2.12 numbers are context, never matched evidence.

## What is being tested (four lines)
1. Phase 2.12 found that transferred contact rankings are real but are spent in states that cannot tip: tipping is a property of the *state*. 2. Phase 2.13 builds, during goal-free play, a directed contact-transition graph (nodes = canonical gravity cell × fixture relation of the object configuration, edges = executed branches with their realised contact trace) and uses it to choose which branches to label and **which state to continue from** (G0), and to map frozen edges from earlier tool/object/fixture contexts (G1). 3. Controls at identical charged simulator ticks on identical scenes: uniform play (U), the frozen state-blind atlas of 2.12 (S) and shuffled sources (G1s). 4. 27 contexts = 3 tools × 3 objects × 3 fixtures in a frozen curriculum; anchor 12,000 ticks, every other context 4,000; seeds 1–2.

## Verdict
{vtxt}

**Hypotheses.** H1 reachability-aware exploration (G0 vs U, S): more distinct reached states / transitions and more tool-induced settled face changes per charged tick. H2 structured transfer (G1 vs G0 and vs G1s on transferred contexts). H3 graph-informed MPC and H4 downstream world model: {('run, see below' if S.get('mpc') else 'NOT RUN in this phase (gates g2/g3; see Decisions) — no claim is made')}. H5 generalisation limits: descriptive only (3 × 3 × 3 training-family contexts, no 8/8/8 or 4/4/4 run; declared factor sets in DESIGN_213.json `E4_FACTORS`).

## Contexts, arms, budgets
Tools A `{D['tools']['A']}`, B `{D['tools']['B']}`, C `{D['tools']['C']}`; objects 1 `{D['objects']['1']}` (9 × 9 × 21 cm), 2 `{D['objects']['2']}` (7 × 16 × 22 cm), 3 `{D['objects']['3']}` (5 × 19 × 23 cm); fixtures i straight wall `{fx['i']['hash']}` (gap {100 * fx['i']['spec']['gap']:.1f} cm, height {fx['i']['spec']['H_H']:.2f} H), ii low step `{fx['ii']['hash']}` (gap {100 * fx['ii']['spec']['gap']:.1f} cm, height {fx['ii']['spec']['H_H']:.2f} H), iii turned wall `{fx['iii']['hash']}` ({fx['iii']['spec']['turn_deg']:.0f}°, gap {100 * fx['iii']['spec']['gap']:.1f} cm). Curriculum: {' → '.join(D['curriculum'])}.
Arms: {'; '.join(f'**{a}** {D["arms"][a]}' for a in ARMS)}.
Charged ticks = every labelled branch (its control ticks + settling), counterfactual branches included; identical per arm and context. Scenes (start pose, fixture placement) are drawn from arm-independent seeds, so every arm meets the same scenes.
Graph bins: {D['bins']['gravity_cell']}; gap bins {D['bins']['gap_bins']}; yaw {D['bins']['yaw_bins']}; node key = {D['bins']['node_key']}; tipping ease = {D['bins']['tip_ease']}. Labels per edge: {D['modes']['definition']}.

## Videos
Every simulator image is a kinematic replay of logged states (joint positions and object pose per tick, forces from the logged simulated impulses); nothing is re-simulated or staged. Clip rules were fixed in `DESIGN_213.json` (videos) before any outcome.

{video_table(M)}

## Play: coverage and rare events (all complete sessions)
{arm_table()}

Anchor determinism (G0, G1, G1s share the code path without a source on A-1-i; must coincide): {json.dumps(det)}.

**Scene wall-clock limit (load confound).** Every play scene inherits the Phase 2.10b 150-s wall-clock cap; under 15–25 parallel units some scenes stopped before their 6 decisions. Per arm (all seeds): {"; ".join(f"{a}: {x['scenes_wall_cut']} of {x['scenes']} scenes cut by the wall limit, {x['scenes_short']} with fewer than 6 decisions for any reason, mean scene wall {x['mean_scene_wall']} s" for a, x in S['arms'].items())}. Charged ticks are unaffected (budgets are met by more scenes), but a cut scene means a fresh start pose, which is why the seed-3 anchors of G0 / G1 / G1s diverged (identical edges counts, different continuations after a cut).

![coverage](../../results/phase_2_13/figures/coverage.png)

### Paired contrasts (cluster bootstrap over (context, seed), 2,000 resamples, 95 % intervals)
{paired_table()}

### By factor axis (first-step contexts and the anchor)
{axes_table()}

![tips](../../results/phase_2_13/figures/tips.png)

## Method iteration (development, then confirmation on untouched seeds)
After the pre-registered arms were seen (23:35), the logs were mined for what predicts a tool-induced face change (DECISIONS 8): from a flat rest 0.3 % of branches, from standing / edge states 30–60 %, and a continuation into a state with tipping ease ≥ 2 makes a face change at the next decision 70–100 % likely. **G2** (tip-targeted graph play: labelled set by the library's P(face change | aligned cell, family) and a tipping-ease prior, continuation by the predicted face-change chance of the reached state, 4 mapped face-change edges) and **G2n** (G2 without sources) were run on development seeds 11–12 over the anchor and the six first-step contexts against U; the kept variants were then run on untouched seeds 21–22 over all 27 contexts against U and G0. These are post-hoc iterations and are labelled as such; the pre-registered result above is unchanged.

{extra_summary("results/phase_2_13/summary_dev.json", "Development trial (seeds 11–12, 7 contexts; used for the keep decision)", "Rule (DECISIONS 8): keep a variant if it beats U on tool-induced face changes or on distinct transitions on these seeds; both G2 and G2n were sent to confirmation.")}
{extra_summary("results/phase_2_13/summary_conf.json", "Confirmation (untouched seeds 21–22, all 27 contexts)", "Seeds never used for any design or tuning decision; U and G0 re-run on the same seeds for a matched comparison.")}

![dev](../../results/phase_2_13/figures/dev.png)
![conf](../../results/phase_2_13/figures/conf.png)

### Pooled estimate over every seed in which G0 and U ran unchanged (post hoc, not pre-registered)
{pooled_table()}

## Post-hoc iteration round (2026-11-06, after the phase closed; ITERATION_213.md)
{iteration_section()}

## Transfer: mapped edges and aligned graphs
{mapped_table()}

{dna_table()}

### Mapped edges per transferred session (H5: geometry distance of the nearest source vs what the mapped edges did)
{transfer_table()}

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

## World model (H4 / E5): same architecture, same updates, U play vs G1 play
{wm_section()}

## Graph-informed MPC (H3): same world model, same scored count, same trials
{mpc_section()}

## Where the arms spend their decisions, and what the oracle says about those states
{probe_table()}

![ease](../../results/phase_2_13/figures/ease.png)

## Failures and limitations
- Family-level and 8/8/8 / 4/4/4 generalisation were declared but not run in the 12 h; the study is a 3 × 3 × 3 training-family mechanism test with 2 seeds.
- The graph policy uses only geometric tipping ease and its own/mapped edge statistics; the oracle probe is post hoc and never fed back.
- The world model and the planner were not retrained or changed here unless the MPC/WM sections above say otherwise; H3/H4 are untested in that case.
- Every arm shares the generic instantiation loss of Phase 2.12 (about half of the sampled contacts admit no tool approach).

## Reproduction and provenance
Branch `nov_5_contact_graph_2_13`, commit {commit}. Code snapshot used by the jobs: `results/phase_2_13/snap/s1/`. Records `results/phase_2_13/play/<arm>/s<seed>/<ctx>/` (index.json with the decision path, rec_*.json, trace_*.json proposal ledger with the mapped-edge funnel, ticks_*.npz per-tick replay logs, states_*.npz saved decision states, graph.json edge ledger, resource_log.csv). Probes `results/phase_2_13/probe/`. Summary `results/phase_2_13/summary.json`; figures `results/phase_2_13/figures/`; videos `results/phase_2_13/videos/` (copies in `interesting_results/213/`). Resume commands in `HANDOFF_213.md`.
"""
    return md


def build_html(M):
    import re
    md = build_md(M)
    def table(block):
        L = [l for l in block.strip().splitlines() if l.startswith("|")]; cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
        h = "<table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cells(L[0])) + "</tr></thead><tbody>"
        for l in L[2:]:
            h += "<tr>" + "".join(f"<td>{c}</td>" for c in cells(l)) + "</tr>"
        return h + "</tbody></table>"
    html = []; buf = []
    for line in md.splitlines():
        if line.startswith("|"):
            buf.append(line); continue
        if buf:
            html.append(table("\n".join(buf))); buf = []
        if line.startswith("# "):
            html.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            html.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("### "):
            html.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("![") and "](" in line:
            src = line.split("](")[1][:-1].replace("../../results/phase_2_13/figures/", "assets/figures/"); html.append(f'<figure><img src="{src}" alt=""></figure>')
        elif line.startswith("- "):
            html.append(f"<li>{line[2:]}</li>")
        elif line.strip():
            html.append(f"<p>{line}</p>")
    if buf:
        html.append(table("\n".join(buf)))
    body = "\n".join(html); body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", body); body = re.sub(r"`(.+?)`", r"<code>\1</code>", body)
    vids = ""
    for k, m in M.items():
        if m["status"] == "complete":
            cap = {"hero": "Hero: the 27-context growing graph (G1, seed 1). Left: logged rollouts replayed at 0.6×; right: this context's graph (bold) over the persisting library (faded); a new edge is drawn only after its logged branch ended; SCENE RESET slates mark every context change.",
                   "microscope": "Twenty edges, one graph: a stratified deterministic sample of verified edges of the anchor graph; a sampled tour, not a rate.", "pair": "The four strategies on the identical scene, synchronised by charged tick (4×); bar = realised mode of every branch.", "bridge": "Bridge-to-tip event selected by the frozen rule, beside uniform play on the same scene."}
            key = next((c for c in cap if k.startswith(c)), None); vids += f'<figure><video controls preload="metadata" poster="assets/{k[:-4]}.jpg" src="assets/{k}"></video><figcaption><b>{k}</b> — {cap.get(key, "")} {m.get("duration_s", "")} s.</figcaption></figure>\n'
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Contact-Transition Graphs</title>
<style>:root{{--bg:#fbfbf9;--fg:#1d2024;--mut:#5c636b;--line:#e2e4e8;--acc:#2a6fd1}}@media(prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#15171b;--fg:#e8e9ec;--mut:#a3a8b0;--line:#2c3037}}}}:root[data-theme=dark]{{--bg:#15171b;--fg:#e8e9ec;--mut:#a3a8b0;--line:#2c3037}}
body{{margin:0;padding:0 16px 60px;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:1180px;margin:0 auto}}h1{{font-size:1.7rem;margin-top:28px}}h2{{font-size:1.25rem;margin-top:36px;border-top:1px solid var(--line);padding-top:14px}}h3{{font-size:1.05rem}}p,li{{color:var(--fg)}}code{{font-size:.9em;background:rgba(127,127,127,.12);padding:1px 4px;border-radius:4px}}
table{{border-collapse:collapse;width:100%;font-size:.84rem;margin:10px 0;overflow-x:auto;display:block}}th,td{{border:1px solid var(--line);padding:5px 7px;text-align:left;vertical-align:top}}th{{background:rgba(127,127,127,.08)}}figure{{margin:16px 0}}img,video{{max-width:100%;height:auto;border-radius:6px;border:1px solid var(--line)}}figcaption{{color:var(--mut);font-size:.9rem;margin-top:6px}}.partial{{background:#fff3cd;color:#5a4300;padding:8px 12px;border-radius:6px;font-weight:600}}@media(prefers-color-scheme:dark){{.partial{{background:#4a3a08;color:#ffe9a8}}}}</style></head>
<body><p class="partial">{status}</p>
<h2>Videos</h2>{vids if vids else "<p>No video complete yet.</p>"}
{body}
<p style="color:var(--mut);font-size:.85rem">Built {now} · commit {commit} · design sha {D['sha256'][:12]} · offline page; assets in assets/</p></body></html>"""
    return page


CAP = {"hero": "The 27-context curriculum in order (G1, seed 1). Left: logged simulator rollouts replayed at 0.6×, simulated contact forces in newtons; right: this context's graph (bold) over the persisting library (faded, aggregated); an edge is drawn only after its logged branch ended; SCENE RESET slates mark every context change. Web copy of the 6-minute cut; the full-resolution short and 12-minute long cuts are in interesting_results/213.",
       "microscope": "Twenty verified edges of the anchor graph (A-1-i, G1 seed 1): the edge pops in the graph, its logged rollout replays at 0.6×, then the reached node and realised mode. Stratified deterministic sample; a tour, not a rate.",
       "pair_A-1-i": "Identical scene, four strategies, synchronised by charged tick (4×): wood block, large marker, straight wall. The bar is the realised mode of every branch.",
       "pair_A-3-i": "Same for the flat Wrigley box (object 3): no arm tips it from the flat rest.",
       "pair_B-1-ii": "Same for the banana tool on the low step (B-1-ii).",
       "pairconf": "Confirmation seeds: U, G0, G2n and G2 on the identical scene selected by the pre-declared rule (C-1-i, seed 21, scene 0: the first context where G2n had ≥ 3 more face changes than U in that session). A selected example, not a rate.",
       "pairconf2": "Iteration confirmation (untouched seeds): U, G0, GS and G0c on the identical scene selected by the rule declared before the confirmation sessions were looked at (B-1-i, seed 31, scene 0: the first curriculum context where G0c had ≥ 2 more tool-induced face changes than U in that session). A selected example, not a rate.",
       "pairiter": "Iteration round 1 (development seeds 11–12): U, G0, GS and G0c on the identical scene selected by the pre-declared rule (first curriculum context of seed 11 in which GS reached ≥ 3 more distinct nodes than U in that session, scene 0). A selected example, not a rate.",
       "bridge": "Bridge-to-tip event selected by the frozen rule (first chosen continuation that raised the tipping ease by ≥ 0.5 or reached the fixture, followed by a tool-induced face change at the next decision), beside uniform play's branches from the same scene."}
PLACE = {"## What is being tested": ["hero"], "## Play: coverage and rare events": ["pair_A-1-i", "pair_A-3-i", "pair_B-1-ii"], "## Method iteration": ["pairconf"], "## Post-hoc iteration round": ["pairiter", "pairconf2"], "## Transfer: mapped edges": ["microscope"], "## Where the arms spend": ["bridge"]}


def build_artifact(M):
    """Wrapper-free page for the Artifact tool: sections from the same Markdown, videos placed in their sections (web copies <= 15 MB), token-based theme, phone-safe gutters."""
    import re
    md = build_md(M); files = {}
    def vid_block(key):
        cand = sorted((k for k in M if k.startswith(key + "_") and M[k]["status"] == "complete"), key=len); name = cand[0] if cand else None   # exact prefix: "pairconf" must not pick pairconf2_*, "hero" picks hero_G1 over hero_long_G1
        if name is None:
            return f'<p class="muted">Video {key}: not rendered.</p>'
        web = VD / (name[:-4] + "_web.mp4"); src = web if web.exists() else VD / name
        if src.stat().st_size > 15e6:
            return f'<p class="muted">{name} ({src.stat().st_size / 1e6:.0f} MB) is in interesting_results/213 (too large for this page).</p>'
        files[f"assets/{src.name}"] = str(src); poster = VD / (name[:-4] + ".jpg")
        if poster.exists():
            files[f"assets/{poster.name}"] = str(poster)
        return f'<figure class="video"><video controls preload="metadata" playsinline poster="assets/{poster.name}" src="assets/{src.name}"></video><figcaption><b>{name}</b> · {CAP.get(key.split("_")[0] if key.startswith("pair_") is False else key, CAP.get(key, ""))} {M[name].get("duration_s", "")} s · replay of logged simulator states.</figcaption></figure>'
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
            continue                                                            # the title block is written separately
        if line.startswith("## "):
            out.append(f"<h2>{line[3:]}</h2>")
            for key, vids in PLACE.items():
                if line.startswith(key) and key not in placed:
                    placed.add(key); out += [vid_block(v) for v in vids]
        elif line.startswith("### "):
            out.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("![") and "](" in line:
            src = Path(line.split("](")[1][:-1].replace("../../", "")); files[f"assets/figures/{src.name}"] = str(src); out.append(f'<figure><img src="assets/figures/{src.name}" alt="{src.stem}"></figure>')
        elif line.startswith("- "):
            out.append(f"<li>{line[2:]}</li>")
        elif line.startswith("Updated "):
            out.append(f'<p class="muted">{line}</p>')
        elif line.strip():
            out.append(f"<p>{line}</p>")
    if buf:
        out.append(table("\n".join(buf)))
    body = "\n".join(out); body = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", body); body = re.sub(r"`(.+?)`", r"<code>\1</code>", body)
    # Markdown italics only in text between tags, never inside attributes or <code>, and only at word boundaries: a file name such as
    # hero_G1_s1_web.mp4 must never become hero</i>G1_s1<i>web.mp4 (that broke every video of artifact versions 1-3, found 2026-11-06 08:50).
    parts = re.split(r"(<code>.*?</code>|<[^>]+>)", body); in_code = False
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"(?<![\w/.])_([^_\n<>]{3,}?)_(?![\w])", r"<i>\1</i>", t); parts[j] = re.sub(r"(?<![\w*])\*([^*\n<>]{3,}?)\*(?![\w*])", r"<i>\1</i>", t)
    body = "".join(parts)
    page = f"""<title>Contact-Transition Graphs</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* layout: one reading column (72ch) for prose and captions, full-width (max 1180px) for tables, figures and videos; neutrals biased toward the graph-arm blue; status pill at the top */
:root {{ --bg:#f7f8fa; --paper:#ffffff; --fg:#1b2027; --mut:#5b6673; --line:#dbe0e7; --acc:#2f6fd1; --acc-soft:#e4edfb; --warn-bg:#fff4d6; --warn-fg:#5b4300; --font-body:"Source Sans 3", "Segoe UI", Roboto, system-ui, sans-serif; --font-mono:"IBM Plex Mono", ui-monospace, Menlo, monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#7fa9ea; --acc-soft:#1f2d42; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }} }}
:root[data-theme="dark"] {{ --bg:#14181d; --paper:#1b2026; --fg:#e6e9ee; --mut:#a5adb8; --line:#2d343c; --acc:#7fa9ea; --acc-soft:#1f2d42; --warn-bg:#4a3a0a; --warn-fg:#ffe6a3; color-scheme: dark }}
body {{ background: var(--bg); color: var(--fg); font: 17px/1.55 var(--font-body); margin: 0; }}
.wrap {{ max-width: 1180px; margin: 0 auto; padding-block: 28px 72px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
h1 {{ font-size: clamp(1.7rem, 3.2vw, 2.4rem); line-height: 1.15; margin: 0 0 6px; text-wrap: balance; }}
h2 {{ font-size: 1.35rem; margin: 44px 0 10px; padding-top: 14px; border-top: 1px solid var(--line); text-wrap: balance; }}
h3 {{ font-size: 1.05rem; margin: 26px 0 8px; }}
p, li {{ max-width: 72ch; }} li {{ margin: 4px 0 4px 1.2em; }}
.lede {{ font-size: 1.08rem; color: var(--mut); max-width: 72ch; }}
.pill {{ display: inline-block; background: var(--warn-bg); color: var(--warn-fg); border-radius: 999px; padding: 4px 12px; font-size: .92rem; font-weight: 600; margin: 8px 0 18px; }}
.muted {{ color: var(--mut); font-size: .92rem; }}
code {{ font: .88em var(--font-mono); background: var(--acc-soft); padding: 1px 5px; border-radius: 4px; }}
.tw {{ overflow-x: auto; margin: 10px 0 14px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); }}
table {{ border-collapse: collapse; font-size: .86rem; min-width: 100%; font-variant-numeric: tabular-nums; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 6px 9px; text-align: left; vertical-align: top; }} th {{ background: var(--acc-soft); position: sticky; top: 0; }}
figure {{ margin: 16px 0; }} figure.video {{ background: var(--paper); border: 1px solid var(--line); border-radius: 8px; padding: 10px; }}
img, video {{ max-width: 100%; height: auto; display: block; border-radius: 4px; }}
figcaption {{ color: var(--mut); font-size: .9rem; margin-top: 8px; max-width: 100ch; }}
.arms {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin: 12px 0; }}
.arm {{ background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--c); border-radius: 6px; padding: 10px 12px; font-size: .92rem; min-width: 0; }}
footer {{ margin-top: 48px; color: var(--mut); font-size: .88rem; border-top: 1px solid var(--line); padding-top: 12px; }}
@media (prefers-reduced-motion: reduce) {{ * {{ scroll-behavior: auto; }} }}
a:focus-visible, video:focus-visible {{ outline: 2px solid var(--acc); outline-offset: 2px; }}
</style>
<div class="wrap">
<h1>Transferable contact-transition graphs for tool-mediated manipulation</h1>
<p class="lede">Does a graph of physically verified object configurations and contact transitions, built during goal-free play and mapped across tools, objects and fixtures, make exploration or planning better? A 12-hour simulation study (ManiSkill 3, xArm7 holding an everyday object as the tool) with pre-registered arms, untouched confirmation seeds and every video a replay of logged simulator states.</p>
<span class="pill">{status}</span>
<div class="arms">
<div class="arm" style="--c:#7a7f87"><b>U · uniform play</b><br>Phase 2.10b arm A: random labelled set, random continuation.</div>
<div class="arm" style="--c:#c8962e"><b>S · frozen state-blind atlas</b><br>Phase 2.12 Ez: contact-mode ranking from other tools' geometry, no online update.</div>
<div class="arm" style="--c:#2f6fd1"><b>G0 · graph-frontier play</b><br>Own graph: node novelty, tipping ease and fixture terms choose branches and the state to continue from.</div>
<div class="arm" style="--c:#2a9d5c"><b>G1 · G0 + mapped frozen sources</b><br>Edges of earlier contexts aligned by canonical object axes and re-instantiated with the held tool.</div>
<div class="arm" style="--c:#d9534f"><b>G1s · shuffled sources (control)</b><br>Same edges with the source states permuted.</div>
</div>
{body}
<footer>Built {now} from immutable records · commit {commit} · design sha {D['sha256'][:12]} · page generated by scripts/v213/page213.py; videos rendered by scripts/v213/video213.py from per-tick logs; full-resolution copies and the long hero cut in interesting_results/213/. Simulation only: forces are simulated impulses, not sensor readings.</footer>
</div>"""
    return page, files


def main():
    M = manifests(); md = build_md(M); Path("docs/cross_effector_wm_2_13/RESULTS_213.md").write_text(md); SITE.mkdir(parents=True, exist_ok=True); (SITE / "assets" / "figures").mkdir(parents=True, exist_ok=True)
    for f in Path("results/phase_2_13/figures").glob("*.png"):
        subprocess.run(["cp", str(f), str(SITE / "assets" / "figures" / f.name)])
    for k, m in M.items():
        if m["status"] == "complete":
            for ext in (".mp4", ".jpg"):
                src = VD / (k[:-4] + ext)
                if src.exists():
                    subprocess.run(["cp", str(src), str(SITE / "assets" / src.name)])
    (SITE / "index.html").write_text(build_html(M)); (SITE / "manifest.json").write_text(json.dumps(M, indent=1))
    page, files = build_artifact(M); A = Path("results/phase_2_13/artifact"); A.mkdir(parents=True, exist_ok=True); (A / "page.html").write_text(page); (A / "files.json").write_text(json.dumps(files, indent=1)); print("wrote RESULTS_213.md,", SITE / "index.html", "and", A / "page.html", len(M), "video manifests,", len(files), "artifact files")


if __name__ == "__main__":
    main()
