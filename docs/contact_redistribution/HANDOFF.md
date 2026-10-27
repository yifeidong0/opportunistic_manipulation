# HANDOFF — 2026-10-27 08:45 CET (GCT stage, supersedes every header below)

GCT stage: method `METHOD.md` §11, report `docs/gct/REPORT.md` (authoritative for page https://claude.ai/artifact/3UtTTLpcHbiRZeUN94XTPv, v3 published
04:00), log `docs/gct/RESULTS_GCT.md`, Chinese `RESULTS_ZH.md` §14, commands `README.md` (last section). Main results: cube 6 students ≥ 6/12 strict,
bowl and cylinder 2 each (grasping only), ball 0 (grasp-twist 4/12 mean-error); information ablation: teacher trajectory necessary where the goal does not
imply the path (0/108 vs 23/108 strict), M neutral, W harmful.
Running (queue `jobs/gct_main.txt`, manager `bdex-queue-gct-main19`, 3 parallel): _v6 non-prehensile bowl students (whole-motion cost, fitted walls),
_v6 in-place cylinder and ball students, then information-ablation seed 1 (_fl), then the rest of A. User feedback to honour (memory
`demo-feedback-gct.md`): demo shows only working plans with real contact; no wrong overlays; prefer non-prehensile wall/tool strategies for cylinder
and bowl; avoid occlusion. Next: when _v6 finishes, `python scripts/gct/render_pending.py --best-per-student`, reel, `bash scripts/gct/build_page.sh`,
publish with the media listed in the page; update `docs/gct/results_text.md` (narrative) by hand.

# HANDOFF — 2026-10-27 04:30 CET (GCT stage; supersedes every header below)

New stage: geometry-general contact transfer (`src/bdex/gct`, `scripts/gct`, report `docs/gct/REPORT.md`, log `docs/gct/RESULTS_GCT.md`, page
https://claude.ai/artifact/3UtTTLpcHbiRZeUN94XTPv built by `scripts/gct/build_page.sh`). Four teachers (DexCanvas 9611 tumble, 82452 cylinder,
94789 bowl, human ball video), 11 students each, four execution variants, information ablation (goal / V / V+M / V+M+W). Running: one queue
(`jobs/gct_main.txt`, manager unit `bdex-queue-gct-main11`, 4 parallel × 4 workers): D contact recovery, then ablation seed 1, then the rest of A.
After it finishes: `python scripts/gct/render_pending.py --best-per-student`, `python scripts/gct/grid.py reel --out results/gct/media/reel.mp4`,
`bash scripts/gct/build_page.sh`, publish `results/gct_site/index.html` with the media listed by `grep -o 'media/[^"]*' results/gct_site/index.html`.

# HANDOFF — 2026-10-26 11:15 CET (morning session; supersedes every header below)

Read `REPORT.md` first. New this morning: clips draw measured fixture forces (green arrows; `<clip>.json` per render) and captions state
whether a fixture is touched (several earlier "fixture" clips never touched it). **E6 extrinsic stop tumble** (`configs/contact_redistribution/
cube_stop.yaml`, `--config`, `--require-fixture`, `--lp-rising-push`, `--wvm-prior mixture`): 15 seeds × 2 variants: demonstration W+V+M 0.71 / 0.72
(with / without the fixture requirement) vs task 0.21 / 0.21, goal-only 0.59; paired vs task 25/2 (p = 6e-6), vs goal-only 10/5 (n.s.); summary `stop_summary.py` →
`results/wvm/stop_summary.json`. Grids recomposed (`jobs/compose_tumble.sh`, `jobs/compose_turn.sh`).
Running: one master queue `jobs/master.txt` (unit `bdex-queue-master4`, ≤ 2 jobs, ≥ 10 GB free; stop seeds 5–14 done): mp3 two-tumble seeds, oomd re-queues (tools, mp3 s1), pf15 s7–9. Do not start parallel queues next to it: five pools at once made systemd-oomd
kill five jobs. After it finishes: update REPORT §3.3 (two tumbles, tools, regulated planning), rebuild
(`build_report_page.py`) and publish to the same artifact.

