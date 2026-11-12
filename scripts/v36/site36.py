"""Phase 3.6 page: builds results/phase_3_6/artifact/page.html (+ files.json) from REPORT_36.md (the eight answers), RESULTS_36.md tables,
FAILURES_36.md and the rendered videos under results/phase_3_6/videos (mosaic: <name>/mosaic.mp4 + mosaic_manifest.json; compare / factorial grids:
<name>/compare.mp4 + compare_manifest.json). Web parts via the Phase 3.2 helpers (native resolution, CRF 23, split by duration).
  python scripts/v36/site36.py"""
import json, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v35")
import site34
from site34 import Page, md_table, inline, CSS, JS, linkify
from site35 import section_md, paras

D = Path("docs/cross_effector_wm_3_6"); RES = Path("results/phase_3_6"); VD = RES / "videos"; A = RES / "artifact"; A.mkdir(parents=True, exist_ok=True)
site34.VD = VD


def cvideo(pg, name, cap):
    src = VD / name / "compare.mp4"
    if not src.exists():
        return f'<p class="muted">Video "{escape(name)}": not rendered.</p>'
    man = json.load(open(VD / name / "compare_manifest.json")); parts = pg.S32.web_parts(src); pj = pg.S32.poster(src); pg.files[f"assets/{name}.jpg"] = str(pj)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip() or 0)
    for q in parts:
        pg.files[f"assets/{name}_{q.name}"] = str(q)
    srcs = ",".join(f"assets/{name}_{q.name}" for q in parts)
    return (f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{name}.jpg" data-parts="{srcs}" src="assets/{name}_{parts[0].name}"></video>'
            f'<div class="muted plabel">part 1 / {len(parts)} (plays on)</div><figcaption>{cap} <span class="muted">({dur / 60:.1f} min at 1.0×, {man.get("n_slots", "?")} slots × {man.get("n_panels", man.get("cols", "?"))} panels, synchronised scenes, 0.4 s white separators; every episode is a counted record.)</span></figcaption></figure>')


def tables(sec):
    return "".join(md_table(sec, hp) for hp in ("| controller", "| arm", "| stratum", "| by", "| model", "| set", "| selector", "| cond", "| effector", "| class", "| variant", "| contrast", "| horizon", "| queue", "| step"))


def build():
    pg = Page(); RM = (D / "RESULTS_36.md").read_text(); RP = (D / "REPORT_36.md").read_text(); FM = (D / "FAILURES_36.md").read_text() if (D / "FAILURES_36.md").exists() else ""
    body = []; add = body.append
    add("<title>Low-Fixture Tool Manipulation</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">")
    add(f"<style>{CSS}</style><div class=\"wrap\">")
    add("<h1>Non-prehensile manipulation with a rigidly held tool over low fixtures: geometry-conditioned dynamics, feasibility-filtered MPC and tool/grasp selection</h1>")
    add('<p class="lede">Phase 3.6 of the opportunistic-manipulation project. An xArm7 holds one of 47 tools at one of 170 grasps and must push, pivot or re-pose one of 36 objects on a table with no fixture or a single fixture at most 10 mm tall. The page compares the frozen Phase 3.5 controller with a planner that adds an explicit feasibility pre-filter, a scene-geometry edge risk and a dynamics model trained on graph-guided low-fixture play, and tests whether world-model features help choose the tool and grasp.</p>')
    add(f'<p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_6/eval). Authoritative report: docs/cross_effector_wm_3_6/REPORT_36.md. Every count is given with its denominator; PARTIAL rows carry their pending count.</p>')
    sec0 = section_md(RP, "0.")
    add("<h2>Research question and setting</h2>" + paras(sec0))
    add("<h2>Ours on the fresh core benchmark (3×3 mosaic, curated: successes first, then failures)</h2>" + pg.video("main", "Ours (explicit filter + edge risk + graph-trained low-fixture model W36-G) on CORE36 tasks: panels 1–6 training-split target and tool, panels 7–9 a held-out target or tool. Each panel shows two thirds successes then failures; the sidebar gives goal / current orientation, position error, fixture height and the measured outcome."))
    add("<h2>Reference controller on the same core (3×3 mosaic)</h2>" + pg.video("ref", "Reference (Phase 3.5 controller with the W32 model) on CORE36, same panel rule."))
    add("<h2>What exactly is ours</h2>" + paras(section_md(RP, "1.")))
    sec2 = section_md(RP, "2."); add("<h2>Does ours improve over the reference on fresh low-fixture tasks?</h2>" + paras(sec2) + tables(sec2))
    add(cvideo(pg, "cmp", "Same CORE36 trial under the reference (left), ours (middle) and a literature baseline (right); rows where ours succeeds and the reference fails first, then the reverse, then the rest."))
    sec3 = section_md(RP, "3."); add("<h2>Graph-guided play: coverage, prediction, success</h2>" + paras(sec3) + tables(sec3))
    sec4 = section_md(RP, "4."); add("<h2>Do world-model features help choose the tool and grasp?</h2>" + paras(sec4) + tables(sec4))
    sec5 = section_md(RP, "5."); add("<h2>Universal, category-fixed, specialised or general selector</h2>" + paras(sec5) + tables(sec5))
    sec6 = section_md(RP, "6."); add("<h2>Bare gripper and low fixtures on paired tasks</h2>" + paras(sec6) + tables(sec6))
    add(cvideo(pg, "quartet", "Effector × fixture quartets of the same base trial under ours: tool + fixture, tool without fixture, bare closed gripper + fixture, bare without fixture."))
    sec7 = section_md(RP, "7."); add("<h2>Literature baselines: what ran and how faithful</h2>" + paras(sec7) + tables(sec7))
    sec8 = section_md(RP, "8."); add("<h2>Failures, completeness and how to resume</h2>" + paras(sec8) + tables(sec8))
    sec9 = section_md(RP, "9."); add("<h2>Extension: global graph-indexed diverse reset for play (W36-GR)</h2>" + paras(sec9) + tables(sec9))
    if FM:
        add("<h3>Failure taxonomy (generated)</h3>" + paras(section_md(FM, "")[:0]) + "".join(md_table(section_md(FM, h), "| controller") for h in ("SMOKE36", "CORE36", "CROSS_TEST36", "FACTORIAL36")))
    heading = lambda h: next((l.lstrip("# ").strip() for l in RM.splitlines() if l.startswith("## " + h)), h)
    add("<h2>Full result tables</h2>" + "".join(f"<h3>{escape(heading(h))}</h3>" + paras(section_md(RM, h)) + tables(section_md(RM, h)) for h in ("1.", "2.", "3.", "4.", "5.", "6a", "6b", "7.", "8.")))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · records results/phase_3_6/eval · catalog sha {json.load(open(D / "CATALOG_36.json")).get("sha256", "?")[:16]} · controllers docs/cross_effector_wm_3_6/CONTROLLERS_36.json · freeze SELECTIONS_FREEZE_36.json · built {time.strftime("%Y-%m-%d %H:%M CET")}</footer></div><script>{JS}</script>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files")


if __name__ == "__main__":
    build()
