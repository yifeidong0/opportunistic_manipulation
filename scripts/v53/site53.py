"""Phase 5.3 results page (English) from verified records only: docs/cross_effector_wm_5_3/{REPORT_53, RESULTS_53}.md sections, results/phase_5_3/
analysis/{dev,confirm}/table.md, analysis/confirm/figs/*.png, results/phase_5_2/wm/table_gate_eval.md, results/phase_5_2/mpc/{dev24,confirm96}/table.md,
results/phase_5_3/videos/*.mp4 (split into <= 14 MB parts). -> results/phase_5_3/artifact/index.html (+ videos/, figures/).   python3 scripts/v53/site53.py"""
import html, json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, "scripts/v52")
import site52 as S52

R = Path("results/phase_5_3"); A = R / "artifact"; VID = A / "videos"; FIG = A / "figures"; VID.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); D = Path("docs/cross_effector_wm_5_3")
S52.A = A; S52.VID = VID; S52.FIG = FIG
md, fig, video, sect, read, inline = S52.md, S52.fig, S52.video, S52.sect, S52.read, S52.inline


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def main():
    T = (J(R / "analysis/confirm/table.json") or {}).get("rows", {}); f = lambda a, k, d=2: f"{T[a][k]['mean']:.{d}f} ± {T[a][k]['sd']:.{d}f}" if a in T and k in T[a] else "–"
    css = S52.main.__code__.co_consts  # not used; keep the 5.2 stylesheet by reading it from the module source
    src = Path("scripts/v52/site52.py").read_text(); css = src[src.index('css = """') + 9:src.index('"""', src.index('css = """') + 9)]
    status = read(D / "REPORT_53.md").splitlines()[2][len("Updated: "):] if read(D / "REPORT_53.md") else "pending"
    H = [f"<title>Yield-Guided Pivot Play</title><meta name='claude:viewport-fit-sides' content='cover'><style>{css}</style><main>",
         "<p class='muted small'>Phase 5.3 · opportunistic tool-based manipulation · overnight iteration on play-data collection efficiency (box–screwdriver–step system)</p>",
         "<h1>How many stable face changes, contact transitions and orientations can play data cover per simulator tick, and which collector gets there?</h1>",
         f"<p class='status'><b>Status.</b> {html.escape(status)}</p>",
         "<p class='lead'>Starting from the Phase 5.2 staged collector, six development rounds (10,000-tick runs, two seeds each) tested transition targeting, stable-verified constructed sources, Go-Explore cell archives, route mixtures and (face, family) bandits. The decisive observation was the yield structure of this box: pivots complete 91–93 % of the time from the end face and 42 % via the edge flip from the broad side, but 3–13 % from the long narrow sides. A Thompson-sampling bandit over (source face, pivot family) with these yields as priors, executing the chosen pivot directly and spending the other half of its decisions on uniform play, raises the contact face-change rate 3.2× over the 5.2 collector at 40,000 ticks; a face-prior source selector with a cell archive gives the widest transition and orientation coverage. World models (scalar-token ensembles and the Phase 5 x0-DiT) and MPC panels on the same roots as Phase 5.2 test whether the data, or the model class, helps downstream.</p>",
         "<h2>1. Findings at a glance</h2>", md(sect(D / "REPORT_53.md", "## 0. Conclusions so far", "## 1. Method")),
         "<div class='grid'>"
         f"<div class='card'><b>Lying-to-lying contact face changes per 1,000 ticks (3 seeds × 40k; RESULTS §M, §O)</b><span class='ours'>0.82 ± 0.10 lying-source bandit (V12c)</span> · 5.2 staged 0.58 ± 0.15 · uniform 0.47 ± 0.19 · V11 0.61 · V9c 0.40 · V10u 0.26.</div>"
         f"<div class='card'><b>Contact face changes per 1,000 ticks, all faces (3 seeds × 40k)</b><span class='ours'>{f('V10u', 'contact face changes / 1k')} yield bandit (V10u)</span> · face-prior sources + cells (V9c) {f('V9c', 'contact face changes / 1k')} · 5.2 staged {f('Ours52', 'contact face changes / 1k')} · uniform {f('U52', 'contact face changes / 1k')} · coverage-only {f('Cov51R52', 'contact face changes / 1k')}.</div>"
         f"<div class='card'><b>Distinct contact transitions</b><span class='ours'>{f('V9c', 'distinct contact transitions', 1)} V9c</span> · V10u {f('V10u', 'distinct contact transitions', 1)} · staged {f('Ours52', 'distinct contact transitions', 1)} · uniform {f('U52', 'distinct contact transitions', 1)}.</div>"
         f"<div class='card'><b>Stable orientation cells (15°)</b><span class='ours'>{f('V9c', 'stable orientation cells', 1)} V9c</span> · staged {f('Ours52', 'stable orientation cells', 1)} · V10u {f('V10u', 'stable orientation cells', 1)} · uniform {f('U52', 'stable orientation cells', 1)}.</div>"
         f"<div class='card'><b>Object loss rate</b><span>{f('V10u', 'loss', 3)} V10u</span> · uniform {f('U52', 'loss', 3)} · staged {f('Ours52', 'loss', 3)} · V9c {f('V9c', 'loss', 3)}.</div>"
         "</div>",
         "<h2>2. The yield structure that drives everything</h2>", md(sect(D / "RESULTS_53.md", "**Yield structure", "## D.")), md(sect(D / "RESULTS_53.md", "## P. Parameter diagnostic", "## Q.")),
         "<h2>3. Complete play videos of the new collectors (every accepted transition, 16×)</h2>",
         "<p class='small'>Seed-0 confirmation runs replayed from the recorded shards at 16× with a white flash at every reset / restore; sidebar as in Phase 5.2 (charged ticks, route / stage, support face, contact mode, patch and pivot axis, novelty, rotation / translation, outcome). Nothing is cut.</p>",
         video(R / "videos/play_V10u_s0.mp4", "Yield bandit (V10u) — all accepted transitions of confirmation seed 0 (40,000 charged ticks, 16×).", "play_V10u_s0"),
         video(R / "videos/play_V13_s0.mp4", "Lying-source bandit + cell archive + moment-arm-filtered pivots (V13, the final collector) — all accepted transitions of confirmation seed 0 (16×).", "play_V13_s0"),
         video(R / "videos/play_V12c_s0.mp4", "Lying-source bandit + cell archive (V12c) — all accepted transitions of confirmation seed 0 (16×).", "play_V12c_s0"),
         video(R / "videos/play_V9c_s0.mp4", "Face-prior sources + cell archive (V9c) — all accepted transitions of confirmation seed 0 (16×).", "play_V9c_s0"),
         video(R / "videos/compare_s0.mp4", "Uniform play, the 5.2 staged collector, V9c and V10u (seed 0) synchronized by executed discovery ticks, 16×, with running orientation-cell and face-change counts.", "compare_s0"),
         "<h2>4. Confirmation results (three paired seeds × 40,000 ticks, against the Phase 5.2 collectors)</h2>", md(sect(D / "RESULTS_53.md", "## R. Confirmation of V13", "### I.5")), md(sect(D / "RESULTS_53.md", "## O. Confirmation of V12c", "### I.4")), md(sect(D / "RESULTS_53.md", "## M. End-face audit", "## N.")), md(sect(D / "RESULTS_53.md", "## G. Confirmation of V9c", "## H.")), md(sect(D / "RESULTS_53.md", "## J. Confirmation of V10u", "## K.")), md(sect(D / "RESULTS_53.md", "## L. Confirmation of V11", "### I.2")), md(sect(D / "RESULTS_53.md", "## S. Six-seed", "### K.7")), md(sect(D / "RESULTS_53.md", "### S.2", "### I.8")),
         fig(R / "analysis/confirm/figs/curves_confirm53.png", "Growth against charged ticks for the 5.3 collectors and the 5.2 references: orientation cells, stable face changes, signatures, effective signatures; one line per seed."),
         fig(R / "analysis/confirm/figs/support_matrix_confirm53.png", "Stable support-face transition matrices (source → destination face, all seeds pooled) per collector."),
         fig(R / "analysis/confirm/figs/orient_confirm53_support.png", "Every state of every run in the orientation-centric UMAP, coloured by support face; grey = union of all runs."),
         "<h2>5. Development rounds</h2>", md(sect(D / "RESULTS_53.md", "## B. Development round 1", "**Yield structure")), md(sect(D / "RESULTS_53.md", "## D. Development round 3", "## G.")), md(sect(D / "RESULTS_53.md", "## H. Development round 6", "## I.")), md(sect(D / "RESULTS_53.md", "## N. Development round 7", "## O.")), md(sect(D / "RESULTS_53.md", "## Q. Development round 8", "## R.")), md(sect(D / "RESULTS_53.md", "## T. Round 9", "### I.7")),
         "<h2>6. Downstream: world models and MPC on the same roots as Phase 5.2</h2>", md(sect(D / "RESULTS_53.md", "## I. World model", "## J.")), md(sect(D / "RESULTS_53.md", "## K. MPC", "## L.")), md(sect(D / "RESULTS_53.md", "### K.5", "### K.6")), md(sect(D / "RESULTS_53.md", "### K.6", "## S.")), md(sect(D / "RESULTS_53.md", "### K.7", "## T.")), md(sect(D / "RESULTS_53.md", "### I.7", "### S.2")), md(sect(D / "RESULTS_53.md", "### I.8", "### I.9")), md(sect(D / "RESULTS_53.md", "### I.9", "### K.8")), md(sect(D / "RESULTS_53.md", "### K.8")),
         video(R / "videos/mpc_same_trials.mp4", "Same root, goal and candidate pool for the uniform-data, 5.2 staged-data, V9c-data and V10u-data world models (2 × 2, synchronized, 1.0×); successes of the V10u model first, then failures; every common root of the panel is included.", "mpc_same_trials53"),
         "<h2>7. Failures and limitations</h2>", md(sect(D / "REPORT_53.md", "## 3. Failures", "## 4. Next")),
         "<h2>8. Reproduction</h2>", md(sect(D / "HANDOFF_53.md", "## Code", "## Resume")), md(sect(D / "HANDOFF_53.md", "## Resume", "## State")),
         f"<p class='muted small'>Built {os.popen('date').read().strip()}.</p></main>"]
    (A / "index.html").write_text("\n".join(H)); print(A / "index.html", round(sum(p.stat().st_size for p in VID.glob('*.mp4')) / 1e6, 1), "MB of video")


if __name__ == "__main__":
    main()
