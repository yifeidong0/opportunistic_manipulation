#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while systemctl --user is-active --quiet bdex-p23_queue_gate4; do sleep 60; done
echo "$(date +%H:%M) gate 4 play done -> downstream cells"
source $HOME/miniconda3/etc/profile.d/conda.sh && conda activate opman && export PYTHONPATH=src
bash scripts/p23_gate4_eval.sh
