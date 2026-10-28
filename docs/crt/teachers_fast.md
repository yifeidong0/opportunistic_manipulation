# Human-speed teacher timing (opt-in variant, not used by v2)

**Verdict.** With the stored teacher parameters, an opt-in "fast" timing puts all 7 MANO teachers inside the DexCanvas
10th–90th percentile band for both peak and median wrist speed. Every task keeps nominal success, and robustness on the
8 standard noisy starts is the same or better (plate_flip 7/8 → 8/8, box_tip stored 7/8 → 8/8, ball_stairs 3/8 → 3/8,
others 8/8). The log dimensionless jerk (LDLJ) is inside the band for 4 of 7. **Main caveat:** the contact-role
abstraction (bdex.crt.modes) is tuned to the slow teachers. The role-phase sequence changes for 6 of 7 tasks, and
box_tip loses its "hand drives + table pivot" phase. Do not feed these teachers to the students without checking the roles.

The v2 experiment is untouched. The default timing is bit-identical to HEAD (checked on box_tip, tile_slot, ball_stairs,
plate_flip and bar_insert), the variant writes to `results/crt/teachers_fast/<task>`, and `results/crt/teachers` is
only read.

## What the variant changes

All settings are in `bdex.crt.teacher.TIMINGS["fast"]` and its `per_program` overrides. Select the variant with
`Runner(timing="fast")`, `CRT_TEACHER_TIMING=fast`, or `make_teacher.py --timing fast`.

| part | default (v1 / v2) | fast variant | why |
|---|---|---|---|
| palm drive | zero velocity target, so damping caps the hand at F_MAX / c = 0.5 m/s (measured 0.43) | velocity feed-forward of the commanded target, target interpolated over the 20 substeps; spring offset clamped as before, then spring + damping together clamped to F_MAX = 25 N / T_MAX = 2.5 N m | without it no timing change can exceed 0.45 m/s; free-space tracking error ≤ 2 mm at 1.1 m/s |
| feed-forward exceptions | – | none for target jumps > 1.6 m/s or 10 rad/s; none during act phases whose target comes from the measured object (steer, progress) | feeding the ball's own motion back into the push diverged (7 m/s, ball off the table) |
| reach | fixed T (1.0–1.4 s), stop at the stand-off pose, then the close's approach | duration from arc length (peak 1.0 m/s, 7 rad/s); one movement through the stand-off pose (0.25 m/s) decelerating onto the grasp pose; turn finished at 80 % of the transport | fewer stop-and-go submovements; a hand still turning at the stand-off sweeps its fingertips into the object |
| close | T | 0.6 T (squeeze only when blended) | |
| act (object following) | T · tscale | T · tscale · 0.5; lag tolerance of the clock × 2; target between path samples | a fixed lag in cm is a shorter delay at higher speed; an integer path index gives a staircase target that the feed-forward hand follows stop-and-go |
| release | 40 % open in place, 60 % back off | open in 0.2 s, back off at 0.6 m/s peak | |
| waits | T | 0.5 T between contact phases, 0.7 T final | |

Per-program overrides were tuned on the nominal start and the 8 noisy starts (`scripts/crt/timing_sweep.py`):
- **tip_grasp:** act 0.4. At 0.5 the pivot stays below 0.21 m/s and the median is 0.18.
- **roll_up (ball):** act 1.0, final wait 1.0, no blended close, close 1.0. The pushes were already at human speed
  (median 0.34). At act 0.8–0.9 the ball rolls off the far end of the landing. A blended close changes which noisy starts
  climb the second step. Only the free-space motion is faster.
- **edge_flip (plate):** the transport ends 4 cm farther back along the approach. The fingertips go under a 5 cm
  overhang, and the plain blended reach lifted the plate during the approach.
- **slot_pinchroll (tile):** act [0.3, 0.4, 0.4, 0.3, 0.3]. The drag and the two pushes are the slowest phases.

## Results (simulated, nominal start; robustness on the 8 standard noisy starts)

"current" means the stored v2 teachers (`results/crt/teachers`). `*` marks a value inside the DexCanvas
10th–90th percentile band (100 human trajectories with box-like objects). The full table is in
`docs/crt/results_humanlike_fast.md`.

