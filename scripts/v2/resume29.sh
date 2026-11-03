#!/usr/bin/env bash
# One command to resume all of Phase 2.9 after a stop, crash or power loss: rebuilds the remaining work from outputs on disk and starts one queue. Order = the order of the files in jobs/p29_order.txt.
# Safe to run at any time: units already running are left alone, the queue skips them.
cd "$(dirname "$0")/../.."; source $HOME/miniconda3/etc/profile.d/conda.sh; conda activate opman
python scripts/v2/pending29.py --write jobs/p29_pending.txt $(grep -v '^#' jobs/p29_order.txt) | tail -30
sed -i 's#-- env OPLAY_SPLIT=#-- env PYTHONPATH=results/oplay29/snap/play/src OPLAY_SPLIT=#' jobs/p29_pending.txt      # play runs from a source snapshot, so edits cannot reach it
rm -f jobs/p29_pending.txt.done
systemctl --user stop bdex-p29_queue 2>/dev/null
exec scripts/guard/launch.sh p29_queue 1G -- python scripts/guard/queue.py jobs/p29_pending.txt --parallel ${1:-17} --min-free-gb 4 --global-prefix ${2:-p29}
