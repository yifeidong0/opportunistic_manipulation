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

## 2026-10-27 09:00–09:40 — non-prehensile bowl: v6 negative, physics probe, v7 queued
- v6 (whole-motion cost, 32 × 8, fitted wall + projection): push_wall 7/12 mean-error, push_corner 0, spatula_wall 5, hook_wall 0, rod_wall 4 —
  **0/12 strict in all five**; largest rotation error 26–85° (the teacher tilts 52.9°): no student tilts the bowl. Measured wall contact on the
  nominal rollout: 0, 0, 0, 4 %, 15 % (push_wall 14 %) of frames. Not demo material.
- Teacher geometry: the bowl tips over its own base edge (rim radius 8.3 cm, base 5.1 cm, COM rises 2.6 cm; it passes over the edge only at 62°),
  so the tilt must be held; the top tips toward the side where the fitted wall stands, the rim reaches the wall (≤ 1 mm) at the peak.
- Physics probe (`scripts/gct/probe_bowl_wall.py`, jaw, yaw 150°, nominal start, one push over the whole motion; contacts chosen from geometry
  relative to the tipping direction, 32 rollouts): pressing the rim lip on the wall side (patch 91, down into the surface) tips the bowl to
  47–56° at the teacher's peak time (teacher 52.9°), the rim rests on the wall on 22–52 % of frames, the bowl slides 1.5–3 cm. Lifting under the
  far rim from outside: the jaw never reaches the contact (0 % robot contact). Pushing the far upper wall toward the wall: ≤ 14° tilt.
- Why the planner missed it: the screen rejects patch 91 at most keyframes — at the peak the jaw body overlaps the wall in the geometry check
  (0/13 roll angles pass), so no Viterbi sequence contains it (false rejection by module 2/3).
- All press-in probes ended "unsafe_force". Force trace: the no-tangent variant follows the tilt (14 → 53 → 59 → 4°) with 0.3–7 N and one
  single-step impulse of 126 N (rim hitting the wall); the variant with an upward tangent jams for real (66–150 N over ~40 steps).
- Changes (v7): `plan.py --probe-contacts K` (module 3b: one nominal single-push rollout per atlas patch, the K best join the CEM sequences;
  `probe.json` records each patch's cost and the fraction of keyframes the screen rejected it), `--unsafe-window 4` (force averaged over 0.2 s before
  the unsafe-force check; per-step check unchanged for all earlier runs), `fix_frac` (measured fixture-contact fraction) in every held-out row.
- Demo selection now requires ≥ 1/12 strict and, for wall / corner / stop students, measured fixture force; the bowl demo therefore shows only the
  two grasping plans until a non-prehensile plan tilts the bowl.
- Queued (front of `jobs/gct_main.txt`): _v7 for the eight bowl wall / corner / stop students and the six in-place cylinder students.

## 2026-10-27 09:55–10:40 — strict cost, YCB tools as mesh tools, slide-under approach
- v7 bowl results: push_wall chose a probe patch that does **not** tilt the bowl (12/12 mean-error, 0/12 strict, largest error 52–53°, no wall
  contact) — the cost rewards skipping the tilt (DTW squeezes the tilt into a few frames). push_corner, spatula_wall, hook_wall: spatula_wall
  is the first non-prehensile bowl plan with strict successes (2/12, largest error 28° and 29°, wall touched on 15 % / 3 % of their frames;
  probe patch 26); hook_wall 0/12 strict (40–57°, wall touched 11–75 %).
- `plan.py --strict-cost`: hinge terms at the strict limits, 3 × (largest rotation error − 30°)/10 + 3 × (largest position error − 5 cm)/2.
  v8 = v7 + strict cost (eight bowl students, six in-place cylinder students).
- YCB tools (user request: "pan to scoop the cylinder up against the wall"): `scripts/gct/build_ycb_tools.py` (ported from the basketball-step
  branch) builds convex collision parts for 033 spatula and 029 plate (scans) and a lid-free 027 skillet proxy (r 13.7 cm, rim 8.4 cm, 0.95 kg;
  the scan has its lid on). `effectors.YCB_TOOLS`: rigid mount on the TCP (pan and spatula at the handle, plate by a top-down rim pinch);
  working faces = clusters of the outer surface by position and normal (13–14 per tool); students pan / plate / yspatula × wall / corner.
