# Phase 6.1 second collection machine (no communication; merge afterwards)

Written 2026-11-28 08:31 CET (DECISIONS_61 D22). For Claude Code (or a person) setting up a second PC to collect Phase 6.1 data in parallel.

## Principle

Every machine collects ALL 603 training cells, layered, with a DISJOINT root range, up to a per-cell cap; nothing is exchanged while
collecting. A root's scene (start pose, fixture kind and pose, physics) and seeds are a pure function of (cell, task, root), so identical root
ids would duplicate data -- the root ranges must differ:

| Machine | P61_ROOT_BASE | P61_MAX_LAYER | Data dir |
|---|---|---|---|
| laptop (first, running since 02:29) | 10000 | 1000 (set when the workstation starts; default 2000) | results/phase_6_1/data |
| workstation (second) | 50000 | 1000 | results/phase_6_1/data (its own copy) |

Each machine records its hostname in every root's phase61 field. Model checks (training + MPC test route) run only on the laptop.

## Setup on the workstation

1. Copy the working tree (code is NOT committed; use rsync, not git clone), excluding the large results:
   `rsync -a --exclude results --exclude interesting_results --exclude .git <laptop>:~/Documents/KTH/git/opportunistic_manipulation/ <dst>/`
   then copy `results/object_decomp/` (13 MB) and `results/phase_6_1/geom61.npz`.
2. ManiSkill assets: copy `~/.maniskill/data` (94 MB, YCB + scanned objects).
3. Conda env `opman`: on the laptop `conda env export -n opman > opman.yml`; on the workstation `conda env create -f opman.yml`
   (CPU torch is enough; no GPU needed on the workstation).
4. Guard: copy `scripts/guard/` (already in the tree) and make sure systemd user units work (`systemd-run --user true`) and that a
   `bdex.slice` user slice exists (as on the laptop; the orchestrator reads its memory.stat for the memory gate -- adjust the path F in
   scripts/v61/collect61.py if the cgroup path differs).
5. Smoke test (2 decisions, ~1 min):
   `bash scripts/v61/q61.sh --cell 043g0_T01 --source teacher --phys train --task repose --roots 59999 --system T01 --assets docs/cross_effector_wm_6_1/ASSETS_61.json --grasp 043_phillips_screwdriver:g61_0 --max-decisions 2 --pool-rare --arm sim --pool full --pool-mult 2 --kin-check --refine-multi --sel-cost hinge --stop-rot 12 --stop-pos 2.4 --rank-all --record --perturb 0 --tag T61 --out /tmp/smoke61 --branch-out /tmp/smoke61br/j1`
6. Worker count and memory gates in results/phase_6_1/control.json (copy the laptop's file first so sources / task weights / p_face are
   identical, then edit). Workstation yif-aloe (32 threads, 62 GB RAM, RTX 4090; checked 08:3x): `"workers": 28, "anon_launch_gb": 36,
   "anon_stop_gb": 44` (about 0.45 GB per worker; keep about 15 GB for the desktop). The cgroup path follows the user id automatically.
   The guard launcher sources $HOME/miniconda3/etc/profile.d/conda.sh: if conda lives elsewhere (e.g. ~/anaconda3), symlink it or edit
   scripts/guard/launch.sh on that machine only.
7. Start: `P61_ROOT_BASE=50000 P61_MAX_LAYER=1000 bash scripts/v61/orch61.sh start`; optionally the data card loop
   `bash scripts/guard/launch.sh p61_stats 2G --env opman -- bash scripts/v61/stats61_loop.sh` (it adapts sources on that machine).
   Do NOT start check61 there.
8. Watchdog: the same checklist as HANDOFF_61.md (state.json: running, failed_last20, anon_gb, total).

## Merge (after both reach their cap, or at any time for an interim model)

Copy the workstation's `results/phase_6_1/data/br/<cell>/<task>/j*` and `data/rec/<cell>/<task>/T61/root_5*` into the laptop's tree
(job directory names and root ids are unique across machines; `rsync -a --ignore-existing`). Shards are rebuilt by scripts/v61/shard61.py.
Merged milestones for the data-size ablation: merged m per cell = the first m/2 transitions of each machine (laptop roots 10000-49999,
workstation roots 50000+), so every milestone mixes both machines evenly.
