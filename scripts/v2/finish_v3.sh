#!/usr/bin/env bash
# After the queue is empty: refuses if cells are missing, then tables, 3 x 3 mosaic with its integrity check, and page data with clips. Then write data/text.json from the results, run write_report_v3 and publish. Under guard: scripts/guard/launch.sh p3_finish 8G -- bash scripts/v2/finish_v3.sh
export PYTHONPATH=src; PY=/home/yif/miniconda3/envs/opman/bin/python
(cd ../om_locked_v2 && $PY scripts/v2/pending_v3.py) | tee /dev/stderr | grep -q '^pending 0$' || { [ "$1" = partial ] || { echo "cells missing: run scripts/v2/resume_v3.sh"; exit 1; }; }
$PY scripts/v2/final_tables.py && $PY scripts/v2/make_mosaic.py && $PY scripts/v2/check_mosaic.py results/oplay28c/mosaic && $PY scripts/v2/page_data_v3.py --media
