#!/usr/bin/env bash
export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V2.json
exec bash scripts/v2/gpu.sh scripts/v2/pom_v2.py p2 results/oplay28b/practice/r1 results/oplay28b/practice/r2
