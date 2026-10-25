# Contact redistribution — how to run

Environment: conda `bball` (GPU PhysX + rendering) for everything below; `opman` runs the CPU-only parts.
Always `PYTHONPATH=src` from the repo root; long jobs through `scripts/guard/launch.sh` (see CLAUDE.md).

```bash
# Gate 1: task validity, finger geometry, jaw opening, oracle push (CPU, ~3 min)
python scripts/contact_redistribution/validate_cube_env.py
# Gate 2: synthetic teacher records, phase inference, human-video importer on the synthetic stand-in clips
python scripts/contact_redistribution/run_teacher_import.py
# Tool mode: YCB index, agent vs heuristic shortlist, grasp preflight (CPU)
python scripts/contact_redistribution/select_tool.py
# Gate 3/4: planner, four methods, held-out verification, videos (GPU, ~25 min per cuboid/effector)
scripts/guard/launch.sh cr_plan_c1_jaw 6G --env bball -- python scripts/contact_redistribution/plan_and_rollout.py --cuboid cuboid_01 --effector jaw --wall wall
scripts/guard/launch.sh queue-cr-plans 1G -- python scripts/guard/queue.py jobs/cr_plans.txt --parallel 1 --min-free-gb 6
# Gate 5: <= 12 demonstrations, BC, PPO variants (GPU)
python scripts/contact_redistribution/generate_student_demos.py --plans results/contact_redistribution/plans/cuboid_01_jaw_wall/plans.json --method functional --cap 12
python scripts/contact_redistribution/bc.py --demos results/contact_redistribution/demos/cuboid_01_jaw --out results/contact_redistribution/rl/bc/bc.pt
scripts/guard/launch.sh queue-cr-rl 1G -- python scripts/guard/queue.py jobs/cr_rl.txt --parallel 1 --min-free-gb 6
# DexCanvas (opman env: pyarrow, pandas, rtree): import one trajectory (record, phases, timeline, overlay), batch statistics, atlas, wrench screen
python scripts/dexcanvas/import_traj.py --shard 75 --row 89            # -> results/dexcanvas/traj_00009611/
python scripts/dexcanvas/batch_phases.py --shards 75 150 --per-shard 20 && python scripts/dexcanvas/batch_phases.py --plot
python scripts/dexcanvas/contact_atlas.py banana powerdrill cube2 bowl && python scripts/dexcanvas/wrench_screen.py
# Orientation goals (tumble) with the seven methods; clean template: jobs/cr_flip_v3c.txt
scripts/guard/launch.sh cr3c_cube 6G --env bball -- python scripts/contact_redistribution/plan_and_rollout.py --backend cuda --cuboid cube_dc1 --effector jaw --wall ledge --goal flip:x:-90 --K 1 --tag _K1c --teacher results/contact_redistribution/teacher/dexcanvas_9611 --methods functional functional_wrench task_informed wrench_informed goal_only trajectory_only direct_contact
# CPU PhysX re-verification of a selected plan (32 held-out starts) and batched-GPU replay clips
BDEX_WORKERS=8 scripts/guard/launch.sh cpuv 8G -- python scripts/dexcanvas/cpu_heldout.py results/contact_redistribution/plans/<run> wrench_informed
scripts/guard/launch.sh rerec 8G --env bball -- python scripts/contact_redistribution/rerecord_videos.py results/contact_redistribution/plans/<run>
# Aggregate + page (traces missing runs first): bash scripts/contact_redistribution/refresh_page.sh
python scripts/contact_redistribution/evaluate_baselines.py && python scripts/contact_redistribution/build_page.py
# Tests
PYTHONPATH=src:tests python -m pytest tests/test_cr_core.py -q
```

Outputs: `results/contact_redistribution/{gate1,teacher,tools,plans,demos,rl,page}`, `summary.json`.
Method (paper-style, with the math): `METHOD.md`. Results: `RESULTS_DEXCANVAS.md` (2026-10-25 session, every number), `RESULTS_ZH.md` (Chinese, all sessions),
status and next steps: `HANDOFF.md`. Human videos: see `VIDEO_ANNOTATION.md`. DexCanvas lives in `/home/yif/datasets/dexcanvas/` (12 shards + meshes).
Planner options added 2026-10-25: `--goal flip:<x|y>:<deg>`, `--methods functional_wrench task_informed wrench_informed`, `--starts N`, `--dist-max`, `--phases general`.
