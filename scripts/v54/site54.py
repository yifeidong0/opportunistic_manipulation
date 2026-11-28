"""Phase 5.4 results page (English) from verified records only: docs/cross_effector_wm_5_4/{REPORT_54, RESULTS_54, HANDOFF_54}.md sections,
results/phase_5_4/figures/*.png (+ captions.json), results/phase_5_4/registry/layout54_*.png, results/phase_5_4/videos/*.mp4 (split into parts
<= 14 MB at native resolution by the Phase 5.2 helper). -> results/phase_5_4/artifact/index.html (+ videos/, figures/).   python3 scripts/v54/site54.py"""
import html, json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_4"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_4")
S52.A = A; S52.VID = VID; S52.FIG = FIG
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read


def cap(name):
    c = json.loads((R / "figures/captions.json").read_text()) if (R / "figures/captions.json").exists() else {}; return c.get(name, "")


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(D / "REPORT_54.md"); status = rep.splitlines()[2][len("Updated: "):] if rep else "pending"
    H = [f"<title>Closing the On-Policy Gap</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.4 · opportunistic tool-based manipulation · screwdriver – wooden box – 10 mm rail · simulation (ManiSkill / PhysX)</p>",
         "<h1>Can a learned world model rank primitives as well as the simulator that generated its data?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>A robot holding a screwdriver must reorient, reposition and repose a wooden box using pushes, yaw arcs and three kinds of pivot (on the table, against a 10 mm rail, over the table edge). At every decision a model-predictive controller draws the same pool of candidate primitives and ranks them with a learned world model; a privileged baseline ranks the same candidates by simulating each one. This phase asks which change to the world model — on-policy data, settled-end prediction, executor-matched tokens, local contact geometry, multimodal decoders, calibrated risk — closes the gap between the two.</p>",
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_54.md", "## 0. Conclusions", "## 1.")),
         "<h2>2. Setup</h2>", fig(R / "registry/layout54_oblique.png", "The registered rail layout (layout54_v1): 10 mm × 10 mm × 0.30 m rail at (0.09, 0.02) m, yaw 90°; table edge at y = −0.22 m. Box 1.02 kg, rigid screwdriver grasp."),
         md(sect(D / "PLAN_54.md", "## 6. Tasks", "## 7.")),
         "<h2>3. Sealed confirmation (288 untouched trials per controller)</h2>", md(sect(D / "RESULTS_54.md", "## P. Sealed", "## Q.")), md(sect(D / "RESULTS_54.md", "## Q. Sealed", None)), fig(R / "figures/waterfall_confirm.png", cap("waterfall_confirm.png")),
         "<h2>3b. Development evidence and the frozen configuration</h2>", md(sect(D / "RESULTS_54.md", "## E. Gate 2", "## F.")), md(sect(D / "RESULTS_54.md", "## I. Closed-loop", "## J.")),
         fig(R / "figures/ablation.png", cap("ablation.png")), md(sect(D / "RESULTS_54.md", "## N. Freeze", "## O.")), fig(R / "figures/waterfall.png", cap("waterfall.png")), md(sect(D / "RESULTS_54.md", "## M. Oracle-gap", "## N.")),
         "<h2>4. Same trials, different selectors</h2>",
         video(R / "videos/mpc_reorient.mp4", "Reorientation: the same sealed roots and goals for random selection, Base54, the frozen Phase 5.4 stack and the privileged simulator selector (2 × 2, synchronized, 1.0×; Full54 successes first, then failures).", "mpc_reorient"),
         video(R / "videos/mpc_reposition.mp4", "Reposition: same layout and ordering rule.", "mpc_reposition"), video(R / "videos/mpc_repose.mp4", "Repose: same layout and ordering rule.", "mpc_repose"),
         "<h2>5. Why the learned selector fails: prediction at the states it visits</h2>", md(sect(D / "RESULTS_54.md", "## F. A2", "## G.")), fig(R / "figures/flip.png", cap("flip.png")), fig(R / "figures/confusion.png", cap("confusion.png")), fig(R / "figures/predreal.png", cap("predreal.png")),
         video(R / "videos/wm_predictions.mp4", "World-model predictions against the simulator on sealed chunks of every physical outcome mode (window at 1.0×, then a labelled cut to the settled end).", "wm_predictions"),
         "<h2>6. On-policy aggregation (DAgger)</h2>", md(sect(D / "RESULTS_54.md", "## K. A1", "## L.")), md(sect(D / "RESULTS_54.md", "## L. Combined", "## M.")), fig(R / "figures/coverage.png", cap("coverage.png")),
         "<h2>7. Risk and calibration</h2>", md(sect(D / "RESULTS_54.md", "## J. A6", "## K.")), fig(R / "figures/calibration.png", cap("calibration.png")),
         "<h2>8. Data</h2>", md(sect(D / "RESULTS_54.md", "## B. Gate 1", "## C.")), fig(R / "figures/datasize.png", cap("datasize.png")),
         video(R / "videos/play_Balanced54_s0.mp4", "Balanced54 play (seed 0): every executed transition in order, 16× (documentary acceleration as specified for play videos), white cards at resets; group, route, stage, contacts, forces and outcome in the sidebar.", "play_Balanced54"),
         video(R / "videos/play_OnPolicy54_reorient_r1.mp4", "On-policy branches (DAgger round 1, reorientation): every simulated candidate of every decision state, 16×.", "play_OnPolicy54"),
         "<p class='muted small'>The uniform-play and graph-continuation documentaries (seed 0, every transition, 16×; 36–37 MB each) are kept at full resolution in interesting_results/54/videos/ (play_Uniform54_s0.mp4, play_Graph54_s0.mp4) because the page's total size limit (256 MB) does not allow all four documentaries next to the mosaics and the world-model video.</p>",
         "<h2>9. Measurement corrections</h2>", md(sect(D / "RESULTS_54.md", "## C. Loss-definition", "## D.")), md(sect(D / "RESULTS_54.md", "## G. Execution-protocol", "## H.")),
         "<h2>10. Failures and limitations</h2>", md(sect(D / "REPORT_54.md", "## 3.", "## 4.")),
         "<h2>11. Next</h2>", md(sect(D / "REPORT_54.md", "## 4.", "## 5.")),
         "<h2>12. Reproduction</h2>", md(sect(D / "HANDOFF_54.md", "## Code", "## Resume")), md(sect(D / "HANDOFF_54.md", "## Resume", "## State")),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_4 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted Phase 5.4 code).</p></main>"]
    (A / "index.html").write_text("\n".join(x for x in H if x)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
