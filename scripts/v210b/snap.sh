#!/usr/bin/env bash
# Copy src to results/oplay210b/snap/<tag>/src (repo paths through links) so running jobs never import code being edited. Prints the src path.
cd "$(dirname "$0")/../.."; d=results/oplay210b/snap/$1; [ -d $d/src ] && { echo $d/src; exit 0; }; mkdir -p $d; cp -r src $d/src; find $d -name __pycache__ -type d -prune -exec rm -rf {} +
(git rev-parse HEAD; git status --short src) > $d/COMMIT; R=$PWD; for x in assets configs docs results; do ln -sfn $R/$x $d/$x; done; echo $d/src