# HANDOFF — 2026-10-26 05:10 CET (night session complete; all queues empty; supersedes every header below)

Read `REPORT.md` first (authoritative; page v37 generated from it). Tonight's measured additions: effector/fixture sweeps for both teachers;
family-balanced prior (no strategy change); two consecutive tumbles (0/3); E1 robust LP ranking (negative, 0.09 vs 0.18); stiffness diagnostic
(softer gains kill the press); E3 turn at a consistent 320-step horizon (goal-only 0.88 = demonstration 0.83 > task 0.38, p = 0.055);
E4 second tumble teacher 9610 over 20 seeds (0.145 vs task 0.055, p = 0.038; ≈ 9611). Tool diagnosis: minimal-force LP ranking anchors the
tool on a marginal contact. Next (per REPORT §8): force-controlled loading for the press (not gain reduction), contact-mode sequence search
for multi-phase tasks, tool-aware candidates with a force target, HOT3D / OakInk2 importer for more non-prehensile teachers.

Done tonight: sweep of effectors/fixtures for both teachers (jaw ≥ goal-only on every fixture; tools: demonstration arm 0/9, goal-only 5/9);
family-balanced prior (no strategy change); two consecutive tumbles (0/3); **E1 robust LP ranking: negative (0.09 vs 0.18)**; stiffness
diagnostic: softer gains kill the press. Grids: `grid_tumble.mp4` (5 strategies), `grid_turn.mp4` (7). E3 done (04:15): turn at a consistent 320-step horizon, ten seeds — goal-only 0.88, demonstration W+V+M 0.83, task W+V+M 0.38, mirrored 0.29;
demonstration > task (8/10, p = 0.055), = goal-only. REPORT.md §3.3 updated; all queues empty.

**Page standard (CLAUDE.md, 2026-10-26):** `docs/contact_redistribution/REPORT.md` is the authoritative research report (8 sections: verdict,
question, evidence, related work, alternatives, recommendation, decisive experiments, action plan); the page is generated from it by
`scripts/contact_redistribution/build_report_page.py` (left TOC, videos/figures as evidence, expandable blocks, cited links). Edit the report,
rebuild, publish to https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e with the media files listed by `grep -o 'media/[^"]*' results/wvm_site/index.html`.
`build_wvm_page.py` (process-story layout) is superseded.

Page is now a process story (v26): §1 one demonstration → many strategies (grid videos `results/wvm/grid_tumble.mp4`, `grid_turn.mp4`; manifests
`results/wvm/grids.json`, `strategies.json`), §2 pipeline with figures (`results/wvm/fig/*/atlas.png`, `cem.png`, `*_timeline.png`, `pipeline.png`),
§3 compact findings + collapsed tables, §4 data (`DATASET_ALTERNATIVES.md`) and next steps. Running: `queue-sweep` (effector/fixture sweep, both
teachers), then `queue-fam` (family-balanced LP prior, `--wvm-prior families`), then `queue-mp` (two tumbles = 180° about x, K = 2). After they
finish: `wvm_p2_summary.py` does not cover these tags; read `results/logs/sw_*.log`, `fam_*.log`, `mp_*.log` (`== arm ...` lines) and the run dirs
`plans/*_sw_s*`, `*_fam_s*`, `*_mp_s*`; render clips for successes with `demo_video.py` (CPU), compose grids with `compose_grid.py`, rebuild and
publish. Teacher rule: non-prehensile table-top demonstrations only (9611 tumble, 9625 pivot-turn).


