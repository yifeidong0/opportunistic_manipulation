"""Phase 5.7 results page (English) from verified records only (user request 2026-11-27 "where is 5.6 5.7 artifacts"):
docs/cross_effector_wm_5_7/REPORT_57.md sections, RESULTS_57.md (scripts/v57/res57.py, generated from trial records), results/phase_5_7/figures/*.png
(+ captions.json), results/phase_5_7/videos/*.mp4 (copied at native resolution, split into stream-copied <= 14 MB parts by the Phase 5.2 helper).
-> results/phase_5_7/artifact/index.html (+ videos/, figures/).   python3 scripts/v57/site57.py"""
import html, json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_7"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_7")
S52.A = A; S52.VID = VID; S52.FIG = FIG; S52.PART_MB = 12                                  # 12 MB target: stream-copy splits at keyframes, so 14 MB targets produced a 15.9 MB part (> 15 MB per-file limit)
md, fig, video, sect, read = S52.md, S52.fig, S52.video, S52.sect, S52.read
MOSAIC = ("2 × 3 mosaic, one panel per tool–object combination: a wood block + flat screwdriver, b wood block + knife, c foam brick + Phillips screwdriver (top row); "
          "d ink-cartridge box + large marker, e cosmetics box + adjustable wrench, f wood block + Phillips screwdriver (bottom row). Rail fixture identical in every panel. "
          "Each panel plays 9 distinct real counted trials (roots 200–207, three tasks) in 9 synchronized rounds at 1.0× simulation speed (30 fps, 3 frames per 0.1 s control tick), "
          "finished panels hold their final frame, 0.4 s white separators. Each panel shows successes first, then up to three failures (lost trials first). "
          "The selection is curated qualitative evidence, not a success rate; rates are in the table of Section 6. "
          "The goal ghost and tabletop marker appear only for position-scored goals (reposition, repose). Sidebar: method, combination, goal and current 3D views, measured outcome after the 30-tick hold, "
          "termination, goal, decision / primitive family / phase, object and mass, tool and grasp, task and root, simulated tool (orange) and rail (green) contact forces, simulated time. "
          "Every shown trial's replayed final state reproduces its record (replay check passed for all 54).")
J5V = ("<b>Joint MLP outcome model (J5)</b>, one 3-member MLP ensemble trained on 12 994 privileged-teacher candidates from each of combinations a–e, with the Ours 5.6 controller "
       "(24 decisions + stop; no simulator in the loop). Panel f is absent from its training data. Success on these trials: a–e 83/120 (6 lost), f 19/24. " + MOSAIC)
DITV = ("<b>Joint diffusion-transformer outcome model (DIT_J5)</b>, trained on the same data as J5 (2.89 M parameters; 8 sampled outcomes per candidate), same controller. "
        "Success: a–e 92/120, f 19/24. Of its 28 failures on a–e, 11 lost the object (J5: 6 of 37) and 17 ran out of decisions; the selection rule shows lost trials first among the failures. " + MOSAIC)
GEOV = ("<b>Privileged planner</b> (simulated outcome of every candidate, Ours 5.6 settings; an upper-bound diagnostic, not deployable) on the same combinations. "
        "Success: 21 / 21 / 21 / 22 / 18 of 24 on a–e, 24/24 on f. Panels d and f have fewer than three failures (d 7 successes + 2 failures, f 9 successes). " + MOSAIC)
CMP = ("Same fresh trials (Conf56, roots fixed by rule before rendering), four methods in 2 × 2 panels per root: top left Phase 5.5 (learned world-model ensemble + MPC, 24 decisions), "
       "top right Phase 5.5b (C_all outcome model + Phase 5.5 controller), bottom left <span class='ours'>Ours 5.6</span> (C_all + reachability check, refinement candidates, tolerance-aware cost, 2× pool, measured stop, 48 decisions), "
       "bottom right the privileged planner with the Ours 5.6 settings. Rule: the first two thirds of roots where Ours 5.6 succeeded, then one third where it did not, in root order. 1.0× simulation speed, synchronized, finished panels frozen, white separators. Curated selection, not a rate.")
DATAV = ("Training-data composition of the C_all outcome model (90 206 candidates): each panel re-executes one recorded training candidate exactly from its saved decision snapshot at 1.0×, "
         "one panel per data source × outcome (Phase 5.5 teacher, teacher with face-change goals, refinement-state seek, edge-state seek; refinement / other / face change / lost); "
         "the sidebar shows the measured pool shares (by source 52.1 / 22.1 / 19.2 / 6.6 %; by outcome other 60.3 %, refinement 27.8 %, face change 11.8 %, lost 4.2 %). Fixed selection rule (hash order, exact-replay check).")
WMV = ("Outcome-model accuracy of C_all on held-out candidates: each panel re-executes one held-out candidate exactly; the wireframes are C_all's predicted settled poses "
       "(blue: most likely landing face; green: pose given the true face, privileged). Rows: refinement, other motion, face change. Fixed-rule sample, not a rate "
       "(held-out medians: 4.6° refinement, 7.5° other, 89° face change; face-change AP 0.39).")


