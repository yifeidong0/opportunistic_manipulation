#!/usr/bin/env bash
# Finer geometry: twice the object and tool points and twice the contact pairs, same architecture otherwise. Does contact localisation limit tilt prediction?
export OPLAY_NP_OBJ=192 OPLAY_NP_TOOL=128 OPLAY_K_CONTACT=32 V2_ROOTS="results/oplay28b/play/a"
exec bash scripts/v2/wm_rung.sh g0 --steps 8000
