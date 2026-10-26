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

# (W, V, M) stage (2026-10-25; opman env, CPU pool is the primary solver)
```bash
python scripts/contact_redistribution/wvm_check.py                      # P0: extraction checks + figure (results/wvm/p0_wvm_check.*)
python scripts/contact_redistribution/wvm_p1.py                         # P1: LP relaxation, false-rejection test, candidate figure
# P2: equal-budget ablation, one process per task and seed (eight arms); CPU pool, 12 workers
BDEX_WORKERS=12 scripts/guard/launch.sh queue-p2c-cpu 1G -- python scripts/guard/queue.py jobs/p2c_cpu.txt --parallel 1 --min-free-gb 10
python scripts/contact_redistribution/wvm_p2_summary.py                 # groups runs by family (_p2c, _p2ctight, _p2cg), Wilson CIs, curves
python scripts/contact_redistribution/perturb_check.py results/contact_redistribution/plans/<run> wvm_teacher_WVM --n 16 --workers 8
# P3: lying cylinder with a mesh atlas (no cylinder-specific rules)
python scripts/contact_redistribution/plan_and_rollout.py --backend cpu --workers 12 --cuboid cyl_dc1 --effector jaw --wall none --goal flip:z:90 --K 2 --atlas mesh:/home/yif/datasets/dexcanvas/assets/objects/cylinder1/mesh.stl:ry90 --teacher results/contact_redistribution/teacher/dexcanvas_82402 --methods wvm_task_WVM wvm_teacher_WVM goal_only
python scripts/contact_redistribution/wvm_p3_summary.py
# Demo clips (teacher replay | student), then the page
scripts/guard/launch.sh demo 6G -- python scripts/contact_redistribution/demo_video.py --shard 75 --row 89 --teacher results/contact_redistribution/teacher/dexcanvas_9611 --teacher-spec results/wvm/wvm_dexcanvas_9611.json --run results/contact_redistribution/plans/<run> --method wvm_teacher_WVM --backend physx_cpu --out results/wvm/demo_tumble.mp4
python scripts/contact_redistribution/build_wvm_page.py                 # results/wvm_site/index.html (+ media), manifest results/wvm/p4_video.json
```
# Report-driven page (2026-10-26)
```bash
python scripts/contact_redistribution/build_report_page.py          # docs/contact_redistribution/REPORT.md -> results/wvm_site/index.html (+ media)
python scripts/contact_redistribution/process_figures.py results/contact_redistribution/plans/<run> wvm_teacher_WVM --out results/wvm/fig/<name>
python scripts/contact_redistribution/compose_grid.py --out results/wvm/grid_x.mp4 --title "..." clip1.mp4:label1 clip2.mp4:label2
python scripts/contact_redistribution/e1_compare.py; python scripts/contact_redistribution/e3_summary.py
```
