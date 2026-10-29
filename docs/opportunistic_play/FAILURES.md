# Failures, dead ends and credibility threats (kept, not buried)

Conclusion first: three engineering failures cost about an hour in total and changed the method; each is recorded here with the
measured symptom and the fix. Scientific negative results from the experiments are listed in RESULTS.md and summarised at the end
of this file once the runs finish.

## Engineering failures during the build (2026-10-29)
| # | Symptom (measured) | Cause | Fix |
|---|---|---|---|
| F1 | 300 and 600 ticks of play with **zero** robot–cube contact, although 136–194 ticks per episode were "approach" actions | the approach target was re-sampled every 2 ticks (no commitment), so navigation never converged; side approaches with gripper rotations of ±90° about the push axis put the gripper body below the table and were screened out | persistent intention until contact / arrival / 60-tick timeout; effector face chosen among those whose alignment keeps the approach axis near vertical, with the smallest rotation from the current pose; small psi only |
| F2 | TCP oscillated between z = 0.207 and 0.218 m above the target without descending | re-planned waypoint lists re-targeted the already-reached "hover" waypoint because the arm realizes only ≈ 60 % of a commanded delta per tick | skip waypoints within 12 mm / 0.1 rad; descend directly when the TCP is above the pre-contact pose; `REALIZE = 0.6` in the kinematic prediction |
| F3 | all 10 play collections were **OOM-killed by their own 3 GB unit cap at ≈ 5 600 ticks** (`anon-rss 3.1 GB`, kernel log 19:09–19:16) and the queue chain went on to train world models on the partial data | the collector kept every rendered video frame of every episode in memory until the end of the run (5 000 frames × 640 × 480 × 3 B ≈ 4.6 GB) | videos are written per episode and the frames freed; only every 4th episode is rendered; unit cap 4 GB; partial datasets moved to `results/oplay/_partial_oom/` (not used); collections restarted from scratch (≈ 25 min lost) |
| F4 | smoke-data world model worse than the no-motion persistence baseline at every horizon (1.5° vs 1.0° at one step, 1 500 transitions, 300 steps) | too little data for a 5-member ensemble; heavy-tailed inputs made the MLP extrapolate (one-step held-out median error 131° before input clamping) | inputs clamped to ±6 σ, outputs bounded by per-tick physical limits; verified the SO(3) composition path (true targets reproduce the next pose to 0.03°). The real test is the 10 000-tick datasets |
| F5 | replanning took 2.5 s for 128 candidates × 4 iterations × 5 members | the planner's cost built 7 680 scipy `Rotation` objects per replan; members were evaluated in a Python loop | vectorised geodesic cost; ensemble members stacked into batched matmuls (≈ 1 s on a loaded CPU, ≈ 0.35 s of it in the batched point encoder) |

| F6 | **v1 play never flipped the cube**: 10 000 ticks per condition, 8–12 % contact ticks, every episode kept its starting face up (seen in the clips by the user) | the intrinsic objective counted contact bins, not object poses; no primitive could tip the cube (a straight push at the top edge slides it; the jaw's long pads spread the contact over the side face); approach intentions ended at first contact so nothing was ever "dragged" | v2 objective: object-pose coverage (144 orientation bins, 24 resting states, flip transitions) as the primary bonus with expected-outcome scoring; press-and-drag family (verified: 4 mm press + 6 cm outward drag with descent tips the cube 90° for jaw, apple and box; a 10 mm press jams); intentions persist until their motion completes. Smoke (1 000 ticks): 24 flips, all six faces down, 28 % flat-bin coverage, 28 % contact ticks. v1 data kept as a baseline in `results/oplay/v1_contactbins/` |
| F7 | world model (v1 data, 800 steps) worse than persistence on held-out windows even after the input clamp (h5 2.9° vs 2.1°), also in no-contact windows | 90 % of transitions are a resting cube; the rebalanced (50 % moving) batches bias every output toward motion | learned motion gate (BCE on "cube moved"), hard-thresholded in rollouts; to be re-checked on v2 data |

| F8 | first CEM-MPC evaluations: no cube motion at all in 150 actions (best error = start error), every candidate with identical cost J = 3.92 | (a) the 1.5 s horizon cannot cover the approach from the 22 cm start height, so no candidate was predicted to touch the cube; (b) the learned TCP increment drifted 9 cm over 15 zero-action steps, so the predicted effector never reached the predicted cube | (a) goal-agnostic approach shaping in the cost (predicted effector–object distance at the horizon end, weight 2 per metre); (b) TCP predicted kinematically in rollouts (commanded delta × realized fraction), the learned residual is trained but unused. After the fix the planner reaches the cube within ~20 replans and predicts error reductions, but the real cube often moves less or the wrong way (model exploitation: predicted 50°, real 82° on one trial) — this gap is what the evaluations measure |
| F9 | replanning took 6.3 s with ten CPU jobs (eight minutes per trial) | 5 × 64–128 candidate rollouts of 15 steps with the 96-point effector encoder, three torch threads per job, ten jobs on 20 threads | CEM budget 64 × 3, four evaluation jobs at a time, low-value cells dropped |

## Known limitations that are design choices, not bugs
- Contact modes are kinematic inferences (PhysX reports normal impulses only). Labels carry a confidence; `unknown` is excluded from high-confidence coverage.
- Held YCB objects use convex hulls; the apple's stem dimple and the sugar box's slightly rounded edges are lost.
- Random-walk control (A0) starts from the same 22 cm TCP height as play: it is a control for "free-space flailing", not a strong exploration baseline.
- One play seed and one training seed per cell; 30 evaluation trials per cell. Rates carry Wilson intervals and no significance claims.

## Scientific negative results (measured)
- Learned-model CEM-MPC: jaw 1/30, teacher-model 0/30, horizon-30 0/30, play-proposal 0/15; box shared 2/30, separate 0/15; apple shared 2/15,
  separate 1/15, no-contact 1/15; Stage 3 cells 1–2/15; all no-model controls 0/30. The oracle-simulator MPC reaches the goals, so the
  learned model is the bottleneck (model exploitation under contact).
- Teacher contact prior: no effect on coverage or success → removed from the recommended pipeline.
- Transfer jaw → apple: censored (no arm above 3 successes); exploration-efficiency transfer could not be read from MPC success at this model quality.
- Box as effector: flips rarely in play (14 vs 93 for the jaw in 10 000 ticks) because its wide end face overhangs the cube; its world model
  is not better than persistence (the cube barely moves under the box).
