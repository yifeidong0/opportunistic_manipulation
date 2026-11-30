# Phase 6.2 execution plan: evaluation of H1-H3 (bold rows of Tables I-IV)

Written 2026-11-30 21:15 CET on the laptop (yif-GS66), branch phase6_1_collect (6.2 code lives in scripts/v62 and docs/cross_effector_wm_6_2,
new files only, so the running Phase 6.1 collection is untouched). Source of the experiment definitions: the paper draft
`_RSS_2027__held_object_manipulation (8).pdf` (Section V, Tables I-IV). Decisions: DECISIONS_62.md. State and resume: HANDOFF_62.md.

**Status: plan + code. Large collection, training and comparison runs start only on the user's go.** Small smoke tests are allowed and done
(section 9). The Phase 6.1 collection of the nine new objects keeps running on both machines.

## 0. Scope

Only the rows the user marked bold are run in Phase 6.2; every other row of Tables I-IV stays blank (`\tbd`).

| # | Table | Row | What it is | Status |
|---|---|---|---|---|
| 1 | I (H1 planning) | Oracle MPC | same planner, simulator as dynamics (privileged upper reference) | code exists (wscheck61 --method sim) |
| 2 | I | Diffusion Policy | model-free policy trained on teacher-executed skills | to implement (dp62.py) |
| 3 | I | Per-step PETS-style | per-step probabilistic ensemble (MLP), rolled out over each skill | code exists on the workstation (l161, l1mlp) |
| 4 | I | Per-step Diffusion WM | per-step DiT, same backbone and data as OMO-WM, rolled out over each skill | code exists (l161, l1dit) |
| 5 | I | OMO-WM (ours) | outcome DiT + PointNet geometry | code exists (train61 o_dit) |
| 6 | II (H1 prediction / decisions) | Grounded in Contact | flow-matching skill-effect model adapted to our setting | to implement (fm62.py) |
| 7 | II | Per-step Diffusion WM | = row 4, prediction quality | evaluator partly exists (evalood61) |
| 8 | II | OMO-WM (ours) | = row 5 | idem |
| 9 | III (H2 data curation) | Coverage-driven play | collection that spreads visits over the state space | **code done + smoke-tested (cov62 / collect62)** |
| 10 | III | Counterfactual play (ours) | our data, sub-sampled to the same simulation budget | **code done (budget62)** |
| 11 | IV (H3 selection) | Given configuration | no selection | to implement (sel62.py) |
| 12 | IV | Tool selection only | choose the tool | idem |
| 13 | IV | Joint selection | choose tool, grasp and support | idem |

Order of work (user): **Table III first** (the only part that needs new data), then the models for Tables I-II, then Table IV, then figures.

## 1. Fixed ingredients (shared by all tables)

- **Simulator, robot, controller, skills**: as in Phase 6.1 (ManiSkill3 / PhysX CPU, xArm7 + parallel gripper, rigid held tool, v3 candidate
  generator `--contact3`, Ours 5.6 controller: kin-check, hinge selection cost, stop 12 deg / 2.4 cm, success 15 deg / 3 cm after a 3 s hold).
- **Training data**: Phase 6.1 collection, 14 training tools x their 67 grasps x 19 training objects = 1 206 cells (T01-T10 + N01-N09); both
  machines, disjoint root ranges (laptop 10000+, workstation 50000+), merged at the shard level (outcome models) or trained on the workstation's
  own branch stores (per-step models).
- **Test set TEST62** (frozen 21:10, docs/cross_effector_wm_6_2/TEST62.json, scripts/v62/test62.py): five splits as in the paper (in-domain over
  all 19 training objects, unseen combination, OOD tool, OOD object, held-out physics), 96 candidate trials per split (32 per task) in a fixed
  order; every method is scored on the **first 72 trials per split with a valid goal** (start, goal and physics are a pure function of cell,
  task and root, so the scored trials are identical across methods). Roots 940000+.
- **Planner defaults** (paper): N = 24 candidates, K = 8 samples. The implemented planner is the one-skill horizon (H = 1) with staged cost;
  multi-skill chaining (H = 4) is not implemented yet -- all Phase 6.2 results use H = 1 and the paper must say so (section 8).
