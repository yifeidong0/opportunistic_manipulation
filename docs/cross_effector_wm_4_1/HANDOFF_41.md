# Phase 4.1 handoff (read first after a context loss)

Updated: 2026-11-24 10:53 CET. Status: CLOSED — verdict NOT IMPROVED; page https://claude.ai/artifact/YXDF9ePPAeJqFFGwEr34zi (private, version 1). Phase 4.2 PAUSED by the user; Phase 5 running (HANDOFF_5).

## Rules in force
Jobs only via scripts/guard/launch.sh / queue.py; ≤ 11 CPU workers (8 simulators while the GPU trains); one GPU training at a time (env opman_gpu, OPLAY_DEVICE=cuda, OPLAY_GPU_FRACTION ≤ 0.6); at most two processes holding the chunk data pool; OMP_NUM_THREADS=1 on simulator workers; never pkill -f (stop units with systemctl --user stop bdex-<unit>); atomic outputs; resumable jobs; no commits unless asked; never git add results; no Chrome / artifact opening during runs; frozen evaluators untouched (new code only in scripts/v41, scripts/v42, src/opportunistic_play/phase41, phase42); disk ≈ 8 GB free: collection capped, no videos until the end.

## State
- Nothing of Phase 4.1 runs. bdex-thermal41 (pause-file toggling) serves Phase 5's GPU jobs.
- Paused: jobs/q41_gateD_A4.txt (A4 3k Gate D, 18 / 24 recorded) — optional completion; Phase 4.2 (results/phase_4_2/models/.paused).
- Done: SMOKE41; Gate A; matched-sibling collection (216 contexts); six-variant screen + verdict; A4 promotion (9k); Gate C (test split) NOT MET; Gate D A4_p 23 / 24; simulator-replay ceiling; Phase 3.12 40k reference; verdict41.json; REPORT_41 (Chinese); interesting_results/401; page built locally.
- Done: page published https://claude.ai/artifact/YXDF9ePPAeJqFFGwEr34zi (rebuild: `STATUS_TEXT=... python3 scripts/v41/site41.py`, republish to the same URL from a session that has read it). Optional leftovers: the A4-3k Gate D arm has 18 / 24 scenes (jobs/q41_gateD_A4.txt resumes it); promotion-set rows for A1 / A7 / A4_p (gate41.py --set promo).

## Resume after power loss (outputs on disk are the truth; every script skips finished work)
```
scripts/guard/launch.sh thermal41 200M -- bash scripts/v41/thermal41.sh                                                   # launches / pulses g41_chain (chain41d.sh) then g42_chain (chain42.sh)                                    # (recipe v3 chain: A0 A1 A3-A7 A9 → A10 A11 → promote 2 × 9k) skips models with metrics.json, resumes ckpt.pt
scripts/guard/launch.sh q41_gate 10G --env opman_gpu -- env PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4 python scripts/v41/gate41.py --watch   # GPU: ≈ 1 min per variant (CPU: > 10 min)
```
Queue .done files may list killed play jobs as done: a context whose index.json status is RUNNING is incomplete; delete its line from jobs/q41_play.txt.done (or the whole .done file) and relaunch the queue.
