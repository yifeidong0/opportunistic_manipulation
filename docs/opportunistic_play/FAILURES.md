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

## Known limitations that are design choices, not bugs
- Contact modes are kinematic inferences (PhysX reports normal impulses only). Labels carry a confidence; `unknown` is excluded from high-confidence coverage.
- Held YCB objects use convex hulls; the apple's stem dimple and the sugar box's slightly rounded edges are lost.
- Random-walk control (A0) starts from the same 22 cm TCP height as play: it is a control for "free-space flailing", not a strong exploration baseline.
- One play seed and one training seed per cell; 30 evaluation trials per cell. Rates carry Wilson intervals and no significance claims.

## Scientific negative results
(filled from the measured runs; see RESULTS.md)
