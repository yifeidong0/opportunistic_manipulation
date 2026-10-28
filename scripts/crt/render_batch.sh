#!/usr/bin/env bash
# All clips with the current overlays: the demo clips of the page (side by side), the gallery and transfer-grid cells
# (student only), then the composed grids and the reel. Run it through the guard (one render at a time).
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=src
python scripts/crt/summarize.py > /dev/null
python scripts/crt/gallery.py select
python scripts/crt/render_pending.py
python scripts/crt/gallery.py render
python scripts/crt/gallery.py compose
