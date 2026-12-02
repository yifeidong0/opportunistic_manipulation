# Phase 6.2 execution plan: evaluation of H1-H3 (bold rows of paper Tables I-IV), numbered experiments, two machines

Updated 2026-12-01 11:14 CET (laptop), following `paper/rss.pdf` (11-30) and the user's decisions of 12-01 (DECISIONS_62 E18-E25).
**Live status and the next command for each machine: STATUS_62.md** (each machine updates its own section; git is the channel).

**Master plan: `paper/rss.pdf`** (committed 12-01; Sections III-V define the hypotheses, tables and methods). Paper text that the experiments
make inaccurate is collected in PAPER_CHANGES_62.md and given to the user after all runs end.

**Coordination (user 12-01; every 5 minutes since 12:55): both machines sync with git every 5 minutes from the full hour** (systemd timer
bdex-p61_gitsync running scripts/v61/gitsync61.sh: laptop at :00:00 / :05:00 / ..., workstation 30 s later, to avoid push races). **After every sync, each machine's
Claude reviews** what changed (STATUS_62.md: its own Inbox and the other machine's section; EXECUTION_62.md; DECISIONS_62.md), adjusts its
queue if needed, and records the adjustment in its STATUS section (laptop review at :07 / :22 / :37 / :52, workstation at :02 / :17 / :32 / :47).
Incoming changes to code that a running job executes are not merged automatically (gitsync REVIEW); the receiving Claude merges them by hand
when its jobs allow.

**Deadline: every training and evaluation run finishes by Friday 2026-12-04 03:00 CET**; Friday 03:00 to Saturday 13:00 is for figures,
videos and writing. Seed 0 of every bold row first; seeds 1-2 only after every experiment has seed-0 numbers.

## U. User directives (thread of 11-30 / 12-01; binding, newest wins)

1. Scope: only the bold rows of Tables I-IV of paper/rss.pdf; the goal is evidence for H1-H3 that supports the paper's front part.
2. Deliverables: every number of those rows; useful curves and plots; qualitative results, especially which tools are selected; a 2D
   visualization of data coverage (coverage vs counterfactual play) on the artifact page.
3. Table III first (it needs new data): coverage-driven play compared with ours at **equal simulation budget, not equal transition count**;
   coverage play on all 14 tools x 19 objects (1 206 combinations), originally 500 per combination, **stopped at layer 400** (12-01).
4. 12-01 00:00: the laptop stopped the Phase 6.1 paper-data collection and switched to coverage play; never relaunch the 6.1 laptop
   collection. The laptop's collection efficiency must not suffer from other work (transfers at lowest priority, no laptop GPU training).
5. Number every experiment; **12-01 11:15: start all data transfers, collection, training and MPC rollouts as soon as possible**.
6. Budget: about 80 h from 12-01 00:00 with the laptop and half of the workstation (CPU tests with 22 workers, GPU shared: use what is free).
   **Every training and test run ends by Fri 2026-12-04 03:00 CET**; then 1 day 10 h for writing.
7. Hyperparameters follow the paper where reasonable; planner H = 2 (plan A: step 1 as before, step 2 only decides among the good first
   candidates, smaller pool and K there); OMO-WM also at H = 1.
8. Seeds: seed 0 of every experiment first; seeds 1-2 after every experiment has data.
9. Table IV: training tools only; per-category = box vs non-box.
10. Training data: v3 mainly, some v2; all 19 objects; combinations may differ but balanced; as much high-quality data as possible; **never
    discard more than 25 % of all training data**; the 50 / 25 / 25 class split was dropped for the input-side weighting of section 2 (E27).
11. All main models train on the workstation (faster GPU), per-step models first; all workstation data are copied to the laptop over ssh (the
    workstation's data are deleted after the paper is submitted); **any deletion on the workstation is done by the user by hand, after the
    laptop says so**.
12. Coordination: paper/rss.pdf is the master plan (in git); both machines sync with git every 15 min, review after each sync, and keep
    both Claudes aligned; the laptop launches the workstation steps over ssh (single launcher), the workstation Claude monitors, fixes and
    reports (STATUS_62).
13. Paper text the experiments make inaccurate is collected in PAPER_CHANGES_62.md and given to the user after all runs end.
14. (12-01 12:35) paper/main.tex and paper/references.bib are in git (commit 6e82c749). **As soon as a result is verified (final run, denominators
    in RESULTS_62.md), fill it into the paper's tables / text** (previous LaTeX kept as a comment above the replacement), recompile
    paper/main.pdf, and commit main.tex + main.pdf explicitly; wording changes beyond numbers stay in PAPER_CHANGES_62.md for the user.
15. (12-01 12:52) Both machines sync with git every 5 minutes from the full hour (laptop :00, workstation +30 s); the coverage counts / state
    sync of E3.1 also every 5 minutes (bdex-p62_covsync on the laptop).
16. (12-01 12:52) **Whenever a decision of the user is needed, tell the user promptly and clearly and send a phone alert (PushNotification);
    do not stay idle waiting.**
17. (12-01 12:56) Reviews on both machines every 5 minutes, 2 min after each sync (laptop :02 / :07 / ...; the workstation sets its own).
18. (12-01 12:56) Decision questions are sent to the desktop AND the phone every time (PushNotification), even when the user is at the terminal.
19. (12-01 12:55) The user agreed (directly) to E34: the laptop's coverage orchestrator also counts both machines and fills every combination to 500
    in total (restarted 12:54 with P62_PEER_STATE and cap 500).
20. (12-02 08:15, D1) **Our method = the flow-matching model F62m** (rectified flow, 10 Euler steps; same architecture, features, data and H = 1
    planner as the DDIM OMO-WM, which becomes the objective-ablation row). Tables I-IV all use it for "ours"; Table III models are trained with
    scripts/v62/fm62.py and planned with wscheck_fm62.py; Table IV runs with the FM sampler (q62sel.sh). GiC row removed (E55).
21. (12-02 08:40-08:44, E55) Within every table: same data amount, same test set, same test protocol. Coverage stopped short of exactly 300
    (user: approximately is enough); Table III uses per combination the budget coverage actually reached (capped at 300) for both schemes.
22. (12-02 08:55, E56) **Seed order.** First one seed of every table: Table III seed 0 (coverage-driven data vs our counterfactual play, both
    FM; the just-collected coverage data first) and Table IV seed 0 (FM); Table I and II seed 0 are done. Only when Tables I-IV all have one
    seed are further seeds added, in the order **Table IV -> Table I -> Table III -> Table II** (Table I seeds 1-2 in the row order ours F62m,
    per-step DiT and PETS, Diffusion Policy, oracle, DDIM ablation; Table II up to 5 seeds). Jobs of a later priority only fill compute that
    the higher priority cannot use at that moment (e.g. the GPU while Table III shards are not ready) and yield as soon as it can.
23. (12-02 08:55, E56) **No duplicate work between the machines.** Before starting any run, a machine writes "starting <tag> (<what>)" in its own
    STATUS section and commits it; it checks the other section first and never starts a tag the other machine lists. Each STATUS section keeps
    an up-to-date "running now / next" list. Git sync stays every 5 minutes on both machines.
24. (12-02 09:44, E57) New Table I / II baseline row **per-step flow-matching WM** (P62_l1fm, scripts/v62/l1fm62.py), after Tables III / IV
    seed 0; its extra seeds follow U.22 like the other rows of Tables I and II.
25. (12-02 20:12, user decisions E62-E68; current plan to Fri 13:00, both machines)
    - Table IV = E64 design (all 67 tool-grasps, fixed step8, selection by full-execution success on 50 tasks per category, 2 x 2 rows x
      columns + random baseline, evaluation 180 new tasks per row); selection runs at cap 16 / K 4 / 5 steps (E65); seeds 0, 1, 2 have priority
      among the extra seeds (E67). Split: laptop tools 1-6, workstation the rest; queues scripts/v62/sel64q.sh (W) and lq62_sel64.sh (L).
    - Table III = L100 only, three training seeds, offline metrics AND closed loop on all five TEST62 splits (E62, E68); L200 / L300 stay at
      seed 0 as measured.
    - Table I: oracle one seed (E67); seeds 1-2 for ours, DDIM ablation, per-step flow matching (new row E57, before per-step diffusion E66),
      PETS (done), Diffusion Policy (laptop), per-step diffusion last.
    - Table II: five seeds for ours, DDIM ablation, per-step diffusion, PETS; per-step flow matching three seeds (E67).
    - Last, only if time remains: goal-free play collection (E62, E68).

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
| Training data (Tables I, II, IV) | all v3 + v2 samples of both machines with input-side weights; per-step models and the matched OMO-WM on one per-step subset (section 2) | built on the workstation |
| Training schedule | 80 000 steps, best-validation checkpoint (train61 / l161 defaults) | per model: outcome DiT about 0.7 h, per-step DiT 1.3 h, per-step MLP 0.9 h on the RTX 4090 (11-29 run) |
| Raw rollout data (user 12-01 12:40) | **every test MPC rollout (E0.4 excepted) keeps the data needed to render it later**: per-tick log `root_XXXXX_log.npz` (`--log`: robot qpos, object / tool / TCP poses and velocities, contact tokens and impulses `agg_J` for tool-object and fixture-object, phase, decision, family, action), decision records `root_XXXXX.json` (all candidates with predicted and, for the oracle, simulated outcomes, the selection, measured result), goal `root_XXXXX_goal.pt`, decision snapshots for re-simulation where the runner writes them | about 0.3 MB per trial (Phase 6.1 measurement) -> a few GB for all seeds; used for paper figures, success / failure clips and the artifact (render-only replay, scripts/v61/mpcvid61.py; scripts/v57/vidgeo57m.py for contact-annotated frames). Never deleted; copied to the laptop with the results |
| Table IV | training tools only (14 tools x 2 grasps x supports {none, 2 fixture placements} = 84 configurations); categories box (8 training objects) / non-box (11) | user 12-01 |

## 2. Common training set (E0.1; DECISIONS_62 E27, user 12-01 11:00 -- replaces the hard 50 / 25 / 25 split)

- **Outcome models (OMO-WM main, GiC flow matching; DP uses the executed skills of the same set): every v3 and v2 sample of both machines**
  (estimate 4.2 M of 4.7 M collected = about 90 %; only v1 is left out). Laptop v3 records are copied to the workstation (rec only, 1.8 GB).
- **Weights at training time, input side only** (train62): train61's validated default (face changes 25 % of each batch) x combination weight
  n_c^-0.5 (every one of the 1 206 combinations and all 19 objects learned, without fully flattening the data amounts) x version weight
  (v3 1.0, v2 0.5: test time uses the v3 generator). No outcome-class split or outcome-class weighting: classes defined by the outcome would
  bias the learned outcome probabilities (face change, loss) that the planner ranks with; the natural candidate distribution is also the
  distribution the planner queries.
- **Per-step models (per-step DiT, PETS-style)**: the per-tick data of all samples (about 140 M ticks) do not fit the workstation, so they use
  the largest subset that fits: workstation roots with sha256(cell|task|root) % 10000 < k (curate62 plan; target about 0.94 M samples =
  0.85 M episodes = 22 M ticks, the size that trained on the 4090 on 11-29; measured 8.4 KB per episode on disk). **Matched OMO-WM** (E1.1m):
  the same roots, train61 defaults, for the H2a comparison (per-step vs skill-level on identical data); the main OMO-WM row uses all data.
- Training: 80 000 steps, best-validation checkpoint; if the main model's validation loss still falls at 80 000, 120 000 steps.
- Memory: train62 computes the feature normalization and the device copy in chunks (4.2 M x 705 features = 12 GB float32).

## 3. Experiments (IDs) and where they run

L = laptop (18 CPU workers; GPU idle because GPU load halves its CPU collection); W = workstation (22 CPU workers, RTX 4090 shared with
another project: use what is free).

| ID | What | Machine | Needs | Est. cost |
|---|---|---|---|---|
| E0.1a | outcome shards of all W data (shard61, 22 parallel units) | W CPU | - | 1-2 h |
| E0.1b | curate62 scan (22 parts) + plan -> counts per machine / version, discarded share, per-step subset k (STATUS_62) | W CPU | E0.1a | < 1 h |
| E0.1c | per-step data of the subset (l162 data, 22 parts) + merge; geometry tables (geom61) | W CPU | E0.1b | 3-5 h |
| E0.2 | frozen sets: TEST62 (done), held-out validation (train61 split), SEL62 for Table IV | L | - | minutes |
| E0.3 | code: l162 + train62 rows, H = 2 planner + --plan-seed + score62, dp62, fm62, rank62, sel62, budget62 export | L (Claude) | - | Tue-Wed, pushed when smoke-tested |
| E0.4 | timing pilot: 4 TEST62 trials per method (not scored) | W CPU | models, H = 2 code | 1 h |
| E1.1 | train OMO-WM main (all v3 + v2, weighted; train62), s0 / s1 / s2 | W GPU | E0.1a/b | 0.7-1 h each |
| E1.1m | train matched OMO-WM (per-step subset, --plain) for the H2a comparison, s0-s2 | W GPU | E0.1b | 0.5 h each |
| E1.2 | train per-step DiT on the per-step subset (l162), s0-s2 | W GPU | E0.1c | 1.3 h each |
| E1.3 | train per-step PETS-style ensemble on the per-step subset (l162), s0-s2 | W GPU | E0.1c | 0.9 h each |
| E1.4 | train Diffusion Policy (dp62) on the executed skills of the common set, s0-s2 | W GPU | dp62 | 0.5 h each |
| E1.5 | Oracle MPC (simulator dynamics, H = 2), TEST62 | W CPU | H = 2 code | about 180 CPU-h |
| E1.6 | OMO-WM MPC, H = 2 (and H = 1 ablation) | W CPU | E1.1 | about 54 (+30) CPU-h |
| E1.7 | per-step DiT MPC, H = 2 | W CPU (+GPU) | E1.2 | 80-120 CPU-h (pilot) |
| E1.8 | PETS-style MPC, H = 2 | W CPU | E1.3 | 60-90 CPU-h (pilot) |
| E1.9 | Diffusion Policy (model-free, snapped to the feasible pool) | W CPU | E1.4 | about 20 CPU-h |
| E2.1 | frozen OOD candidate sets (oodset61; W already has 107 roots in results/phase_6_1/oodeval) -> complete | W CPU | - | 2-4 h |
| E2.2 | train GiC-style flow matching (fm62) on the common set, s0-s2 | W GPU | fm62 | 0.5 h each |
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

**Forecast with measured rates, resource use and the reordered workstation queue: FORECAST_62.md (12-01 12:30); it supersedes this table where they differ.**


| When | Workstation | Laptop |
|---|---|---|
| Tue 11:00-13:00 | `git pull`; E0.1a shards; E2.1 completion on spare CPU | E3.1 running; pull of W data (to about 17:00); Claude writes l162 + train62 rows |
| Tue 13:00-15:00 | E0.1b scan + select dry run -> counts to STATUS_62; E0.1c pilot after l162 arrives; user confirms the size | review counts, push final ROWS62 rule |
| Tue 15:00-21:00 | E0.1c per-step data (CPU); GPU: E1.1 s0 as soon as ROWS62 exists | Claude: H = 2 planner, --plan-seed, score62 |
| Tue 21:00-Wed 05:00 | GPU: **per-step first (user)**: E1.2 s0, E1.3 s0, E1.2 s1, E1.3 s1, E1.2 s2, E1.3 s2 | Claude: dp62, fm62, rank62 |
| Wed 05:00-06:00 | per-step training done; laptop copy verified -> **the user deletes W's raw branch stores by hand** (frees about 80 GB) | verify the copy (file counts and sizes), tell the user |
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
