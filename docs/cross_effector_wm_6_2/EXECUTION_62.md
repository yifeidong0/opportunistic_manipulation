# Phase 6.2 execution plan: evaluation of H1-H3 (bold rows of paper Tables I-IV), numbered experiments, 80-hour schedule

Updated 2026-12-01 00:15 CET (laptop), following the paper draft `paper/rss.pdf` (11-30 23:32). Decisions: DECISIONS_62.md. State and
resume: HANDOFF_62.md. Smoke tests: RUN_LOG_62.md.

**Rule: experiments are started only when the user names their number (E-id) and the machine.** The only experiment running is E3.1
(coverage-driven play on the laptop, started 12-01 00:00 by the user's instruction). Everything that needs trained models waits for the
workstation's final training data.

## 0. Scope and what each experiment must show

Bold rows of `paper/rss.pdf` (checked from the PDF fonts): Table I Oracle MPC, Diffusion Policy, Per-step PETS-style, Per-step Diffusion WM,
OMO-WM; Table II Grounded in Contact, Per-step Diffusion WM, OMO-WM; Table III Coverage-driven play, Counterfactual play (ours); Table IV
Given configuration, Tool selection only, Joint selection. All other rows stay blank.

| Hypothesis (paper) | Evidence that supports it | Evidence that would refute it | Experiments |
|---|---|---|---|
| **H1** shared contact dynamics: one geometry-conditioned skill-effect model predicts well enough to plan with unseen objects and tools | OMO-WM success close to the oracle and clearly above the model-free policy on all five splits, with a modest in-domain to OOD drop; lower OOD pose / contact error and higher rank correlation than the alternatives | OOD success near the model-free policy, or OOD prediction no better than the per-step / flow-matching models | E1.x, E2.x |
| **H2a** temporal abstraction: skill-outcome prediction plans better than per-step dynamics | OMO-WM > per-step DiT and > PETS-style ensemble at matched data, backbone, candidates, objective and search budget (Table I), and better regret (Table II) | per-step models equal or better (Phase 6.1 v1 + v2 data: 58 vs 48 / 47 of 98, p 0.027-0.053, so not yet settled) | E1.6-E1.8, E2.3 |
| **H2b** contact-transition data: counterfactual play beats coverage-driven play at equal simulation budget, most at small budgets | higher face-change AUROC, lower face-change rotation error and regret, higher planning success, at every budget | coverage play equal or better at matched simulation steps | E3.x |
| **H3** joint selection of tool, grasp and support beats fixed or tool-only choices and finds tools that work across tasks | joint > tool only > given configuration, per-category >= cross-category > given | no gain over a random configuration | E4.x |

## 1. Frozen protocol and hyperparameters (identical for every method in a table)

| Item | Paper (rss.pdf) | Used in Phase 6.2 | Note |
|---|---|---|---|
| Planning horizon H | default 4 (Eq. 4) | **1** | the implemented planner is one-skill receding horizon with staged cost (C_prep) and loss term; multi-skill chaining is not implemented. Paper must state H = 1 for these results (D-P1). Oracle with H = 4 would cost about N^H simulations per decision. |
| Candidate pool N | 24 | **24 feasible candidates** (`--pool-mult 2`, uniform seeded subsample to 24 if more) | measured today: v1 controller median 16 feasible of 30 proposed, so a cap alone is not enough; flag `--pool-n 24` to write (E0.3) |
| Rollouts per candidate K | 8 | **8** (DDIM, 10 steps) | OMO-WM, per-step DiT, flow-matching; PETS-style: one rollout per member (trajectory sampling) |
| Cost | Eq. (4): C_goal + C_prep + lambda_loss p_loss | hinge cost with staged terms, lambda_loss = 180 (COST54) | as in all Phase 6.1 results |
| Decision budget | "planning budget" | 48 skills per trial | TEST4_61 protocol (Phase 6.1 v3 results 58 / 98) |
| Success | 15 deg / 3 cm / both, 3 s hold | same | also report object loss and face-change success |
| Test set | 5 splits, 72 trials per split | TEST62.json (frozen 11-30 21:10): first 72 trials per split with a valid goal | 0/1 fixture and no-thin-box-upright rules apply |
| Seeds | 3 (Table I caption) | seed s = model training seed s **and** planning seed s (pool subsample + DDIM noise), same trials | seed 0 for all rows first, then seeds 1, 2 by priority (section 4) |
| Training | train61 defaults | outcome DiT 80 000 steps, best-validation checkpoint, PointNet geometry, face-change re-weighting as in the paper | verify the re-weighting flag in train61 (E0.3) |
| Data | ~1.2 M, 603 combinations (setup text) | final merged set of both machines, 1 206 combinations (14 tools x their grasps x 19 objects) | setup text in the paper is outdated (D-P3) |

## 2. Experiments (IDs)

Columns: machine (L = laptop, 18 CPU workers; W = workstation, the usable half: about 29 CPU workers and the RTX 4090), depends on, size,
estimated cost, output. Costs are estimates from Phase 6.1 measurements; E0.4 replaces them by measured times before E1 / E3.5 / E4 start.

### E0. Preparation (no paper numbers)
| ID | What | Machine | Depends on | Cost | Status |
|---|---|---|---|---|---|
| E0.1 | Freeze the final training data after W's collection stops at 12-01 10:00 (DW10): **common training set D for every model of Tables I-II = the workstation's data at one milestone per combination (default m = 1 200, the train61 / l161 milestone rule, so outcome and per-step models see the identical candidate set)**; the laptop's branch stores (25 GB) do not fit on W (disk threshold 24 GB, DW11), so laptop data enter only through `rec` (about 5 GB; outcome-model-only extras, not used in matched comparisons). Rebuild shards, per-step data (l161 data/merge at m) and geometry tables (geom61, all training + test objects). Merge caveats: WORKSTATION_61 | W | W collection stop (10:00) | 2-4 h (per-step data build dominates) | commands exist (shard61, l161 data/merge, geom61) |
| E0.2 | Frozen evaluation sets: TEST62 (done), held-out validation roots (sha split of train61), SEL62 (Table IV, E4.1) | L or W | - | minutes | TEST62 done; SEL62 to write |
| E0.3 | Code: `--pool-n 24` and `--plan-seed s` in the controller, score62 (TEST62 scorer), rank62 (Table II metrics), dp62 (Diffusion Policy), fm62 (GiC-style flow matching), sel62 (Table IV), face-change re-weighting check | - | - | about 1 day of coding | to write; smoke-tested before use |
| E0.4 | Timing pilot: 4 TEST62 trials per Table I method (oracle, OMO-WM, per-step DiT, PETS-style, DP) with the final protocol; not scored | W | E0.3, E1.1-E1.4 seed 0 | about 1 h | - |

### E1. Table I -- H1 planning (task success on 5 splits x 72 trials)
| ID | Row | What | Machine | Depends on | Size per seed | Est. cost per seed |
|---|---|---|---|---|---|---|
| E1.1 | OMO-WM (ours) | train outcome DiT + PointNet (train61 o_dit), seeds 0 / 1 / 2 | W GPU | E0.1 | 3 models | 0.5-1 h GPU each (W61_L500 took 16.5 min) |
| E1.2 | Per-step Diffusion WM | train per-step DiT (l161 dit, same backbone, geometry, data), seeds 0-2 | W GPU | E0.1 | 3 models | 2-3 h GPU each |
| E1.3 | Per-step PETS-style | train per-step probabilistic MLP ensemble (l161 mlp), seeds 0-2 | W GPU | E0.1 | 3 models | 1-2 h GPU each |
| E1.4 | Diffusion Policy | train dp62: conditional diffusion over the teacher-executed skill parameters (state, goal, geometry as condition) | W GPU | E0.1, E0.3 | 3 models | 0.5-1 h GPU each |
| E1.5 | Oracle MPC | simulator in place of the model, same pool (N = 24), objective, H = 1; privileged upper reference | W or L CPU | E0.3 only (no training) | 360 trials | about 60 CPU-h |
| E1.6 | OMO-WM (ours) | MPC with E1.1 model | W / L CPU | E1.1, E0.3 | 360 trials | about 30 CPU-h |
| E1.7 | Per-step Diffusion WM | MPC, each candidate rolled out per step over the skill | W CPU (+GPU if available) | E1.2 | 360 trials | 60-90 CPU-h (pilot E0.4) |
| E1.8 | Per-step PETS-style | MPC with trajectory sampling over ensemble members | W CPU | E1.3 | 360 trials | 40-60 CPU-h (pilot) |
| E1.9 | Diffusion Policy | model-free: K = 8 skill samples, each snapped to the nearest feasible pool candidate of its family; most frequent candidate executed; no cost or world model | W / L CPU | E1.4 | 360 trials | about 20 CPU-h |

Paired analysis: success per split with denominators, sign tests on the same trials (OMO-WM vs each baseline), object losses, face-change
success, decisions per trial.

### E2. Table II -- H1 OOD prediction and decision quality
| ID | Row / item | What | Machine | Depends on | Cost |
|---|---|---|---|---|---|
| E2.1 | frozen OOD candidate sets | oodset61: v3 teacher on the test cells (unseen combination, OOD tool, OOD object, held-out physics), every candidate simulated and recorded; one decision = one frozen candidate set with simulated outcomes | W CPU (or L) | - (can run now) | about 6 CPU-h |
| E2.2 | Grounded in Contact | train fm62: conditional flow matching (rectified flow, 10 Euler steps, K = 8) on the same inputs, targets (9-D outcome + loss) and data as OMO-WM; labelled "GiC-style re-implementation" | W GPU | E0.1, E0.3 | 0.5-1 h GPU per seed |
| E2.3 | all three rows | Pos (cm) and Rot (deg) of the predicted settled pose; Contact (%) = accuracy of the predicted support-face change; Rank = Spearman rho between predicted and simulated candidate cost per set; Regret = J_sim(chosen) - min J_sim over the set. Per-step DiT rolled out per skill | W GPU | E2.1, E1.1, E1.2, E2.2 | about 1-2 h per seed |

### E3. Table III -- H2 data curation at equal simulation budget
| ID | What | Machine | Depends on | Size / cost |
|---|---|---|---|---|
| **E3.1** | **coverage-driven play (cov62 via collect62/orch62)**: all 1 206 combinations, layers of 100 up to 500 per combination, root base 70000, 18 workers, 4 roots per job. **Running since 12-01 00:00.** | L | - | 603 k transitions; at 13-15 k per hour about 40-46 h (layer 100 after about 9 h). Stop rule: if at T0 + 36 h the projected end of layer 500 is later than T0 + 56 h, stop at the last complete layer at T0 + 56 h |
| E3.2 | equal-simulation-budget subsets at L = 100, 200, 300, 500 (budget62 match; ours = v3 counterfactual data of the merged set) | W | E3.1 layer done, E0.1 | minutes |
| E3.3 | train OMO-WM on each subset (same architecture, schedule, steps scaled by nothing: 80 000 steps, best validation), coverage vs ours | W GPU | E3.2 | 8 models per seed, 0.3-0.5 h each |
| E3.4 | offline metrics: face-change AUROC, rotation error on face-change transitions, regret; evaluated on two frozen held-out sets reported separately -- teacher candidate sets (E2.1 + in-domain validation roots) and held-out coverage episodes (roots 79000+, not used for training) | W GPU | E3.3, E2.1 | about 1 h |
| E3.5 | planning success: TEST62 in-domain (72) and unseen-combination (72) for the L500 pair (L100 pair if time) | W / L CPU | E3.3 | 288 trials per budget, about 25 CPU-h |
| E3.6 | coverage figures (cov2d62: planar maps, face x yaw occupancy, outcome classes, PCA, occupied state bins and entropy) and budget curves | L | E3.2 | minutes |

### E4. Table IV -- H3 configuration selection (OMO-WM, H = 1)
| ID | What | Machine | Depends on | Size / cost |
|---|---|---|---|---|
| E4.1 | frozen SEL62: categories by asset family (box: 8 training objects; non-box: 11); per category 12 selection tasks (start, goal) and 36 evaluation tasks, disjoint roots; candidate configurations = 14 training + 8 unseen tools x 2 grasps x supports {none, 2 fixture placements} | L | - | minutes (script sel62, E0.3) |
| E4.2 | scoring: J*(c) = predicted cost of the best candidate skill from the start state for every configuration on every selection task (one planner decision, no execution) | W CPU | E1.1, E4.1 | 24 tasks x 132 configs x about 40 s = about 35 CPU-h |
| E4.3 | selection: per-category and cross-category (tool, grasp) by the mean start-normalized J*; tool only = tool with default grasp g0 and the task's given support; joint = tool and grasp, support chosen per evaluation task (3 options scored) | W | E4.2 | about 3 CPU-h |
| E4.4 | execution on the 72 evaluation tasks: given configuration (random, seeded; same number in both columns), tool only x 2 columns, joint x 2 columns | W / L CPU | E4.3 | 360 trials, about 30 CPU-h per seed |
| E4.5 | qualitative: selected tool / grasp per category with ranked predicted costs; executions of selected configurations (mpcvid61) | L | E4.4 | - |

### E5. Figures, videos, artifact
E5.1 tables with denominators and paired tests; E5.2 budget curves and coverage maps (E3.6); E5.3 selected-tool gallery (E4.5); E5.4 videos
(same-trial comparisons ours vs baselines, success-first mosaics per the repository standard); E5.5 artifact page from the verified records.

## 3. Schedule (T0 = 12-01 00:00; 80 h = until 12-04 08:00)

| Window | Laptop (18 workers) | Workstation, half (about 29 workers + RTX 4090) |
|---|---|---|
| T0 - T0+10 h | E3.1 coverage | collects new objects until 10:00 (DW10); code E0.3 written (laptop) and smoke-tested |
| T0+10 - 24 h | E3.1 | E0.1 freeze + shards + per-step data; GPU: E1.1 s0 -> E1.4 s0 -> E2.2 s0 -> E1.3 s0 -> E1.2 s0; CPU: E2.1 OOD sets, E1.5 oracle s0 (no model needed) |
| T0+24 - 48 h | E3.1 (layer 300-500) | E0.4 pilot; CPU: E1.6 s0, E1.9 s0, E1.8 s0, E1.7 s0; E2.3 s0; E4.2-E4.4 s0; GPU: seeds 1-2 of E1.1, E1.2, E1.3, E1.4, E2.2 |
| T0+40 - 60 h | E3.1 ends -> E1.x seeds 1-2 trials (laptop CPU) | E3.2-E3.4 (as layers finish), E3.5; Table I seeds 1-2 |
| T0+60 - 80 h | E3.5 / E4.4 seed 1-2, E5 figures and videos | remaining seeds; buffer for re-runs |

CPU budget (estimate): Table I about 250 CPU-h per seed (x3 = 750), Table III planning 25-50, Table IV about 70 per seed, OOD set 6;
available about 1 900 CPU-h on W (29 workers x 65 h) + about 630 on L after coverage -> 3 seeds for Table I fit if the per-step rollouts
cost what is estimated. GPU: about 25 h of training in total.

## 4. Priority if time runs short
1. Seed 0 of every bold row (E1.5-E1.9, E2.3, E3.5 at L500, E4.4).
2. Table III budget curve (L100, L300) offline; Table II GiC row.
3. Seeds 1-2: OMO-WM and oracle first, then per-step DiT, PETS-style, DP; then Table III / IV seeds.

## 5. Paper text to align (D-P items)
- D-P1: results use H = 1 (Sec. V "Other Experiments" says H = 4 default) -- or implement chaining first (not in the 80 h plan).
- D-P2: Table III "budgets from 1,000 to 2,000 transitions per combination" -> 100 to 500 per combination, measured as equal simulation steps.
- D-P3: setup "14 tools ... and the 10 objects form 603 training combinations ... about 1.2 M" -> 19 objects, 1 206 combinations, final count.
- D-P4: Table II "Contact (%)" = support-face-change accuracy; "Grounded in Contact" = our flow-matching re-implementation.
- D-P5: H3 sentence "than selecting these factors independently" vs rows given / tool only / joint: say "than fixed configurations or tool-only selection", or add an independent-selection row.

## 6. Coverage-driven play (E3.1) -- design (implemented: scripts/v62/cov62.py)
Same simulator, scenes, fixtures, physics randomization, v3 candidate generator, controller and recording as ours; what differs:
1. **Starts**: 8 start proposals per episode (ordinary, near-fixture, near-edge placements in turn); the least-visited discretized state for
   this cell is used. State = support face (6) x yaw bin (8) x planar position bin (3 x 3) x support context (free / near fixture / near
   edge). Ties at random; a start that cannot be used (e.g. unstable rest pose) adds 5 penalty visits to its bin.
2. **Skills**: the full candidate pool is generated as for the teacher; one skill is chosen by coverage, not task cost:
   `score = need(dimension the skill family changes) / sqrt(1 + uses of its skill bin)`, sampled with p ~ score^2. need(d) = visits of the
   current value of state dimension d / mean visits over d's values. Families -> dimensions: pivots and flips -> face, yaw arcs -> yaw,
   pushes and pokes -> position, fixture seat / push-to-edge -> context. Skill bin = family x push-direction octant and elevation x tool
   contact kind -- **as run, the contact-kind part is always 'other'** (the skill dictionaries carry no tool-contact field under that name;
   DECISIONS_62 E17), so the novelty term uses family x direction octant x elevation. Feasibility checked in sampled order over the whole
   pool; the first feasible one is executed.
3. **Safety guard** (geometric): pushes and pokes whose nominal end leaves the workspace or reaches the table edge get weight 0.05.
4. **Stuck rule**: after 2 consecutive decisions without a feasible skill, the rest of the root skips the checks; visits count only when a
   skill is executed.
5. **Recording**: only the executed skill; the execution reuses its simulation. Goal-free: up to 10 skills per episode or until the object is
   lost. Counts per cell persisted per root (results/phase_6_2/cov/counts), so the collection resumes after power loss.

**Equal simulation budget** (budget62.py): budget = simulated control steps (ticks + settle ticks) of every recorded skill rollout. Coverage
subset = first L transitions per combination; ours = the longest prefix of our v3 transitions with at most the same steps. Measured: coverage
40.3 steps per transition; ours 37-51 (three combinations), so ours gets about 0.8-1.1 times as many transitions. Approximation: shards drop
candidates whose simulation failed, so the subset can exceed the budget by those few samples in the last root.

**Resume / control** (laptop): `P62_ROOT_BASE=70000 P62_MAX_LAYER=500 bash scripts/v62/orch62.sh start` (state rebuilt from disk);
pause: `touch results/phase_6_2/cov/.pause`; workers: results/phase_6_2/cov/control.json. Workstation share (only if the user decides):
same command with `P62_ROOT_BASE=90000` on its own disk, merged afterwards like the Phase 6.1 data.

## 7. Code status
| File | Purpose | State |
|---|---|---|
| scripts/v62/cov62.py, q62.sh, collect62.py, orch62.sh, switch62.sh | coverage-driven play (E3.1) | written, 6 smoke tests, running since 00:00 |
| scripts/v62/budget62.py, shard62.py, train62.py, cov2d62.py | E3.2-E3.4, E3.6 | written, smoke-tested except train62 (thin wrapper of train61) |
| scripts/v62/test62.py | TEST62 | done |
| --pool-n, --plan-seed, score62, rank62, dp62, fm62, sel62 | E0.3 | to write |
