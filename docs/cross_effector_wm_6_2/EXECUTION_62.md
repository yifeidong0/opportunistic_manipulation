# Phase 6.2 execution plan: evaluation of H1-H3 (bold rows of paper Tables I-IV), numbered experiments, two machines

Updated 2026-12-01 10:45 CET (laptop), following `paper/rss.pdf` (11-30) and the user's decisions of 12-01 (DECISIONS_62 E18-E25).
**Live status and the next command for each machine: STATUS_62.md** (each machine updates its own section; git is the channel).

**Master plan: `paper/rss.pdf`** (committed 12-01; Sections III-V define the hypotheses, tables and methods). Paper text that the experiments
make inaccurate is collected in PAPER_CHANGES_62.md and given to the user after all runs end.

**Coordination (user 12-01): both machines sync with git every 15 minutes** (systemd timer bdex-p61_gitsync running scripts/v61/gitsync61.sh:
laptop at :05 / :20 / :35 / :50, workstation at :00 / :15 / :30 / :45, staggered to avoid push races). **After every sync, each machine's
Claude reviews** what changed (STATUS_62.md: its own Inbox and the other machine's section; EXECUTION_62.md; DECISIONS_62.md), adjusts its
queue if needed, and records the adjustment in its STATUS section (laptop review at :07 / :22 / :37 / :52, workstation at :02 / :17 / :32 / :47).
Incoming changes to code that a running job executes are not merged automatically (gitsync REVIEW); the receiving Claude merges them by hand
when its jobs allow.

**Deadline: every training and evaluation run finishes by Friday 2026-12-04 03:00 CET**; Friday 03:00 to Saturday 13:00 is for figures,
videos and writing. Seed 0 of every bold row first; seeds 1-2 only after every experiment has seed-0 numbers.

## 0. Scope and what each experiment must show

Bold rows of `paper/rss.pdf`: Table I Oracle MPC, Diffusion Policy, Per-step PETS-style, Per-step Diffusion WM, OMO-WM; Table II Grounded
in Contact, Per-step Diffusion WM, OMO-WM; Table III Coverage-driven play, Counterfactual play (ours); Table IV Given configuration, Tool
selection only, Joint selection. All other rows stay blank.

| Hypothesis | Supported if | Refuted if | Experiments |
|---|---|---|---|
| H1 shared contact dynamics | OMO-WM success close to the oracle and clearly above the model-free policy on all five splits; lower OOD pose / contact error and higher rank correlation than the alternatives | OOD success near the model-free policy, or OOD prediction no better than the per-step / flow-matching models | E1, E2 |
| H2a temporal abstraction | OMO-WM > per-step DiT and > PETS-style at identical data, candidates, objective and search (H = 2 makes per-step errors compound over two skills) | per-step models equal or better (Phase 6.1: 58 vs 48 / 47 of 98, p 0.027-0.053) | E1.6-E1.8, E2.3 |
| H2b contact-transition data | counterfactual play > coverage-driven play at equal simulation steps, most at small budgets | coverage equal or better | E3 |
| H3 configuration selection | joint > tool only > given; per-category >= cross-category > given | no gain over the given configuration | E4 |

## 1. Frozen protocol (identical for every method of a table)

| Item | Value | Note |
|---|---|---|
| Planner | receding horizon, **H = 2 with beam** (plan A, user 12-01): step 1 = the existing controller's pool (v3 generator, kin-check, no cap) with K = 8 samples; the B = 3 lowest-cost first skills are expanded with N2 = 12 second-step candidates, K2 = 4 samples each; sequence cost = Eq. (4) (terminal goal cost + staging / preparation terms + loss penalty), second step discounted (gamma 0.9); a "no second skill" option keeps one-skill completions unpenalized; execute the first skill, replan | second-step states for learned models: the predicted pose (sample of median cost within the most frequent support face) placed in a planning-only copy of the scene, geometry only, restored afterwards; the executed rollout is never altered. Oracle: true simulated end states |
| H = 1 | OMO-WM also at H = 1 (ablation point and fallback) | cheap |
| Decision budget / success | 48 skills; 15 deg / 3 cm / both, 3 s hold; also object loss and face-change success | as Phase 6.1 |
| Test set | TEST62.json (frozen 11-30): 5 splits, first 72 valid trials per split | 0/1 fixture, no thin-box-upright |
| Seeds | seed s = training seed and planning seed (pool sampling, DDIM noise), same trials | s = 0 first |
| Training data (Tables I, II, IV) | **ROWS62.json** = one explicit sample list used by every model (section 2) | built on the workstation |
| Training schedule | 80 000 steps, best-validation checkpoint (train61 / l161 defaults) | per model: outcome DiT about 0.7 h, per-step DiT 1.3 h, per-step MLP 0.9 h on the RTX 4090 (11-29 run) |
| Table IV | training tools only (14 tools x 2 grasps x supports {none, 2 fixture placements} = 84 configurations); categories box (8 training objects) / non-box (11) | user 12-01 |

## 2. Common training set ROWS62 (E0.1; scripts/v62/curate62.py)

- Source: the workstation's Phase 6.1 data (the per-step models need the per-tick branch stores, which stay on the machine that trains).
  Versions: **v3 first, v2 only where v3 runs out (share <= 0.3), v1 never**. All 19 objects, all 1 206 combinations.
- Composition (user 12-01): **A 50 %** ordinary push / slide / poke (< 3 cm, < 15 deg, incl. contact approaches without motion),
  **B 25 %** yaw >= 15 deg, yaw arcs, refinement proposals (post-flip refinement), route preparation (seat / to_edge), planar moves >= 3 cm,
  **C 25 %** face change or any pivot / flip skill (table / fixture / edge pivots, incl. failed attempts and second-stage pivots). Losses
  follow the skill. Each class is water-filled over the combinations (each gives min(available, level)) -> as balanced as the data allow.
- Size: the largest total with the exact 50 / 25 / 25 split, the v2 cap and the per-step memory / time cap (--max-total from the E0.1c
  pilot). **Note**: in counterfactual data class A is the scarcest (smoke on 3 combinations: available A 104, B 856, C 1 247), so the total is
  about 2 x the available A; the workstation scan gives the real numbers before the user confirms.

## 3. Experiments (IDs) and where they run

L = laptop (18 CPU workers; GPU idle because GPU load halves its CPU collection); W = workstation (22 CPU workers, RTX 4090 shared with
another project: use what is free).

| ID | What | Machine | Needs | Est. cost |
|---|---|---|---|---|
| E0.1a | outcome shards of all W data (shard61, 22 parallel units) | W CPU | - | 1-2 h |
| E0.1b | curate62 scan (22 parts) + select dry run -> class / version counts in STATUS_62 | W CPU | E0.1a | < 1 h |
| E0.1c | per-step data pilot (l162, 50 combinations) -> bytes per tick -> --max-total; final ROWS62; per-step data for ROWS62 (22 parts) + merge | W CPU | E0.1b, l162 (L pushes by Tue 13:30) | 4-6 h |
| E0.2 | frozen sets: TEST62 (done), held-out validation (train61 split), SEL62 for Table IV | L | - | minutes |
| E0.3 | code: l162 + train62 rows, H = 2 planner + --plan-seed + score62, dp62, fm62, rank62, sel62, budget62 export | L (Claude) | - | Tue-Wed, pushed when smoke-tested |
| E0.4 | timing pilot: 4 TEST62 trials per method (not scored) | W CPU | models, H = 2 code | 1 h |
| E1.1 | train OMO-WM (outcome DiT + PointNet) on ROWS62, s0 / s1 / s2 | W GPU | ROWS62, train62 | 0.7 h each |
| E1.2 | train per-step DiT on ROWS62, s0-s2 | W GPU | per-step data | 1.3 h each |
| E1.3 | train per-step PETS-style ensemble on ROWS62, s0-s2 | W GPU | per-step data | 0.9 h each |
| E1.4 | train Diffusion Policy (dp62) on the executed skills inside ROWS62, s0-s2 | W GPU | ROWS62, dp62 | 0.5 h each |
| E1.5 | Oracle MPC (simulator dynamics, H = 2), TEST62 | W CPU | H = 2 code | about 180 CPU-h |
| E1.6 | OMO-WM MPC, H = 2 (and H = 1 ablation) | W CPU | E1.1 | about 54 (+30) CPU-h |
| E1.7 | per-step DiT MPC, H = 2 | W CPU (+GPU) | E1.2 | 80-120 CPU-h (pilot) |
| E1.8 | PETS-style MPC, H = 2 | W CPU | E1.3 | 60-90 CPU-h (pilot) |
| E1.9 | Diffusion Policy (model-free, snapped to the feasible pool) | W CPU | E1.4 | about 20 CPU-h |
| E2.1 | frozen OOD candidate sets (oodset61; W already has 107 roots in results/phase_6_1/oodeval) -> complete | W CPU | - | 2-4 h |
| E2.2 | train GiC-style flow matching (fm62) on ROWS62, s0-s2 | W GPU | fm62 | 0.5 h each |
| E2.3 | Table II metrics (Pos, Rot, Contact = face-change accuracy, Spearman rho, regret) | W GPU | E2.1, E1.1, E1.2, E2.2, rank62 | 1-2 h |
| **E3.1** | **coverage-driven play, all 1 206 combinations, up to layer 400 (user)** | **L CPU, running since 12-01 00:00** | - | ends about Thu 03:00 |
| E3.2 | equal-simulation-budget subsets L100-L400: coverage vs the laptop's v3 counterfactual data (both on the laptop) | L | E3.1 layers | minutes |
| E3.3 | shards of both sets (laptop), copied to W; 8 OMO-WM models per seed (2 schemes x 4 budgets) | L CPU -> W GPU | E3.2 | 0.4 h each |
| E3.4 | offline metrics: face-change AUROC, face-change rotation error, regret, on two held-out sets | W GPU | E3.3, E2.1 | 1 h |
| E3.5 | planning success, in-domain 72 + unseen-combination 72, L400 pair (L100 if time) | L CPU | E3.3 models copied back | about 45 CPU-h |
| E3.6 | coverage maps and budget curves (cov2d62) | L | E3.2 | minutes |
| E4.1 | SEL62 (12 selection + 36 evaluation tasks per category) | L | sel62 | minutes |
| E4.2-E4.4 | scoring 84 configurations x 24 selection tasks; selection; 360 execution trials | W CPU | E1.1, sel62 | about 25 + 30 CPU-h |
| E4.5 / E5 | selected-tool gallery, videos, tables, figures, artifact | L | results | Fri |

## 4. Timeline (CET; T0 = Tue 12-01 00:00)

| When | Workstation | Laptop |
|---|---|---|
| Tue 11:00-13:00 | `git pull`; E0.1a shards; E2.1 completion on spare CPU | E3.1 running; pull of W data (to about 17:00); Claude writes l162 + train62 rows |
| Tue 13:00-15:00 | E0.1b scan + select dry run -> counts to STATUS_62; E0.1c pilot after l162 arrives; user confirms the size | review counts, push final ROWS62 rule |
| Tue 15:00-21:00 | E0.1c per-step data (CPU); GPU: E1.1 s0 as soon as ROWS62 exists | Claude: H = 2 planner, --plan-seed, score62 |
| Tue 21:00-Wed 05:00 | GPU: **per-step first (user)**: E1.2 s0, E1.3 s0, E1.2 s1, E1.3 s1, E1.2 s2, E1.3 s2 | Claude: dp62, fm62, rank62 |
| Wed 05:00-06:00 | per-step training done -> laptop copy verified -> delete W's raw branch stores (frees about 80 GB) | verify the copy (file counts and sizes) |
| Wed 05:00-12:00 | GPU: E1.1 s1-s2, E1.4 s0-s2, E2.2 s0-s2; CPU: E0.4 pilot, then E1.5 / E1.6 / E1.9 s0 | Claude: sel62, SEL62, budget62 export |
| Wed 12:00-Thu 04:00 | CPU: E1.7 / E1.8 s0, rest of Table I s0; GPU: E2.3; E4.2-E4.4 s0 | E3.1 |
| Thu 03:00-08:00 | GPU: E3.3 (8 models, shards from the laptop) | E3.1 ends (layer 400) -> E3.2 -> shards -> copy to W |
| Thu 08:00-Fri 03:00 | CPU: Table I seeds 1-2 (OMO-WM and oracle first, then the others), E4 seed 1-2; GPU: E3.4, Table III seed 1 | CPU: E3.5, Table I seed 1-2 share; figures |
| Fri 03:00 | **all runs end** | |

CPU budget (estimate; E0.4 replaces it): Table I seed 0 about 450 CPU-h (20 h on 22 workers), Table IV about 55, Table III planning
about 45; GPU about 15-25 h with sharing. Seeds 1-2 of Table I fit only partly; priority OMO-WM, oracle, per-step DiT, PETS, DP.

## 5. Paper text to align (user)
D-P1 H = 2 (beam, B = 3) instead of H = 4; step 1 = existing pool, step 2 = 12 candidates; K = 8 / 4. D-P2 Table III budgets 100-400 per
combination as equal simulation steps. D-P3 setup: 19 objects, 1 206 combinations. D-P4 Table II "Contact" = face-change accuracy; GiC =
our re-implementation. D-P5 H3 sentence vs the rows (given / tool only / joint). D-P6 training-set composition 50 / 25 / 25 (section 2).

## 6. Coverage-driven play (E3.1) -- design as run (scripts/v62/cov62.py)
Same simulator, scenes, fixtures, physics randomization, v3 candidate generator, controller and recording as ours; differences:
least-visited of 8 start proposals (state = support face x yaw bin x 3x3 position x free / fixture / edge; unusable starts penalized);
one skill per decision chosen by coverage need of the dimension the family changes / sqrt(1 + uses of the skill bin), skill bin =
family x push-direction octant x elevation (the contact-kind component is inactive, E17); geometric off-table guard; whole-pool feasibility
check; stuck rule; goal-free (a failed goal draw falls back to a reposition goal, E15); only the executed skill is recorded. Equal budget =
simulated control steps (budget62). Resume: `P62_ROOT_BASE=70000 P62_MAX_LAYER=400 bash scripts/v62/orch62.sh start`.