- **Seeds**: 1 planning seed first for every row; 3 seeds (paper caption) only if time allows (section 7).

## 2. Table III (H2: data curation) -- priority 1

### 2.1 Question and claim
At an equal **simulation budget**, does our simulator-guided counterfactual play (goal-directed teacher, every simulated candidate recorded,
transition-emphasizing starts) train a better skill-level model than coverage-driven play, which spreads visits uniformly over the state
space? Prediction (H2): ours has higher face-change AUROC, lower rotation error on face-change transitions, lower regret and higher planning
success, with the largest gap at small budgets.

### 2.2 Coverage-driven play (implemented: scripts/v62/cov62.py)
Same simulator, scenes, fixtures, physics randomization, v3 candidate generator, controller and recording as ours; what differs:
1. **Starts**: 8 start proposals per episode (ordinary, near-fixture, near-edge placements in turn) and the one whose discretized state is
   least visited for this cell is used. State = support face (6) x yaw bin (8) x planar position bin (3 x 3) x support context (free / near
   fixture / near edge). Ties at random; a start that cannot be used (e.g. unstable rest pose) adds 5 penalty visits to its bin.
2. **Skills**: the full candidate pool is generated as for the teacher; one skill is chosen by coverage, not by task cost:
   `score = need(dimension the skill family changes) / sqrt(1 + uses of its skill bin)`, sampled with p ~ score^2. need(d) = visits of the
   current value of state dimension d / mean visits over d's values (> 1: over-visited, so changing d spreads the visits). Families map to
   dimensions: pivots and flips -> face, yaw arcs -> yaw, pushes and pokes -> position, fixture seat / push-to-edge -> context. Skill bin =
   family x push-direction octant and elevation (object frame) x tool contact kind (tip / side / surface point). Candidates are checked for
   kinematic feasibility in sampled order over the whole pool (the teacher checks its whole pool too); the first feasible one is executed.
3. **Safety guard** (geometric, no simulation): pushes and pokes whose nominal end (COM + travel along the push direction) leaves the workspace
   or reaches the table edge get weight 0.05. Without it, 2 of the first 2 smoke episodes ended with the object pushed off the table.
4. **Recording**: only the executed skill (no counterfactual branches); the execution reuses the skill's simulation (no second simulation).
   Goal-free: 10 skills per episode (or until the object is lost); the task's goal is drawn only to keep the same goal rules as ours.
5. **Counts** are per cell, persisted per finished root (results/phase_6_2/cov/counts/<cell>/r<root>.json), so the collection is
   resumable and the coverage state survives power loss.

### 2.3 Equal simulation budget (implemented: scripts/v62/budget62.py)
Budget = simulated control steps (ticks + settle ticks) of every distinct skill rollout that produced a recorded transition. Ours: every
simulated candidate (all recorded). Coverage: the executed skill. The teacher's second simulation of its executed skill is an implementation
artifact and is charged to neither scheme. For each cell, the coverage subset is the first L transitions (L = 100, 200, 300, 500) and ours is
the longest prefix of our **v3** transitions (train61 sample order) with at most the same simulated steps -> `results/phase_6_2/subsets/
{cov,ours}_L<L>.json` (train61 --subset format).
Measured: coverage play 40.3 simulated steps per transition (smoke, 18 transitions); ours (v3) 42.6 / 50.8 / 37.2 steps per transition on
three cells (026g0_N02 / 043g0_T01 / 005g1_N01). At equal budget, ours therefore has roughly 0.8-1.1 times as many transitions as coverage
play; the difference comes from the outcome mix (ours contains more pivots and flips, which run longer). Matching tested on the smoke cell:
coverage 18 transitions / 725 steps vs ours 15 transitions / 714 steps. Approximation: the subset lists roots plus a count; shards drop
candidates whose simulation failed, so the first n shard samples can extend a few samples past the budget in the last root (bounded by the
number of dropped candidates, which the budget already charged).

### 2.4 Scale (decision needed from the user before launch)
Measured cost of coverage play: 4.4 s per transition for a single job of 4 roots including start-up, while the 18 Phase 6.1 workers
ran (smoke 6: 29 transitions in 129 s); thin-box cells cost more because more starts are unusable (smoke 4: 18 transitions in 94 s; the
2-worker orchestrator smoke: 46 transitions in 160 s). Estimate 4.5-7 CPU-s per transition. Options:

