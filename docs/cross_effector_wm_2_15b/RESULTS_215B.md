# Phase 2.15b results — why more diverse play does not raise closed-loop success; tool-geometry primitives; 3×3 rollout mosaics

Updated 2026-11-07 18:21 CET. **Status: PARTIAL — A1 pom215 on the full matrix 891 / 1,080 (face-with-fixture complete, 208 pairs: +2.9 pp, p = 0.36 — null by the keep rule); A3 wedgeforce 243 (face-with-fixture 158 pairs: +1.9 pp), r1_wedge done (214 pairs: −2.8 pp); parent phase closed.** Built by `scripts/v215b/page215b.py` (commit f0c7272). Plan `PLAN_215B.md`; decisions `DECISIONS_215B.md`; parent phase `../cross_effector_wm_2_15/`. Records so far: ours215c 1080; ours215c_pom215 900; ours215c_wmonly 22; ours215c_wedgeforce 243; r1_wedge 330; ours215c_nowedge 90.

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
| ours215c-r1_m3h | 927, +0.2 [-1.7, +2.2] | -0.9 (315) | -3.4 (207), 10/17, p = 0.2478 | 16.9 / 20.3 % |
| ours215c_pom215-ours215c | 781, +1.5 [-1.8, +5.2] | +3.0 (298) | +2.9 (208), 18/12, p = 0.3616 | 18.8 / 15.9 % |
| ours215c_pom215-r1_m3h | 776, +0.6 [-3.2, +4.1] | +1.0 (298) | -1.9 (211), 12/16, p = 0.5716 | 18.0 / 19.9 % |
| ours215c_wmonly-ours215c | 22, +0.0 [+0.0, +0.0] | +0.0 (22) | +0.0 (22), 2/2, p = 1.0 | 18.2 / 18.2 % |
| ours215c_wedgeforce-ours215c | 213, +0.5 [-4.6, +4.8] | +0.5 (213) | +1.9 (158), 13/10, p = 0.6776 | 18.4 / 16.5 % |
| ours215c_wedgeforce-r1_m3h | 217, +0.5 [-2.6, +3.3] | +0.5 (217) | -0.6 (164), 10/11, p = 1.0 | 18.9 / 19.5 % |
| r1_wedge-r1_m3h | 296, -2.0 [-4.1, +0.0] | -2.0 (296) | -2.8 (214), 12/18, p = 0.3616 | 18.2 / 21.0 % |
| ours215c-ours215c_nowedge | 82, +1.2 [+0.0, +3.9] | +1.2 (82) | +1.9 (54), 4/3, p = 1.0 | 18.5 / 16.7 % |


