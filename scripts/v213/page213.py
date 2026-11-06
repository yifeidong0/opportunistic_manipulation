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


def pooled_table():
    f = Path("results/phase_2_13/summary_pooled.json")
    if not f.exists():
        return "_Not available._"
    X = json.loads(f.read_text()); rows = ["| contrast | n pairs (seeds) | Δ tool-induced face changes / session | wins / ties / losses | Δ fixture-assisted | Δ distinct nodes | Δ transitions | totals |", "|---|---|---|---|---|---|---|---|"]
    for k, v in X.items():
        rows.append(f"| {k} | {v['n']} ({', '.join(v['seeds'])}) | {ci(v['tool_tips'])} | {'/'.join(map(str, v['tool_tips_wins']))} | {ci(v['fixture_tips'])} | {ci(v['nodes'])} | {ci(v['transitions'])} | {v['totals']} |")
    return "\n".join(rows) + "\n\n*Seeds 1–3 are the pre-registered test (the primary evidence); seeds 21–22 were run as matched controls for the development variants with the G0 and U code unchanged, so they are an independent replication; the pooled line combines both and was computed after both were seen. Development seeds 11–12 are excluded.*"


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

## Transfer: mapped edges and aligned graphs
{mapped_table()}

{dna_table()}

### Mapped edges per transferred session (H5: geometry distance of the nearest source vs what the mapped edges did)
{transfer_table()}

![dna](../../results/phase_2_13/figures/dna.png)
![funnel](../../results/phase_2_13/figures/funnel.png)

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
    (SITE / "index.html").write_text(build_html(M)); (SITE / "manifest.json").write_text(json.dumps(M, indent=1)); print("wrote RESULTS_213.md and", SITE / "index.html", len(M), "video manifests")


if __name__ == "__main__":
    main()
