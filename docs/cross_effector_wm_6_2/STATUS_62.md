# Phase 6.2 status and coordination (laptop <-> workstation)

Plan and experiment IDs: EXECUTION_62.md. Decisions: DECISIONS_62.md. Results with denominators: RESULTS_62.md (created with the first number).

## How the two machines communicate
- **Git is the channel.** Both machines run the 15-minute sync (laptop :05/:20/:35/:50, workstation :00/:15/:30/:45) (bdex-p61_gitsync: commit own tracked changes, fetch, merge with origin preferred,
  push). In addition, **`git pull` before starting any E-id and `git push` right after changing this file**.
- **Each machine edits only its own section below** (Laptop / Workstation), so merges never conflict. A request to the other machine goes into
  its "Inbox" line; the receiver moves it into its table when it starts the work.
- Data moves only by rsync over Tailscale, started from the laptop (`ssh yif-aloe` works without a password). Every transfer is listed in the
  transfer table with size and state; a consumer starts only when the row says "complete".
- Run outputs (results/) are not in git. Numbers go to RESULTS_62.md with run ID, commit, split and denominators.
- There is no direct chat between the two Claude sessions (the remote-control peers are offline); the user relays urgent requests.

## Workstation (yif-aloe) -- 22 CPU workers, RTX 4090 shared (use what is free)
Inbox (from laptop, 12-01 11:20): please `git pull`, then run W1-W3 now, in this order; report counts and times here.
Inbox (from laptop, 12-01 11:20, user request): read `paper/rss.pdf` (the master plan) and EXECUTION_62.md first. Your git sync timer was set
to every 15 min (:00 / :15 / :30 / :45) from the laptop over ssh; please set up your own review loop at :02 / :17 / :32 / :47 (after each
sync: read this file and the plan, act on your Inbox, update the Workstation section, commit and push it).

| Step | E-id | Command (repo root, after `git pull`) | State |
|---|---|---|---|
| W1 | E0.1a shards of all data (22 units) | `mkdir -p results/phase_6_2/curate/parts && python3 -c "import json;C=sorted(json.load(open('docs/cross_effector_wm_6_1/CELLS_61.json'))['cells']);[open(f'results/phase_6_2/curate/parts/sh_{k}.txt','w').write(','.join(C[k::22])) for k in range(22)]" && for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_shard_$k 3G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v61/shard61.py --cells $(cat results/phase_6_2/curate/parts/sh_$k.txt); done` | pending |
| W2 | E2.1 complete the OOD candidate set (107 of 208 roots exist; resumable) | `bash scripts/guard/launch.sh p61_oodset 1G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/oodset61.py --units 4 --collect 0 --restore 0` (runs next to W1; W1 has priority, so keep it at 4 units) | pending |
| W3 | E0.1b class / version scan, then a dry-run selection (no size cap) | after W1: `for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_cur_$k 2G --env opman -- env PYTHONPATH=src python scripts/v62/curate62.py scan --part $k --parts 22; done`, then `PYTHONPATH=src python scripts/v62/curate62.py select --versions v3,v2 --v2-max 0.3 --out results/phase_6_2/curate/rows_dry.json` -> paste the printed summary (total, classes, versions, objects, per_cell, available) here | pending |
| W4 | E0.1c per-step data pilot and build; then GPU queue (EXECUTION_62 section 4) | commands follow when the laptop pushes scripts/v62/l162.py and train62 rows support (target Tue 13:30) | waiting for code |

Do not delete anything under results/phase_6_1/data until the laptop's copy is verified and the per-step trainings are finished (Wed ~05:00).

## Laptop (yif-gs66) -- 18 CPU workers (coverage), GPU idle
| Item | State (12-01 10:50) |
|---|---|
| E3.1 coverage-driven play | running, 17-18 workers, 103 461 transitions (all 1 206 combinations: min 70, median 80; 267 at layer 100), about 9.3 k per hour; stops by itself at layer 400 (about Thu 03:00); orchestrator restarted 10:26 with the layer-400 cap |
| Pull of the workstation's Phase 6.1 data | running since 10:18 (bdex-p61_pull_ws), stage 1 rec about two thirds done (laptop rec 11 GB incl. its own 3.7 GB), about 3.9 MB/s; then branch stores (80 GB, about 5-6 h) |
| Code E0.3 | curate62 done; waiting for the user's choice on the composition (hard 50 / 25 / 25 split vs 50 / 25 / 25 sampling weights, see the chat of 12-01 10:45); next l162 + train62 rows |
| Disk / memory | 187 GB free; collection memory 6.9 GB; no failures, no oomd kills |

## Transfers
| What | From -> to | Size | State |
|---|---|---|---|
| Phase 6.1 data (rec, branch stores, ledger, snapshots) | W -> L | 92 GB | running (10:18-) |
| coverage + laptop-v3 shards for Table III | L -> W | about 2 GB | Thu after E3.1 |
| trained models for laptop-side evaluation (E3.5, Table I seeds) | W -> L | small | after training |