- Slide-under approach (`--slide`, controller `_slide_under`): a contact on the object's underside while it rests on the table is approached
  edge-first along the table, the working face pitched 12° (leading edge on the table, face as a ramp), toward the nearest wall.
  `--tall-walls`: walls touch the start footprint and are higher than the reference path.
- Scoop tests (YCB spatula, cylinder, one underside contact, nominal start): with the fitted wall (10 cm away) nothing holds the cylinder;
  with the tall start wall the blade slides in along the table but meets the cylinder's vertical side above the table — it pushes and tips the
  cylinder over instead of wedging under its flat base. No lift (0–4 cm vs the teacher's 18 cm). Scooping an upright flat-bottomed cylinder
  probably needs it tipped first (a gap under the base), i.e. a two-contact sequence; queued the YCB students (v9) to let the probe and CEM
  search, without expecting a scoop.
- v8 push_wall (strict cost): the probe now ranks the tilting press-in patches first (66, 16); the plan tilts the bowl with real wall contact
  (34–71 % of frames, largest error 17–55°) but **all 12 held-out starts end in unsafe_force** (> 80 N over 0.2 s). Force trace: the robot force
  jumps 41 → 152 N within two control steps when the rim reaches the wall at the peak tilt (wall 97–114 N) — the bowl is clamped.
- `--comply` (opt-in, controller COMPLY_F = 20–40 N): fades lag compensation, look-ahead, press depth and the reference clock with the measured
  robot force, backs off 3 mm at 40 N. Replay (`scripts/gct/replay_plan.py`, nominal + 4 held-out): without 4/5 unsafe, largest error 16–42°;
  with the first version 4/5 unsafe; with clock gating 3/5 unsafe and worse tracking (39–110°): the force chatters 25 ↔ 100–160 N step to step
  (bowl wedged between the position-controlled jaw and the wall). Negative: a 20 Hz force-limited push does not hold a wedged object; not used
  in any queued run.

## 2026-10-27 10:40–11:25 — YCB cylinder students, v8 bowl, reproducibility of borderline plans
- YCB tools on the cylinder (v9; first runs had the large tool overlapping the object at reset → `env.START_LIFT_LARGE`, re-run as `_r`):
  spatula / plate / pan with a tall wall: **0/12 strict and 0/12 mean-error in all three; largest lift 0 / 1.5 / 0 cm** (teacher 18 cm); the
  cylinder stands against the wall (41–70 % of frames) but the tool reaches it on 12–36 % of frames. spatula_corner: same (0/12).
- v8 bowl (strict cost): push_corner follows the tilt (largest rotation error 19–27° in 8/12 starts, corner walls touched 18–40 %, no unsafe
  force) but ends 5–6 cm from the teacher's final position — the single pressing contact tilts the bowl and never drags it (teacher drags
  ~5 cm first): 0/12. spatula_wall 1/12 strict (v7: 2/12), push_stop 0/12 (no tilt, stop never touched).
- `plan.py --probe-hybrid` (v10): screened-sequence heads (e.g. a drag) + a probe contact (the tilt). push_wall: best hybrid 7.76 vs best single
  contact 12.52 (lower is better); CEM round 0 already 6/32 mean-error successes.
- **Reproducibility of borderline plans.** The held-out test runs in a pool whose workers reuse one simulator instance for many episodes. The
  v7 spatula_wall plan (2/12 strict in the pool) re-simulated in a fresh simulator: **0/13 strict** over all 12 held-out starts and the nominal
  start (largest rotation error 30–83°; the closest, start 2, 30° largest and 19° final). Contact-rich plans near the threshold are not
  bit-reproducible across simulator instances; strict counts of 1–2/12 are within that noise. Renderer: `--find-strict N` re-simulates
  candidate starts and renders only a start that is strict in its own simulator (`render_pending.py --demo` uses it), otherwise nothing.

## 2026-10-27 11:35–12:35 — v10 (probe hybrids): only the jaw works on the bowl; page v4
- v10 push_wall (jaw): drag (screened head) then press the near rim (probe contact): **10/12 strict, 12/12 mean-error** in the pool; **fresh-simulator
  re-test 11/13 strict** (`replay_plan.py --fresh`, one simulator per rollout); wall force on 16–73 % of frames; no unsafe force. Demo clip rendered
  from held-out start 8 (strict in the render simulator).
- v10 tools on the bowl (strict / mean-error / largest rotation error): spatula_wall 0/4 (28–63°, 7/12 unsafe — clamped against the wall),
  hook_wall 0/5 (33–69°), rod_wall 2/9 (28–65°; 2/12 is within simulator noise), spatula_corner 0/0 (30–54°, 4 unsafe), hook_corner 0/0 (26–63°),
  push_corner 0/0 (the single contact never drags the bowl, final 4.8–8.1 cm). Hybrids are rarely chosen for tools (their cost is higher).
