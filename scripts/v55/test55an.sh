#!/usr/bin/env bash
# Phase 5.5 sealed Test55 analysis on the predeclared common prefix (roots 500-547 x 3 tasks; DECISIONS D20).
set -u; cd "$(dirname "$0")/../.."
source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
A=results/phase_5_5/analysis; T="T1 T0ext Full54 Bcomb2_all Bfinal A_DP_SR1 A_DP_DA1"
python scripts/v55/tab55.py --panel results/phase_5_5/eval/test55 --roots 500-547 --tags $T --pairs T1:T0ext Bcomb2_all:Full54 Bfinal:Full54 Bfinal:Bcomb2_all A_DP_SR1:Full54 A_DP_DA1:A_DP_SR1 Bfinal:A_DP_SR1 Bcomb2_all:A_DP_SR1 Bfinal:T1 A_DP_SR1:T1 Full54:T1 --out $A/test55 > /dev/null
python scripts/v55/fail55.py --panel results/phase_5_5/eval/test55 --roots 500-547 --tags $T --out $A/fail_test55 > /dev/null
python3 scripts/v55/mdtab55.py summary $A/test55.json $T > $A/test55_summary.md
python3 scripts/v55/mdtab55.py pairs $A/test55.json > $A/test55_pairs.md
python3 scripts/v55/mdtab55.py fail $A/fail_test55.json $T > $A/test55_fail.md
cat $A/test55_summary.md $A/test55_pairs.md $A/test55_fail.md
