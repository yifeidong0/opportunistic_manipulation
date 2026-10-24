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
# Aggregate + page
python scripts/contact_redistribution/evaluate_baselines.py && python scripts/contact_redistribution/build_page.py
# Tests
PYTHONPATH=src:tests python -m pytest tests/test_cr_core.py -q
```

Outputs: `results/contact_redistribution/{gate1,teacher,tools,plans,demos,rl,page}`, `summary.json`.
Method (paper-style, with the math): `METHOD.md`. Human videos: see `VIDEO_ANNOTATION.md` (drop clips + annotation JSON into `data/contact_redistribution/`).