| Option | Cells | Per cell | Transitions | CPU-h | Wall-clock with about 32 workers (laptop 18 + half workstation 14) |
|---|---|---|---|---|---|
| A | 1 206 (all tools x grasps x objects) | 500 | 603 k | 750-1 170 | 23-37 h |
| **B (recommended)** | 266 (14 tools x 19 objects, first grasp g0 of each tool) | 500 | 133 k | 165-260 | 5-8 h |
| C | 1 206 | 100 | 121 k | 150-235 | 5-7 h |

B keeps every tool and every object (the user's requirement) and reaches the 500-per-cell budget; A does not fit the four days next to the
other tables. Our budget-matched subset uses the same 266 cells. Laptop root base 70000, workstation 90000 (disjoint).

### 2.5 Training and evaluation
- Shards for BOTH data sets with `shard62.py --min-ok 1` (rank55 drops decisions with < 3 successful candidates; coverage has 1 per decision,
  so both sets use the same setting), written to results/phase_6_2/{cov,ours}/shards (Phase 6.1 shards untouched).
- Models: `train62.py` = train61 o_dit, identical architecture and schedule, at L = 500 for both schemes first (2 models), then L = 100, 200,
  300 for the budget curve (6 models). Workstation GPU, about 15-30 min each.
- Metrics (Table III columns): face-change AUROC and rotation error on face-change transitions on two held-out sets reported separately
  and averaged (validation roots of both schemes on the 266 cells); selection regret on frozen candidate sets (teacher decisions, rank62);
  planning success on TEST62 in-domain (72) and OOD (72, pooled over the four OOD splits) for the L = 500 pair.
- Figures (scripts/v62/cov2d62.py, tested): planar COM coverage maps, support-face x yaw occupancy, outcome-class composition, 2D PCA of
  settled states, occupied state bins and normalized entropy per scheme; plus budget curves (AUROC, rotation error, success vs simulated steps).

### 2.6 Commands (on the user's go)
```bash
# cells of option B (first grasp of each tool x 19 objects)
python3 -c "import json;C=json.load(open('docs/cross_effector_wm_6_1/CELLS_61.json'))['cells'];print(json.dumps(sorted(k for k,v in C.items() if v['grasp'].endswith(':g61_0'))))" > docs/cross_effector_wm_6_2/CELLS_COV_B.json
mkdir -p results/phase_6_2/cov && echo '{"workers": 18, "roots_per_job": 4, "sources": {"teacher": 1.0}}' > results/phase_6_2/cov/control.json
bash scripts/guard/launch.sh p62c_orch 2G --env opman -- env P62_CELLS=docs/cross_effector_wm_6_2/CELLS_COV_B.json P62_MAX_LAYER=500 P62_ROOT_BASE=70000 python scripts/v62/collect62.py
# workstation: same with P62_ROOT_BASE=90000 and its own worker count; merge: rsync -a --ignore-existing <ws>:.../results/phase_6_2/cov/data/ results/phase_6_2/cov/data/
python scripts/v62/budget62.py match --cov results/phase_6_2/cov/data --ours results/phase_6_1/data --version v3 --layer 500 --tag L500
PYTHONPATH=src ... python scripts/v62/shard62.py --root results/phase_6_2/cov
PYTHONPATH=src ... python scripts/v62/shard62.py --root results/phase_6_1 --out results/phase_6_2/ours/shards --cells <cells of the subset>
OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v62/train62.py --shards results/phase_6_2/cov/shards --tag C62_L500 --subset results/phase_6_2/subsets/cov_L500.json
OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v62/train62.py --shards results/phase_6_2/ours/shards --tag O62_L500 --subset results/phase_6_2/subsets/ours_L500.json
python scripts/v62/cov2d62.py --set "Counterfactual play (ours)=results/phase_6_2/ours/shards:results/phase_6_2/subsets/ours_L500.json" \
  --set "Coverage-driven play=results/phase_6_2/cov/shards:results/phase_6_2/subsets/cov_L500.json" --out results/phase_6_2/figs
```
Our v3 data on the 266 cells: the laptop has about 450 v3 transitions per old cell and up to 2 000 per new cell; the workstation about
1 800 per old cell. The ours-subset is built where enough v3 data exist (workstation for old cells) -- budget62 reports cells where ours has
less data than the budget allows (`short_cells`).

## 3. Final training set and models for Tables I-II -- priority 2

- **Data**: merged shards of both machines (outcome models) after the new-object collection ends; curated composition as planned by the
  user (raise face changes, pivots / transitions and refinements, lower ordinary pushes; target rare / mid / common = 1/3 / 1/3 / 1/3 by the
  measured outcome classes) at about 1 M samples -> `curate62.py` (to write; same subset format). The natural-composition set of equal size
  is kept for reference.
- **Models** (workstation GPU, half capacity): OMO-WM (train61 o_dit, 80 k steps, best validation checkpoint, about 1 h); per-step DiT and
  per-step MLP ensemble (l161, on the workstation's branch stores, about 2-3 h each); GiC-style flow-matching model (fm62.py, about 1 h);
  Diffusion Policy (dp62.py, about 1 h). Geometry tables must be rebuilt on any machine that trains (27 objects):
  `OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/geom61.py`.
- **Grounded in Contact (row 6), our re-implementation**: conditional flow matching (rectified flow, 10 Euler steps, K samples) on the same
  9-D settled outcome and the same inputs as OMO-WM, so the row isolates the generative objective; the paper must call it "GiC-style
  flow-matching skill-effect model (our re-implementation)". Architecture details of Kim et al. are to be aligned by the user (not verified).
- **Diffusion Policy (row 2)**: conditional diffusion over the parameters of the teacher-executed skill (branch entries flagged
  `selected`), conditioned on state, goal and geometry; at test time it ranks the candidate pool by the policy's denoising loss and executes
  the best, so the controller and the candidate generator are identical to the other rows ("candidate-projected Diffusion Policy").

## 4. Table I (H1 planning) -- priority 3

- Rows 1, 2, 3, 4, 5 on TEST62 (5 splits x 72 scored trials), H = 1, N as implemented, K = 8, 24-decision budget, `wscheck61 --contact3
  --trials docs/cross_effector_wm_6_2/TEST62.json` (methods: `sim` for the oracle, `wm` with the model directory for the learned models;
  per-step models through pred61's dispatch). Scoring: first 72 valid per split (score62.py, to write; generalizes score4_61).
- Cost per seed: learned models about 5 CPU-min per trial, oracle about 8 -> about 30 CPU-h per learned row and about 55 for the oracle;
  all five rows about 180 CPU-h, i.e. about 6 h on 30 cores per seed. Per-step rollouts are slower on CPU -> run them on the workstation.

## 5. Table II (H1 prediction and decision quality) -- with priority 3

- Rows 6, 7, 8. Held-out transitions: the OOD teacher set (oodset61, v3 teacher on the 52 test cells, 4 roots each, all candidates recorded;
  about 3 CPU-h) plus in-domain validation roots.
- Columns: Pos (cm) and Rot (deg) = settled COM / rotation error of the representative prediction (evalood61); **Contact (%)** = accuracy of
  the predicted support-contact transition (face change yes / no) -- the definition must be stated in the paper; **Rank (rho)** = Spearman
  correlation between predicted and simulated candidate costs per decision; **Regret** = simulated cost of the model's choice minus the
  best simulated cost in the same frozen candidate set (rank62.py, to write: candidates of one teacher decision = one frozen set, simulated
  outcomes from the records, predicted costs with the planner's hinge cost over K samples).

## 6. Table IV (H3 tool selection) -- priority 4

- **Procedure** (paper Sec. IV-C, H = 1 for now): a configuration c = (tool, grasp, support placement) is scored without execution by the
  planner's predicted cost from the task's start state, J*(c) = min over the candidate skills of the expected cost (K samples); the selected
  configuration is then fixed during execution.
- **Settings (rows)**: given configuration = a random (tool, grasp, support) per task (seeded), no selection; tool selection only = choose
  the tool, with each tool's default grasp g0 and the task's given support, so that only the tool factor changes; joint selection = choose
  tool and grasp, and the support per task.
- **Columns**: per-category = one tool and grasp per object category chosen by the mean J* over that category's selection tasks;
  cross-category = one tool and grasp for all categories. Support still chosen per task. Categories = asset family (DECISIONS_62 E11): box
  (8 training objects) and non-box (10 irregular + 1 elongated). The given-configuration row involves no selection, so it is the same
  number in both columns (one random draw per evaluation task).
- **Selection score** (paper Sec. IV-C): J*(c) = min over skill sequences of the Eq. (4) objective from the start state with configuration
  c; with H = 1 this is the best single candidate's expected cost including the staging term and the loss penalty. Selection tasks
  (starts and goals) are disjoint from the evaluation tasks.
- **Sizes**: 12 selection tasks per category x 28 tool-grasps (2 grasps per tool) x 3 support options (none, low rail, step) about 2 k
  scoring runs x about 40 s = about 22 CPU-h; evaluation 24 held-out tasks per category and setting -> 3 x 2 x 2 x 24 = 288 closed-loop trials
  about 24 CPU-h. sel62.py (to write) wraps mpc61 with --arm wm --max-decisions 1 and reads the predicted costs from the decision record.
- **Qualitative**: the selected tool and grasp per category with the ranked predicted costs (gallery figure), and executions of the selected
  configurations (mpcvid61).

## 7. Compute plan (estimate; starts on the user's go)

| Block | Where | Size | Estimate |
|---|---|---|---|
| Table III collection (option B) | laptop 18 + workstation about 14 workers | 133 k transitions | 5-8 h |
| Table III shards + 8 models + figures | workstation GPU | | 3-4 h |
| Table III evaluation (offline + 2 x 144 trials) | CPU | | about 3 h |
| Final curated set + 5 models (rows 2-6, 8) | workstation GPU | | about 8 h |
| OOD transition set (Table II) | CPU | 208 teacher roots | about 3 h |
| Table I (5 rows x 360 trials, 1 seed) | CPU, per-step rows on the workstation | | about 6-8 h |
| Table II evaluation | GPU / CPU | | about 1 h |
| Table IV scoring + 288 trials | CPU | | about 1 day of CPU, about 4-6 h wall |
| Figures, videos, artifact page | | | about 0.5 day |

Collection of the new objects keeps priority on CPU until it ends (workstation estimate about 11:00 on 12-01); Table III collection uses the
CPU after that, or a share of it earlier if the user decides.

## 8. Notes for the paper (to keep the text consistent with what is run)
- State H = 1 (one-skill lookahead with staged cost) for all Phase 6.2 results; Eq. (4) with H > 1 is future work unless implemented.
- Table III: define the simulation budget (simulated control steps); say that coverage play records only executed skills and uses a geometric
  safety guard; report both held-out sets.
- Table II "Contact (%)" = support-contact transition (face change) accuracy; "Grounded in Contact" row = our flow-matching re-implementation.
- Table I caption says 3 seeds; report 1 seed unless more are run.
- Table IV: one-skill scoring approximation; categories = SPLIT_V3 kinds.

## 9. Code status (all new files; nothing in scripts/v61 or scripts/v57 is modified)

| File | Purpose | State |
|---|---|---|
| scripts/v62/cov62.py | coverage-driven play job (hooks around mpc61) | written, 6 smoke tests (RUN_LOG_62.md); last: 29 transitions, no losses, 0 double simulations |
| scripts/v62/q62.sh | worker script | tested |
| scripts/v62/collect62.py | orchestrator (copy of collect61, own data root / units) | tested end-to-end (2 cells, 2 workers, 46 transitions), then data removed |
| scripts/v62/budget62.py | budget accounting, equal-budget subsets | stats and match tested (smoke cell vs our v3 data) |
| scripts/v62/shard62.py | shards for any root, --min-ok | tested (smoke data) |
| scripts/v62/train62.py | train61 on any shards | written (thin wrapper; first run at launch) |
| scripts/v62/cov2d62.py | coverage figures and statistics | tested |
| scripts/v62/test62.py | frozen TEST62 | done (TEST62.json) |
| score62.py, rank62.py, curate62.py, fm62.py, dp62.py, sel62.py | scoring, Table II metrics, curated set, GiC-style model, Diffusion Policy, Table IV | to write, in this order |
