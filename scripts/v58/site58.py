"""Phase 5.8 results page (English) from verified records only: docs/cross_effector_wm_5_8/REPORT_58.md sections (figures referenced in the
report are inserted at their place with the report's italic caption), DECISION_58.md, results/phase_5_8/figures/*.png, results/phase_5_8/videos/*.mp4
(copied at native resolution, split into stream-copied <= 12 MB parts by the Phase 5.2 helper).
-> results/phase_5_8/artifact/index.html (+ videos/, figures/).   python3 scripts/v58/site58.py"""
import html, os, re, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_8"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_8")
S52.A = A; S52.VID = VID; S52.FIG = FIG; S52.PART_MB = 12
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read
REP = D / "REPORT_58.md"
SIDEBAR = ("Render-only replay of the logged simulation at 1.0× (30 fps, 3 frames per 0.1 s control tick); finished panels hold their last frame; 0.4 s white "
           "separators between rounds. Sidebar: method, goal and current 3D views, measured outcome, goal, decision / primitive / phase, object, tool and grasp, "
           "simulated tool (orange) and rail (green) contact forces, simulated time. The goal ghost appears only for position-scored goals.")
WMV = ("<b>Per-tick world-model predictions against the simulator</b> on 9 held-out validation candidates (never trained on; 3 face changes, 3 refinements, 3 other motions, "
       "chosen by a fixed sha256 order before rendering). Every row is one candidate in three synchronized panels: left the simulator's recorded rollout, middle the per-tick MLP "
       "(L1-MLP, mean of 3 members), right the per-tick DiT (L1-DiT, mean of 2 samples). Robot and tool replay their recorded poses in all panels; only the object differs. "
       "The models start from the planning-time state (the information available when the candidate is chosen) and roll out tick by tick until they predict the end of the primitive; "
       "after that their pose is held. Sidebar: per-tick rotation and centre-of-mass error against the simulator, predicted vs simulated tool-contact mode, loss probability. "
       "Several face changes are missed or predicted with the wrong landing face, matching the low face-change recall from the planning-time start (Section 3).")
CMPV = ("<b>Same development trials (smoke roots 696–707), six predictors, one controller.</b> Rows: outcome model (O), per-tick world model (L1), hybrid (H); columns: MLP (left), DiT (right). "
        "Roots by a fixed rule: the first two thirds where the hybrid DiT succeeded, then one third where it did not, in root order — a curated selection, not a success rate. " + SIDEBAR)
CONFV = ("<b>Fresh confirmation repose trials</b> (roots 672–695, run once) under the reference (top left), the outcome MLP (top right), the per-tick MLP (bottom left) and the outcome DiT "
         "(bottom right); outcome and per-tick models trained on the same 17 020 candidates. Roots by the fixed rule with the per-tick MLP as ordering arm (two thirds successes, then failures). " + SIDEBAR)
OVWV = ("<b>Per-tick world model (L1-MLP) + MPC on the fresh confirmation trials</b>: one column per task (reorientation, repositioning, repose), 6 synchronized rounds of distinct real "
        "counted trials. Per task the first non-successes (up to two, lost first) come last, after successes in root order; repositioning had no failure. Curated qualitative evidence; "
        "the rates are 19/24, 24/24 and 13/24 (Section 6). " + SIDEBAR)