def cap(name):
    c = json.loads((R / "figures/captions.json").read_text()) if (R / "figures/captions.json").exists() else {}; return c.get(name, "")


def main():
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    rep = read(D / "REPORT_57.md"); status = next((l[len("Status: "):] for l in rep.splitlines() if l.startswith("Status: ")), "pending")
    H = [f"<title>Cross-Category Outcome Model</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.7 · held tools – box-like objects – 10 mm rail · simulation (ManiSkill / PhysX) · learned outcome model + model-predictive control</p>",
         "<h1>What is the smallest recipe that keeps the Phase 5.6 level, and does one outcome model serve several tools and objects?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>A robot arm holds a tool and must reorient, reposition or fully repose a box-like object next to a rail fixture within 24 decisions. "
         "A learned <b>outcome model</b> predicts, for every candidate contact primitive, where the object will settle, on which face, and whether it will be lost; the Phase 5.6 controller executes the best candidate. "
         "This phase (i) strips the recipe down to the data, model and controller components that matter, confirmed on 72 fresh trials; (ii) moves to five new tool–object combinations; and "
         "(iii) trains <b>one joint outcome model on all five</b>, compared with one model per combination at equal data on the same 120 trials. "
         "The joint MLP matches the per-combination models (83 vs 84 of 120); a joint diffusion transformer reaches 92/120 but loses the object more often (11 vs 6).</p>",
         "<div class='grid'>"
         "<div class='card'><b>Joint DiT, new combinations</b><span class='ours'>92 / 120</span></div>"
         "<div class='card'><b>Joint MLP / one MLP per combination</b><span>83 / 84 of 120</span></div>"
         "<div class='card'><b>Block-trained model, no new data</b><span>74 / 120</span></div>"
         "<div class='card'><b>Privileged planner</b><span>103 / 120</span></div></div>",
         "<h2>Learned joint models on the new tool–object combinations</h2>",
         video(R / "videos/geo_DIT_J5.mp4", DITV, "geo_DIT_J5"), video(R / "videos/geo_J5.mp4", J5V, "geo_J5"),
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_57.md", "## 0.", "## 1.")),
         "<h2>2. Minimal recipe (development set)</h2>", md(sect(D / "REPORT_57.md", "## 1.", "## 2.")),
         fig(R / "figures/data57.png", cap("data57.png")), fig(R / "figures/planner57.png", cap("planner57.png")),
         "<h3>What the training data contain</h3>", video(R / "videos/data_composition.mp4", DATAV, "data_composition"),
         "<h3>How accurate the outcome model is</h3>", video(R / "videos/wm_accuracy.mp4", WMV, "wm_accuracy"),
         "<h2>3. Fresh confirmation</h2>", md(sect(D / "REPORT_57.md", "## 2.", "## 3.")),
         "<h2>4. Phase 5.5, 5.5b, 5.6 and the privileged planner on the same fresh trials</h2>", fig(R / "figures/compare57.png", cap("compare57.png")), md(sect(D / "REPORT_57.md", "## 3.", "## 4.")),
         "<h3>Repose trials</h3>", video(R / "videos/cmp_repose.mp4", CMP, "cmp_repose"), "<h3>Reorientation trials</h3>", video(R / "videos/cmp_reorient.mp4", CMP, "cmp_reorient"),
         "<p class='small'>All 144 fresh trials of Ours 5.6, unselected: see the <a href='{P56}'>Phase 5.6 page</a>.</p>",
         "<h2>5. Other tool–object combinations</h2>", md(sect(D / "REPORT_57.md", "## 4.", "## 5.")), video(R / "videos/geo_overview.mp4", GEOV, "geo_overview"),
         "<h2>6. Cross-category outcome model</h2>", md(sect(D / "REPORT_57.md", "## 5.", "## 6.")),
         "<p class='small'>Videos of the joint MLP and the joint DiT on these combinations are at the top of the page.</p>",
         "<details><summary>All generated tables (trial records → RESULTS_57.md)</summary>", md(sect(D / "RESULTS_57.md", "## 1.", None)), "</details>",
         "<h2>7. Limitations</h2>", md(sect(D / "REPORT_57.md", "## 7.", "## 8.")),
         "<h2>8. Recommendations and next experiments</h2>", md(sect(D / "REPORT_57.md", "## 8.", "## 9.")),
         "<h2>9. Reproduction</h2>", md(sect(D / "REPORT_57.md", "## 9.", None)),
         f"<p class='muted small'>Built {os.popen('date').read().strip()} from results/phase_5_7 and docs/cross_effector_wm_5_7 (commit {os.popen('git rev-parse --short HEAD').read().strip()} + uncommitted Phase 5.5–5.7 code under scripts/v55, v55b, v56, v57 and src/opportunistic_play). "
         "Every number comes from trial records via REPORT_57.md / RESULTS_57.md. Full-resolution copies of all videos: interesting_results/56 and interesting_results/57.</p></main>"]
    page = "\n".join(x for x in H if x).replace("{P56}", os.environ.get("P56_URL", "#"))
    (A / "index.html").write_text(page); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
