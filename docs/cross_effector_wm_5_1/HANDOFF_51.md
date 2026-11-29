# Phase 5.1 handoff

Updated: 2026-11-24 20:15. STATUS: PHASE 5.1 CLOSED. Page (private, v4): https://claude.ai/artifact/X2VQRma5pXkYMzahxCr33G. Authoritative record REPORT_51.md (conclusions §0, closeout answers §5, completion gate §6); tables RESULTS_51.md §A–F; registry results/phase_5_1/registry; runs results/phase_5_1/runs/{dev,dev2,dev3,confirm}; analysis results/phase_5_1/analysis; videos results/phase_5_1/videos (+ interesting_results/51). No units running (thermal supervisor only). Disk ≈ 2.1 GB free; the artifact copies (results/phase_5_1/artifact/videos, 201 MB) are regenerable with scripts/v51/site51.py if space is needed.

## Commands (all resumable)
- Collector run: `env P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v51/play51.py --arm <arm> --seed <s> --ticks <n> --out results/phase_5_1/runs/<set>/<arm>_s<s>` (resumes from its registry; finished runs are skipped by chain51.sh).
- Chain (one guarded unit): `JOBS="arm:seed:ticks:out ..." bash scripts/v51/chain51.sh` (launched with systemd-run into bdex.slice, 6 GB).
- Metrics: `PYTHONPATH=src python scripts/v51/metrics51.py --runs results/phase_5_1/runs/<set> --budget <n> --out results/phase_5_1/analysis/<set>`; figures: `viz51.py --metrics .../metrics.json --out .../figs --name <set>`; replay: `replay51.py --run <run> --n 3 --out results/phase_5_1/analysis/replay/<run>`; videos: `vid51.py` (graph growth, 1.0×), `allvid51.py` (all rollouts, 8×), `dupreel51.py`.
- Environment note: umap-learn 0.6.0 and scikit-learn 1.9.1 were installed into env opman on 2026-11-24 18:40 (no other package changed).
