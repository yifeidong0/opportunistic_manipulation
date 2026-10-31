# Full method — configuration behind the Phase 2.5 results (2026-10-31)

This document describes the complete pipeline exactly as it produced the latest best numbers: **460/600 (77 %) on 40 training held tools, 125/150 (83 %) on 10 unseen tools** (hybrid planner, 300 control steps, 5 starts × 3 goals per tool; `docs/cross_effector_wm_2_5/RESULTS.md`), and the Phase 2.4 in-domain reference 94/120 with two-stage proposals. Everything below is implemented in `src/opportunistic_play/`; numbers in brackets are the values actually used. Nothing in the pipeline reads tool or object names: selection, retrieval and conditioning use measured geometry and measured effects only.

## 0. Problem and setting
- Robot: xArm7 with a parallel-jaw gripper that **holds a YCB object as its effector** (the "tool"). The jaw stays closed on the tool; the task object is only ever moved by contact.
- Task object: 57 mm cube on a table next to a fixed step (15 mm high, 160 × 60 mm footprint, centre (−0.10, 0.11) m). Phase 2.7 swaps the cube for 12 YCB meshes.
- Control: 10 Hz Cartesian TCP increments (position step 0.03 m, rotation step 0.15 rad per unit command, realised partially per tick), simulated at 500 Hz in ManiSkill 3 / SAPIEN 3 (PhysX, CPU). A force reflex retreats when the robot force on the object exceeds a soft threshold and stops the trial at 80 N.
- Goals: a relative rotation of the object from its start pose: yaw90 (±90° about vertical), yaw180, flip90 (±90° about a horizontal axis). Success = geodesic orientation error ≤ 30° held for 3 consecutive control ticks with the object on the table (secondary: ≤ 15°). Budget: 300 control steps (30 s).
- Held tools: 50 usable YCB objects (one hull extent ≤ 80 mm fits the jaw, protrusion ≤ 220 mm, mass ≤ 1.5 kg, volume ≥ 20 cm³), mounted by a hull rule (smallest fitting extent along the closing axis, longest remaining extent along the approach axis, 30 mm of the tool inside the jaw). Split 40 training / 10 test by hull-shape family (round, box, cylinder, elongated, irregular from fill ratio, aspect and sphericity), near-duplicates removed (`scripts/p25_make_split.py`, `configs/oplay/split_2_5.json`).

## 1. Stage A — goal-free play (data collection)
Per training tool, one pass of 16 000 control ticks (`cli collect --config phase23_fixprop.yaml`, seeds 71 / 81), episodes of 200 ticks. The 29 tools added in Phase 2.5 were seeded with the libraries of the 11 training tools that already had Phase 2.2–2.4 play; test tools have no play at all.

**A1. Start states** (`play/starts.py`, `reset_mix`): object on the table away from the step (0.4), near the step (0.4), tilted against the step (0.2); the step position is jittered by ±3 cm in x and y each episode (`fixture_jitter`).

**A2. Generic contact-screw primitive** (`play/generic_primitives.py`). One parametrised primitive replaces hand-named skills. Parameters θ, all in the object body frame so a record transfers across object poses and tools:
- s: contact point on the object hull surface; a: approach direction (inward normal tilted up to ~45°); δ: contact depth along a; v: post-contact motion direction (mix of into-object and tangential, may have a vertical part); L: motion length; m_s: speed cap; (w, φ): optional effector rotation about a body axis during the motion; optional second leg (v₂, L₂) with mode {none, continue, maintain, recontact}; ψ: effector roll about the approach axis.
- Instantiation: a reachable tool orientation (tool axis pointing down, z < −0.7 in the world) is chosen, waypoints are built (free-space approach to a 25 mm standoff, then the contact motion), and a kinematic screen (workspace, table clearance 3 mm, fixture clearance) rejects infeasible θ. Pushes, presses, drags over edges, pivots, sweeps and fixture pushes are all points of this space; their effect is measured, never declared.
- Fixture-aware sampling (`p_fixture` 0.5): half of the sampled motion directions point into or along the nearest fixture face (read from scene geometry).

**A3. Exploration objective** (quality–diversity, `play/collector.py`). Each decision samples 48 candidate θ (15 % uniform), predicts their effect with the current effect library (kNN, A4) and scores novelty of: contacted object patch (s_c), expected resting-face / pose bin / environment-contact state (s_p), contact configuration (s_x), rotation direction (s_d), world-model disagreement (s_u), transfer novelty (s_tr), with a safety penalty (s_s: object lifted > 12 cm or displaced > 15 cm). The best candidate is executed as an *intention*: its waypoints run closed-loop until completed, stalled (no TCP progress), timed out (60 ticks) or stopped by the force reflex.

