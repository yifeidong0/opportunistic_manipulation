#!/usr/bin/env bash
# POM capacity experiment: scripts/p28_q.sh <name> <steps> <width>
export POM_WIDTH=$3 POM_FLAGS=--no-qs
exec scripts/p28_pom.sh $1 $2 results/oplay28/practice/p1 results/oplay28/practice/p2 results/oplay28/practice/p3 results/oplay28/practice/p4 results/oplay28/play/w2 results/oplay28/play/w3