- v8 for comparison: hook_wall 0/4, rod_wall 0/6, spatula_corner 2/2 (within noise).
- Page v4 published (feedback section §3.9, ball overlay clips re-rendered, curated demos, summary figure with planner variants).

## 2026-10-27 12:35–13:40 — YCB tools on the bowl (v11), in-place cylinder (v10); ball contacts annotated
- YCB on the bowl (strict / mean-error, largest rotation error): yspatula_wall 0/2 (30–76°, unsafe on several), plate_wall 0/0 (27–34° but all 12 unsafe,
  wall touched 0–3 %), pan_wall 0/6 (52–55°, never tilts), plate_corner 0/0 (53–56°), pan_corner 0/0 (52–57°, 9 failures), yspatula_corner 0/0 (23–73°, 6 failures).
  No YCB tool reproduces the bowl tilt.
- In-place cylinder with probe hybrids (v10): hook_wall 0/0 (cylinder knocked over: largest error up to 52 cm / 180°), rod_wall 0/0.
- Ball video contacts: per-finger annotation by eye (configs/gct/ball_contacts_annotated.json, 45 keyframes) replaces the rim heuristic (thumb
  never marked, fingers behind the ball marked); two keyframes corrected after a full-resolution re-check; page v4.1.

## 2026-10-27 16:30 — information ablation, two seeds (E1, E2 complete)
- Path-dependent teachers (ball, cylinder, bowl; 3 students each), strict rollouts seed 0 / seed 1 / pooled: goal 0/0/**0 of 216**, V 23/20/**43**,
  V + M 23/19/**42**, V + M + W 13/33/**46**. Plans with ≥ 6/12 strict: goal 0/18, V 4/18, V + M 4/18, V + M + W 4/18 (one-sided Fisher p = 0.05).
  Rollout level goal vs V p ≈ 2e-14 (starts of one plan not independent). V vs V + M + W p = 0.8.
- Cube (goal pose fixes the path): goal 48/72, V 38/72, V + M 26/72, V + M + W 50/72.
- **Seed 0's "W is harmful" does not replicate** (seed 1: V + M + W best). Plans are near all-or-nothing per seed: ball jaw V + M + W 0/12 → 11/12
  strict, bowl jaw V + M + W 2/12 → 12/12. E2 (video W vs planner W on the ball): 0/12 → 11/12 vs 4/12 (loose) → 0/12: seed-dominated, no conclusion.
- Page text (verdict, §3.6, §3.7, experiments, recommendation, action) rewritten accordingly.

## 2026-10-27 — fifth teacher: puck turned in the fingers (video/inhand-reorient-cylinder.mp4)
- Object (user): 75 mm × 45 mm, 200 g, "relatively low friction"; sim μ = 0.3 (assumed). Contacts (user): 3, sometimes 4, of four fingers; not annotated per frame.
- Tracker `scripts/gct/track_puck.py`: rim ellipse + hole angle, +380° CCW over 23.6 s, all frames; apparent tilt (median 10°, max 20°) treated as perspective, yaw-only reference + ≈ 4 cm drift. Overlay `scripts/gct/puck_overlay.py`.
- 17 plans, seed 0, tag `_p` (probe hybrids + strict cost), 12 held-out starts:
  - jaw_table V / V + M / V + M + W: 12/12 / 12/12 / 12/12 strict (one grasp, wrist twist +381°, largest rot error 14–16° mean); goal only 0/12 (idle; goal 21° from start).
  - jaw_table V re-run in fresh simulators: 14/14 strict (max rot 13–15°).
  - jaw_wall V + M 4/12 (grasp only, wall touched 6 frames — not a wall strategy).
  - All non-prehensile plans 0/12: push_table V +319° nominal but mean largest rot error 105°; V + M +211°; V + M + W +22°; push_wall +68°, push_corner +49°, push_stop +21°, rod_corner +37°, hook_wall +41°, hook_table 0°, spatula_wall +41°, spatula_table +26°.
- Render: visual-only light marker + side stripe added for dark objects (env.py) so the student's turn is visible; physics unchanged.
- Report §3.10, §3.3 row, verdict updated (also the stale ball "4 of 12" → 11/12 seed 1 / 0/12 seed 0).