### A2 — ranking regret on frozen candidate sets (held-out states)
**Phase 2.8c outcome model (pom/p) + world models** — regret in degrees of the top pick against the best realised branch of the same decision state; 'reach' = share of picks within 30° of the goal among the states where some branch reaches it. Goal kinds: `yaw` = goal within 25° of the current gravity direction; otherwise `I` (the state's sampling goal) or `H` (hindsight: a pose some branch of the state really reached) followed by the tipping-ease bin of the current rest pose (0.6 × height / support margin: `<1.2` flat, `1.2-2`, `>2` easy to tip). The predictor row `pom28` is the outcome model named in the heading.

| predictor | goal kind | n states | regret (deg) | reach | n (reachable) |
|---|---|---|---|---|---|
| random | I1.2-2 | 166 | 5.45 | 0.286 | 7 |
| random | H1.2-2 | 23 | 47.41 | 0.435 | 23 |
| random | yaw | 461 | 21.22 | 0.73 | 371 |
| random | H>2 | 63 | 71.53 | 0.27 | 63 |
| random | I>2 | 25 | 36.52 | 0.375 | 8 |
| random | I<1.2 | 128 | 2.8 | None | 0 |
| random | H<1.2 | 3 | 176.53 | 0.0 | 3 |
| oracle | I1.2-2 | 166 | 0.0 | 1.0 | 7 |
| oracle | H1.2-2 | 23 | 0.0 | 1.0 | 23 |
| oracle | yaw | 461 | 0.0 | 1.0 | 371 |
| oracle | H>2 | 63 | 0.0 | 1.0 | 63 |
| oracle | I>2 | 25 | 0.0 | 1.0 | 8 |
| oracle | I<1.2 | 128 | 0.0 | None | 0 |
| oracle | H<1.2 | 3 | 0.0 | 1.0 | 3 |
| pom28 | I1.2-2 | 166 | 3.49 | 0.714 | 7 |
| pom28 | H1.2-2 | 23 | 32.43 | 0.609 | 23 |
| pom28 | yaw | 461 | 11.9 | 0.879 | 371 |
| pom28 | H>2 | 63 | 63.83 | 0.349 | 63 |
| pom28 | I>2 | 25 | 36.18 | 0.25 | 8 |
| pom28 | I<1.2 | 128 | 1.59 | None | 0 |
| pom28 | H<1.2 | 3 | 176.72 | 0.0 | 3 |
| wm:results/phase_2_15/wm/w215c | I1.2-2 | 141 | 3.95 | 0.571 | 7 |
| wm:results/phase_2_15/wm/w215c | H1.2-2 | 23 | 45.09 | 0.478 | 23 |
| wm:results/phase_2_15/wm/w215c | yaw | 347 | 10.78 | 0.892 | 277 |
| wm:results/phase_2_15/wm/w215c | H>2 | 50 | 51.54 | 0.5 | 50 |
| wm:results/phase_2_15/wm/w215c | I<1.2 | 78 | 1.9 | None | 0 |
| wm:results/phase_2_15/wm/w215c | I>2 | 19 | 29.28 | 0.6 | 5 |
| wm:results/phase_2_15/wm/w215c | H<1.2 | 3 | 176.45 | 0.0 | 3 |
| wm:results/oplay210/wm/c5w | I1.2-2 | 141 | 3.25 | 0.571 | 7 |
| wm:results/oplay210/wm/c5w | H1.2-2 | 23 | 43.88 | 0.478 | 23 |
| wm:results/oplay210/wm/c5w | yaw | 347 | 11.03 | 0.888 | 277 |
| wm:results/oplay210/wm/c5w | H>2 | 50 | 53.07 | 0.5 | 50 |
| wm:results/oplay210/wm/c5w | I<1.2 | 78 | 1.19 | None | 0 |
| wm:results/oplay210/wm/c5w | I>2 | 19 | 26.59 | 0.4 | 5 |
| wm:results/oplay210/wm/c5w | H<1.2 | 3 | 176.67 | 0.0 | 3 |

**retrained outcome model (pom215) + w215c** — regret in degrees of the top pick against the best realised branch of the same decision state; 'reach' = share of picks within 30° of the goal among the states where some branch reaches it. Goal kinds: `yaw` = goal within 25° of the current gravity direction; otherwise `I` (the state's sampling goal) or `H` (hindsight: a pose some branch of the state really reached) followed by the tipping-ease bin of the current rest pose (0.6 × height / support margin: `<1.2` flat, `1.2-2`, `>2` easy to tip). The predictor row `pom28` is the outcome model named in the heading.

| predictor | goal kind | n states | regret (deg) | reach | n (reachable) |
|---|---|---|---|---|---|
| random | I1.2-2 | 166 | 5.45 | 0.286 | 7 |
| random | H1.2-2 | 23 | 47.41 | 0.435 | 23 |
| random | yaw | 461 | 21.22 | 0.73 | 371 |
| random | H>2 | 63 | 71.53 | 0.27 | 63 |
| random | I>2 | 25 | 36.52 | 0.375 | 8 |
| random | I<1.2 | 128 | 2.8 | None | 0 |
| random | H<1.2 | 3 | 176.53 | 0.0 | 3 |
| oracle | I1.2-2 | 166 | 0.0 | 1.0 | 7 |
| oracle | H1.2-2 | 23 | 0.0 | 1.0 | 23 |
| oracle | yaw | 461 | 0.0 | 1.0 | 371 |
| oracle | H>2 | 63 | 0.0 | 1.0 | 63 |
| oracle | I>2 | 25 | 0.0 | 1.0 | 8 |
| oracle | I<1.2 | 128 | 0.0 | None | 0 |
| oracle | H<1.2 | 3 | 0.0 | 1.0 | 3 |
| pom28 | I1.2-2 | 166 | 3.6 | 0.714 | 7 |
| pom28 | H1.2-2 | 23 | 36.49 | 0.652 | 23 |
| pom28 | yaw | 461 | 11.61 | 0.865 | 371 |
| pom28 | H>2 | 63 | 48.91 | 0.524 | 63 |
| pom28 | I>2 | 25 | 21.99 | 0.625 | 8 |
| pom28 | I<1.2 | 128 | 1.72 | None | 0 |
| pom28 | H<1.2 | 3 | 177.19 | 0.0 | 3 |
| wm:results/phase_2_15/wm/w215c | I1.2-2 | 141 | 3.95 | 0.571 | 7 |
| wm:results/phase_2_15/wm/w215c | H1.2-2 | 23 | 45.09 | 0.478 | 23 |
| wm:results/phase_2_15/wm/w215c | yaw | 347 | 10.78 | 0.892 | 277 |
| wm:results/phase_2_15/wm/w215c | H>2 | 50 | 51.54 | 0.5 | 50 |
| wm:results/phase_2_15/wm/w215c | I<1.2 | 78 | 1.9 | None | 0 |
| wm:results/phase_2_15/wm/w215c | I>2 | 19 | 29.28 | 0.6 | 5 |
| wm:results/phase_2_15/wm/w215c | H<1.2 | 3 | 176.45 | 0.0 | 3 |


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
