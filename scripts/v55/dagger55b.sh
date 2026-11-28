#!/usr/bin/env bash
# Phase 5.5 policy-DAgger round (PLAN_55 §7.3). Stages (each resumable; rerun the same stage command after an interruption):
#   roll  <policy.pt> <round> <task> <roots>   learner rollouts on TRAINING roots, saving visited states (every 40 ticks + failed final state)
#   select <round> <budget>                    choose teacher queries (dagsel55: failed end states first, then uniform)
#   label <round> <task> [glob]                T1 continuations (optional glob on the start-file suffix, e.g. '*[02468]_*' to split by root parity) from the selected states (mpc55x --start, --record --log); successful ones become
#                                              positive windows (source 'dagger') in dpdata55; the learner's own success counter is unaffected
set -u; cd "$(dirname "$0")/../.."
D=results/phase_5_5/data/dagger
case $1 in
  roll) pol=$2; rd=$3; task=$4; roots=$5; bash scripts/v55/dpq55.sh $pol learner_r$rd $D$rd/rollouts "$task:$roots" --dagger-out $D$rd/starts --dagger-every 40 ;;
  select) rd=$2; budget=$3; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman; PYTHONPATH=src python scripts/v55/dagsel55.py --src $D$rd/starts --out $D$rd/query --budget $budget ;;
  label) rd=$2; task=$3; pat=${4:-*}; export P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src
         python scripts/v55/mpc55x.py --task $task --arm sim --pool full --max-decisions 24 --refine-multi --sel-cost hinge --start "$D$rd/query/start_${task}_${pat}.pt" --tag T1dag --record --log --out $D$rd/labels ;;
esac
