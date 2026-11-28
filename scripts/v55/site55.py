"""Phase 5.5 results page (English) from verified records only: docs/cross_effector_wm_5_5/{REPORT_55, RESULTS_55, METHOD_55, HANDOFF_55}.md
sections, results/phase_5_5/figures/*.png (+ captions.json), results/phase_5_5/videos/*.mp4 (copied at native resolution; files above 14 MB are
split into stream-copied parts by the Phase 5.2 helper). -> results/phase_5_5/artifact/index.html (+ videos/, figures/).   python3 scripts/v55/site55.py"""
import html, json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_5"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_5")
S52.A = A; S52.VID = VID; S52.FIG = FIG
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read
VIDEOS = json.loads((R / "videos" / "page_videos.json").read_text()) if (R / "videos" / "page_videos.json").exists() else []


def cap(name):
    c = json.loads((R / "figures/captions.json").read_text()) if (R / "figures/captions.json").exists() else {}; return c.get(name, "")


def vids(section):
    return [video(R / "videos" / v["file"], v["caption"], Path(v["file"]).stem) for v in VIDEOS if v["section"] == section]


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(D / "REPORT_55.md"); status = next((l[len("Status: "):] for l in rep.splitlines() if l.startswith("Status: ")), "pending")
    H = [f"<title>Teacher-Bootstrapped Manipulation</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.5 · tool-based non-prehensile manipulation · screwdriver – wooden block – 10 mm rail · simulation (ManiSkill / PhysX)</p>",
         "<h1>A privileged simulator teacher trains two learners: which one turns the supervision into task success?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>A robot arm holding a screwdriver must reorient, reposition and repose a 1 kg wooden block on a table with a rail and a finite edge, using only pushes, yaw arcs and pivots. A simulator teacher that tries every candidate primitive in simulation solves most tasks; the question is whether its experience can be distilled into controllers that see only the current state: (A) a goal-conditioned Diffusion Policy that outputs robot commands directly, and (B) a learned dynamics model that a model-predictive controller uses to rank candidate primitives.</p>",
         *vids("top"),
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_55.md", "## 0.", "## 1.")),
         "<h2>2. Method</h2>", md(sect(D / "METHOD_55.md", "## Fixed system", "## Teacher")), md(sect(D / "METHOD_55.md", "## Teacher", "## Data stores")),
         md(sect(D / "METHOD_55.md", "## Route A", "## Route B")), md(sect(D / "METHOD_55.md", "## Route B", "## Evaluation protocol")), md(sect(D / "METHOD_55.md", "## Evaluation protocol", "## Evaluation panels")),
         "<h2>3. Sealed comparison (Test55)</h2>", md(sect(D / "RESULTS_55.md", "## Sealed comparison", None)), fig(R / "figures/test55.png", cap("test55.png")), *vids("test"),
         "<h2>4. Teacher improvement</h2>", md(sect(D / "RESULTS_55.md", "## Teacher", "## Route A: tiny-fit")), fig(R / "figures/teacher_dev55.png", cap("teacher_dev55.png")), *vids("teacher"),
         "<h2>5. Development comparison (Dev55)</h2>", md(sect(D / "RESULTS_55.md", "## Dev55 closed-loop", "## RecoveryDev55")), fig(R / "figures/dev55_all.png", cap("dev55_all.png")), *vids("dev"),
         "<h2>6. Route A: from tiny-fit to novel roots</h2>", md(sect(D / "RESULTS_55.md", "## Route A: tiny-fit", "## Route B: offline")), fig(R / "figures/dp_curves.png", cap("dp_curves.png")), fig(R / "figures/data_coverage.png", cap("data_coverage.png")), *vids("policy"),
         "<h2>7. Recovery from disturbed states</h2>", md(sect(D / "RESULTS_55.md", "## RecoveryDev55", "## Sealed comparison")), *vids("recovery"),
         "<h2>8. Route B: what the dynamics models predict</h2>", md(sect(D / "RESULTS_55.md", "## Route B: offline", "## Dev55 closed-loop")), fig(R / "figures/wmoff_dev55.png", cap("wmoff_dev55.png")), *vids("wm"),
         "<h2>9. Measurement contract (Gate 0)</h2>", md(sect(D / "RESULTS_55.md", "## Gate 0", "## Teacher")),
         "<h2>10. Limitations and next experiment</h2>", md(sect(D / "REPORT_55.md", "## 6.", None)),
         "<h2>11. Reproduction</h2>", md(sect(D / "HANDOFF_55.md", "## Key paths", "## Next steps")),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_5 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted Phase 5.5 code under scripts/v55 and src/opportunistic_play/phase55).</p></main>"]
    (A / "index.html").write_text("\n".join(x for x in H if x)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
