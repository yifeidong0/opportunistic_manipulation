# GCT stage — chronological results log (2026-10-26/27)

Authoritative report: `docs/gct/REPORT.md` (page https://claude.ai/artifact/3UtTTLpcHbiRZeUN94XTPv). Every number below comes from
`results/gct/runs/<teacher>/<student>/<arm>_s<seed>[_<tag>]/heldout.json`, collected by `scripts/gct/summarize.py` into `results/gct/summary.json`.

## 2026-10-26 evening: pipeline
- New package `src/bdex/gct` (objects, motion, reference, effectors, env GCT-v0, controller, planner, students); scripts in `scripts/gct`.
- Teachers: cube_tumble (DexCanvas traj_00009611), cyl_lift (traj_00082452), bowl_tilt (traj_00094789), ball_spin (video/inhand-reorient.mp4;
  tracker `scripts/gct/track_ball.py`: +351.5° tracked, +362.7° after SIFT loop closure; the camera faces the palm, palm mapped to the table).
- Smoke tests: cube grasp-rotate and push tumbles track within ~1 cm; ball pushes fail (a single pusher rolls the ball); the LP alone accepted "no
  contact" for the slow ball spin → drive condition added (robot wrench must do positive work along the reference twist when the object could rest).
- Bugs fixed on the way: read-only trimesh normals in SciPy (grasp runs crashed, re-run), MANO teacher render in a separate process (one SAPIEN render
  device per process), render frames as JPEG (a 4 GB render cap was hit), gripper-base collision points 2 cm spacing / tools 1 cm.

## 2026-10-26 21:30 – 2026-10-27 01:15: per-teacher students (11 students × 4 teachers)
- A (fixed depth) and C (force-regulated): see the per-student tables (REPORT §3.5). First five A runs used the single best rollout; all later runs
  use robust selection (mean of 4 noisy re-evaluations of the 6 best samples).
- Episode budget bug: the original budget (1.6× the time-scaled reference) cut off nominal rollouts — ball 14/15, cylinder 12/14, bowl 6/13, cube 0/16.
  Long budget (3×) from 00:30 for B and D.
- Strict success (largest DTW error ≤ 5 cm and 30°) added 02:10: the bowl's push and tool students pass the mean-error criterion but none tilts the
  bowl (largest error 35–58° vs the 55° tilt); only grasping plans reproduce the tilt (12/12 strict).

## 2026-10-27 01:40 – 03:50: information ablation seed 0 (force-regulated, long budget, tag _fl)
- Path-dependent teachers (ball, cylinder, bowl), strict rollouts: goal 0/108, V 23/108, V+M 23/108, V+M+W 13/108; plans with ≥ 6/12 strict:
  goal 0/9, V 2/9, V+M 2/9, V+M+W 1/9. Cube: goal 25/36, V 16/36, V+M 12/36, V+M+W 21/36.
- Ball (video teacher), jaw student: wrench found by the planner 4/12, video wrench as a target 0/12. The ball goal-only reference asks for no motion
  (the turn ends where it starts); an idle plan is evaluated (V score 0.05).

## 2026-10-27 04:00 – 06:50: contact recovery (D, tag _rc, long budget)
- Recovery helps the jaw students most (bowl jaw 12/12 strict, cylinder jaw 11/12 strict); paired with robust fixed-depth plans 44/156 vs 21/156
  held-out successes (better on 4 plans, worse on 2) — confounded with the longer budget.
- After D: cube 6 students ≥ 6/12 strict; bowl 7 students ≥ 6/12 mean-error but only the 2 grasping students strict; cylinder 2 (both grasping); ball 0.

## 2026-10-27 06:50 – 08:45: user feedback and non-prehensile students
- Ball overlay: MediaPipe fingertips were wrong on the palm-facing view → `scripts/gct/ball_overlay.py` draws skin-on-rim arcs; runs ≤ 40° are fingertip
  contacts (median 2 per frame), longer ones the palm. Reference contact points now come from these arcs (ball equator, ball frame).
- LP: jaw pads modelled as soft-finger contacts (1.5 cm torsional patch, as in the simulator) — the screen now proposes pressing on top of the ball and
  twisting. First result (pushes only, table): partial turn in training, 0/12 held-out (the ball rolls away).
- Renderer: three cameras (opposite the contact, high, side), per frame the one with most visible object pixels as the main view.
- Demo curation (`summarize.demo_selection`): grids and the reel show only plans with ≥ 1/12 strict or ≥ 4/12 mean-error successes; for the cylinder and
  the bowl, grasping plans are hidden when two non-prehensile plans work.
- Non-prehensile cylinder (tags _v2 fitted walls + projection onto walls, _v3 + projection onto the table, _v4 + merged segments, _v5 in-place swing):
  0/12 in all 18 runs so far (mean errors 8.5–34 cm). Diagnosis: fragmented contact sequences (≥ 85 % of steps in re-approaches before `--min-seg`),
  then the tipped cylinder rolls away; a carried object needs a grasp or a sustained friction pinch the plans do not achieve.
- Non-prehensile bowl (_v2): pushes with a wall 10/12 mean-error but 0/12 strict and the wall never touched — the tilt is skipped; `--max-cost` (largest
  error in the cost) and a larger search (32 × 8) running as _v6 for eight wall / corner / stop students.
