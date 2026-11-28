#!/usr/bin/env bash
# When Bcomb2_all is trained: offline evaluation and Dev55 screens under both decision protocols.
set -u; cd "$(dirname "$0")/../.."
M=results/phase_5_5/wm/models
until [ -f $M/Bcomb2_all/metrics.json ]; do sleep 30; done
bash scripts/guard/launch.sh p55_bcomb_ext 5G -- bash scripts/v55/wmeval55.sh $M/Bcomb2_all Bcomb2_all dev
bash scripts/guard/launch.sh p55_bcomb_orig 5G -- bash scripts/v55/q55.sh reorient,reposition,repose 200 223 12 -- --arm wm --pool full --tag Bcomb2_all_orig --model ens52:$M/Bcomb2_all --log --out results/phase_5_5/eval/dev55
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman; PYTHONPATH=src OMP_NUM_THREADS=2 python scripts/v55/wmoff55.py --models Full54=results/phase_5_4/wm/models/F_hybrid_term_A1 Bnew_all=$M/Bnew_all Bcomb2_all=$M/Bcomb2_all --out results/phase_5_5/analysis/wmoff_dev55_bcomb
