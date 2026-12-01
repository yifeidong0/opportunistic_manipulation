#!/usr/bin/env bash
# Code sync of this machine's branch with GitHub origin, every 15 min since 12-01 (user; laptop at :05/:20/:35/:50, workstation at :00/:15/:30/:45).
#   1. commit modified tracked files (never untracked results / data);  2. fetch;
#   3. if the incoming commits touch the collection code or scripts that running units execute, do NOT merge (log "REVIEW") -- the teacher
#      policy follows this machine (user rule); a person / Claude merges these by hand;  4. else merge (on conflict: abort, log "CONFLICT");
#   5. push. Log: results/logs/p61_gitsync.log.
#   systemd-run --user --unit=bdex-p61_gitsync --on-calendar='*-*-* *:00:00' --working-directory="$PWD" bash scripts/v61/gitsync61.sh
set -u; cd "$(dirname "$0")/../.."; B=phase6_1_collect; L=results/logs/p61_gitsync.log; log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> "$L"; }
[ "$(git rev-parse --abbrev-ref HEAD)" = "$B" ] || { log "SKIP: not on $B"; exit 0; }
# GITSYNC_EXCLUDE (space-separated paths; an entry ending in / excludes a directory): modified tracked files that are never committed
# automatically (laptop: the user's own uncommitted edits, e.g. paper/ jobs/p38_play_full.txt). GITSYNC_THEIRS=1: merge with -X theirs (origin preferred on conflicts). Defaults: off.
EXC=" ${GITSYNC_EXCLUDE:-} "; MOD=""
for f in $(git diff --name-only; git diff --name-only --cached); do
  skip=0; for e in $EXC; do case "$f" in "$e"|"$e"*) [ "${e%/}" != "$e" ] || [ "$f" = "$e" ] && skip=1;; esac; done   # entries ending in / exclude a directory
  [ "$skip" = 1 ] || MOD="$MOD $f"
done
if [ -n "$MOD" ]; then
  git add -- $MOD && git commit -q -m "$(hostname) sync $(date '+%m-%d %H:%M')

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0167ejQHiYiNCoxoEG1kQaxQ" && log "committed local changes"
fi
git fetch -q origin || { log "FETCH FAILED"; exit 1; }
n_in=$(git rev-list --count HEAD..origin/$B)
if [ "$n_in" -gt 0 ]; then
  live=$(git diff --name-only HEAD...origin/$B | grep -E '^scripts/v61/(collect61|mpc61|q61|orch61|stats61_loop|run4_61|run4v3_61|cmp23_61|pred23_61)\.(py|sh)$|^scripts/v62/(cov62|collect62|q62|orch62)\.(py|sh)$|^scripts/v57/mpc57sd\.py$|^src/opportunistic_play/(phase38/prims38|envs/physical_tool)\.py$' || true)
  if [ -n "$live" ]; then
    log "REVIEW: $n_in incoming commits touch collection / running code, not merged: $(echo $live | tr '\n' ' ')"
  elif git merge -q --no-edit $([ "${GITSYNC_THEIRS:-0}" = 1 ] && echo "-X theirs") "origin/$B" >/dev/null 2>&1; then
    log "merged $n_in incoming commits"
  else
    git merge --abort; log "CONFLICT: merge of $n_in incoming commits aborted"
  fi
fi
n_out=$(git rev-list --count origin/$B..HEAD)
if [ "$n_out" -gt 0 ] && [ "$(git rev-list --count HEAD..origin/$B)" -eq 0 ]; then
  if git push -q origin "$B" 2>/dev/null; then log "pushed $n_out commits"
  else                                                                                             # the other machine pushed meanwhile (both sync on the hour): one retry
    sleep 20; git fetch -q origin; live=$(git diff --name-only HEAD...origin/$B | grep -E '^scripts/v61/(collect61|mpc61|q61|orch61|stats61_loop)\.(py|sh)$|^scripts/v62/(cov62|collect62|q62|orch62)\.(py|sh)$|^scripts/v57/mpc57sd\.py$|^src/opportunistic_play/(phase38/prims38|envs/physical_tool)\.py$' || true)
    if [ -z "$live" ] && git merge -q --no-edit "origin/$B" >/dev/null 2>&1 && git push -q origin "$B"; then log "pushed after retry"; else git merge --abort 2>/dev/null; log "PUSH FAILED (retry)"; fi
  fi
elif [ "$n_out" -gt 0 ]; then
  log "not pushed: $n_out local commits wait for the pending merge"
else
  log "in sync"
fi
