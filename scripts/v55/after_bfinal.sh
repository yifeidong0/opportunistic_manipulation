#!/usr/bin/env bash
# When Bfinal is trained: Test55 (24 decisions; DECISIONS D29), Dev55 screen, offline evaluation.
set -u; cd "$(dirname "$0")/../.."
M=results/phase_5_5/wm/models
until [ -f $M/Bfinal/metrics.json ]; do sleep 30; done
bash scripts/guard/launch.sh p55_test_Bfinal 5G -- bash scripts/v55/test55q.sh mpcx Bfinal "--arm wm --pool full --max-decisions 24 --model ens52:$M/Bfinal"
bash scripts/guard/launch.sh p55_bfinal_dev 5G -- bash scripts/v55/wmeval55.sh $M/Bfinal Bfinal dev
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman; PYTHONPATH=src OMP_NUM_THREADS=2 python scripts/v55/wmoff55.py --models Full54=results/phase_5_4/wm/models/F_hybrid_term_A1 Bnew_all=$M/Bnew_all Bcomb2_all=$M/Bcomb2_all Bfinal=$M/Bfinal --out results/phase_5_5/analysis/wmoff_dev55_final
