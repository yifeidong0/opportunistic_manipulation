#!/usr/bin/env bash
# Tables, missing demo clips (sequential re-simulation with rendering), page build. Run through the guard.
set -e
cd "$(dirname "$0")/../.."
export PYTHONPATH=src
python scripts/crt/summarize.py
python scripts/crt/render_pending.py
bash scripts/crt/build_page.sh
