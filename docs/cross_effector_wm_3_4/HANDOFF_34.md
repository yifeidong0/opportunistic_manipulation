# Phase 3.4 handoff

Updated 2026-11-10 00:50 CET. Start 23:07, deadline 2026-11-10 11:07 CET. **Status: RUNNING — crossed dev pilot 336/640 episodes (15/32 task rows complete, finish expected ≈ 02:00), WM scoring 53/246 tasks (dev 32/32 done; test A in progress, 6 workers), 4-decision imagined-rollout diagnostic 5/32 dev tasks (1 worker). No test episode yet; variant not frozen.** Branch nov_5_contact_graph_2_13; setup commit 81f9d6b. Read PLAN_34.md, METHOD_34.md, RUN_LOG_34.md.

## Resume (records are atomic; job lists rebuilt from disk; all jobs through scripts/guard)
* Pilot: `python3 scripts/v34/jobs34.py --kind pilot --name pilot && scripts/guard/launch.sh q34_pilot 1G -- python scripts/guard/queue.py jobs/p34_pilot.txt --parallel 12 --global-prefix p34_pilot --min-free-gb 6`
* Scoring: `python3 scripts/v34/jobs34.py --kind score --name sd --split dev --rep 0 --depth2; python3 scripts/v34/jobs34.py --kind score --name st --split test --rep 0 --depth2; cat jobs/p34_sd.txt jobs/p34_st.txt > jobs/p34_score.txt; rm -f jobs/p34_score.txt.done; scripts/guard/launch.sh q34_score 1G -- python scripts/guard/queue.py jobs/p34_score.txt --parallel 4 --global-prefix p34_s --min-free-gb 6`
* Tables: `python3 scripts/v34/analyze34.py` → RESULTS_34.md.
* Freeze + test launch (after the pilot): `python3 scripts/v34/analyze34.py; python3 scripts/v34/fitret34.py; VARIANT=<best dev pair-weighted AUC> PAR=12 bash scripts/v34/freeze34.sh` (idempotent: re-run as more test tasks are scored; appends only new episodes to jobs/p34_ex.txt).
* 4-decision diagnostic: `scripts/guard/launch.sh q34_dn 1G -- python scripts/guard/queue.py jobs/p34_dn.txt --parallel 1 --global-prefix p34_dn --min-free-gb 6`.
