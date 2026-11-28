"""Phase 5.5b results page (English) from verified records only: docs/cross_effector_wm_5_5b/{REPORT_55b, RESULTS_55b, METHOD_55b,
HANDOFF_55b}.md sections, results/phase_5_5b/figures/*.png (+ captions.json), results/phase_5_5b/videos/*.mp4 listed in page_videos.json
(copied at native resolution; files above the part size are split into stream-copied parts by the Phase 5.2 helper).
-> results/phase_5_5b/artifact/index.html (+ videos/, figures/).   python3 scripts/v55b/site55b.py"""
import html, json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_5b"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_5b")
S52.A = A; S52.VID = VID; S52.FIG = FIG
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read
VIDEOS = json.loads((R / "videos" / "page_videos.json").read_text()) if (R / "videos" / "page_videos.json").exists() else []


def cap(name):
    c = json.loads((R / "figures/captions.json").read_text()) if (R / "figures/captions.json").exists() else {}; return c.get(name, "")


def vids(section):
    return [video(R / "videos" / v["file"], v["caption"], Path(v["file"]).stem) for v in VIDEOS if v["section"] == section]


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(D / "REPORT_55b.md"); status = next((l[len("Status: "):] for l in rep.splitlines() if l.startswith("Status: ")), "pending")
    H = [f"<title>World-Model Error Diagnosis</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.5b · diagnostic extension of Phase 5.5 · screwdriver – wooden block – 10 mm rail · simulation (ManiSkill / PhysX)</p>",
         "<h1>Why are the learned dynamics' predictions wrong, and what would fix them?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>Across Phases 5.2–5.5 the learned dynamics models that rank candidate pushes, pivots and edge flips for model-predictive control kept large settled-end prediction errors, and model changes did not close the gap to a simulator that ranks the same candidates. This page traces the error to its sources: labels and frames, capacity, the inputs seen at training versus planning time, physical predictability, and the prediction of support-face changes (tip-overs), and tests the fixes in closed loop. A second part tests whether more face-change and refinement training data, at controlled shares, close the gap (Section 9).</p>",
         *vids("top"),
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_55b.md", "## 0.", "## 1.")),
         "<h2>2. Question and method</h2>", md(sect(D / "REPORT_55b.md", "## 1.", "## 2.")), md(sect(D / "METHOD_55b.md", "## What", "## Diagnostics")), md(sect(D / "METHOD_55b.md", "## Diagnostics", "## Planning-consistent")), md(sect(D / "METHOD_55b.md", "## Planning-consistent", None)),
         "<h2>3. Held-out prediction error by outcome type</h2>", fig(R / "figures/heldout_errors.png", cap("heldout_errors.png")), md(sect(D / "RESULTS_55b.md", "## 5.", "## 6.")), *vids("wm"),
         "<h2>4. What was ruled out</h2>", md(sect(D / "REPORT_55b.md", "## 2.", "## 3.")), md(sect(D / "RESULTS_55b.md", "## 3.", "## 4.")),
         "<h2>5. Cause 1 — training inputs differ from planning inputs (small motions)</h2>", md(sect(D / "REPORT_55b.md", "## 3.", "## 4.")), fig(R / "figures/input_variants.png", cap("input_variants.png")), md(sect(D / "RESULTS_55b.md", "## 1.", "## 2.")),
         "<h2>6. Cause 2 — the model cannot tell whether the block tips over</h2>", md(sect(D / "REPORT_55b.md", "## 4.", "## 5.")), fig(R / "figures/face_change.png", cap("face_change.png")), md(sect(D / "RESULTS_55b.md", "## 7.", "## 8.")),
         "<h3>Physical predictability</h3>", md(sect(D / "RESULTS_55b.md", "## 2.", "## 3.")), *vids("bif"), "<h3>Observability and distribution shift</h3>", md(sect(D / "RESULTS_55b.md", "## 4.", "## 5.")),
         "<h2>7. Closed loop: do the fixes change task success?</h2>", md(sect(D / "REPORT_55b.md", "## 5.", "## 5b.")), fig(R / "figures/dev55_closed_loop.png", cap("dev55_closed_loop.png")), md(sect(D / "RESULTS_55b.md", "## 6.", "## 7.")), *vids("closed"),
         "<h2>8. More face-change data</h2>", fig(R / "figures/flip_scaling.png", cap("flip_scaling.png")), md(sect(D / "RESULTS_55b.md", "## 8.", None)),
         "<h2>9. Training-data composition: more face-change and refinement data</h2>", md(sect(D / "REPORT_55b.md", "## 5b.", "### Face-change share")),
         fig(R / "figures/startqa.png", "Sampled start configurations (visual QA): rows = table-rail junction, rail edge, refinement (any face), table edge; each settled and validated before the teacher recorded its candidate groups."),
         md(sect(D / "REPORT_55b.md", "### Face-change share", "### What explains")), fig(R / "figures/sweep20k.png", cap("sweep20k.png")), fig(R / "figures/grid.png", cap("grid.png")),
         md(sect(D / "REPORT_55b.md", "### What explains", "## 6.")), fig(R / "figures/controls.png", cap("controls.png")), *vids("grid"),
         "<details><summary>All composition tables (offline metrics of every cell, paired sign tests against every reference)</summary>", md(sect(D / "RESULTS_55b.md", "## 9.", None)), "</details>",
         "<h2>10. How to reduce the error: recommendations</h2>", md(sect(D / "REPORT_55b.md", "## 6.", "## 7.")),
         "<h2>11. Gate status, limitations and open questions</h2>", md(sect(D / "REPORT_55b.md", "## 7.", "## 9.")),
         "<h2>12. Reproduction</h2>", md(sect(D / "HANDOFF_55b.md", "## Resume", None)),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_5b and results/phase_5_5/eval/dev55 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted Phase 5.5 / 5.5b code under scripts/v55, scripts/v55b and src/opportunistic_play). Diagnostic phase: no sealed-panel evaluation.</p></main>"]
    (A / "index.html").write_text("\n".join(x for x in H if x)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
