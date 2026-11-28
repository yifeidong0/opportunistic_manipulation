#!/usr/bin/env bash
# Sequential mpc54 panels: JOBS="task|arm|tag|model|pool|roots|out|extra ..." (model '-' = none; extra = further flags with ',' for spaces).
# Each panel resumes root by root (root_XXX.json is the record). Env set here (systemd units do not forward it).
set -u; cd "$(dirname "$0")/../.."
# optional waits: WAIT_FILE=<path that must exist> (e.g. a model's metrics.json), WAIT_UNIT=<systemd unit that must have ended> (worker cap)
if [ -n "${WAIT_FILE:-}" ]; then until [ -f "$WAIT_FILE" ]; do sleep 20; done; fi
if [ -n "${WAIT_UNIT:-}" ]; then while systemctl --user is-active --quiet "$WAIT_UNIT"; do sleep 20; done; fi
export P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
for j in $JOBS; do
  IFS='|' read -r task arm tag model pool roots out extra <<< "$j"
  mflag=""; [ "$model" != "-" ] && mflag="--model $model"; ex="${extra//,/ }"
  if [ "$model" != "-" ]; then md="${model#*:}"; md="${md%%:*}"; until [ -f "$md/metrics.json" ] || [ -f "$md/dit.pt" ]; do sleep 30; done; fi   # wait for the model
  echo "$(date +%H:%M:%S) start $task $tag"; python scripts/v54/mpc54.py --task $task --arm $arm --tag $tag $mflag --pool $pool --roots $roots --out $out $ex; echo "$(date +%H:%M:%S) end $task $tag rc=$?"
done
