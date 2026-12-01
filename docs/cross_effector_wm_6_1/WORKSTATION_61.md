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
| Target per cell | 500 | **4 000** (DW7, 11-29 18:37; DW2: 3 000; first 1 500) |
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

## Updating to a newer collection policy (both machines)

After the 11-29 merge the collection policy is v3 (DECISIONS_61 DW1 + DW4; COLLECTION_V2_61.md, COLLECTION_V3_61.md): low fixtures (rail10,
rail15, step8, ledge15), size classes from the smallest planar width, `--contact3` in the teacher (collect61 TEACH). The laptop's own D26
size-aware source fields in control.json (`sources_large`, `sources_small`, `p_face_fixture`) are no longer read. To update a running machine:
```bash
git pull
python3 -c "import json,os;p='results/phase_6_1/control.json';c=json.load(open(p));c['sources']=dict(teacher=0.15,fixture=0.30,edge=0.30,coverage=0.25);json.dump(c,open(p+'.tmp','w'),indent=1);os.replace(p+'.tmp',p)"
bash scripts/v61/orch61.sh stop; P61_ROOT_BASE=<its base> P61_MAX_LAYER=<its cap> bash scripts/v61/orch61.sh start
```
New workers use the new code; running ones finish with the old code (roots are labelled by phase61.variant.collection_version).

## Monitoring (Claude Code on this machine: run this checklist every 30 min; no questions to the user, fix and relaunch)

```bash
cat results/phase_6_1/state.json | python3 -c "import json,sys;s=json.load(sys.stdin);print({k:v for k,v in s.items() if k not in('counts','sources')})"
systemctl --user is-active bdex-p61_orch bdex-p61_stats
tail -5 results/logs/p61_orch.log
find results/logs -name 'p61_w_*.log' -mmin -30 -exec grep -l FAILED {} \;     # new failures
```

Healthy: `running` close to `workers_target` (25), `failed_last20` near 0, `anon_gb` below the gate, `total` increasing, both units active.
- Orchestrator inactive: `P61_ROOT_BASE=50000 P61_MAX_LAYER=4000 bash scripts/v61/orch61.sh start` (it rebuilds all counts from disk).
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

**Executed 12-01 10:18 on the laptop** with scripts/v61/pull_ws61.sh (pull over Tailscale, `ssh yif-aloe`; checks below passed: 0 job-dir
collisions, disjoint roots, identical manifests; workstation variants.jsonl kept in results/phase_6_1/ws_side/variants).

