# Phase 3.4 handoff

Updated 2026-11-09 23:53 CET. Start 23:07, deadline 2026-11-10 11:07 CET. **Status: RUNNING — crossed dev pilot 155/640 episodes (6/32 task rows complete), WM scoring 17/246 tasks (dev first, then test A, test B, transfer). No test episode has run; nothing frozen yet beyond the catalog and manifests.** Branch nov_5_contact_graph_2_13; setup commit 81f9d6b. Read PLAN_34.md, METHOD_34.md, RUN_LOG_34.md.

## Resume (records are atomic; job lists rebuilt from disk; all jobs through scripts/guard)
* Pilot: `python3 scripts/v34/jobs34.py --kind pilot --name pilot && scripts/guard/launch.sh q34_pilot 1G -- python scripts/guard/queue.py jobs/p34_pilot.txt --parallel 12 --global-prefix p34_pilot --min-free-gb 6`
* Scoring: `python3 scripts/v34/jobs34.py --kind score --name sd --split dev --rep 0 --depth2; python3 scripts/v34/jobs34.py --kind score --name st --split test --rep 0 --depth2; cat jobs/p34_sd.txt jobs/p34_st.txt > jobs/p34_score.txt; rm -f jobs/p34_score.txt.done; scripts/guard/launch.sh q34_score 1G -- python scripts/guard/queue.py jobs/p34_score.txt --parallel 4 --global-prefix p34_s --min-free-gb 6`
* Tables: `python3 scripts/v34/analyze34.py` → RESULTS_34.md.
