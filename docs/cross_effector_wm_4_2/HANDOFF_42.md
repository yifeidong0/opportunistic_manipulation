# Phase 4.2 handoff

Updated: 2026-11-24 10:16. Status: PAUSED (user, 09:50): results/phase_4_2/models/.paused present; resume = remove it and relaunch scripts/v41/thermal41.sh (or chain42.sh directly with WAIT=0).

- Build manifests (after the collection): `python3 scripts/v42/manifests42.py` → results/phase_4_2/manifests/{x42,c42}.json + subset_*.json.
- GPU chain: `scripts/guard/launch.sh g42_chain 14G --env opman_gpu -- bash scripts/v42/chain42.sh` (waits for results/phase_4_1/models/.chain_done; WAIT=0 to skip).
- Offline evaluation of the cells: `scripts/guard/launch.sh q42_eval 10G --env opman_gpu -- env PYTHONPATH=src OPLAY_DEVICE=cuda OMP_NUM_THREADS=4 bash scripts/v42/eval42.sh promo` (and `test`); tables / plot: `python3 scripts/v42/report42.py --set promo`.
- Docs: RUN_LOG_42.md, RESULTS_42.md, HANDOFF_42.md (this file).