| task | teacher | nominal | robust | duration (s) | peak wrist (m/s) | median wrist (m/s) | LDLJ | finger range (rad) | peak finger (rad/s) |
|---|---|---|---|---|---|---|---|---|---|
| DexCanvas band | | | | | 0.56 – 1.37 | 0.19 – 0.51 | -13.9 – -11.6 | 0.25 – 0.59 | 3.2 – 11.6 |
| box_tip | current | yes | 7/8 | 8.6 | 0.44 | 0.06 | -14.3 | 0.50 * | 8.8 * |
| | fast | yes | 8/8 | 3.9 | 0.71 * | 0.23 * | -10.9 | 0.50 * | 10.0 * |
| box_flip | current | yes | 8/8 | 14.2 | 0.44 | 0.10 | -16.1 | 0.55 * | 8.8 * |
| | fast | yes | 8/8 | 7.4 | 0.72 * | 0.22 * | -13.8 * | 0.54 * | 10.0 * |
| box_turn_air | current | yes | 8/8 | 11.4 | 0.44 | 0.07 | -15.1 | 0.55 * | 10.0 * |
| | fast | yes | 8/8 | 4.4 | 0.79 * | 0.28 * | -12.1 * | 0.52 * | 10.4 * |
| plate_flip | current | yes | 7/8 | 13.8 | 0.44 | 0.15 | -15.8 | 0.52 * | 4.9 * |
| | fast | yes | 8/8 | 8.7 | 0.89 * | 0.23 * | -14.0 | 0.52 * | 4.5 * |
| ball_stairs | current | yes | 3/8 | 8.6 | 0.45 | 0.34 * | -15.6 | 0.44 * | 3.5 * |
| | fast | yes | 3/8 | 7.8 | 0.90 * | 0.36 * | -13.7 * | 0.44 * | 3.5 * |
| tile_slot | current | yes | 8/8 | 25.7 | 0.43 | 0.09 | -19.0 | 1.02 | 6.4 * |
| | fast | yes | 8/8 | 13.8 | 0.81 * | 0.21 * | -17.7 | 1.02 | 7.2 * |
| bar_insert | current | yes | 8/8 | 15.9 | 0.42 | 0.09 | -16.1 | 0.40 * | 3.2 |
| | fast | yes | 8/8 | 8.5 | 0.87 * | 0.20 * | -13.0 * | 0.40 * | 4.2 * |

**Forces.** The palm drive force reaches but never exceeds 25 N / 2.5 N m (clamped by construction). The largest
hand-on-object contact force, palm and fingers together, is 20–32 N in the fast teachers. HEAD's default re-runs give
21–31 N (box_flip 31.7 vs 31.0, box_turn_air 30.1 vs 29.9).

## Caveats

1. **The role abstraction changes with speed.** `modes.track_contacts` uses absolute velocity thresholds (slip
   0.015 m/s, move 0.01 m/s), and `modes.phases` merges runs shorter than 0.3 s.
   - At the faster pivot of box_tip, the table edge flickers between pivot and support. The drive + pivot run lasts
     0.24 s and is merged away, giving `table:support | manip:drive + table:support | table:pivot | table:support`.
   - Other sequences mostly lose short guide / support flickers. box_turn_air's drive / support alternation in the air
     becomes one `manip:drive` phase.
   - Ball_stairs keeps its sequence.

   Using these teachers for the students needs time-scaled thresholds in `modes`, which is shared with v2 and was not
   changed here.
2. **The stored box teachers predate commit b381532 (release changes).** At HEAD the default timing re-records
   box_tip in 8.1 s (stored 8.6 s) with 8/8 robustness (stored 7/8), box_turn_air in 9.8 s (11.4 s) and box_flip in
   12.4 s (14.2 s), all with nominal success. ball_stairs re-records with the same duration but not bit-identically.
   tile_slot, plate_flip and bar_insert re-record bit-identically. Part of the "current → fast" box difference is
   therefore code drift. HEAD-default robustness is box_tip 8/8, box_flip 8/8, box_turn_air 8/8, plate_flip 7/8,
   ball_stairs 3/8, tile_slot 8/8, bar_insert 8/8.
3. **The robustness figures are in-sample.** The per-program settings were chosen on the same 8 noisy starts that are
   reported, and no held-out starts were run. The CEM parameters were tuned for the default timing and reused unchanged.
4. **Some median margins are thin:** bar_insert 0.197, tile_slot 0.209 and box_flip 0.217 against a band edge of
   0.186. LDLJ is outside the band for box_tip (-10.9, smoother than the human 90th percentile), plate_flip (-14.0, just
   below -13.9) and tile_slot (-17.7: five contact phases, each a rest-to-rest movement).
5. **Ball_stairs stays fragile** (3/8, the same starts as the default teacher). Its pushes are not faster.
6. **Finger range on tile_slot** (1.02 rad) is outside the band for both timings (two in-hand pinch-rolls).

## Reproduce

```
scripts/guard/launch.sh <name> 3G --wait -- python scripts/crt/make_teacher.py <task> --reuse --timing fast --video --workers 3
scripts/guard/launch.sh <name> 3G --wait -- python scripts/crt/humanlike.py --teachers results/crt/teachers_fast \
    --compare <current teachers dir> --md docs/crt/results_humanlike_fast.md --json results/crt/humanlike_fast.json
scripts/guard/launch.sh <name> 3G --wait -- python scripts/crt/timing_sweep.py <task> --set '{"act": 0.4}' --robust --save
```
`--reuse` reads the parameters from `results/crt/teachers/<task>/teacher.json` and re-measures robustness for the
variant. The variant's `teacher.json` records the timing profile, the per-start robustness and the largest palm drive
force and torque.