Final numbers (all in `RESULTS_WVM.md`, page v19): tumble 20 seeds — teacher W+V+M 18/20 seeds, held-out 0.14; task W+V+M 15/20, 0.06; paired
held-out sign test p = 0.01; goal-only and mirrored 0/20 (H1 p = 2e-9). Same-object control (5.2 cm cube): teacher not better than task (0.03 vs 0.06),
the light cube's feasible set is wide. Yaw with the table-top teacher 9625 at 320 steps: teacher W+V+M 0.96 vs goal-only 0.85, task W+V+M 0.00,
mirrored 0.38 (200-step protocol truncates gentle plans: 0.29 / 0.53 / 0.00 / 0.01). 180° and cylinder unsolved by constrained arms.
Rules now in force: teachers = non-prehensile table-top demonstrations only; same-object control next to cross-object results; evaluate
yaw plans at 320 steps (and say which horizon). Still running: GPU replicate 180° seeds (`queue-p2c-yaw`), a wall-yaw clip with the teacher
W+V+M plan (`jobs/demo_wall_teacher.sh`). Next: 20 seeds for the yaw H2 test at 320 steps; a teacher search in more shards for other
non-prehensile categories; M per task class; wider pad or ledge for a robust tumble press.


User directions received 21:00 and in progress: (a) **teachers must be non-prehensile table-top demonstrations** (pushing, pivoting, reorienting) —
the in-hand turn 9596 is being replaced; cube/cuboid shards 275, 300, 425, 600, 625, 850 are being downloaded and scanned for table-top turns
(`results/dexcanvas/scan.csv`, filter z_max < 0.07, dz < 0.04, large rotation); the yaw teacher arms and the turn clips must then be redone with
such a teacher; (b) **same-object control**: `cube_dc2` (the 9611 teacher's own 5.2 cm cube) runs as the student object (`jobs/p2h_dc2.txt`,
chained after tumble seeds 10–19, `jobs/p2g_tumble.txt`); (c) all docs under `docs/contact_redistribution` updated to this state (METHOD §10,
PLAN / AUDIT / DESIGN / VIDEO_ANNOTATION / RESULTS_DEXCANVAS headers, README commands).

Read first: `docs/contact_redistribution/RESULTS_WVM.md` (chronological, every number), `RESULTS_ZH.md` §11, page https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e
(v13; builder `scripts/contact_redistribution/build_wvm_page.py`, clips via `results/wvm/p4_video.json`).
Main result (tumble, 10 seeds, 192 rollouts/arm, CPU): teacher W+V+M succeeds in 10/10 seeds (held-out 0.18), task W+V+M 7/10 (0.08), every other arm
0/10 — Fisher p = 5e-6 vs goal-only (H1 holds), p = 0.11 vs task spec (consistent with H2, not significant; ~20 seeds needed). Yaw 90°: goal-only best (0.53), V ≈ goal-only, M/W terms harmful.
180°: solved only by goal-only at K = 4, 64 × 12 (0.44). Cylinder (mesh atlas): pipeline runs, 0/3 seeds for all arms on both solvers.
Fixes made today: LP target = τ_min; pad-drag term; teacher spec adapted to the student object; force stop → orientation goals only; yaw drift
bound ≥ 6 cm; pool z-axis goal; demo multi-push end detection. Still running: GPU replicate `queue-p2c-yaw` (`_p2cg`, long). Next steps:
(1) ten more tumble seeds for H2 at p < 0.05; (2) M written per task class (allow contact breaks for yaw); (3) a wider pad or ledge for a
robust tumble press; (4) cylinder: candidates on the end faces, or roll-to-turn decomposition.

# HANDOFF — 2026-10-25 16:10 CET (WVM stage in progress; this header supersedes the 10:45 version below)

