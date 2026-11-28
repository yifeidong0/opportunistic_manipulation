#!/usr/bin/env bash
# After the DAgger round-1 rollouts: select 120 teacher queries and launch T1 labeling (one unit per task).
set -u; cd "$(dirname "$0")/../.."
bash scripts/v55/dagger55b.sh select 1 120
for t in reorient reposition repose; do bash scripts/guard/launch.sh p55_dag1lab_${t}_e 4G -- bash scripts/v55/dagger55b.sh label 1 $t "*[02468]_*"; bash scripts/guard/launch.sh p55_dag1lab_${t}_o 4G -- bash scripts/v55/dagger55b.sh label 1 $t "*[13579]_*"; done
