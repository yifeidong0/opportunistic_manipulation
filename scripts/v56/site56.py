"""Phase 5.6 results page (English) from verified records only (built 2026-11-27 after Phase 5.7, on user request "where is 5.6 5.7 artifacts"):
docs/cross_effector_wm_5_6/{REPORT_56, METHOD_56}.md sections, results/phase_5_6/figures/*.png (+ captions.json), results/phase_5_6/videos/*.mp4
(captions from videos56.json; copied at native resolution, split into stream-copied <= 14 MB parts by the Phase 5.2 helper).
-> results/phase_5_6/artifact/index.html (+ videos/, figures/).   python3 scripts/v56/site56.py"""
import html, json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_6"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_6")
S52.A = A; S52.VID = VID; S52.FIG = FIG
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read
VCAP = {v["file"]: v["caption"] for v in json.loads((R / "videos/videos56.json").read_text())}
FRESH = ("Every counted trial of Ours 5.6 (C_all outcome model; reachability check, refinement candidates, tolerance-aware cost, 2× pool, measured stop, 48 decisions) "
         "on the two fresh suites Conf56 (roots 600–623) and Conf56b (roots 624–647), 3 tasks each: 144 trials, 111 successes, in a 3 × 3 mosaic of 16 rounds. "
         "Trials are ordered by episode length, every trial exactly once: this is the complete, unselected set, not a curated success-first selection. "
         "<b>Played at 2× simulation speed</b> (user request; labelled on screen); the per-panel sidebars print the 1.0× of the master, which is kept at full resolution in "
         "interesting_results/56/fresh144_1x.mp4 (736.7 s). Within each round, simulation time is synchronized across panels, finished panels hold their final frame, and white frames separate rounds. "
         "Sidebar: goal and current orientation, remaining error, executed primitive, simulated tool (orange) and rail (green) contact forces, measured outcome.")


def cap(name):
    c = json.loads((R / "figures/captions.json").read_text()) if (R / "figures/captions.json").exists() else {}; return c.get(name, "")


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(D / "REPORT_56.md"); status = next((l[len("Status: "):] for l in rep.splitlines() if l.startswith("Status: ")), "pending")
    H = [f"<title>Learned Controller Repair</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.6 · held screwdriver – wooden block – 10 mm rail · simulation (ManiSkill / PhysX) · learned outcome model + model-predictive control</p>",
         "<h1>Why does the learned-model controller fail where a simulator planner succeeds, and which fixes transfer?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>A robot arm holds a screwdriver and must reorient, reposition or fully repose a wooden block next to a rail fixture within a fixed number of decisions. "
         "At each decision a learned <b>outcome model</b> (C_all: an ensemble of three MLPs trained on 90 206 simulated candidates) predicts where the block will settle, on which face, "
         "and whether it will be lost, for every candidate contact primitive; the controller executes the best one. Phase 5.5b left this controller at 37/72 development trials, "
         "well below planners that rank the same kind of candidates by simulation. This phase finds that most of the gap was the controller around the model, not the model, "
         "and confirms the repaired controller (<span class='ours'>Ours 5.6</span>) on 144 fresh trials: <b>111/144 vs 69/144</b> for the unrepaired controller with the same frozen model; "
         "the privileged planner with the same settings reaches 133/144.</p>",
         "<div class='grid'>"
         "<div class='card'><b>Ours 5.6, fresh trials</b><span class='ours'>111 / 144</span></div>"
         "<div class='card'><b>Same model, Phase 5.5b controller</b><span>69 / 144</span></div>"
         "<div class='card'><b>Privileged planner, same settings</b><span>133 / 144</span></div>"
         "<div class='card'><b>Physical losses (Ours / baseline)</b><span>10 / 11</span></div></div>",
         "<h2>All 144 fresh trials of Ours 5.6</h2>", video(R / "videos/fresh144_2x.mp4", FRESH, "fresh144_2x"),
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_56.md", "## 0.", "## 1.")),
         "<h2>2. Method</h2>", md(sect(D / "METHOD_56.md", "## Benchmark", "## Controller")), md(sect(D / "METHOD_56.md", "## Controller", "## Phase 5.6 runner")), md(sect(D / "METHOD_56.md", "## Phase 5.6 runner", None)),
         "<h2>3. Fresh confirmation</h2>", fig(R / "figures/fresh.png", cap("fresh.png")), md(sect(D / "REPORT_56.md", "## 1.", "## 2.")),
         "<h2>4. Same trials, four controllers</h2>",
         video(R / "videos/same_repose.mp4", VCAP.get("same_repose.mp4", ""), "same_repose"), video(R / "videos/same_reorient.mp4", VCAP.get("same_reorient.mp4", ""), "same_reorient"),
         "<p class='small muted'>The outcome model's predicted versus simulated settled poses (the same frozen C_all model) are shown on the Phase 5.5b page: <a href='https://claude.ai/artifact/Tcy32oBdozr5yWFFRJfFgJ'>World-Model Error Diagnosis</a>.</p>",
         "<h2>5. Diagnosis from existing records</h2>", md(sect(D / "REPORT_56.md", "## 2.", "## 3.")),
         "<h2>6. Screen: single factors, combinations and the privileged ladder</h2>", fig(R / "figures/screen56.png", cap("screen56.png")), md(sect(D / "REPORT_56.md", "## 3.", "## 4.")),
         "<h2>7. Development set, placement panel and ablations</h2>", fig(R / "figures/dev55.png", cap("dev55.png")), fig(R / "figures/panel.png", cap("panel.png")),
         md(sect(D / "REPORT_56.md", "## 4.", "## 5.")), fig(R / "figures/transfer.png", cap("transfer.png")), fig(R / "figures/budget.png", cap("budget.png")),
         "<h2>8. Targeted data</h2>", md(sect(D / "REPORT_56.md", "## 5.", "## 6.")),
         "<h2>9. Where the learned controller still fails</h2>", md(sect(D / "REPORT_56.md", "## 6.", "## 7.")),
         "<h2>10. Limitations</h2>", md(sect(D / "REPORT_56.md", "## 7.", "## 8.")),
         "<h2>11. Recommendations</h2>", md(sect(D / "REPORT_56.md", "## 8.", "## 9.")),
         "<p class='small'>Follow-up (Phase 5.7): minimal data and model recipe, other tool–object combinations and a cross-category outcome model — see the <a href='https://claude.ai/artifact/P3scjEdmbkrbs44be5vzUj'>Phase 5.7 page</a>.</p>",
         "<h2>12. Reproduction</h2>", md(sect(D / "REPORT_56.md", "## 9.", None)),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_6 and docs/cross_effector_wm_5_6 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted Phase 5.5–5.7 code under scripts/v55, v55b, v56, v57 and src/opportunistic_play). "
         "Every number on this page comes from the trial records via REPORT_56.md / RESULTS_56.md; development-set results (Dev55, Screen56) were used for selection, confirmed claims rest on the fresh suites.</p></main>"]
    (A / "index.html").write_text("\n".join(x for x in H if x)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
