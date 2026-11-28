# Phase 6.1 data collection on the workstation (second machine)

Written 2026-11-28 (DECISIONS_61 D22, D24). For the user and for Claude Code running on the workstation. Read this file first; the full plan
is EXECUTION_61.md, the laptop's status is HANDOFF_61.md (both in this folder).

## What this machine does

It collects Phase 6.1 training data **independently** of the laptop -- no network communication while collecting -- and the two datasets are
merged at the end.

| | Laptop (yif-GS66) | Workstation (this machine) |
|---|---|---|
| Cells | all 603 training cells | all 603 training cells |
| Root ids | from 10000 | from **50000** (disjoint: a root's scene, start, fixture, physics and seeds are a pure function of (cell, task, root), so equal ids would duplicate data) |
| Target per cell | 500 (merged total 2 000) | **1 500** |
| Workers | 18 | **25** |
| Model checks (training + MPC test) | yes (GPU loop) | **no** -- collection only |

Each root records the machine's hostname (phase61.host). Data format, code, cells, grasps, assets and the source mix are identical.

## One-time setup and launch (one command)

```bash
git clone -b phase6_1_collect https://github.com/yifeidong0/opportunistic_manipulation.git
cd opportunistic_manipulation
bash scripts/v61/setup_workstation61.sh          # defaults: WORKERS=25 MAX_LAYER=1500 ROOT_BASE=50000
```

The script (idempotent; safe to rerun): installs Miniconda in ~/miniconda3 if absent; creates conda env `opman` (Python 3.11, CPU torch,
versions pinned to the laptop: docs/cross_effector_wm_6_1/requirements_opman.txt) and installs the repo package; copies the bundled assets
(workstation_bundle/: ManiSkill data with the YCB tools / objects, 15 Google Scanned Objects) to ~/.maniskill/data and ~/datasets/gso_models;
writes a memory-capped systemd user slice `bdex.slice` (65 % / 75 % of RAM) and enables linger; writes results/phase_6_1/control.json
(25 workers, memory gates); runs a 1-2 min smoke test; starts the orchestrator unit `bdex-p61_orch` (systemd Restart=always) and the data-card
loop `bdex-p61_stats`. Object decompositions are in the branch (results/object_decomp); tool collision hulls are built on first use (cached).

## Updating to a newer collection policy (e.g. D26, 11-28 11:13: low fixtures, fixture / edge flips, small-object loss avoidance)

If the workstation was set up before an update of branch phase6_1_collect:
```bash
git pull
python3 -c "import json;c=json.load(open('results/phase_6_1/control.json'));w=json.load(open('docs/cross_effector_wm_6_1/control_workstation.json'));[c.__setitem__(k,w[k]) for k in ('sources_large','sources_small','p_face_fixture','p_face','task_w')];json.dump(c,open('results/phase_6_1/control.json','w'),indent=1)"
bash scripts/v61/orch61.sh stop; P61_ROOT_BASE=50000 P61_MAX_LAYER=1500 bash scripts/v61/orch61.sh start
```
New workers use the new code; running ones finish with the old code (their roots are labelled by fixture kind and source).

## Monitoring (Claude Code on this machine: run this checklist every 30 min; no questions to the user, fix and relaunch)

```bash
cat results/phase_6_1/state.json | python3 -c "import json,sys;s=json.load(sys.stdin);print({k:v for k,v in s.items() if k not in('counts','sources')})"
systemctl --user is-active bdex-p61_orch bdex-p61_stats
tail -5 results/logs/p61_orch.log
find results/logs -name 'p61_w_*.log' -mmin -30 -exec grep -l FAILED {} \;     # new failures
```

Healthy: `running` close to `workers_target` (25), `failed_last20` near 0, `anon_gb` below the gate, `total` increasing, both units active.
- Orchestrator inactive: `P61_ROOT_BASE=50000 P61_MAX_LAYER=1500 bash scripts/v61/orch61.sh start` (it rebuilds all counts from disk).
- Many FAILED workers: read one log (`grep -v -i warn results/logs/p61_w_<...>.log | tail`), fix the cause, restart the orchestrator; it pauses
  itself after 15 failures in 20 jobs (`results/phase_6_1/.pause`; remove the file to resume).
- Change workers live: edit `workers` in results/phase_6_1/control.json.
- Do not edit scripts that running units execute (bash reads incrementally); do not start check61; do not delete anything under
  results/phase_6_1/data.
Rate estimate: about 1.3x the laptop per worker-thread budget, roughly 18-20 k transitions per hour; 1 500 per cell (about 900 k transitions)
in about 2 days.

## Merge with the laptop (at the end, or for an interim model)

Run on the laptop (pull) -- job directories and root ids are unique per machine, nothing is overwritten:
```bash
rsync -a --ignore-existing kei@<workstation>:~/opportunistic_manipulation/results/phase_6_1/data/ results/phase_6_1/data/
python scripts/v61/shard61.py          # rebuild outcome-model shards (per-tick data stay in the branch stores)
```
Merged milestones for the data-size ablation: merged m per cell = the first m/4 transitions of the laptop (roots 10000-49999) and the first
3m/4 of the workstation (roots 50000+), i.e. the final 500 : 1 500 proportion at every milestone.
