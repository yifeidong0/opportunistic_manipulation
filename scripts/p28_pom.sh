#!/usr/bin/env bash
# Outcome-model training on the GPU: scripts/p28_pom.sh <name> <steps> <roots...>. Internal proxy split: three training objects held out from fitting; sealed objects are refused by the loader.
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman_gpu
export PYTHONPATH=src OPLAY_DEVICE=${OPLAY_DEVICE:-cuda} OPLAY_THREADS=4
name=$1; steps=$2; shift 2
exec python -m opportunistic_play.models.pom28 --roots "$@" --out results/oplay28/pom/$name --holdout "${POM_HOLDOUT-006_mustard_bottle,065-j_cups,073-e_lego_duplo}" --steps $steps --width ${POM_WIDTH:-512} --w-rank ${POM_RANK:-0.5} ${POM_FLAGS:-}
