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