def md_figs(text):
    """Markdown with the report's image lines rendered as figures (caption = the italic paragraph right after the image)."""
    out = []; lines = text.splitlines(); buf = []; i = 0
    while i < len(lines):
        m = re.match(r"!\[(.*?)\]\((.*?)\)", lines[i].strip())
        if not m:
            buf.append(lines[i]); i += 1; continue
        out.append(md("\n".join(buf))); buf = []; i += 1; cap = []
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i < len(lines) and lines[i].startswith("*"):
            while i < len(lines) and lines[i].strip():
                cap.append(lines[i].strip()); i += 1
        src = Path(m.group(2).replace("../../", "")); out.append(fig(src, html.escape(" ".join(cap).strip("*"))))
    out.append(md("\n".join(buf))); return "\n".join(out)


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(REP); status = next((l[len("Updated: "):] for l in rep.splitlines() if l.startswith("Updated: ")), "pending")
    H = [f"<title>World Model Gate</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.8 · held tool – wood block – 10 mm rail, plus four other tool–object combinations · simulation (ManiSkill / PhysX) · learned predictors + model-predictive control</p>",
         "<h1>Should the planner use a per-tick world model, a primitive outcome model, or both?</h1>",
         f"<p class='status'><b>Status.</b> {S52.inline(status)}</p>",
         "<p class='lead'>A robot arm holds a screwdriver and must reorient, reposition or repose a wooden block next to a rail within 24 decisions. Before each decision the planner scores "
         "about 30 candidate contact primitives with a learned predictor and executes the best one. This phase compares three predictors trained on the same 17 020 simulated candidates: "
         "an <b>outcome model</b> that maps a candidate directly to where the object settles, a <b>per-tick world model</b> that predicts object, tool and contact mode every 0.1 s and is rolled out "
         "to the end of the primitive, and a <b>hybrid</b> in which the world model vetoes candidates without viable contact and the outcome model ranks the rest — each as an MLP ensemble and as a "
         "diffusion transformer (DiT). It also tests four geometry inputs on other tools and objects. <b>Result:</b> at matched data the per-tick MLP (56/72) and the outcome DiT (56/72) beat the "
         "outcome MLP (46/72) on fresh trials, but no learned predictor reaches the Phase 5.7 reference trained on 5× more data (60/72), the hybrid does not help, and geometry inputs do not "
         "improve transfer. Phase 6 therefore plans with the outcome model (DiT candidate).</p>",
         "<div class='grid'>"
         "<div class='card'><b>Per-tick MLP world model, fresh trials</b><span class='ours'>56 / 72</span></div>"
         "<div class='card'><b>Outcome MLP, same data</b><span>46 / 72</span></div>"
         "<div class='card'><b>Outcome DiT, same data / hybrid DiT</b><span>56 / 53 of 72</span></div>"
         "<div class='card'><b>Reference (outcome MLP, all data)</b><span>60 / 72</span></div></div>",
         "<h2>The per-tick world model on fresh trials</h2>", video(R / "videos/overview_L1_MLP.mp4", OVWV, "overview_L1_MLP"),
         "<h2>1. Findings at a glance</h2>", md(sect(REP, "## 0.", "## 1.")),
         "<h2>2. Systems, data and splits</h2>", md(sect(REP, "## 1.", "## 2.")),
         "<h2>3. Predictors</h2>", md(sect(REP, "## 2.", "## 3.")),
         "<h2>4. Offline accuracy on held-out candidates (Gate A)</h2>", md_figs(sect(REP, "## 3.", "## 4.")),
         "<h3>Per-tick predictions against the simulator</h3>", video(R / "videos/wm_per_tick.mp4", WMV, "wm_per_tick"),
         "<h2>5. Closed-loop smoke test (Gate A)</h2>", md(sect(REP, "## 4.", "## 5.")),
         "<h3>Same trials, six predictors: repose</h3>", video(R / "videos/cmp_repose.mp4", CMPV, "cmp_repose"),
         "<h3>Same trials, six predictors: reorientation</h3>", video(R / "videos/cmp_reorient.mp4", CMPV, "cmp_reorient"),
         "<h3>Same trials, six predictors: repositioning</h3>", video(R / "videos/cmp_reposition.mp4", CMPV, "cmp_reposition"),
         "<h2>6. Geometry inputs on other tool–object combinations (Gate B)</h2>", md_figs(sect(REP, "## 5.", "## 6.")),
         "<h2>7. Fresh confirmation (Gate C)</h2>", md_figs(sect(REP, "## 6.", "## 6b.")),
         "<h3>Fresh repose trials: reference, outcome MLP, per-tick MLP, outcome DiT</h3>", video(R / "videos/conf_repose.mp4", CONFV, "conf_repose"),
         "<h2>8. Hypotheses and decision for Phase 6</h2>", md(sect(REP, "## 6b.", "## 7.")), md(sect(D / "DECISION_58.md", "## Decision", "## Hypotheses")),
         "<h2>9. Failures and limitations</h2>", md(sect(REP, "## 8.", "## 9.")),
         "<h2>10. Next steps</h2>", md(sect(REP, "## 9.", "## 10.")),
         "<details><summary>Training-loss curves of the per-tick models</summary>", fig(R / "figures/fig_train.png", "Training-loss terms of L1-MLP and L1-DiT (each family's own losses; absolute values are not comparable across families)."), "</details>",
         "<h2>11. Reproduction</h2>", md(sect(REP, "## 10.", None)),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_8 and docs/cross_effector_wm_5_8 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted "
         "Phase 5.5–5.8 code; file hashes in results/phase_5_8/manifests/phase6_config.json). Every number comes from trial records via REPORT_58.md. Full-resolution copies of all videos: interesting_results/58.</p></main>"]
    page = "\n".join(x for x in H if x); (A / "index.html").write_text(page)
    print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video", max((p.stat().st_size for p in VID.glob('*.mp4')), default=0) / 1e6, "MB largest")


if __name__ == "__main__":
    main()