**A4. Effect library** (`play/effect_library.py`). Every executed intention is one record: θ, effector id, gravity direction in the body frame g_b, tool shape summary (protrusion, radius), the **measured effect** (rotation axis and angle in the body frame, body-frame translation dp_b, environment contact, resting-face change, peak force, ticks, status) and a contact graph (environment contact before/after, resting face before/after, fixture direction and distance in the body frame, tilt class). Records are binned by rotation axis (6) × angle (5–20–45–100°) × translation (1–4 cm) × environment contact; the library's kNN prediction (k = 8 over θ, g_b and shape) gives the expected effect of any θ for scoring and planning. Per tool, 16 000 ticks yield roughly 1 100–1 300 records with about 1 100 measured resting-face changes.

## 2. Stage B — cross-effector world model
`models/ensemble_world_model.py`, trained with `cli train-wm` on the GPU (`scripts/p22_train_gpu.sh`), W40 = 139 play datasets of the 40 training tools (Phase 2.2 G1–G4, Phase 2.4 G5, Phase 2.5 G6, plus the Phase 2.1 sequences of the 11 old tools), 6 704 episodes, deterministic train/validation split by episode-id hash (20 % validation).

**B1. Representation** (`models/features.py`, object body frame). Inputs per tick: gravity direction, object height, heights of the 8 hull support extremes, object linear/angular velocity, TCP position and rotation (6-D), TCP velocities, jaw gap, proximity (minimum signed distance of effector points to the object hull, fraction within 1 cm), nearest effector point, world x-axis in body frame, fixture slot (presence, centre, half extents, step-top height relative to the object), **contact tokens** for the three pairs robot / table / step (51 numbers: active flag, normal, impulse, mode one-hot over none / impact / sticking / sliding / pivoting / rolling / release / unknown) and the 7-D action. Effector geometry enters as a 96-point TCP-frame surface descriptor (points + normals + curvature) transformed into the body frame.

**B2. Conditioning** (`cond_mode both`): a *local* PointNet over the 16 effector points nearest to the object (offset to the nearest object surface point, point normal, object normal, curvature, signed distance) and a *global* pose-invariant PointNet over all descriptor points in the TCP frame. No tool-identity one-hot. A tool unknown to the checkpoint (new tool, grasp variant) gets its descriptor appended at load time (`ensure_effector`).

**B3. Network and targets**: ensemble of 7 independent MLPs, width 768, depth 3 (`phase24_wm_w768.yaml`), batched as one tensor. Output (47): object translation and rotation increment, next velocities, TCP residuals, jaw-gap change, 3 × 8 contact-mode logits, impulse magnitudes and a *motion gate* logit (a resting object with no contact stays exactly still). Loss: normalised one-step regression + mode cross-entropy + gate, plus an 8-step unroll loss (position / 2 cm, geodesic rotation / 0.1 rad) from step 600 on, every second step; Adam 1e-3 with cosine decay, batch 512 per member (bootstrap), 6 000 steps (~35 min on the GPU), checkpoints every 500 steps with resume.

**B4. Rollout** (`compose`): the object pose is integrated from the predicted increments in the body frame; the TCP follows the commanded increment kinematically and is *projected* out of the predicted object beyond a 4 mm penetration cap and kept above the table (`tcp_mode projected`); next-tick contact tokens are derived from predicted geometry and modes. Held-out one-step rotation error 0.59°, 5-step 2.32°, 15-step 6.36° (W40); the persistence baseline is far worse at 15 steps.

## 3. Stage C — skill-level MPC (the planner)
`planning/skill_mpc.py`, planner json of the final configuration:
`{"contact_match": true, "per_bin": 2, "abort_deg": 90.0, "w_library": 0.3, "horizon": 45, "w_brace": 1.0, "frac_brace": 0.3}` on top of the defaults (24 candidates, execute 2 ticks per decision, CVaR 0.4 over 7 members, w_U 0.15, done at 12°, stall after 6 ticks, no-progress penalty).

**C1. Proposals** (`propose_goal`, 24 candidates per decision):
- *Retrieval* (50 %): library records whose measured effect, applied at the current object pose, brings the object closest to the goal, with a bonus for the same tool, a preference for measured resting-face changes when the goal needs one, a penalty when the stored environment-contact state differs from the current one, and a **contact-precondition match** (`contact_match`): the stored fixture direction and distance in the body frame must match the current ones (+20 cost if the direction cosine < 0.7 or the distance differs by > 3 cm; +8 if the tilt class differs). At most 2 records per effect bin (`per_bin`) for diversity. Each retrieved θ is re-instantiated at the current pose; some are lightly perturbed copies.
- *Two-stage brace approach* (`frac_brace` 0.3, Phase 2.5 flip thread): when the remaining goal rotation has a horizontal-axis component ≥ 30° and the object is not touching a fixture, 30 % of the proposals are records whose measured **translation** moves the object toward the fixture with little rotation (`retrieve_for_translation`): move to a brace first, tilt afterwards.
- *Random* (30 %): fresh θ from the generic sampler for exploration.
- Records that were executed in this episode without effect are excluded (`failed`).

