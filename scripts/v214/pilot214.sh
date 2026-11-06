#!/usr/bin/env bash
# Gt pilot (DESIGN transfer.pilot): development seeds 11-12, the 6 primary contexts of tools T0-T1, sources = G0c dev graphs of the other 5;
# settings window {10 %, 20 %} x ranking {predictor, descriptor}; 8 units (one per setting x seed), parallel 4.
set -euo pipefail; cd "$(dirname "$0")/../.."; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
CT=T0-O0-i,T0-O1-ii,T0-O2-iii,T1-O1-iii,T1-O2-i,T1-O3-ii; : > jobs/p214_pilot.txt
for W in 1200 2400; do for R in predictor descriptor; do
  TAG="w${W}_${R}"; python scripts/v214/jobs214.py play --arms Gt --seeds 11 12 --ctxs "$CT" --root "results/phase_2_14/pilot/$TAG" --lib results/phase_2_14/dev/G0c --tag "t${TAG}_" --extra "--window $W --rank $R" --out "jobs/p214_pilot_$TAG.txt" >/dev/null; cat "jobs/p214_pilot_$TAG.txt" >> jobs/p214_pilot.txt
done; done
wc -l jobs/p214_pilot.txt; scripts/guard/launch.sh q214_pilot 1G -- python scripts/guard/queue.py jobs/p214_pilot.txt --parallel 4 --global-prefix p214_t --min-free-gb 8
