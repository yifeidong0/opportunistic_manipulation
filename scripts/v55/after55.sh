#!/usr/bin/env bash
# Run a command after the given systemd user units have finished: bash scripts/v55/after55.sh "<unit> [<unit>...]" -- <command ...>
set -u; cd "$(dirname "$0")/../.."
units=$1; shift; [ "${1:-}" == "--" ] && shift
for u in $units; do while systemctl --user is-active --quiet "$u"; do sleep 20; done; done
echo "$(date +%H:%M:%S) after55: $units finished; running: $*"
exec "$@"
