#!/usr/bin/env bash
# Phase 3.4 test launcher / refresher (idempotent): selections from the frozen variant -> exec job list (append-only) -> queue (started if not running).
#   VARIANT=J1+a bash scripts/v34/freeze34.sh         (re-run whenever more test tasks are scored; already-run episodes are skipped)
set -euo pipefail
cd "$(dirname "$0")/../.."
VARIANT=${VARIANT:?frozen score variant}; PAR=${PAR:-16}
python3 scripts/v34/select34.py --split test --variant "$VARIANT" --name main
python3 scripts/v34/jobs34.py --kind exec --name ex --set test --sel results/phase_3_4/selections_main.json
if ! systemctl --user is-active --quiet bdex-q34_test; then
  scripts/guard/launch.sh q34_test 1G -- python scripts/guard/queue.py jobs/p34_ex.txt --parallel "$PAR" --global-prefix p34_ex --min-free-gb 6
fi
echo "$(date +%H:%M) test queue refreshed (variant $VARIANT)"