Read first: `docs/contact_redistribution/RESULTS_WVM.md` (every number of the (W,V,M) stage, chronological), `RESULTS_ZH.md` §11 (Chinese),
new page https://claude.ai/artifact/9fa8YZJc8KcD8X68VL6i6e (`results/wvm_site`, builder `scripts/contact_redistribution/build_wvm_page.py`).
Running queues (all under the guard): `queue-p2c-cpu` (180° seeds 1–2), then `queue-p2d-cpu` (yaw seeds 0,3,4; 180° seeds 3,4; tumble seeds 3,4;
one bigger 180° attempt), GPU: first-pass 180° → `p2-rerun-s0` → `queue-p2c-tumble` (GPU replicate `_p2cg`) and `queue-p3` (cylinder).
After they finish: `wvm_p2_summary.py`, `wvm_p3_summary.py`, `build_wvm_page.py`, publish to the artifact above (files in `results/wvm_site/media`).
Demo clips: `demo_video.py` (see RESULTS_WVM.md for the pipeline); `jobs/demo_180.sh <run> <unit>` renders a 180° clip when a run has a success.
Key findings so far: tumble — only LP-seeded arms succeed, teacher spec 3/3 seeds vs task 1/3; yaw — goal-only best, constraints neutral-to-harmful;
two fixes on the way (force stop → orientation goals only; drift bound ≥ 6 cm for yaw); 180° unsolved at pop 64 × 6.

# Handoff — contact redistribution (branch `contact-redistribution`), 2026-10-25 10:45 CET

This note replaces the 2026-10-24 21:30 handoff. Nothing is running. Full logs of the night: `RESULTS_DEXCANVAS.md` (English, every
number), `RESULTS_ZH.md` §10 (Chinese). Page: https://claude.ai/artifact/RudUPfmNgajjzfmUYr7F18 (version 34; republish from
`results/contact_redistribution/page/index.html`, new clips go in the `files` map as `media/<name>` → `results/contact_redistribution/page/media/<name>`).

## What was built tonight (all committed)
- **DexCanvas import** (`src/bdex/contact_redistribution/dexcanvas_import.py`, `scripts/dexcanvas/`): HF Dex-GEM/DexCanvas → object-centric
  TeacherRecord with measured forces, general phase analysis (any rotation axis, make/break, stick/slide), overlay videos, contact timelines,
  batch statistics (698 rotating phases). Dataset on disk: `/home/yif/datasets/dexcanvas/` (12 shards, 1.1 GB). No Rubik's cube in DexCanvas;
  the clean table-top demos are the cube2 tumbles traj_00009610/9611.
- **Orientation goals** (`--goal flip:<x|y>:<deg>`): success = geodesic error ≤ 10°; six world-aware faces, top-face pressing with a 3-D push
  direction (`elev`), a `ledge` fixture, objects `cube_dc1` and `bar_dc2`; success excludes unsafe impulses; **compliant arm gains** for
  orientation goals (config `robot.compliant`), **force-limited push waypoints** (`robot.push_force_stop` = 40 N).
- **Priors**: `functional_wrench` (teacher's measured drive wrench, goal-relative mapping), `wrench_informed` (quasi-static wrench screen,
  `src/bdex/contact_redistribution/wrench.py`, with the pad-geometry constraint), `task_informed` (functions from the goal, no teacher),
  `--starts N` (elite re-scoring), contact atlas for irregular meshes (`scripts/dexcanvas/contact_atlas.py`).

## Results that matter (GPU-verified, 32 held-out starts; v3c = compliant arm + force limit)
| tumble setting | wrench_informed (table / +ledge graph) | every other method |
|---|---|---|
| cube_dc1, ledge, K=1 | 0.44 / 0.47 | 0.00 |
| cube_dc1, plain table, K=1 | 0.38 | 0.00 |
| bar_dc2 (stand on its side), ledge, K=1 | 0.16 / 0.72 | 0.00 (teacher wrench 0.03) |
| cube_dc1, ledge, K=2 | 0.16 / 0.59 | 0.00 |
| cube_dc1, toward the robot, K=1 | 0.22 / 0.25 | 0.00 |

- Across the five settings the physics prior (no demonstration) is the only method that tumbles anything; the teacher-derived wrench prior and
  the function-label methods never do. The ledge is never touched by the successful plans; the +ledge/table difference is sampling variance.
