# Run log (chronological, actual commands)

Environment: `source ~/miniconda3/etc/profile.d/conda.sh && conda activate opman && export PYTHONPATH=src`, repository commit at start `f85872d`
(branch `play_wm`). All long jobs through `scripts/guard/launch.sh` / `scripts/guard/queue.py` (systemd `bdex.slice`).

| Time (CET, 2026-10-29) | Step | Command / artefact |
|---|---|---|
| 18:25 | audit | `docs/opportunistic_play/REPO_AUDIT.md` |
| 18:40 | G0 scene / effector check | `results/oplay/g0/*.png`, `*_push.mp4` (scripted push, not learning data) |
| 18:55–19:00 | smoke chain | `python -m opportunistic_play.cli collect … --steps 600/800 --out results/oplay/smoke/…`, `train-wm --steps 120/300`, `eval-mpc --eval-seeds 1 --max-actions 20` |
| 19:00 | A0 control | `scripts/guard/launch.sh op_a0_randomwalk 3G -- python -m opportunistic_play.cli collect --config …/stage1_jaw.yaml --effector jaw --fixture no_step --teacher none --seed 0 --steps 10000 --policy random_walk --out results/oplay/ablations/A0_random_walk_jaw --wm-refit-every 0 --video-every 5` |
| 19:02 | collections (first attempt) | `jobs/oplay_collect.txt` via `scripts/guard/launch.sh op_queue_collect 1G -- python scripts/guard/queue.py jobs/oplay_collect.txt --parallel 6 --global-prefix op_` → **all OOM-killed at ≈ 5 600 ticks** (FAILURES.md F3), partial data in `results/oplay/_partial_oom/` |
| 19:22 | collections (second attempt) | same job file, 4 GB caps, per-episode videos; chain `scripts/oplay_chain.sh` (collect → `jobs/oplay_wm.txt` → `jobs/oplay_eval.txt`) |
| 19:40–20:05 | v1 collections finished (10 × 6 000–10 000 ticks) but the user saw that no play ever flipped the cube → stopped the chain before models/evals; v1 data moved to `results/oplay/v1_contactbins/` (baseline) | `scripts/oplay_chain.sh` stopped |
| 20:05–20:25 | v2 play objective (pose coverage + press-drag + intention completion), press-drag parameter sweep (`press 4 mm, drag 6 cm, descent 0.6–1.2` flips all effectors), smokes 800 / 1 000 ticks | code in `play/`, `contacts/archive.py` |
| 20:27 | v2 collections (11 jobs incl. A0 random walk re-run) | `jobs/oplay_collect.txt` via `op_queue_collect`, then `scripts/oplay_chain.sh` (WM → eval) and `scripts/oplay_chain2.sh` (transfer) |
| 20:44–21:29 | v2 world models (12) | `jobs/oplay_wm.txt`; five Stage 1/2 models finished before the pause and were kept (the queue restarted them by mistake for 2 min; stopped) |
| 21:30 | evaluations + transfer started, then stopped at 21:50 | planning took 6.3 s per replan with 10 CPU jobs → CEM budget reduced to 64 candidates × 3 iterations (configs + `cem_mpc.DEFAULT`), low-value cells dropped (`jobs/oplay_eval2.txt`: 16 cells; dropped jaw/shared, jaw/no-contact, Stage 3 separate step models, box/no-step shared6), eval parallel 4, transfer parallel 2 |
| 21:52 | evaluations (16 cells) + transfer (13 cells) relaunched | `op_queue_eval` (`jobs/oplay_eval2.txt`), `op_queue_tr` (`jobs/oplay_tr.txt`); brick demo `jobs/oplay_gen.txt` running since 20:46 |
| 22:00–22:25 | planner diagnostics (no motion at all): approach shaping + kinematic TCP rollout (FAILURES F8); evaluations + transfer relaunched 22:26 | `op_queue_eval` (parallel 4), `op_queue_tr` (parallel 2) |
| 22:30 | scope cut for time: remaining evaluation cells 5 starts × 3 goals = 15 trials, 120 actions (Stage 1 cells keep 30 trials); transfer budgets {0, 2500} only (5 cells, 15 trials); dropped box+step, box/apple random controls | `jobs/oplay_eval2.txt`, `jobs/oplay_tr.txt` regenerated |
| 2026-10-30 01:30 | Phase 1 complete: all evaluation and transfer cells finished (oracle diagnostic 13/15); final site build and RESULTS.md | `python -m opportunistic_play.reporting.build_site`, page v12 |
