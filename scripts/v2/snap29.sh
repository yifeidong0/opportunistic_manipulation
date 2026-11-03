#!/usr/bin/env bash
# Copy the source tree to results/oplay29/snap/<name>/src, so a running job never imports code being edited. Print the path.
cd "$(dirname "$0")/../.."; d=results/oplay29/snap/$1; mkdir -p $d; rm -rf $d/src; cp -r src $d/src; find $d -name __pycache__ -type d -prune -exec rm -rf {} +; git rev-parse --short HEAD > $d/commit.txt; R=$PWD; for x in assets configs docs results; do ln -sfn $R/$x $d/$x; done; echo $d/src
