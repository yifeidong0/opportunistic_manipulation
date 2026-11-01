#!/usr/bin/env bash
# Self-improvement round: wait for the practice queue, retrain the outcome model with the new labels. scripts/p28_loop.sh <practice arm> <model name> <steps>
arm=$1; name=$2; steps=$3
until ! systemctl --user is-active -q bdex-${arm}q; do sleep 30; done
export POM_WIDTH=512 POM_FLAGS=--no-qs POM_HOLDOUT=
exec scripts/p28_pom.sh $name $steps results/oplay28/practice/p1 results/oplay28/practice/p2 results/oplay28/practice/p3 results/oplay28/practice/p4 results/oplay28/practice/p5 results/oplay28/play/w2 results/oplay28/play/w3
