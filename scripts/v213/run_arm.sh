#!/usr/bin/env bash
# One (arm, seed) of Phase 2.13 play over the frozen curriculum (DESIGN_213.json), context after context; a context whose index.json says COMPLETE is
# skipped, so the same command resumes after a kill. G1 / G1s map from this arm's own finished earlier contexts (frozen graph.json files).
#   scripts/v213/run_arm.sh G1 1 [results/phase_2_13/play]
set -euo pipefail
ARM="$1"; SEED="$2"; ROOT="${3:-results/phase_2_13/play}"; OUT="$ROOT/$ARM/s$SEED"
SNAP="${SNAP:-.}"; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json; export PYTHONPATH="$SNAP/src"
mapfile -t CUR < <(python -c "import json; print('\n'.join(json.load(open('results/phase_2_13/DESIGN_213.json'))['curriculum']))")
if [[ -n "${CTXS:-}" ]]; then IFS=',' read -r -a CUR <<< "$CTXS"; fi
PREV=()
for CTX in "${CUR[@]}"; do
  if [[ -f "$OUT/$CTX/index.json" ]] && python -c "import json,sys; sys.exit(0 if json.load(open('$OUT/$CTX/index.json')).get('status')=='COMPLETE' else 1)"; then
    echo "[$ARM s$SEED] $CTX complete, skipped"
  else
    EXTRA=()
    if [[ -n "${SCENE_LIMIT:-}" ]]; then EXTRA+=(--scene-limit "$SCENE_LIMIT"); fi
    if [[ "$ARM" == "G1" || "$ARM" == "G1s" || "$ARM" == "G2" ]] && [[ ${#PREV[@]} -gt 0 ]]; then EXTRA=(--library "$OUT" --sources "${PREV[@]}"); fi
    python "$SNAP/scripts/v213/play213.py" --arm "$ARM" --ctx "$CTX" --seed "$SEED" --out "$OUT/$CTX" "${EXTRA[@]}"
  fi
  PREV+=("$CTX")
done
echo "[$ARM s$SEED] curriculum done"
