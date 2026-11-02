#!/usr/bin/env bash
# Outcome model on the same labels as p1, with the finer geometry sets.
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json OPLAY_NP_OBJ=192 OPLAY_NP_TOOL=128
exec bash scripts/v2/gpu.sh scripts/v2/pom_v2.py p3 results/oplay28b/practice/r1
