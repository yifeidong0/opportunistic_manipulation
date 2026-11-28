#!/usr/bin/env bash
# ValPred55 (PLAN_55 §4): frozen offline candidate groups from the T0 teacher on roots 300-363 (one task per root block), --record.
set -u; cd "$(dirname "$0")/../.."
bash scripts/v55/q55.sh reorient 300 321 8 -- --arm sim --pool full --tag T0 --record --log --out results/phase_5_5/eval/valpred55
bash scripts/v55/q55.sh reposition 322 342 8 -- --arm sim --pool full --tag T0 --record --log --out results/phase_5_5/eval/valpred55
bash scripts/v55/q55.sh repose 343 363 8 -- --arm sim --pool full --tag T0 --record --log --out results/phase_5_5/eval/valpred55
