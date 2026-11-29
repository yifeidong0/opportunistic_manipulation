# Phase 3.12 handoff (read first after a context loss)

Updated: 2026-11-23 21:22 CET. Status: CLOSED (diagnosis) — Gate A passed, Gate B not met, Gate C not viable; page https://claude.ai/artifact/7Ywf2tripjtJXN8SwFFiEm; nothing running, nothing committed.

## Rules in force (from Phase 3.11 / 3.11b)
Jobs only via scripts/guard/launch.sh / queue.py (memory-capped units); ≤ 11 CPU workers (≤ 8 while a training holds the 4 GB play pool; at most one offline job with the pool beside it — RUN_LOG 13:38; systemd-oomd killed the training at 14:27 when a second one ran); one GPU training job at a time (env opman_gpu, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.6); OMP_NUM_THREADS=1 on CPU workers; never `pkill -f` (stop units with `systemctl --user stop bdex-<unit>`); atomic outputs; resumable jobs; no commits unless asked; never `git add results`; no Chrome / artifact opening during runs; frozen Phase 3.11 evaluators untouched (new code in scripts/v312 and src/opportunistic_play/phase312); disk ≈ 9.5 GB free: no new play collection, small videos.

## State (21:22) — PHASE CLOSED (diagnosis)
- Nothing running; all bdex units idle. Page published: https://claude.ai/artifact/7Ywf2tripjtJXN8SwFFiEm (private, version 1; rebuild with `STATUS_TEXT=... python3 scripts/v312/site312.py` and republish to the same URL from a session that has read it).
- Final: Gate A passed; Gate B not met (results/phase_3_12/analysis/gateB.md, 4 models); Gate C not viable (closed_quarter.md; DiT-MPC 60.6 vs 67.3 %, paired p = 0.12); paired diagnosis diag_quarter.md; videos results/phase_3_12/videos/{wmdit.mp4, cmp/compare.mp4} with copies in interesting_results/312/.
- Dropped by the user's scope decision (18:36): Gate D, the DiT-Plan quarter (jobs/q312_eval_ditplan_deferred.txt), the ablation trainings (det_s0, dit_fo_s0, dit_nohist_s0, dit_f30_s0, dit_f10_s0). Nothing committed (Phase 3.11 rule).
- Next: none for this phase. If the user re-opens DiT-Plan: append jobs/q312_eval_ditplan_deferred.txt to jobs/q312_eval.txt and relaunch the evaluation queue (see Rules); if the ablations are wanted: `scripts/guard/launch.sh g312_chain 16G --env opman_gpu -- bash scripts/v312/chain312.sh` (skips dit_s0). Research-wise, REPORT §7 argues the next lever is the candidate generator and contact execution for support-face changes, not the predictor.

## Resume after power loss (outputs on disk are the truth; every script skips finished work)
```
scripts/guard/launch.sh g312_chain 16G --env opman_gpu -- bash scripts/v312/chain312.sh                        # skips finished models, resumes ckpt.pt
scripts/guard/launch.sh q312_off 1G -- python scripts/guard/queue.py jobs/q312_off.txt --parallel 4 --global-prefix p312 --min-free-gb 5
scripts/guard/launch.sh q312_eval 1G -- python scripts/guard/queue.py jobs/q312_eval.txt --parallel 11 --global-prefix p312 --min-free-gb 5
```
Closed-loop jobs killed mid-way are marked done in jobs/q312_eval.txt.done although scenes may be missing: `python3 scripts/v312/anal312.py --panel quarter` shows records per arm; append a resume list with `sed 's/^p312_/p312_r1_/' jobs/q312_eval.txt | grep -v '^#' >> jobs/q312_eval.txt` (the evaluator skips existing records). Delete jobs/<file>.done before relaunching a queue whose jobs must rerun.
