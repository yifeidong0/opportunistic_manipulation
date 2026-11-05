#!/usr/bin/env bash
# Refresh every derived Phase 2.10b result file and the page from the records on disk (read-only on records). Then publish the page by hand.
#   bash scripts/v210b/update210b.sh "<page status line>"
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman; export PYTHONPATH=src
python scripts/v210b/early210b.py > /dev/null && python scripts/v210b/early_md210b.py && python scripts/v210b/summary210b.py > /dev/null && python scripts/v210b/failures210b.py --ctrl ours210 --sub dev_t800 --cap 600 > /dev/null && python scripts/v210b/failures210b.py --ctrl c10b_m0 --sub official_t600 > /dev/null && python scripts/v210b/failures_md210b.py > /dev/null && python scripts/v210b/results_md210b.py "${2:-running}" && python scripts/v210b/page210b.py "${1:-Live, preliminary}"
