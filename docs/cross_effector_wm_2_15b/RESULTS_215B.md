# Phase 2.15b results — why more diverse play does not raise closed-loop success; tool-geometry primitives; 3×3 rollout mosaics

Updated 2026-11-07 12:52 CET. **Status: PARTIAL — A1/A3 evaluations, the ranking audit and the scoop smoke are running.** Built by `scripts/v215b/page215b.py` (commit 9c12a46). Plan `PLAN_215B.md`; decisions `DECISIONS_215B.md`; parent phase `../cross_effector_wm_2_15/`. Records so far: ours215c 657; ours215c_pom215 13; ours215c_wedgeforce 34; r1_wedge 133; ours215c_nowedge 90.

## Verdict
_Written after the decisive experiments are seen (pending)._

## Part A — the play → MPC gap
**Starting point (Phase 2.15):** the wedge family raised fixture-assisted face changes in goal-free play by +12 per session, but the planner, which draws 30 % of its proposals from the family on support-face goals, executed a wedge candidate in 2.6 % of decisions and in no successful trial (RESULTS_215, proposal funnel). The ranking — V pre-rank, then the Phase 2.8c primitive outcome model mixed with the world model — never puts the family first. Tests, one mechanism at a time:
- **A1 ranking by a stale outcome model**: outcome model retrained from scratch on the 2.15 play (`pom215`; DECISIONS 2–3) → `ours215c_pom215`; secondary `ours215c_wmonly` (world model alone).
- **A2 frozen-candidate audit** on held-out play states (pudding box and wood block, never seen by pom215 or V): the same 8 labelled branches of a decision ranked by each predictor against the realised outcomes (ranking regret; Phase 2.9 protocol `scripts/v2/regret29.py`).
- **A3 does the primitive deliver when executed?** `ours215c_wedgeforce` (wedge-dominated pool on support-face goals, no graph cache).

### A1 / A3 — paired closed-loop contrasts on the official matrix (face-with-fixture stratum is where the family can act)
| contrast (same trials, valid for both) | all: n, Δ pp [95 %] | face strata Δ (n) | face with fixture Δ (n), discordant A/B, McNemar p | rates A / B on face-with-fixture |
|---|---|---|---|---|
| ours215c-r1_m3h | 452, +0.9 [-2.2, +4.2] | +0.0 (149) | -5.2 (97), 5/10, p = 0.3018 | 15.5 / 20.6 % |
| ours215c_wedgeforce-ours215c | 9, +0.0 [+0.0, +0.0] | +0.0 (9) | — | — |
| ours215c_wedgeforce-r1_m3h | 9, +0.0 [+0.0, +0.0] | +0.0 (9) | — | — |
| r1_wedge-r1_m3h | 104, -2.9 [-5.6, +0.0] | -2.9 (104) | -5.6 (54), 3/6, p = 0.5078 | 18.5 / 24.1 % |
| ours215c-ours215c_nowedge | 82, +1.2 [+0.0, +3.9] | +1.2 (82) | +1.9 (54), 4/3, p = 1.0 | 18.5 / 16.7 % |


### A2 — ranking regret on frozen candidate sets (held-out states)
_Phase 2.8c outcome model (pom/p) + world models: not available yet._

_retrained outcome model (pom215) + w215c: not available yet._


## Part B — tool-geometry-indicated primitives (scoop / lever)
Rule of the repository: the method never branches on names; the agent indicates a primitive from the tool's collision geometry and category names appear only in tables. Descriptor rule: thin end = tip cross-section min extent ≤ 2.0 cm over the last 3 cm and protrusion ≥ 6 cm.

| held tool | protrusion (cm) | tip cross-section min × max (cm) | thinnest 2-cm slab (cm) | bounding box (cm) | thin end (rule) |
|---|---|---|---|---|---|
| 013_apple | 4.6 | 7.2 × 7.4 | 3.1 | 7.6 × 7.2 × 7.6 | no |
| 004_sugar_box | 14.8 | 4.5 × 9.5 | 3.2 | 9.6 × 4.9 × 17.8 | no |
| 040_large_marker | 9.2 | 2.0 × 2.0 | 1.9 | 2.0 × 2.0 × 12.2 | yes |
| 030_fork | 16.8 | 1.4 × 2.6 | 0.8 | 2.7 × 1.6 × 19.8 | yes |
| 007_tuna_fish_can | 5.7 | 3.4 × 8.2 | 3.2 | 8.7 × 3.4 × 8.7 | no |
| 031_spoon | 16.7 | 2.0 × 4.0 | 1.0 | 4.2 × 2.3 × 19.7 | yes |
| 050_medium_clamp | 5.6 | 2.5 × 7.8 | 2.0 | 7.9 × 2.7 × 8.6 | no |
| 043_phillips_screwdriver | 18.8 | 3.5 × 3.6 | 2.0 | 3.6 × 3.5 × 21.8 | no |
| 042_adjustable_wrench | 17.4 | 1.5 × 5.9 | 0.9 | 6.0 × 1.5 × 20.4 | yes |
| 005_tomato_soup_can | 7.3 | 6.9 × 6.9 | 3.2 | 6.9 × 6.9 × 10.3 | no |
| 056_tennis_ball | 3.8 | 6.7 × 6.7 | 3.2 | 6.8 × 6.7 × 6.8 | no |
| 044_flat_screwdriver | 18.7 | 3.5 × 3.6 | 1.8 | 3.6 × 3.5 × 21.7 | no |
| 065-a_cups | 3.3 | 5.8 × 5.9 | 3.2 | 5.9 × 5.9 × 6.3 | no |
| 026_sponge | 8.2 | 2.0 × 8.0 | 0.9 | 8.1 × 2.0 × 11.2 | no |
| 011_banana | 16.9 | 3.0 × 5.5 | 1.0 | 7.0 × 3.8 × 19.9 | no |


**Finding that bounds the family (DECISIONS 4):** every held tool is simulated as the convex hull of its collision mesh, so a spoon's bowl is a 2 cm slab and nothing can hook under an object's bottom edge. The family was implemented as a friction lever (lowest feasible contact on the near face, arc about the fixture edge). Smoke outcomes:

| smoke scene (seed 99, up to 2 scenes × 12 decisions) | status | decisions | branches by family (top 5) | scoop branches: onsets / face changes / fixture contact | scoop peak tilt (deg) | wedge branches: onsets / face changes |
|---|---|---|---|---|---|---|
| t03-BlackBlack_Nin-ii | COMPLETE | 12 | pivot 23, wedge_push 22, cov 11, geo 8, arc 7 | 0: 0 / 0 / 0 |  | 27: 7 / 4 |
| t05-008_pudding_bo-ii | COMPLETE | 12 | arc 53, geo 17, wedge_push 12, cov 7, pivot 7 | 0: 0 / 0 / 0 |  | 12: 3 / 0 |
| t08-Guardians_of_t-iii | COMPLETE | 12 | wedge_push 27, arc 26, cov 23, pivot 10, geo 7 | 0: 0 / 0 / 0 |  | 27: 0 / 0 |


## Part C — 3×3 rollout mosaics (slim style)
Rows reorientation / reposition / repose; columns in-domain / one held-out axis / all held out; per panel successes that finished by tick 400, then failures (first 200 ticks); slim sidebar (category names, trial id and held-out tags, goal type, measured status, tick) and thin force arrows with magnitudes.

## Reproduction
`HANDOFF_215B.md`. Records: `results/phase_2_15/mpc/<ctrl>/official_t600/` (variants), `results/phase_2_15b/audit/`, `results/phase_2_15b/smoke/`, `results/phase_2_15b/videos/`.
