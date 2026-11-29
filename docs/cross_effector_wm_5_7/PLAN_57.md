# Phase 5.7 plan: minimal recipe, other geometries, then cross-category

Created: 2026-11-27 04:35 CET, before any Phase 5.7 result. User request (04:25, paraphrased from Chinese): as fast as possible, determine the minimum data fraction, collection method, simplest planner composition and model type / size that still reach the Phase 5.6 fresh-suite level (111/144); test whether a diffusion transformer reaches similar performance; test whether randomly chosen other tool–object–fixture combinations (other box and screwdriver geometries) reach similar performance; if all hold, fix the method and then collect large cross-category data and train a cross-category world model. Also: videos of the MPC rollouts including all 144 fresh trials (slightly accelerated), a performance comparison of Phase 5.5, Phase 5.6 and the near-perfect privileged controller, play videos showing the play-data proportions, and world-model prediction-accuracy videos. If time allows: a cross-category world model on about five combinations (fixture shape and position fixed; tool and object types change; equal data per combination), in-domain performance against one world model per combination.

Paper context: paper/main.tex is due about 2026-12-03; the user asked for efficient exploration and only the necessary videos.

## Starting point (Phase 5.6, verified)

Ours 5.6 controller (reachability check, multi-scale refinement candidates, tolerance-aware cost, 2× pool, measured stop) with the frozen C_all model: fresh suites 111/144 vs C_all 69/144; privileged planner with the same settings 132/143; the original 24-decision budget is sufficient (Dev55 58/72 = 48-decision version).

## Items, hypotheses and decision rules

1. **Minimal data and model (running).** Same controller (24 decisions + stop) with models trained on: 5 / 10 / 25 / 50 % of the decision groups (all sources); teacher data only (old + T1flip, 37 k), Phase 5.5 teacher groups only (20 k), seek data only (edge + refine, 53 k); one ensemble member; a small (128 × 2) and a large (1024 × 4) MLP. Dev55 72 each (reference 58/72). Rule: the minimal recipe is the smallest data / model whose Dev55 success is within 3 of the reference with no more losses; it is then run once on a NEW fresh suite (Conf57) against C_all and Ours 5.6 (the same suite).
2. **Simplest planner composition (running).** One component removed from the final controller at the original budget with stop: no reachability check, no refinement candidates, no hinge cost, no 2× pool, and stop only. Same rule (within 3 of 58/72, no more losses).
3. **Videos.** All 144 fresh trials of Ours 5.6 (and C_all on the same trials) as an accelerated mosaic with the playback speed stated on screen (user request overrides the 1.0× default for this video only); Phase 5.5 / 5.6 / privileged comparison figure and same-start video; play-data proportion video; world-model prediction-accuracy video.
4. **Other geometries.** Add a few other box-like objects and other tools (catalogue assets with existing collision decompositions and tool files), fixture unchanged. First the privileged planner with the Ours 5.6 settings (no learning; tests whether the candidate generator and cost transfer), then learned models with collected data.
5. **Diffusion transformer.** Train a DiT on the same data and inputs as C_all and run it under the same controller; compare with the MLP ensemble at matched data.
6. **Cross-category world model (if time).** About five tool–object combinations, fixture shape and position fixed, equal data per combination; one joint model vs one model per combination, in-domain closed loop and offline.

All Phase 5.7 closed-loop evaluation uses scripts/v56/mpc56x.py (verified reproduction of C_all at default flags). Outputs results/phase_5_7; docs docs/cross_effector_wm_5_7; code scripts/v57; resume `bash scripts/v57/resume57.sh`.
