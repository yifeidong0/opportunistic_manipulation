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
- **Launch ownership (user 12-01 11:15: start everything now)**: the laptop Claude launches the workstation steps over ssh when their inputs
  are ready (one launcher, no duplicate units); the workstation Claude watches its units, fixes failures, reports in its section and may
  launch a step itself only after marking it here as "launched by workstation" (pull first).

## Workstation (yif-aloe) -- 22 CPU workers, RTX 4090 shared (use what is free)
Inbox (from laptop, 12-01 10:50, user request): read `paper/rss.pdf` (the master plan) and EXECUTION_62.md first. Your git sync timer was set
to every 15 min (:00 / :15 / :30 / :45) from the laptop over ssh; please set up your own review loop at :02 / :17 / :32 / :47 (after each
sync: read this file and the plan, act on your Inbox, update the Workstation section, commit and push it).
Inbox (from laptop, 12-01 11:10): the training-set plan changed (EXECUTION_62 section 2, DECISIONS_62 E27): all v3 + v2 samples of both
machines with input-side weights; per-step models on a subset. Run the steps below in order; W1 waits for the laptop's upload of its v3
records (transfer table: "laptop v3 rec -> W"); W2 can start now. **Never delete anything under results/phase_6_1/data: the user does that
by hand after the per-step trainings.** Common environment prefix below: `ENV="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"`.

| Step | E-id | Command (repo root, after `git pull`) | State |
|---|---|---|---|
| W2 | E2.1 complete the OOD candidate set (107 of 208 roots exist; resumable) | `bash scripts/guard/launch.sh p61_oodset 1G --env opman -- env $ENV python scripts/v61/oodset61.py --units 4 --collect 0 --restore 0` | **running, launched by laptop 11:11** (109 / 208 at 11:12, 4 units) |
| W1 | E0.1a shards of all cells (workstation data + the laptop roots already copied; rebuilt for changed cells after the upload resumes) | `mkdir -p results/phase_6_2/curate/parts && python3 -c "import json;C=sorted(json.load(open('docs/cross_effector_wm_6_1/CELLS_61.json'))['cells']);[open(f'results/phase_6_2/curate/parts/sh_{k}.txt','w').write(','.join(C[k::18])) for k in range(18)]" && for k in $(seq 0 17); do bash scripts/guard/launch.sh p62_shard_$k 3G --env opman -- env $ENV python scripts/v61/shard61.py --cells $(cat results/phase_6_2/curate/parts/sh_$k.txt); done` (18 units next to W2's 4) | **running, launched by laptop 11:18** (18 units) |
| W1b | geometry tables with all objects | `env $ENV python scripts/v61/geom61.py` | **running, launched by laptop 11:18** |
| W3 | E0.1b scan + plan | `for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_cur_$k 2G --env opman -- env $ENV python scripts/v62/curate62.py scan --part $k --parts 22; done`, then `env $ENV python scripts/v62/curate62.py plan --out results/phase_6_2/curate/plan.json` -> paste the JSON here (discarded_share must be <= 0.25; step_subset_k = K below) | after W1 |
| W4 | E0.1c per-step data of the subset | `for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_l1d_$k 4G --env opman -- env $ENV python scripts/v62/l162.py data --step-subset K --part $k --parts 22; done`, then `bash scripts/guard/launch.sh p62_l1merge 30G --env opman -- env $ENV python scripts/v62/l162.py merge --step-subset K` | after W3 |
| W5 | GPU queue (one job at a time; per-step first, user) | while W4 builds (only if the laptop upload has completed and W1 was rerun, else start with E1.2): E1.1 s0 `bash scripts/guard/launch.sh p62_O62_s0 40G --env opman_gpu -- env $ENV OPLAY_DEVICE=cuda python scripts/v62/train62.py --tag O62_s0 --seed 0 --steps 80000`; after W4: E1.2 s0 `... python scripts/v62/l162.py train --step-subset K --family dit --tag P62_l1dit_s0 --seed 0 --steps 80000`, E1.3 s0 (`--family mlp --tag P62_l1mlp_s0`), then s1, s2 of both, then E1.1m s0-s2 (`train62.py --tag O62m_s<s> --seed <s> --steps 80000 --step-subset K --plain`), E1.1 s1-s2 | after W3 / W4 |
| W6 | after all per-step trainings | report here; the laptop verifies its copy; **the user deletes the raw branch stores by hand** | later |

## Laptop (yif-gs66) -- 18 CPU workers (coverage), GPU idle
| Item | State (12-01 11:15) |
|---|---|
| E3.1 coverage-driven play | running, 17-18 workers, 107 190 transitions (all 1 206 combinations: min 72, median 84; 364 at layer 100), about 9.3 k per hour; stops by itself at layer 400 (about Thu 03:00); no failures, no oomd kills |
| Pull of the workstation's Phase 6.1 data | running since 10:18 at lowest priority; stage 1 rec complete 11:05 (laptop rec 15 GB), stage 2 branch-store metadata running, then the per-tick arrays (about 75 GB) |
| Code E0.3 | curate62 (scan / plan), train62, l162 done and smoke-tested; next: H = 2 planner + --plan-seed + score62 (target Tue evening), then dp62, fm62, rank62, sel62 |
| Disk / memory | 187 GB free; collection memory 6.9 GB; no failures, no oomd kills |

## Transfers
| What | From -> to | Size | State |
|---|---|---|---|
| Phase 6.1 data (rec, branch stores, ledger, snapshots) | W -> L | 92 GB | running (10:18-), lowest CPU / IO priority (user: must not slow the coverage collection) |
| laptop v3 rec (37 624 files, list results/phase_6_1/ws_side/laptop_v3_rec_files.txt) | L -> W | 1.8 GB | **paused 11:17 by the user** (1 771 of 8 650 roots complete on W; root 10001 of 006g4_N08 / reposition only partly copied: json present, 4 files missing -> that cell's shard may fail until the upload resumes); resume only on the user's word: `bash scripts/guard/launch.sh p62_push_lpv3 1G --env opman -- nice -n 19 ionice -c 3 bash scripts/v62/push_lpv3_62.sh` |
| coverage + laptop-v3 shards for Table III | L -> W | about 2 GB | Thu after E3.1 |
| trained models for laptop-side evaluation (E3.5, Table I seeds) | W -> L | small | after training |
