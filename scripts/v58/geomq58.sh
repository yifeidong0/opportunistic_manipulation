#!/usr/bin/env bash
# Phase 5.8 Gate B data chain: per-tick datasets (data58 gb) then geometry inputs + outcome pools (geom58) for all four combinations. Stateless
# (both steps skip existing outputs).   bash scripts/guard/launch.sh p58_geomq 10G --env opman -- bash scripts/v58/geomq58.sh
set -u; cd "$(dirname "$0")/../.."; export OMP_NUM_THREADS=2 PYTHONPATH=src; C=a_B2_flat,c_FB_phillips,d_OD_marker,e_CP_wrench
while systemctl --user is-active --quiet bdex-p58_gbdata2.service; do sleep 20; done
python scripts/v58/data58.py gb $C && python scripts/v58/geom58.py $C && echo "$(date +%H:%M:%S) GEOMQ58_DONE" || echo "$(date +%H:%M:%S) GEOMQ58_FAILED"
