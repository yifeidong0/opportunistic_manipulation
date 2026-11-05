# Phase 2.12 failures and invalid runs

Updated 2026-11-05 16:28 CET. Counts are from `results/phase_2_12/e1_summary.json` and `e2_summary.json`; the page and `RESULTS_212.md` are built from the same files.

## Invalid or superseded runs (kept on disk, not counted)

| What | Why | Where | Fix |
|---|---|---|---|
| First E1 branch run (16:01-16:06) | The saved state was restored inside the rollout but not before the IK walk, so the arm started each walk where the previous branch left it; only 1-3 of 150 candidates executed per state | `results/phase_2_12/e1_invalid_no_state_restore/` | state restored at the start of every candidate (DECISIONS 5), snapshot s3 |
| First four E2 videos (16:17-16:23) | Camera fixed at the scene origin; the object drifted out of view | `results/phase_2_12/videos_superseded_cam1/` | shared, auto-framed camera per scene (DECISIONS 8) |

## Failure taxonomy of the transfer funnel (E1, new tool B, 24 states x 150 candidates)

| Stage | Lost | Owner hypothesis |
|---|---|---|
| no tool-specific waypoints (instantiation) | 1,555 of 3,600 (43 %); source tool 1,675 (47 %) | generic to the contact sampler (both tools); the atlas's top tip picks are lost here as often as random picks (25 vs 26 of 48) |
| IK infeasible | 399 of 2,045 instantiated | arm reach / tool pose |
| executed without contact | 58 of 1,646 | approach overshoot / object moved |
| contacted but no target mode | most branches slide (1,015) or barely move (none 320) | for tipping: state cannot tip (12 of 24 states have no tipping candidate at all) |

## Play (E2, seeds 1-2)

- The atlas's tip-targeted contacts never tipped in play: 0/43 executed (E), 0/55 (F). 42 of E's 43 were executed in decision states where none of the 8 labelled branches tipped.
- Only 6-10 of the 71-80 decision states per arm offered any tip (any labelled branch tipped).
- About 200 of every 1,000 play ticks exceed 45 N tool-object force in every arm (A 198, D 194, E 194, F 198): not arm-specific, recorded as a play-wide property of the Phase 2.10b rules.

## Open questions with an owner hypothesis

- Real atlas labels beat shuffled ones for wall contact in E1 (top-2 58 % vs 8 %) but not in play (E 15/34 vs F 18/31 targeted wall contacts realised). Hypothesis: both play atlases are re-calibrated online on the new tool's own outcomes (`Atlas.update`), which removes the shuffled control's handicap; test by freezing the atlas in a short E/F rerun.
- The intended contact point and the first tool-object contact differ by a median of 3.2 cm (new tool) and 4.0 cm (source tool): the atlas features describe the sampled contact, not the realised one.