- Sim-to-sim: the plain-table plan re-verified on CPU PhysX gives 0.25 (GPU 0.53 in the v3a run). CPU replays in the clips fail where they fail.
- Yaw task, multi-start CEM: splitting the population (16 plans × 4 starts) drops goal-only from 0.88 to 0.00; elite re-scoring changes nothing
  (cuboid_02 goal-only 0.00 at 6 iterations, 0.22 at 12). Search breadth is the binding constraint at 384 rollouts.

## Added 08:10–10:45 (second block of the session)
- **Evaluation caveat that changes the reading of the tumble results**: GPU PhysX results depend on the batch size (bar plan 0.72 / 0.63 / 0.25
  for 32 / 8 / 1 envs on the same seeds); CPU PhysX re-checks of the clean tumble plans: 0.00, 0.06, 0.00, 0.00 and 0.75 (toward the robot).
  Yaw plans transfer between solvers (cube open-table goal-only 1.00 on both), the edge press does not. Protocol: 32-env GPU number + CPU
  re-check side by side (`scripts/dexcanvas/cpu_heldout.py`, shown in the page table), clips recorded inside the 32-env batch
  (`scripts/contact_redistribution/rerecord_videos.py`; the successes reproduce there).
- **Diverse runs** (`jobs/cr_diverse.txt`): spatula / spoon / knife pressing the cube 0.03 / 0.00 / 0.00; bar stood on its end 0.00;
  population 128 0.03; second DexCanvas teacher (9610) 0.00; cube yaw corner functional 0.97 (table) / goal-only 1.00 / task-informed 1.00;
  bar yaw with wall: only task-informed wall graph 0.28; cube yaw open table functional 1.00 / goal-only 1.00 / task-informed 0.66.
  All ten DexCanvas overlay clips are on the page.

## What the demonstration contributed, honestly
The DexCanvas tumble showed the contact family (press the far top edge) and that the human presses down at 3–5 N; the same family and the
correct direction come out of a 40-line wrench screen with no demonstration, and the human's measured force direction (toward the centre,
nearly vertical, a 0.3 s flick) is wrong for a rigid pad. On the yaw task the demonstration was compute, not information; on the tumble it is a
hint that the physics screen reproduces. The reportable contribution is: effector-aware contact-family selection by a wrench screen + CEM in
physics, with the demonstration as a sanity check of the family. State it that way.

## Next steps (priority)
1. **Make the tumble robust across solvers**: the only plan that passes CPU PhysX is the toward-the-robot press (0.75). Population 128 did not
   help (0.03). Candidates: plan on CPU PhysX (PoolSim, 16 workers) or on a mixed batch of both back-ends; use the CPU re-check inside the
   CEM selection (score elites on CPU); a second phase that corrects the drift after the tumble; a lateral-drift penalty.
2. **Wrench screen as the proposal mechanism for all tasks**: run it on the yaw task (torque about z per unit push force with table friction)
   and use it in place of the teacher-based graph proposal; then the "functional" method is the screen + the demonstration's contact family.
3. **Irregular objects in simulation**: load DexCanvas meshes (bowl, cube2, banana) as convex-decomposed actors, run the contact atlas as the
   categorical, and test the bowl press (3.8 N predicted). Banana and drill are predicted infeasible by a single push: use them as negative cases.
4. **Agent in the loop** (not started): K from the teacher's rotating sub-phases, graph priority with reasons, push family from the wrench
   direction. **Data generation → distillation** (not started): see RESULTS_DEXCANVAS.md §5.
5. PPO stays off.

## Running jobs
Always through `scripts/guard/launch.sh` / `scripts/guard/queue.py`. GPU env `bball`; CPU/aggregation env `opman` (pyarrow, pandas, rtree
installed there; the planner envs do not need pyarrow). `bash scripts/contact_redistribution/refresh_page.sh` traces + aggregates + rebuilds.
Resume logic reuses `<method>_<graph>.json`; delete to recompute. Tumble queues: `jobs/cr_flip_v3c.txt` is the clean template.
