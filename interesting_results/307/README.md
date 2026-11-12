# Phase 3.7 artifact index (updated 2026-11-12 03:30 CET; page not yet published — publish when the machine is idle)

Phase 3.7 = dual-graph play (DG37), primitive-conditioned macro models (ensemble MLP / conditional diffusion), hierarchical depth-2 MPC (MPC37) and a bounded contact-feedback executor on top of the frozen Phase 3.6 controller. Outcome: negative on every gate (see docs/cross_effector_wm_3_7/REPORT_37.md).

| file | page section | source | notes |
|---|---|---|---|
| METHODOLOGY_AND_VALIDATION_37.md | one-page methodology | docs/cross_effector_wm_3_7/ | prospective plan, bilingual |
| gateB_scatter.png | "Can a macro model predict where a primitive leaves the object?" | results/phase_3_7/figures/gateB_scatter.png (scripts/v37/fig37.py) | 600 held-out segments; tick model vs two macro models |
| videos/cmp37_compare.mp4 (+ cmp37_manifest.json) | "Gate C — paired control": same SMOKE36 trial under frozen ours36 / ours36 + contact feedback / hierarchy (L2 ensemble), 10 rows | results/phase_3_7/videos/cmp37/ (plans37.py → mosaic36.py compare → video36.py grid) | 2670×480, 1.0× simulation speed, synchronised scenes, 0.4 s white separators, right sidebar with goal/now views and simulated force readouts; curated order, never a rate |

Artifact URL and version: to be filled at publication (results/phase_3_7/artifact/page.html built by scripts/v37/site37.py).
