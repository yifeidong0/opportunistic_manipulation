#!/usr/bin/env bash
# Finer still: 384 object points, 256 tool points, 48 contact pairs.
export OPLAY_NP_OBJ=384 OPLAY_NP_TOOL=256 OPLAY_K_CONTACT=48 V2_ROOTS="results/oplay28b/play/a"
exec bash scripts/v2/wm_rung.sh g1 --steps 8000 --batch 128
