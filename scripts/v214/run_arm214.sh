#!/usr/bin/env bash
# One (arm, seed) of Phase 2.14 play over a context list (default: the 18 primary contexts of DESIGN_214.json), context after context; a context whose
# index.json says COMPLETE is skipped, so the same command resumes after a kill. Gt / Gts take their sources from the G0c graphs of the other
# contexts of the list for the same seed (LIB root, default results/phase_2_14/play/G0c/s<seed>).
#   CTXS=T0-O0-i,T0-O1-ii scripts/v214/run_arm214.sh Gt 1 results/phase_2_14/play [--window 600 --rank predictor]
set -euo pipefail
ARM="$1"; SEED="$2"; ROOT="${3:-results/phase_2_14/play}"; shift 3 || true; OUT="$ROOT/$ARM/s$SEED"; EXTRA=("$@")
SNAP="${SNAP:-.}"; export OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json; export PYTHONPATH="$SNAP/src"
mapfile -t CUR < <(python -c "import json; D=json.load(open('results/phase_2_14/DESIGN_214.json')); print('\n'.join(D['primary']))")
if [[ -n "${CTXS:-}" ]]; then IFS=',' read -r -a CUR <<< "$CTXS"; fi
LIB="${LIB:-$ROOT/G0c/s$SEED}"
if [[ -n "${SRCCTXS:-}" ]]; then IFS=',' read -r -a SRCS <<< "$SRCCTXS"; else SRCS=("${CUR[@]}"); fi   # SRCCTXS: source context list (default: the run list)
for CTX in "${CUR[@]}"; do
  if [[ -f "$OUT/$CTX/index.json" ]] && python -c "import json,sys; sys.exit(0 if json.load(open('$OUT/$CTX/index.json')).get('status')=='COMPLETE' else 1)"; then
    echo "[$ARM s$SEED] $CTX complete, skipped"
  else
    ARGS=("${EXTRA[@]}")
    if [[ "$ARM" == Gt* || "$ARM" == Gv* || "$ARM" == Gf* ]]; then SRC=(); for C in "${SRCS[@]:-${CUR[@]}}"; do [[ "$C" != "$CTX" ]] && SRC+=("$C"); done; ARGS+=(--library "$LIB" --sources "${SRC[@]}"); fi
    python "$SNAP/scripts/v214/play214.py" --arm "$ARM" --ctx "$CTX" --seed "$SEED" --out "$OUT/$CTX" "${ARGS[@]}"
  fi
done
echo "[$ARM s$SEED] list done"