**C2. Scoring** (`_score`): every candidate's waypoint actions are rolled out in the world model from the first post-navigation waypoint over the horizon (45 ticks). Cost = reach-and-hold orientation cost (minimum goal error over the horizon + tail penalty, position out-of-bounds and lift-off risk) taken as **CVaR over the 40 % worst ensemble members**, + w_U × member disagreement, + proximity term (TCP near the object at the end), + no-progress penalty, + **library prior** (`w_library` 0.3 × the library-predicted goal error of the record, weighted by its probability of moving and penalised for predicted force near the 80 N limit), + **brace prior** (`w_brace` 1.0: while a horizontal-axis rotation is still needed and the object is away from every fixture, a clipped penalty on the predicted end distance to the fixture). "Hybrid" = this full cost; "library-only" = the library prior alone (no model rollout).

**C3. Execution**: the best candidate becomes the current intention and is executed closed-loop for 2 ticks before replanning (the intention persists across decisions until it completes, stalls or is replaced). Early abort on large error growth is disabled (`abort_deg` 90). At the goal the planner holds. The force reflex (`force_reflex: true`) retreats along the contact normal when the measured force exceeds the soft threshold.

## 4. Evaluation protocol (Phase 2.5)
- Fixed start set shared by all cells (resting face, yaw, xy offset; 5 starts) × 3 goal classes = 15 trials per tool; starts and goals are never used in play. 300 control steps per trial, videos every second tick.
- Training tools: hybrid on all 40 (600 trials), library-only on 2 per family (150). Test tools: hybrid and library-only on all 10 (150 each). Oracle rows (simulator ranking of the same proposals) are diagnostics only.
- Results and all failure modes are reported by hull family, protrusion and volume with counts; see `RESULTS.md`. Pages: 2.5 https://claude.ai/artifact/3CSbNfbv5j2AenJAcbDrts.

## 5. What changed since Phase 2.4 (and what did not)
Kept from 2.4: the planner settings found in the 2.4 sweeps (no early abort, library weight 0.3, horizon 45, brace prior), the 7 × 768 ensemble, contact-matched retrieval (2.3), fixture-aware play (2.3), the generic primitive and effect library (2.2). New in 2.5: two-stage brace-approach proposals, the 40-tool library and model, the descriptor fix for unknown tools, the hull-based split and family reporting. Rejected along the way (measured, kept as negatives): contact-phase executor, library growth by more play of the same kind, retrieve-and-refine, stagnation recovery, execution speed/depth scaling, moment-directed and fixture-share proposals, larger or flip-rich world models, a learned effect model in the library.

## 6. Reproduction (commands as run)
```
# play (one training tool)
python -m opportunistic_play.cli collect --config src/opportunistic_play/configs/phase23_fixprop.yaml --effector ycb:<id> --fixture step --teacher none --seed 81 --steps 16000 --out results/oplay25/play/g6/<id>/ds --wm-refit-every 0 --init-library <libraries of training tools>
# world model W40 (GPU)
bash scripts/p22_train_gpu.sh --config src/opportunistic_play/configs/phase24_wm_w768.yaml --dataset <139 training datasets> --out results/oplay25/wm/w40 --seed 0 --cond-mode both --effectors <50 ids>
# evaluation (hybrid, final configuration)
python -m opportunistic_play.cli eval-mpc --config src/opportunistic_play/configs/phase22_step.yaml --policy skill_hybrid --checkpoint results/oplay25/wm/w40 --effector ycb:<id> --fixture step --library <84 library files> --eval-seeds 5 --max-actions 300 --planner-json '{"contact_match": true, "per_bin": 2, "abort_deg": 90.0, "w_library": 0.3, "horizon": 45, "w_brace": 1.0, "frac_brace": 0.3}' --out results/oplay25/eval_test/hyb_w40_a300/<id> --video-every 2
```
Job files: `jobs/p25_play.txt`, `jobs/p25_wm.txt`, `jobs/p25_eval.txt` (generated by `scripts/p25_make_jobs.py`); all runs go through `scripts/guard/` (memory-capped systemd slice).

## 7. Baselines reported next to the method
| row | proposals | dynamics used for scoring | cost terms | needs |
|---|---|---|---|---|
| **hybrid (ours)** | retrieval + two-stage + random (24) | learned ensemble (7 members, CVaR 0.4, disagreement) | model cost + library prior 0.3 + brace prior | play data, measured state |
| library-only | same | none (library kNN prediction only) | library prior alone | play data |
| **sim-MPC** (`skill_sim`, added 2026-10-31) | same | open-loop SAPIEN rollout of each full action sequence from the saved state (single rollout) | identical to hybrid (no CVaR / disagreement) | privileged simulator state, exact tool and object physics |
| oracle (2.4 ladder) | same | closed-loop execution of each candidate in the simulator, realised cost | realised reach-and-hold cost | privileged simulator state |

sim-MPC isolates the learned dynamics: same proposals, same scoring, only the predictor differs. It is a ceiling for the model's dynamics and a deployability contrast, not a competing method: it requires the simulator state of the real scene and known physical parameters. Cells: `results/oplay25/eval_test|eval_train/sim_a300` (10 test tools + the 10 library-control training tools; `jobs/p25_sim.txt`); the page reports success and mean planning time per decision for all three rows. Planned follow-up: perturb friction, mass and tool geometry at evaluation time to test which predictor degrades faster.
