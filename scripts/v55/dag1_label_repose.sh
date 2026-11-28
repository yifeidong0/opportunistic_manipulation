#!/usr/bin/env bash
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman; PYTHONPATH=src python scripts/v55/dagsel55.py --src results/phase_5_5/data/dagger1/starts --out results/phase_5_5/data/dagger1/query --budget 40 --task repose
bash scripts/guard/launch.sh p55_dag1lab_repose_e 4G -- bash scripts/v55/dagger55b.sh label 1 repose "*[02468]_*"; bash scripts/guard/launch.sh p55_dag1lab_repose_o 4G -- bash scripts/v55/dagger55b.sh label 1 repose "*[13579]_*"
