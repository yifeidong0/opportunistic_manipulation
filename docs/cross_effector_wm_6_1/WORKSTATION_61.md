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
| Target per cell | 500 | **3 000** (D26; was 1 500) |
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

**Known issue (yif-aloe, 2026-11-28):** the smoke test segfaulted in `sapien.Device("cpu")` because the Vulkan loader enumerated every
installed ICD (Intel/Radeon/lavapipe plus NVIDIA) and one of them crashed. Fix, scoped to the env (workers run `conda activate opman`):
`conda env config vars set -n opman VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/nvidia_icd.json`, then rerun the setup script.

## Monitoring (Claude Code on this machine: run this checklist every 30 min; no questions to the user, fix and relaunch)

```bash
cat results/phase_6_1/state.json | python3 -c "import json,sys;s=json.load(sys.stdin);print({k:v for k,v in s.items() if k not in('counts','sources')})"
systemctl --user is-active bdex-p61_orch bdex-p61_stats
tail -5 results/logs/p61_orch.log
find results/logs -name 'p61_w_*.log' -mmin -30 -exec grep -l FAILED {} \;     # new failures
```

Healthy: `running` close to `workers_target` (25), `failed_last20` near 0, `anon_gb` below the gate, `total` increasing, both units active.
- Orchestrator inactive: `P61_ROOT_BASE=50000 P61_MAX_LAYER=3000 bash scripts/v61/orch61.sh start` (it rebuilds all counts from disk).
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

## One-off model check on the workstation (user request 2026-11-28 20:00; started 20:08)

Ours -- outcome DiT + PointNet geometry (train61 default model) + MPC, trained on the workstation's L500 snapshot only (roots 50000+, exactly
500 transitions per cell, 573 cells, 283 421 samples; v1 + v2 data), against Baseline -- privileged simulator rollouts + the same MPC
(ceiling, not deployable), on the check61 test route (94 trials per method: in-domain 36, unseen combination 14, OOD tool 16, OOD object 16,
held-out physics 12; roots 900000+, v2 scene variants). Collection workers reduced to 21 / 13 while the routes run.
Outputs: results/phase_6_1/models/W61_L500, results/phase_6_1/checks/W61_L500 and W61_SIM (summary.json; checks.md).
Resume after a power loss (each step skips finished work):
```bash
E="env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"
bash scripts/guard/launch.sh p61_wsc_sim 1G --env opman -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method sim --tag W61_SIM --units 8 --collect 21 --restore 21
bash scripts/guard/launch.sh p61_train_W61_L500 12G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/train61.py --tag W61_L500 --milestone 500
bash scripts/guard/launch.sh p61_wsc_wm 1G --env opman -- env PYTHONPATH=src python scripts/v61/wscheck61.py --method wm --tag W61_L500 --model results/phase_6_1/models/W61_L500 --units 8 --collect 13 --restore 21
```
GPU env opman_gpu = clone of opman with torch 2.14.1+cu130. After both routes: set control.json workers back to 29.

### Result (final, 2026-11-28 20:58; commit de00b242; model W61_L500, 16.5 min on the RTX 4090, final train loss 0.166, no validation loss logged)

Success = measured goal criterion of the Phase 5.7 runner; counts over trials whose goal was valid and that ran (DONE). Same roots, cells,
tasks and scene variants for both methods; paired comparison on the 85 trials valid for both.

| Suite | Ours: outcome DiT + PointNet + MPC | Baseline: privileged simulator + MPC (ceiling) |
|---|---|---|
| In-domain (seen cells, unseen roots) | 11 / 33 (lost 1, invalid 3) | 18 / 33 (lost 0, invalid 3) |
| Unseen tool-object combination | 6 / 13 (lost 2, invalid 1) | 11 / 13 (lost 0, invalid 1) |
| OOD tool | 7 / 15 (lost 0, invalid 1) | 11 / 15 (lost 0, invalid 1) |
| OOD object | 6 / 13 (lost 0, invalid 3) | 8 / 13 (lost 1, invalid 3) |
| Held-out physics | 6 / 11 (lost 1, invalid 1) | 7 / 11 (lost 0, invalid 1) |
| **All, paired (85)** | **36 / 85 (42 %)** | **55 / 85 (65 %)** |

By task (paired): reorient 10 / 31 vs 17 / 31; reposition 20 / 33 vs 26 / 33; repose 6 / 21 vs 12 / 21 (corrected 11-29 07:30; first written as 7 / 21) (repose = orientation + position).
Discordant pairs: ceiling only 21, ours only 2 (exact two-sided sign test p < 0.001); both 34, neither 28. Ours used 14.5 decisions per
trial on average against 10.2 for the ceiling; mean decision latency of ours 3.4 s (CPU inference); the ceiling's latency is not logged.
Caveats: the default model predicts whole-primitive outcomes (it is not a stepwise world model); trained on the workstation's data only
(L500: 500 transitions per cell, v1 + v2 collection); the test scenes use v2 fixtures (<= 15 mm), so these numbers are not comparable with
the laptop's earlier checks (v1 scenes); small per-suite samples, no per-suite confidence intervals.

### Layer 1200 check (user request 2026-11-28 22:20; final 2026-11-29 07:13)

Unit bdex-p61_wsc_L1200 (scripts/v61/wscheck61_L.sh 1200) waits for snapshots/L1200.json (projected about 04:00-05:00 on 11-29), then
rebuilds shards, trains W61_L1200 (exactly 1 200 transitions per cell) and runs the same test route; the ceiling W61_SIM is reused (same
trials and scene variants). Resume: `bash scripts/guard/launch.sh p61_wsc_L1200 1G --env opman -- bash scripts/v61/wscheck61_L.sh 1200`.

**Result (final).** Snapshot L1200 at 06:13; shards 06:23; W61_L1200 trained 06:24-06:50 (679 745 samples = 1 200 per cell, 573 cells;
40 000 steps = the step cap of train61, final train loss 0.176; W61_L500: 34 301 steps, 0.166); test route 06:50-07:13. Paired on the 85
trials valid for all three methods (same trials, scene variants and controller):

| Suite | Ours, 500 per cell | Ours, 1 200 per cell | Privileged simulator ceiling |
|---|---|---|---|
| In-domain | 11 / 33 | 11 / 33 | 18 / 33 |
| Unseen combination | 6 / 13 | 8 / 13 | 11 / 13 |
| OOD tool | 7 / 15 | 6 / 15 | 11 / 15 |
| OOD object | 6 / 13 | 4 / 13 | 8 / 13 |
| Held-out physics | 6 / 11 | 5 / 11 | 7 / 11 |
| **All** | **36 / 85** | **34 / 85** | **55 / 85** |

By task: reorient 10 / 31, 9 / 31, 17 / 31; reposition 20 / 33, 18 / 33, 26 / 33; repose 6 / 21, 7 / 21, 12 / 21. Lost objects 4, 3, 1.
Decisions per trial 14.5, 15.6, 10.2; decision latency of the 1 200 model 3.2 s. Discordant pairs: 1 200 only 4 vs 500 only 6 (sign test
p = 0.75, no detectable change); ceiling only 21 vs 1 200 only 0.
Interpretation: 2.4x more data per cell did not raise closed-loop success on this route. A confound: the step cap (40 000) means the 1 200
model saw each sample about 16 times against about 32 for the 500 model, and its final training loss is higher; under-training is not ruled
out. Next diagnostics: retrain the 1 200 snapshot without the step cap (e.g. 80 000 steps), log validation loss, and compare the model's
ranking of the frozen candidate sets with the simulator's at the decisions where ours and the ceiling diverge (proposal vs ranking error).
