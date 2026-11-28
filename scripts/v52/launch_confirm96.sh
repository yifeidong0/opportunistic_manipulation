#!/usr/bin/env bash
# Launch the Phase 5.2 MPC confirmation panel (roots 200-295, 6 controllers, no --rank-all, --log for videos) as six guarded units.
#   MODELS=results/phase_5_2/wm/models_r1 SUFFIX=-r1 bash scripts/v52/launch_confirm96.sh   (or MODELS=results/phase_5_2/wm/models SUFFIX="")
set -u; cd "$(dirname "$0")/../.."; MODELS=${MODELS:-results/phase_5_2/wm/models}; SUFFIX=${SUFFIX:-}; OUT=results/phase_5_2/mpc/confirm96; ROOTS=${ROOTS:-200-295}; mkdir -p $OUT
for tag in sim random; do
  systemd-run --user --quiet --collect --slice=bdex.slice --unit=bdex-p52_c96_$tag -p MemoryMax=6G --working-directory="$PWD" /usr/bin/bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && TAG=$tag ROOTS=$ROOTS OUT=$OUT EXTRA='--log' bash scripts/v52/mpc_chain52.sh >> results/logs/p52_c96_$tag.log 2>&1"
done
for arm in U52 G3R52 Cov51R52 Ours52; do
  systemd-run --user --quiet --collect --slice=bdex.slice --unit=bdex-p52_c96_$arm -p MemoryMax=6G --working-directory="$PWD" /usr/bin/bash -c "source \$HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && TAG=WM-$arm$SUFFIX ENS=$MODELS/$arm ROOTS=$ROOTS OUT=$OUT EXTRA='--log' bash scripts/v52/mpc_chain52.sh >> results/logs/p52_c96_$arm.log 2>&1"
done
echo "[launch_confirm96] $(date '+%H:%M:%S') launched 6 units (models $MODELS, suffix '$SUFFIX')"
