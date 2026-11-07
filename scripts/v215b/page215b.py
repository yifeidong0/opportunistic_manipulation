"""Phase 2.15b report builder: docs/cross_effector_wm_2_15b/RESULTS_215B.md and the artifact page results/phase_2_15b/artifact/page.html + files.json.
Reads: results/phase_2_15/bench.json (paired contrasts incl. the 2.15b variants), results/phase_2_15b/audit/regret_*.json (frozen-candidate ranking
audit), results/phase_2_15b/tool_descriptors.json, the scoop smoke sessions, results/phase_2_15b/videos/*.mp4.json, results/phase_2_15b/verdict.json.
  python scripts/v215b/page215b.py "<status line>" """
import glob, json, re, subprocess, sys, time
from collections import Counter
from pathlib import Path

import numpy as np

RES = Path("results/phase_2_15b"); VD = RES / "videos"; OUT_MD = Path("docs/cross_effector_wm_2_15b/RESULTS_215B.md"); ART = RES / "artifact"
STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET"); COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
sys.path.insert(0, "scripts/v215"); _argv = sys.argv; sys.argv = [sys.argv[0]]
import page215 as P15
sys.argv = _argv
CTRL = dict(P15.CTRL)
M = json.load(open("docs/cross_effector_wm_2_11/MANIFEST_210B_official.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}


def load(p):
    return json.loads(Path(p).read_text()) if Path(p).exists() else None


def counts_line():
    out = []
    for c in ("ours215c", "ours215c_pom215", "ours215c_wmonly", "ours215c_wedgeforce", "r1_wedge", "ours215c_nowedge"):
        d = Path("results/phase_2_15/mpc") / c / "official_t600"; k = len(list(d.glob("*.json"))) if d.exists() else 0
        if k:
            out.append(f"{c} {k}")
    return "; ".join(out)


def a_table():
    O = load("results/phase_2_15/bench.json")
    if not O:
        return "_Not available yet._\n"
    rows = ["| contrast (same trials, valid for both) | all: n, Δ pp [95 %] | face strata Δ (n) | face with fixture Δ (n), discordant A/B, McNemar p | rates A / B on face-with-fixture |", "|---|---|---|---|---|"]
    for k in ("ours215c-r1_m3h", "ours215c_pom215-ours215c", "ours215c_pom215-r1_m3h", "ours215c_wmonly-ours215c", "ours215c_wedgeforce-ours215c", "ours215c_wedgeforce-r1_m3h", "r1_wedge-r1_m3h", "ours215c-ours215c_nowedge"):
        v = O["paired"].get(k)
        if not v:
            continue
        d = v["delta_pp"]; ff = v.get("face_fixture"); fa = v.get("face")
        s_fa = ("%+.1f (%d)" % (fa["delta_pp"], fa["n"])) if fa else "—"; s_ff = ("%+.1f (%d), %d/%d, p = %s" % (ff["delta_pp"], ff["n"], ff["discordant"][0], ff["discordant"][1], ff["mcnemar_p"])) if ff else "—"; s_r = ("%.1f / %.1f %%" % (100 * ff["rates"][0], 100 * ff["rates"][1])) if ff else "—"
        rows.append(f"| {k} | {v['n']}, {d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}] | {s_fa} | {s_ff} | {s_r} |")
    return "\n".join(rows) + "\n"


def audit_table():
    out = []
    for name, f in (("Phase 2.8c outcome model (pom/p) + world models", "results/phase_2_15b/audit/regret_pom28c.json"), ("retrained outcome model (pom215) + w215c", "results/phase_2_15b/audit/regret_pom215.json")):
        Tt = load(f)
        if not Tt:
            out.append(f"_{name}: not available yet._"); continue
        rows = [f"**{name}** — regret in degrees of the top pick against the best realised branch of the same decision state; 'reach' = share of picks within 30° of the goal among the states where some branch reaches it. Goal kinds: `yaw` = goal within 25° of the current gravity direction; otherwise `I` (the state's sampling goal) or `H` (hindsight: a pose some branch of the state really reached) followed by the tipping-ease bin of the current rest pose (0.6 × height / support margin: `<1.2` flat, `1.2-2`, `>2` easy to tip). The predictor row `pom28` is the outcome model named in the heading.", "", "| predictor | goal kind | n states | regret (deg) | reach | n (reachable) |", "|---|---|---|---|---|---|"]
        for pred, d in Tt.items():
            for kind, v in d.items():
                rows.append(f"| {pred} | {kind} | {v['n']} | {v['regret']} | {v['reach']} | {v['n_reach']} |")
        out.append("\n".join(rows))
    return "\n\n".join(out) + "\n"


def tool_table():
    Dd = load("results/phase_2_15b/tool_descriptors.json")
    if not Dd:
        return "_Not available yet._\n"
    rows = ["| held tool | protrusion (cm) | tip cross-section min × max (cm) | thinnest 2-cm slab (cm) | bounding box (cm) | thin end (rule) |", "|---|---|---|---|---|---|"]
    for t, v in Dd.items():
        rows.append(f"| {t.split(':')[1]} | {v['protrusion_cm']} | {v['tip_min_extent_cm']} × {v['tip_max_extent_cm']} | {v['thinnest_slab_cm']} | {' × '.join(str(x) for x in v['bbox_cm'])} | {'yes' if v['thin_end'] else 'no'} |")
    return "\n".join(rows) + "\n"


def smoke_table():
    rows = ["| smoke scene (seed 99, up to 2 scenes × 12 decisions) | status | decisions | branches by family (top 5) | scoop branches: onsets / face changes / fixture contact | scoop peak tilt (deg) | wedge branches: onsets / face changes |", "|---|---|---|---|---|---|---|"]
    for d in sorted(glob.glob("results/phase_2_15b/smoke/G0cws/s99/*")):
        if not Path(f"{d}/index.json").exists():
            continue
        I = json.loads(Path(f"{d}/index.json").read_text()); G = json.loads(Path(f"{d}/graph.json").read_text()) if Path(f"{d}/graph.json").exists() else dict(edges=[]); E = G["edges"]
        sc = [e for e in E if str(e["family"]).startswith("wedge_scoop")]; w = [e for e in E if str(e["family"]).startswith("wedge") and not str(e["family"]).startswith("wedge_scoop")]; f = lambda L, k: sum(bool(e["labels"][k]) for e in L)
        rows.append(f"| {Path(d).name} | {I['status']} | {sum(s['stat']['decisions'] for s in I['scenes'])} | {', '.join(f'{k} {v}' for k, v in Counter(e['family'] for e in E).most_common(5))} | {len(sc)}: {f(sc, 'tip_onset')} / {f(sc, 'face_change')} / {f(sc, 'env')} | {', '.join(str(round(e.get('tilt_peak', 0))) for e in sc[:10])} | {len(w)}: {f(w, 'tip_onset')} / {f(w, 'face_change')} |")
    return "\n".join(rows) + "\n" if len(rows) > 2 else "_Not available yet._\n"


def build_md():
    V = load("results/phase_2_15b/verdict.json")
    md = f"""# Phase 2.15b results — why more diverse play does not raise closed-loop success; tool-geometry primitives; 3×3 rollout mosaics

Updated {NOW}. **Status: {STATUS}.** Built by `scripts/v215b/page215b.py` (commit {COMMIT}). Plan `PLAN_215B.md`; decisions `DECISIONS_215B.md`; parent phase `../cross_effector_wm_2_15/`. Records so far: {counts_line()}.

## Verdict
{V['text'] if V else '_Written after the decisive experiments are seen (pending)._'}

## Part A — the play → MPC gap
**Starting point (Phase 2.15):** the wedge family raised fixture-assisted face changes in goal-free play by +12 per session, but the planner, which draws 30 % of its proposals from the family on support-face goals, executed a wedge candidate in 2.6 % of decisions and in no successful trial (RESULTS_215, proposal funnel). The ranking — V pre-rank, then the Phase 2.8c primitive outcome model mixed with the world model — never puts the family first. Tests, one mechanism at a time:
- **A1 ranking by a stale outcome model**: outcome model retrained from scratch on the 2.15 play (`pom215`; DECISIONS 2–3) → `ours215c_pom215`; secondary `ours215c_wmonly` (world model alone).
- **A2 frozen-candidate audit** on held-out play states (pudding box and wood block, never seen by pom215 or V): the same 8 labelled branches of a decision ranked by each predictor against the realised outcomes (ranking regret; Phase 2.9 protocol `scripts/v2/regret29.py`).
- **A3 does the primitive deliver when executed?** `ours215c_wedgeforce` (wedge-dominated pool on support-face goals, no graph cache).

### A1 / A3 — paired closed-loop contrasts on the official matrix (face-with-fixture stratum is where the family can act)
{a_table()}

### A2 — ranking regret on frozen candidate sets (held-out states)
{audit_table()}

## Part B — tool-geometry-indicated primitives (scoop / lever)
Rule of the repository: the method never branches on names; the agent indicates a primitive from the tool's collision geometry and category names appear only in tables. Descriptor rule: thin end = tip cross-section min extent ≤ 2.0 cm over the last 3 cm and protrusion ≥ 6 cm.

{tool_table()}

**Finding that bounds the family (DECISIONS 4):** every held tool is simulated as the convex hull of its collision mesh, so a spoon's bowl is a 2 cm slab and nothing can hook under an object's bottom edge. The family was implemented as a friction lever (lowest feasible contact on the near face, arc about the fixture edge). Smoke outcomes:

{smoke_table()}

## Part C — 3×3 rollout mosaics (slim style)
Rows reorientation / reposition / repose; columns in-domain / one held-out axis / all held out; per panel successes that finished by tick 400, then failures (first 200 ticks); slim sidebar (category names, trial id and held-out tags, goal type, measured status, tick) and thin force arrows with magnitudes.

## Reproduction
`HANDOFF_215B.md`. Records: `results/phase_2_15/mpc/<ctrl>/official_t600/` (variants), `results/phase_2_15b/audit/`, `results/phase_2_15b/smoke/`, `results/phase_2_15b/videos/`.
"""
    return md


CAP = {"mosaic": "3×3 overall rollout mosaic of the 2.15b controller (ours215c_pom215) on the official benchmark, slim style, real-time playback (1×), 14 synchronised slots (≈ 10 min). Rows: reorientation / reposition / repose; columns: in-domain / one held-out axis / all held out. Each panel shows all of its own successes (finished within 600 ticks, by trial id) and then its failures (first 200 ticks); the smallest panel (repose, all held out) has 7 successes and 16 failures, so it shows failures from slot 8 while larger panels still show successes. Every clip is an exact kinematic replay of a counted trial; panels hold their last frame until the slot ends; 0.4 s white between slots; thin arrows = simulated normal forces (tool orange, fixture green). Curated by a declared rule, never a success rate.",
       "test_slim": "Slim style test: one face-change trial with a fixture, this phase's controller clean and with thin simulated force arrows, and the previous controller."}
PLACE = {"## Part C": ["mosaic"], "## Part A": ["test_slim"]}


def build_artifact(md):
    files = {}; Mv = {p.name[:-5]: json.loads(p.read_text()) for p in VD.glob("*.mp4.json")} if VD.exists() else {}
    for p in VD.glob("*.mp4"):
        if p.name.endswith("_web.mp4"):
            continue
        Mv.setdefault(p.name, {})

    def vid_block(key):
        cand = sorted((k for k in Mv if k.startswith(key) and (VD / k).exists() and not (key == "mosaic" and not k.endswith("_1x.mp4"))), key=lambda k: (len(k), k))
        if not cand:
            return f'<p class="muted">Video {key}: not rendered.</p>'
        return "\n".join(vid_one(k, key) for k in cand)

    def vid_one(name, key):
        web = VD / (name[:-4] + "_web.mp4"); src = web if web.exists() else VD / name; files[f"assets/{src.name}"] = str(src); poster = VD / (name[:-4] + ".jpg"); pj = ""
        if src.stat().st_size > 15e6:
            return f'<p class="muted">{name} ({src.stat().st_size / 1e6:.0f} MB) is in interesting_results/215b (too large for this page).</p>'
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
    body = "".join(parts); css = P15.build_artifact("")[0].split("<style>")[1].split("</style>")[0]
    page = f"""<title>Play-to-MPC Gap</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}</style>
<div class="wrap">
<h1>Why more diverse play did not raise closed-loop success, and what a held tool's geometry allows</h1>
<p class="lede">Phase 2.15 showed that a step/wall tipping primitive makes goal-free play far richer in fixture-assisted face changes, yet the planner almost never executes it and task success stays level with the previous best controller. This subphase tests one mechanism at a time (a stale outcome model in the ranking, the world model's own ranking, the primitive's effect when forced), audits ranking on frozen candidate sets, indicates tool-specific primitives from collision geometry, and shows 3×3 rollout mosaics with a slimmer overlay. Simulation only (ManiSkill 3, xArm7); every number traced to raw records.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · Phase 2.15b (branch nov_5_contact_graph_2_13)</footer>
</div>"""
    return page, files


def main():
    md = build_md(); OUT_MD.write_text(md); page, files = build_artifact(md); ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); print("wrote", OUT_MD, ART / "page.html", len(files), "artifact files")


if __name__ == "__main__":
    main()
