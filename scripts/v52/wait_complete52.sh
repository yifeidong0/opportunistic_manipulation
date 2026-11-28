#!/usr/bin/env bash
# Wait until every given run directory has index.json with status COMPLETE (poll every 20 s), then exit 0.
set -u; cd "$(dirname "$0")/../.."
while true; do ok=1; for d in "$@"; do grep -q '"status": "COMPLETE"' "$d/index.json" 2>/dev/null || ok=0; done; [ $ok = 1 ] && exit 0; sleep 20; done