Before merging (checked on the laptop 11-30 21:30-22:00; the format is identical, but `--ignore-existing` alone is not enough):
- **Shared per-(cell, task) files** exist on both machines under the same path: `rec/<cell>/<task>/T61/manifest.json` (run constants:
  com_b, system57 with assets_sha; compare assets_sha, then either copy is fine) and `rec/<cell>/<task>/T61/variants.jsonl` (one line per
  root; with --ignore-existing the other machine's lines are dropped -- append them instead). Training reads the root jsons, not these files;
  only stats61 (data card) uses variants.jsonl.
- **Branch-store job directories** `br/<cell>/<task>/j<jid>` use a decisecond time stamp: unique within a machine (laptop: 10 606 jobs, no
  repeat), not guaranteed across machines. Compare the `jdir` fields of both ledgers (results/phase_6_1/ledger.jsonl) before copying; a
  collision would silently drop that job's per-tick data under --ignore-existing.
- **Versions**: both machines hold pre-v3 data (laptop v1 before 11-29 11:39; workstation v1 / v2). Select with
  root json phase61.variant.collection_version (missing = v1); phase61.host and the root's commit give machine and code version.
- **Disk**: laptop data 29 GB on 11-30 22:00 (rec 3.6 GB, br 25 GB, shards 1.1 GB), about 53 GB at the 2 000-per-cell cap of the new
  objects, leaving about 55 GB free; the workstation's data are probably larger. Prefer merging onto the training machine; outcome models
  need only rec (shards are rebuilt from the merged rec; per-cell shard files have the same name on both machines and cannot be copied
  together); br is needed only for per-step models and budget accounting.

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

## Diagnostics of the simulator ceiling (2026-11-29 08:00-08:52)

1. **48-decision budget (tick cap x2) on the 30 failures of W61_SIM** (`wscheck61.py --method sim --tag W61_SIM_D48 --subset W61_SIM
   --decisions 48`): 0 / 30 rescued (no executable candidates 0 / 14, near misses 0 / 5, face change without progress 0 / 10, lost 0 / 1).
   In 4 of the 5 near misses the last 10 decisions at budget 24 had 0 executable candidates (0 / 340 - 0 / 420): the object was pushed into a
   state without a feasible tool pose; with 48 decisions two stayed stuck, two executed again without reaching 3 cm (3.3 -> 3.8 cm,
   8.4 -> 7.1 cm). The budget is not the bottleneck; candidate coverage is.
2. **Candidate preparation failures in all collected data** (`scripts/v61/toolpose61.py` -> results/phase_6_1/toolpose61.json, 2.6 M
   candidates): `no_tool_pose` (prims38.prepare: every tool face x 12 rolls rejected by gripper tilt > ~45 deg, TCP below the table clearance,
   workspace or fixture collision) dominates for bulky tools (apple 81 %, softball 81 %, sponge 74 %, mug 74 %, tomato soup can 73 %) and low
   objects (Lego 88 %, foam brick 81 %, Thomas train 70 %); small objects 82 %, large 37 %. The contact points are sampled by object height
   without regard to the tool size, so side pushes of low objects with bulky tools are infeasible (a 7 cm sphere cannot touch a 2.5 cm high side
   with a horizontal normal without entering the table). The 30 low-yield cells are the worst pairs (apple x Lego 1.8 % executable).
   Proposed fixes (not implemented, user decision): feasibility check at proposal time with resampling; inclined approach at top edges of low
   objects; then a wider gripper tilt; validate offline on recorded decision states, then on the ceiling.

## Four-model comparison (user request 2026-11-29 07:55; running)

Outcome DiT (train61 o_dit), outcome ensemble MLP (train61 o_mlp, 3 members, each with its own PointNet), per-step DiT and per-step MLP
(scripts/v61/l161.py: Phase 5.8 L1 models with the same PointNet geometry as a shared encoder, 10 % plan-start transitions), all trained on the
L1200 snapshot (outcome models 679 745 samples; per-step models 661 515 episodes / 22.1 M ticks, the candidates whose primitive ended before
contact have no per-step transition), 80 000 steps each (outcome: 256 samples per step and member; per-step: 1 024 transitions per step and
member), validation loss every 2 000 steps, best-validation checkpoint. Test: frozen docs/cross_effector_wm_6_1/TEST4_61.json (in-domain
reorient / reposition / repose 30 each, OOD 30 across unseen combination, OOD tool, OOD object, held-out physics; the first 25 trials with a
valid goal of each group are scored), 48-decision budget, plus the privileged simulator ceiling W4_SIM. Data collection has priority: test
routes use 4 units with 25 collection workers; collection returns to 29 at the end.
Resume: `bash scripts/guard/launch.sh p61_run4 1G --env opman -- bash scripts/v61/run4_61.sh` (skips finished models and trials).

## Collection v3 (2026-11-29 11:15; DECISIONS_61 DW4, COLLECTION_V3_61.md)

Workstation collection switched to the v3 candidate generator at 11:15 (collect61 TEACH `--contact3`; orchestrator restarted, 603 cells:
the 30 low-yield cells re-enabled, previous list in results/phase_6_1/inactive_v2.json). The four-model comparison continues with the v2
generator (run4_61.sh); afterwards scripts/v61/run4v3_61.sh repeats it with the v3 generator (`--contact3`), unit bdex-p61_run4v3.
Resume: `bash scripts/guard/launch.sh p61_run4v3 1G --env opman -- bash scripts/v61/run4v3_61.sh`.

**Order changed 11:40 (user):** the v3-generator rollouts (run4v3_61.sh: W4v3_SIM, then the four models) run first; the v2-generator
comparison (run4_61.sh) is paused after W4_SIM (120 / 120) and W4_o_dit (120 / 120) and W4_o_mlp (27 / 120 so far) and resumes after the v3
rollouts (`bash scripts/guard/launch.sh p61_run4 1G --env opman -- bash scripts/v61/run4_61.sh`; finished trials are skipped). All four
models are trained: best validation checkpoint of 80 000 steps: outcome DiT at step 30 000 (val 0.198; later overfitting), outcome MLP at 12 000
(val 1.413; overfitting after), per-step MLP at 80 000 (val 0.537; still improving), per-step DiT at 78 000 (val 0.254). Validation losses are
not comparable across families (different targets and losses).

## Data-version comparison (user request 2026-11-29 15:00; waiting for 300 000 v3 transitions)

Question: does v3 (data and controller) beat v2 at equal data size? Model v2: default outcome DiT trained on 300 000 v2 transitions, tested with
the v2 controller (no `--contact3`). Model v3: the same on 300 000 v3 transitions, tested with the v3 controller (`--contact3`). Both: 80 000
steps max, best-validation checkpoint, identical per-cell quotas (scripts/v61/subset61.py: q_c = min(cap, v2 available, v3 available), so cells
that v2 could hardly collect contribute equally little v3 data; the comparison is at matched combination mix), frozen test set TEST4_61.json,
48 decisions. Reference: the v3 privileged ceiling W4v3_SIM (82 / 98) and the v2 ceiling W4_SIM (57 / 98), not rerun.
Trigger: v3 >= 300 000 transitions (164 428 at 15:00; about 18:00-19:00 at the current rate). Unit bdex-p61_cmp23 (scripts/v61/cmp23_61.sh);
result table results/phase_6_1/checks/cmp23_score.txt. Resume: `bash scripts/guard/launch.sh p61_cmp23 1G --env opman -- bash scripts/v61/cmp23_61.sh`.

**15:40 (user): the three remaining v3 rollouts run in parallel** (W4v3_o_mlp, W4v3_l1mlp, W4v3_l1dit; 4 units each), collection reduced to
13 workers for about 1.5 h; run4v3_61.sh stopped after its W4v3_o_dit route. When the three finish, collection returns to 25 workers and
run4_61.sh (v2-generator routes) resumes. Resume of a v3 route: `bash scripts/guard/launch.sh p61_wsc4v3_W4v3_<m> 1G --env opman -- env
PYTHONPATH=src python scripts/v61/wscheck61.py --method wm --tag W4v3_<m> --model results/phase_6_1/models/W4_L1200_<m> --trials
docs/cross_effector_wm_6_1/TEST4_61.json --decisions 48 --contact3 --units 4 --collect 13 --restore 25`.

### Four-model comparison with the v3 controller: result (final 17:33; `python scripts/v61/score4_61.py W4v3_SIM W4v3_o_dit W4v3_o_mlp W4v3_l1mlp W4v3_l1dit W4_SIM W4_o_dit`)

Frozen test set TEST4_61.json, first 25 valid trials per group (in-domain reorient has only 23 valid of 30), 48 decisions. All models trained on the
L1200 snapshot (v1 + v2 data). v3 controller = `--contact3` at control time.

| Group | v3 privileged ceiling | Outcome DiT | Outcome ensemble MLP | Per-step MLP | Per-step DiT | v2 ceiling | Outcome DiT, v2 controller |
|---|---|---|---|---|---|---|---|
| In-domain reorient | 18 / 23 | 17 / 23 | 12 / 23 | 12 / 23 | 13 / 23 | 16 / 23 | 13 / 23 |
| In-domain reposition | 24 / 25 | 20 / 25 | 18 / 25 | 18 / 25 | 20 / 25 | 19 / 25 | 15 / 25 |
| In-domain repose | 18 / 25 | 8 / 25 | 7 / 25 | 5 / 25 | 2 / 25 | 9 / 25 | 2 / 25 |
| OOD (4 kinds) | 22 / 25 | 13 / 25 | 15 / 25 | 12 / 25 | 13 / 25 | 13 / 25 | 11 / 25 |
| **All** | **82 / 98 (84 %)** | **58 / 98 (59 %)** | **52 / 98 (53 %)** | **47 / 98 (48 %)** | **48 / 98 (49 %)** | 57 / 98 (58 %) | 41 / 98 (42 %) |
| Lost objects | 3 | 4 | 9 | 12 | 14 | 7 | 8 |
| Decisions per trial | 9.7 | 20.2 | 23.0 | 23.6 | 21.9 | 19.6 | 28.3 |

Paired sign tests (scored trials): every model below the v3 ceiling (p <= 3e-6). Between models: outcome DiT vs per-step MLP 16 vs 5 (p = 0.027),
vs per-step DiT 16 vs 6 (p = 0.053), vs outcome MLP 14 vs 8 (p = 0.29); the other pairs p >= 0.38. Outcome DiT with v3 vs v2 controller: 58 vs
41 / 98. Not corrected for multiple comparisons; 98 trials per method.

## Offline prediction error on OOD transitions (user request 2026-11-29 17:45; running)

No OOD transitions with outcome labels existed (collection covers only the 603 training cells; test routes do not record model inputs).
1. OOD set (scripts/v61/oodset61.py, unit bdex-p61_oodset, started 17:44): the collection teacher (v3, every candidate simulated and recorded)
   on the 52 test cells (unseen combination 14, OOD tool 16, OOD object 16, held-out physics 6), 4 roots each (208 roots, roots 920000+),
   4 units, collection 21 workers while it runs. -> results/phase_6_1/oodeval/.
2. Evaluation (scripts/v61/evalood61.py; started automatically after 1): the four L1200 models and the no-motion baseline on the same rows,
   predictions as at planning time; groups in_domain_v3 / in_domain_v1v2 (training cells, validation-split roots) and the four OOD kinds;
   settled rotation error, planar COM error, face-change and loss AUROC. -> results/phase_6_1/evalood/summary.md.
Resume: `bash scripts/guard/launch.sh p61_oodset 1G --env opman -- env PYTHONPATH=src python scripts/v61/oodset61.py --units 4 --collect 21 --restore 25`,
then `bash scripts/guard/launch.sh p61_evalood 16G --env opman_gpu -- env OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v61/evalood61.py`.

**18:00 changes (user: "full effort for v3 data collection").** The OOD prediction test was aborted (7 OOD roots kept and reused); collection
raised to 29 workers; the v2-generator four-model routes (run4_61.sh) paused (W4_SIM, W4_o_dit complete; W4_o_mlp partial); the 300k
comparison (cmp23_61.sh) keeps running but its rollouts use 2 units with 27 collection workers. **Scheduled for 05:00 on 11-30**
(scripts/v61/pred23_61.sh, unit bdex-p61_pred23, waiting): outcome DiT on ALL v3 samples (PRED_v3full) vs the same number of v2 samples
(PRED_v2full, per-cell closest match; subset61 full), OOD set with 2 roots per test cell (3 units, collection 26), then evalood61 on in-domain
validation and OOD transitions (reference W4_L1200_o_dit) -> results/phase_6_1/evalood/summary.md. v3 had 278 983 transitions at 18:00 (about
0.7-0.8 M expected by 05:00, not 1 M). Resume: `bash scripts/guard/launch.sh p61_pred23 1G --env opman -- bash scripts/v61/pred23_61.sh`.

### 300k data-version comparison: result (final 01:42 on 11-30; results/phase_6_1/checks/cmp23_score.txt)

Outcome DiT trained on 299 974 transitions each (identical per-cell quotas over 581 cells; best validation checkpoint of 80 000 steps), frozen
test set TEST4_61.json (98 scored trials), 48 decisions.

| Group | v3 ceiling | v3 data + v3 controller | v2 data + v2 controller | v2 ceiling |
|---|---|---|---|---|
| In-domain reorient | 18 / 23 | 14 / 23 | 10 / 23 | 16 / 23 |
| In-domain reposition | 24 / 25 | 20 / 25 | 17 / 25 | 19 / 25 |
| In-domain repose | 18 / 25 | 10 / 25 | 4 / 25 | 9 / 25 |
| OOD | 22 / 25 | 11 / 25 | 9 / 25 | 13 / 25 |
| **All** | **82 / 98** | **55 / 98 (56 %)** | **40 / 98 (41 %)** | **57 / 98 (58 %)** |
| Lost objects | 3 | 6 | 11 | 7 |
| Decisions per trial | 9.7 | 22.4 | 27.0 | 19.6 |

### Data-version comparison at 300k matched transitions: result (final 2026-11-30 01:42; results/phase_6_1/checks/cmp23_score.txt)

Outcome DiT trained on 299 974 v2 (CMP_v2) or 299 974 v3 (CMP_v3) transitions with identical per-cell quotas over 581 cells (subsets built
19:34; best-validation checkpoints), tested on TEST4_61 (first 25 valid per group, 48 decisions).

| Group | v3 privileged ceiling | v3 data + v3 controller | v2 data + v2 controller | v2 privileged ceiling |
|---|---|---|---|---|
| In-domain reorient | 18 / 23 | 14 / 23 | 10 / 23 | 16 / 23 |
| In-domain reposition | 24 / 25 | 20 / 25 | 17 / 25 | 19 / 25 |
| In-domain repose | 18 / 25 | 10 / 25 | 4 / 25 | 9 / 25 |
| OOD | 22 / 25 | 11 / 25 | 9 / 25 | 13 / 25 |
| **All** | **82 / 98 (84 %)** | **55 / 98 (56 %)** | **40 / 98 (41 %)** | 57 / 98 (58 %) |
| Lost objects | 3 | 6 | 11 | 7 |
| Decisions per trial | 9.7 | 22.4 | 27.0 | 19.6 |

Paired: v3 system vs v2 system 24 vs 9 trials (sign test p = 0.014); v3 ceiling vs v3 system 30 vs 3 (p = 1.4e-6). For reference, the outcome
DiT trained on the L1200 snapshot (v1 + v2, 680k samples) with the v3 controller: 58 / 98; vs CMP_v3 6 vs 9 (p = 0.61). The comparison
changes data and controller together (as requested); the v3 controller alone raised the L1200 model from 41 to 58 / 98, so the effect of v3
data at equal size is not separated by this experiment.

### Prediction error, v3 data vs v2 data (final 07:25 on 11-30; results/phase_6_1/evalood/summary.md)

Outcome DiT on all 854 110 v3 samples (PRED_v3full) vs 854 113 v2 samples (PRED_v2full, per-cell closest match), reference W4_L1200_o_dit (v1 + v2, 1 200 per cell); 69 459 transitions never trained on (validation-split roots of the training cells; OOD set of 104 roots on the 52 test cells, v3 teacher). Settled pose of the representative prediction vs the recorded one.

### in_domain_v1v2: 31685 transitions (4603 face changes, 507 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 22.75 | 89.91 | 5.18 | 0.5 | 0.8524 | 0.5 |
| PRED_v2full | 16.25 | 41.79 | 2.42 | 0.8924 | 0.8866 | 0.9468 |
| PRED_v3full | 17.08 | 44.52 | 2.54 | 0.888 | 0.8809 | 0.9349 |
| W4_L1200_o_dit | 16.56 | 42.28 | 2.45 | 0.8902 | 0.8873 | 0.9379 |

### in_domain_v3: 29473 transitions (3974 face changes, 288 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 22.6 | 89.26 | 4.65 | 0.5 | 0.8638 | 0.5 |
| PRED_v2full | 17.08 | 59.12 | 2.53 | 0.8775 | 0.8895 | 0.9218 |
| PRED_v3full | 17.11 | 52.55 | 2.51 | 0.886 | 0.8886 | 0.9219 |
| W4_L1200_o_dit | 17.48 | 61.17 | 2.57 | 0.875 | 0.8905 | 0.9108 |

### heldout_physics: 1058 transitions (218 face changes, 24 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 21.49 | 90.31 | 5.14 | 0.5 | 0.7892 | 0.5 |
| PRED_v2full | 15.19 | 46.72 | 2.64 | 0.8387 | 0.8191 | 0.7747 |
| PRED_v3full | 14.58 | 51.42 | 2.57 | 0.8362 | 0.825 | 0.8272 |
| W4_L1200_o_dit | 15.42 | 47.89 | 2.6 | 0.8504 | 0.8201 | 0.8633 |

### unseen_combination: 2155 transitions (227 face changes, 7 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 21.09 | 90.17 | 5.22 | 0.5 | 0.8943 | 0.5 |
| PRED_v2full | 15.64 | 54.62 | 2.64 | 0.8912 | 0.9181 | 0.962 |
| PRED_v3full | 15.7 | 57.52 | 2.55 | 0.9096 | 0.9097 | 0.9748 |
| W4_L1200_o_dit | 15.5 | 67.05 | 2.66 | 0.8947 | 0.9176 | 0.946 |

### ood_object: 2156 transitions (501 face changes, 11 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 24.3 | 90.93 | 5.56 | 0.5 | 0.7664 | 0.5 |
| PRED_v2full | 18.94 | 90.36 | 3.28 | 0.6107 | 0.7767 | 0.924 |
| PRED_v3full | 18.69 | 90.27 | 3.21 | 0.6908 | 0.7748 | 0.9157 |
| W4_L1200_o_dit | 20.85 | 90.22 | 3.41 | 0.6125 | 0.7688 | 0.9301 |

### ood_tool: 2932 transitions (627 face changes, 32 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 23.22 | 87.11 | 5.56 | 0.5 | 0.7838 | 0.5 |
| PRED_v2full | 16.26 | 42.69 | 2.65 | 0.9184 | 0.8634 | 0.9386 |
| PRED_v3full | 16.86 | 33.53 | 2.65 | 0.9111 | 0.8562 | 0.9448 |
| W4_L1200_o_dit | 16.47 | 44.82 | 2.69 | 0.9165 | 0.8617 | 0.9342 |

### Prediction error, v3 data vs v2 data (final 2026-11-30 07:25; scripts/v61/pred23_61.sh, results/phase_6_1/evalood/)

Outcome DiT on all 854 110 v3 samples (PRED_v3full, 603 cells) vs 854 113 v2 samples (PRED_v2full, 581 cells; per-cell closest match), 80 000 steps max, best validation checkpoint; reference W4_L1200_o_dit (680k v1 + v2). Rows never trained on: in-domain validation-split roots (v3 and v1 / v2) and the OOD set (scripts/v61/oodset61.py: 104 roots on the 52 test cells, v3 teacher). Predictions as at planning time (8 samples, representative pose). Medians; no confidence intervals.

### in_domain_v1v2: 31685 transitions (4603 face changes, 507 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 22.75 | 89.91 | 5.18 | 0.5 | 0.8524 | 0.5 |
| PRED_v2full | 16.25 | 41.79 | 2.42 | 0.8924 | 0.8866 | 0.9468 |
| PRED_v3full | 17.08 | 44.52 | 2.54 | 0.888 | 0.8809 | 0.9349 |
| W4_L1200_o_dit | 16.56 | 42.28 | 2.45 | 0.8902 | 0.8873 | 0.9379 |

### in_domain_v3: 29473 transitions (3974 face changes, 288 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 22.6 | 89.26 | 4.65 | 0.5 | 0.8638 | 0.5 |
| PRED_v2full | 17.08 | 59.12 | 2.53 | 0.8775 | 0.8895 | 0.9218 |
| PRED_v3full | 17.11 | 52.55 | 2.51 | 0.886 | 0.8886 | 0.9219 |
| W4_L1200_o_dit | 17.48 | 61.17 | 2.57 | 0.875 | 0.8905 | 0.9108 |

### heldout_physics: 1058 transitions (218 face changes, 24 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 21.49 | 90.31 | 5.14 | 0.5 | 0.7892 | 0.5 |
| PRED_v2full | 15.19 | 46.72 | 2.64 | 0.8387 | 0.8191 | 0.7747 |
| PRED_v3full | 14.58 | 51.42 | 2.57 | 0.8362 | 0.825 | 0.8272 |
| W4_L1200_o_dit | 15.42 | 47.89 | 2.6 | 0.8504 | 0.8201 | 0.8633 |

### unseen_combination: 2155 transitions (227 face changes, 7 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 21.09 | 90.17 | 5.22 | 0.5 | 0.8943 | 0.5 |
| PRED_v2full | 15.64 | 54.62 | 2.64 | 0.8912 | 0.9181 | 0.962 |
| PRED_v3full | 15.7 | 57.52 | 2.55 | 0.9096 | 0.9097 | 0.9748 |
| W4_L1200_o_dit | 15.5 | 67.05 | 2.66 | 0.8947 | 0.9176 | 0.946 |

### ood_object: 2156 transitions (501 face changes, 11 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 24.3 | 90.93 | 5.56 | 0.5 | 0.7664 | 0.5 |
| PRED_v2full | 18.94 | 90.36 | 3.28 | 0.6107 | 0.7767 | 0.924 |
| PRED_v3full | 18.69 | 90.27 | 3.21 | 0.6908 | 0.7748 | 0.9157 |
| W4_L1200_o_dit | 20.85 | 90.22 | 3.41 | 0.6125 | 0.7688 | 0.9301 |

### ood_tool: 2932 transitions (627 face changes, 32 object losses)

| Model | Rot. err. median (deg) | Rot. median, face-change rows | COM err. median (cm) | Face AUROC | Face acc. | Loss AUROC |
|---|---|---|---|---|---|---|
| no motion | 23.22 | 87.11 | 5.56 | 0.5 | 0.7838 | 0.5 |
| PRED_v2full | 16.26 | 42.69 | 2.65 | 0.9184 | 0.8634 | 0.9386 |
| PRED_v3full | 16.86 | 33.53 | 2.65 | 0.9111 | 0.8562 | 0.9448 |
| W4_L1200_o_dit | 16.47 | 44.82 | 2.69 | 0.9165 | 0.8617 | 0.9342 |

## Videos (11-30, user request)

- results/phase_6_1/videos/data_reel_new9.mp4: 100 collected transitions of the 9 new objects (one per cell, seeded random over cells with a
  finished root; 100 cells, 14 tools, all 9 objects, reorient 36 / reposition 34 / repose 30), 3x, 3 min 04 s (`datavid61.py reel --systems N
  --name reel_new9`, then `reelcat --name reel_new9`).
- results/phase_6_1/videos/mpc_VID30_PRED_v3full.mp4: 30 MPC rollouts of PRED_v3full (outcome DiT on all 854 110 v3 samples) with the v3
  controller (48 decisions): the first 8 valid trials of each in-domain task group and the first 6 valid OOD trials of TEST4_61.json
  (results/phase_6_1/checks/vid30_trials.json; not chosen by outcome); 17 / 30 succeeded (in-domain reorient 4 / 8, reposition 6 / 8, repose
  3 / 8; unseen combination 2 / 2, OOD tool 2 / 2, OOD object 0 / 2); 6x, 6 min 11 s (`mpcvid61.py reel --checks VID30_PRED_v3full --trials ...`).
