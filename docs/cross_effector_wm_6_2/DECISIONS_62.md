# Phase 6.2 decisions

Each entry: decision, reason, consequence. Plan: EXECUTION_62.md. State: HANDOFF_62.md.

- **E1 (11-30) Scope = the bold rows of paper Tables I-IV only** (13 rows, EXECUTION_62.md §0); all other rows stay blank. Order: Table III
  (needs new data) first, then the models for Tables I-II, then Table IV, then figures and the artifact.
- **E2 (11-30) Coverage-driven play = the same pipeline with the selection replaced.** Same scenes, fixtures, physics randomization, v3
  candidate generator, controller, recording format; starts chosen as the least-visited of 8 proposals, one skill chosen per decision by
  state-dimension need / skill-bin novelty. Reason: the comparison must isolate how data are selected, not the generator or the format.
  Discretization uses geometry only (support face, yaw, planar position, support context), no object or tool names.
- **E3 (11-30) Geometric safety guard for coverage pushes** (weight 0.05 when the nominal push end leaves the workspace or reaches the table
  edge). Reason: in the second smoke test both episodes lost the object within a few skills; ours avoids losses through simulated outcomes,
  which a coverage scheme does not have. The guard uses no simulation and is reported with the baseline.
- **E4 (11-30) Equal simulation budget = simulated control steps of the recorded skill rollouts** (ticks + settle ticks). The teacher's second
  simulation of its executed skill is charged to neither scheme (implementation artifact). Kinematic checks are not simulation.
- **E5 (11-30) Coverage data use tag T61** (not C62), so shard61 / subset61 / evalood61 read them unchanged; the data root
  (results/phase_6_2/cov) keeps the schemes apart.
- **E6 (11-30) Both data sets of Table III are sharded with --min-ok 1** (rank55 drops decisions with < 3 successful candidates; coverage play
  has one candidate per decision). The Phase 6.1 shards are not touched; ours is re-sharded into results/phase_6_2/ours/shards.
- **E7 (11-30) Coverage feasibility check over the whole pool** (MAX_TRY None, was 8): the teacher kin-checks its whole pool, and with a cap
  of 8 the coverage scheme spent decisions on infeasible skills when feasible ones existed (smoke 4: 2 of 10 decisions of one root).
- **E8 (11-30) Unusable coverage starts penalize their state bin** (5 visits) and ties between equally visited proposals are broken at random
  (seeded). Reason: thin boxes (N02) repeatedly drew the same least-visited but unstable start (smoke: NO_ROOT / NO_GOAL_RULE roots).
- **E9 (11-30) Frozen test set TEST62** (docs/cross_effector_wm_6_2/TEST62.json, 21:10): 5 splits x 96 candidate trials, scored on the first
  72 with a valid goal per split; roots 940000+. Never regenerated once a method has been scored.
- **E10 (11-30) All Phase 6.2 planning uses H = 1** (the implemented one-skill receding-horizon planner with staged cost), not the paper's
  default H = 4. The paper must say so or H > 1 must be implemented first (open, for the user).
- **E11 (11-30) Table IV categories = asset family**: box (8 training objects) and non-box (10 irregular + 1 elongated). Category membership
  defines the evaluation protocol (which tasks share one tool); the selector itself only averages predicted costs.
- **E12 (11-30) Coverage stuck rule and visit counting**: after 2 consecutive decisions without a feasible skill the rest of the root skips
  the feasibility checks (time only; the object cannot move without an executed skill), and a state counts as visited only when a skill is
  executed from it. Reason: smoke 5 root 70002 spent 9 decisions and 252 rejected checks next to a fixture, and counted that state 9 times.
- **E13 (11-30 23:35, user) Laptop switches at 12-01 00:00 from the Phase 6.1 paper-data collection to coverage-driven play (E3.1)**; the
  workstation trains the final models first, and no other Phase 6.2 experiment starts before the user names it. Scale = the user's original
  specification: all 1 206 combinations, layers of 100 up to 500 per combination (603 k transitions, about 40-46 h on the laptop); the
  layered order keeps every combination at the same count, so the budget curve (L100-L500) is available as layers complete. Implemented by a
  one-shot systemd timer (bdex-p62_switch -> scripts/v62/switch62.sh) and orch62.sh (Restart=always, like orch61.sh).
- **E14 (11-30) Plan rewritten to the 11-30 paper (rss.pdf) with numbered experiments E0-E5 and an 80-hour schedule**; protocol for every
  table: H = 1 (implemented), N = 24 feasible candidates (pool-mult 2 + seeded subsample; to implement), K = 8, 48-skill budget, success
  15 deg / 3 cm / 3 s hold, TEST62, seed s = training and planning seed. Paper text items D-P1-D-P5 listed in EXECUTION_62 section 5.
- **E15 (12-01 00:06) Goal fallback for coverage play**: in the first minutes of E3.1, 23 of the first 106 roots were dropped by the goal
  rules (NO_GOAL 9, NO_GOAL_RULE 14; 4 more NO_ROOT), e.g. all four face-goal roots of 005g3_N01. Coverage play is goal-free, so a failed
  goal draw now falls back to a reposition goal from the same stream (cov62.cov_goal; the goal only shapes the candidate pool, as for the
  teacher, and never selects skills). Smoke 7 (005g3_N01, the four dropped roots): 4 / 4 roots run, 40 transitions. Jobs started before
  00:07 ran without the fallback; nothing else changed (same data format, budget accounting unaffected: dropped roots cost no skill
  simulation).
- **E16 (12-01 00:15) One common training set for all models of Tables I-II**: the workstation's data at one milestone per combination
  (default 1 200), because the per-step models need the per-tick branch stores, which exist only on the machine that collected them, and the
  laptop's 25 GB of branch stores do not fit on the workstation (DW11: 24 GB disk threshold). Matched comparisons (H2a) require the
  identical candidate set for outcome and per-step models (l161 rule). The user may change m or the version filter at E0.1.
- **E17 (12-01 09:12) Documentation correction, no run change**: cov62.skill_bin reads the tool-contact kind from a key "face" that the
  v3 skill dictionaries do not have, so the contact-kind component is 'other' for every skill (88 269 executed skills at 09:10). The skill
  novelty term therefore counts family x push-direction octant x elevation only. Not changed during E3.1 (a mid-run change would split the
  data set into two selection rules); EXECUTION_62 section 6 now describes the rule as run.
- **E18 (12-01, user) Training data for Tables I, II, IV**: v3 first, part v2 (share <= 0.3), no v1; all 19 objects; combinations may differ
  but stay balanced; as much data as the per-step models' memory and the deadline allow; composition A 50 % (ordinary push / slide / contact
  approach), B 25 % (yaw, reposition, post-flip refinement), C 25 % (face change, table / fixture / edge pivot, second tip, recovery); one
  explicit sample list ROWS62 for every model (scripts/v62/curate62.py; operational class rules in EXECUTION_62 section 2). Smoke on 3
  combinations: class A is the scarcest (104 vs 856 / 1 247), so the total is about 2 x the available A.
- **E19 (12-01, user) Data placement**: models are trained on the workstation (faster GPU) from its own data; per-step models first; the
  workstation's data are copied to the laptop meanwhile (pull since 10:18); after the per-step trainings and a verified copy, the workstation's
  raw branch stores are deleted to free its disk (32 GB free, 99 %). Laptop data are not copied to the workstation for Tables I / II / IV;
  Table III uses the laptop's own v3 counterfactual data against coverage play (both on the laptop), only shards travel.
- **E20 (12-01, user) Deadline**: all training and evaluation finish by Fri 2026-12-04 03:00 CET.
- **E21 (12-01, user) Planner**: H = 2, plan A (step 1 = existing pool, K = 8; B = 3 expanded, N2 = 12, K2 = 4); OMO-WM also at H = 1.
- **E22 (12-01, user) E3.1 stops at layer 400** (orchestrator restarted 10:26 with P62_MAX_LAYER=400; running jobs adopted).
- **E23 (12-01, user) Seeds**: seed 0 of every row first, seeds 1-2 afterwards. **E24** Workstation evaluation uses 22 CPU workers; the GPU
  is shared with another project (use what is free). **E25** Table IV uses training tools only; categories box / non-box.
- **E26 (12-01) Coordination**: STATUS_62.md with one section per machine, git pull before / push after each step, transfers only by rsync
  from the laptop over Tailscale (`ssh yif-aloe`); no direct session-to-session messaging is available.
- **E27 (12-01 11:00, user; replaces the training-set part of E18) Training set**: outcome models use every v3 and v2 sample of both
  machines (about 90 % of all collected data; v1 left out); input-side batch weights only (train61's validated 25 % face-change share x
  combination n_c^-0.5 x version v3 1.0 / v2 0.5); no outcome-class split or weighting (it would bias the predicted face-change and loss
  probabilities the planner ranks with). Per-step models use the largest subset that fits (workstation roots, sha256 rule, about 0.94 M
  samples / 22 M ticks; measured 8.4 KB per episode); a matched OMO-WM on the same subset carries the H2a comparison. Code: curate62 plan,
  train62 (patched train61: data filter, weights, chunked normalization), l162 (patched l161: subset keep set). Smoke-tested on the laptop.
- **E28 (12-01, user) Transfers and deletion**: all workstation data are copied to the laptop at the lowest CPU / IO priority (must not slow
  the coverage collection); the workstation trains the per-step models first; **any deletion on the workstation is done by the user by hand**
  after the laptop has verified its copy.
- **E29 (12-01 11:17, user) Laptop -> workstation upload of the laptop v3 records paused, "do it later"**. The per-step pipeline does not
  need it (workstation roots only) and starts now (W1 at 11:18); the main OMO-WM (E1.1, all v3 + v2 of both machines) waits until the upload
  resumes and W1 is rerun for the changed cells. One laptop root (006g4_N08 / reposition / 10001) is only partly on the workstation.
- **E30 (12-01 11:40, user) Launch ownership option 1**: the workstation's Claude launches and relaunches all workstation jobs; the laptop
  Claude only reads the workstation and reports (no start / stop / delete there unless the user asks). Duplicate per-step DiT stopped 11:35.
  The matched OMO-WM is retrained with --step-subset 2516 (the K the per-step data were built with) if time allows.
- **E31 (12-01 11:45) Correction to E30**: the per-step data were built with K = 2500 (workstation data units, 11:16-11:28), not 2516; the
  matched OMO-WM O62m_s0 (K = 2500) therefore matches the per-step roots exactly and is NOT retrained. All matched models use K = 2500.
  Per-step subset: 1 205 combinations, 924 926 episodes, 29.76 M ticks (merged L62000.npz, 6.4 GB).
- **E32 (12-01 12:08, user) Upload of the laptop v3 records resumed** (workstation disk 69-83 GB free). After completion the workstation reruns
  W1 for changed cells, then trains the main OMO-WM on all v3 + v2.
- **E33 (12-01 12:40, user) Matched OMO-WM seeds 1-2 train 40 000 steps** (O62m_s0 reached its best validation loss at 34 000 of 80 000 steps and
  then overfit; the best-validation checkpoint is kept either way). **Training rule (user 12:45):** the workstation Claude stops a training early on
  clear overfitting and extends the steps when the validation loss still falls at the end; each decision is recorded in STATUS_62 with the curve.
- **E34 (12-01 12:45, user) E3.1 coverage-driven play on both machines, target 500 per combination in total (replaces the layer-400 stop of E22).**
  Identical method (same cov62 / mpc61 / q62 code and package versions, checked by the laptop) and balanced data: collect62 `P62_PEER_STATE` adds
  the other machine's own per-cell counts to every layer / ordering decision, so each of the 1 206 combinations reaches 500 in total; coverage
  visit counts are synced both ways every 10 min, so the coverage policy sees the visits of both machines (lag <= 10 min). Workstation: root
  base 90000, up to 20 workers within the 24-thread limit (3 while the W1 shard rerun runs).
- **E35 (12-01 12:45, user) After E3.1:** goal-free play (Table III row 1, not bold) if CPU remains; the laptop's coverage data move to the
  workstation automatically for E3.2-E3.4.
- **E36 (12-01 12:55-12:56, user, direct)** E34 confirmed for the laptop (cap 500, both machines' counts; orchestrator restarted 12:54);
  reviews every 5 min on both machines; decision questions always to desktop and phone; git and coverage sync every 5 min from the full hour.
- **E37 (12-01 13:05, user) Table III budget and goal-free play.** (1) "500 per combination" means **the simulation budget our counterfactual
  play spends on 500 transitions of that combination**, not 500 transitions of the other schemes. Measured 13:05: ours (W v3, first 500 per
  combination, 25 random combinations) 47.0 simulated steps per transition (38.5-76.4 by combination); coverage play so far (W, 1 893
  transitions) 42.3 -> coverage needs about 556 transitions per combination on average, more where ours is expensive. Per-combination
  budgets: scripts/v62/budget500_62.py -> results/phase_6_2/subsets/budget_ours500.json; collect62 gets a budget mode (progress per combination
  = 500 x simulated steps of both machines / budget), so every combination stops at the same simulation budget as ours at 500 (balanced in
  budget, not in count). The equal-budget subsets L100-L500 are then taken in budget units (ours: first 100-500 transitions; coverage /
  goal-free: the longest prefix within the same steps). (2) **Goal-free play (Table III row 1) has the lowest priority**: after the bold rows,
  or whenever no bold experiment can use the CPU (instead of idling); same budget target per combination. Priority now: Diffusion Policy and
  the bold rows of Table I.
- **E38 (12-01 13:13, user, direct) Laptop coverage orchestrator in budget mode (E37)**, restarted 13:13:42 with P62_BUDGET, peer state and cap
  500. Resume command: `P62_ROOT_BASE=70000 P62_MAX_LAYER=500 P62_PEER_STATE=results/phase_6_2/cov_peer/ws/state.json
  P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json bash scripts/v62/orch62.sh start`. Data collected before count fully (by steps).
- **E39 (12-01 13:32, user) Laptop GPU lane** (RTX 3080 Laptop, 8 GB): lower-priority trainings run on the laptop GPU instead of leaving it
  idle; bold experiments keep priority. Data: all workstation data keep coming over ssh at the lowest priority (pull of the branch stores
  about half done), plus the workstation's outcome shards (12 GB, 1 206 cells) into results/phase_6_2/shards_ws. Lane order: (1) GiC-style
  flow matching (E2.2, Table II) on the matched per-step subset (K = 2500; fits 8 GB; Table II then compares GiC, per-step DiT and the
  matched OMO-WM on identical data), (2) Diffusion Policy (E1.4) on the executed skills, (3) later Table III models if the workstation GPU is
  busy. Code fm62 / dp62 written on the laptop first. Guard: one laptop GPU job at a time, nice 19; if the laptop's coverage rate drops by
  more than 15 % (11-29: laptop GPU training halved collection), pause the GPU job and tell the user.
- **E40 (12-01 14:40, user) Ours first on the workstation (Tables I and II).** The main OMO-WM's numbers come first: model (E1.1 s0 O62_s0 done
  14:41, best val 0.1744 at 72k), prediction errors (Table II rows of ours) and planning success on at least 300 trials across the in-domain
  splits (in_domain, unseen_combination, heldout_physics) and the OOD splits (ood_tool, ood_object): **all of TEST62 (5 x 72 = 360 scored)**.
  Until the H = 2 planner exists, the success rate is run with the existing Phase 6.1 Ours controller at **H = 1** (the planned H = 1 point of
  E1.6; scripts/v61/wscheck61.py --method wm, v3 generator --contact3, 48 decisions, all 480 candidate trials so that 72 valid per split exist;
  per-tick logs kept), run E16h1_O62_s0. The H = 2 row follows with the new planner. Workstation CPU: 8-12 MPC units for ours, coverage
  reduced to 12 workers meanwhile.
- **E41 (12-01 15:32, user: option A) Fair data in Tables I and II.** The OMO-WM row that is compared with the per-step models (per-step DiT,
  PETS-style) in Table I and with GiC flow matching / per-step DiT in Table II is the **matched OMO-WM O62m_s0-s2**, trained on exactly the
  per-step subset (same workstation roots, K = 2500, about 0.94 M samples; the per-step models use the per-tick data of the same roots). The main
  all-data OMO-WM O62_s0 (4.49 M samples) is reported as an additional row "OMO-WM (all data)" (data scaling). Same trials, candidates, cost,
  decision budget and controller (H = 1 now, H = 2 later) for every row. Next: E1.6 of O62m_s0 on TEST62 (H = 1) right after E16h1_O62_s0;
  Table II already evaluates O62_s0 and O62m_s0 together. Diffusion Policy: same common set (executed skills of the same roots for the matched
  comparison).
- **E42 (12-01 15:35, user: option A) Laptop GPU idle until E3.1 coverage play ends** (about Wed morning): the GPU job lowered laptop
  collection by about 20 % (thermal throttling, 88 C, 525 MHz). Then F62m_s0 resumes from its checkpoint (step about 6 000), followed by the
  other laptop-GPU items (E39).
- **E43 (12-01 15:58, user) Oracle and per-step models first** among the Table I baselines on TEST62 (H = 1, the same Phase 6.1 controller as
  ours, 48 decisions, v3 generator, all 480 candidate trials, per-tick logs): scripts/v62/mpcq62.sh, lane sim = E1.5 oracle E15h1_SIM (6 units,
  started 15:59) -> E1.8 PETS-style E18h1_P62_l1mlp_s0; lane wm = after ours (E16h1_O62_s0) -> E1.7 per-step DiT E17h1_P62_l1dit_s0 (12 units)
  -> E1.6 matched OMO-WM E16h1_O62m_s0. Coverage on the workstation reduced to 2 workers for this (the laptop keeps its 18).
- **E44 (12-01 21:40, user) Planner variants first, matched data.** (1) Uncertainty-aware selection: --risk spread (hinge cost + 0.5 x spread of
  the 8 DDIM samples; lambda predeclared = the existing RISK default, not tuned on TEST62), run E16h1spread_O62m_s0; (2) H = 2 beam planner
  (EXECUTION_62 section 1, paper Eq. (4); the second step is lighter: B = 3 expanded first skills, N2 = 12 candidates, K2 = 4 samples, gamma
  0.9, no-second-skill option), run E16h2_O62m_s0 once the code passes a smoke test on non-test trials. Both use the matched OMO-WM O62m_s0
  and are compared with the default E16h1_O62m_s0 (219 / 360) on the same TEST62 trials; no retraining. Because TEST62 is the test set, the
  variants are reported as ablation rows; choosing the main-table planner among them makes TEST62 "previously evaluated" for that choice.
  Both planner variants are written on the workstation (laptop informed); dp62 follows on the workstation.
- **E45 (12-01 21:50, user) Best method first; DAgger; deadline; compute.** (1) Tables III and IV run on our best planner/model variant, so the
  ours ablations come first: uncertainty-aware selection (E44-1), H = 2 (E44-2) and **DAgger** (on-policy data: the matched OMO-WM drives MPC
  on TRAINING combinations with new roots; every candidate of every visited decision is simulated and recorded, --rank-all --record
  --branch-out; then the matched OMO-WM is retrained on matched data + DAgger data and evaluated on TEST62). DAgger may be prioritized if
  promising; its extra simulation budget is reported. The best variant's data/model then serve Table IV (tool selection). (2) **All training and
  evaluation runs end Fri 2026-12-04 13:00 CET** (was 03:00). (3) Compute: night (22:00-08:00) fill CPU and GPU on both machines (leave 1-2
  threads); day: CPU <= 70 % (about 22 threads on the workstation), GPU full; nothing idles.
- **E46 (12-01 23:05, user) Coverage target 300 and equal data within every table.** (1) E3.1 coverage-driven play stops at **300**
  transition-equivalents of ours per combination (budget mode, progress unit = ours' transitions via BUDGET62_ours500.json; collect62 BUD_N fix,
  workstation orchestrator restarted 23:03 with P62_MAX_LAYER=300). Table III compares coverage play with ours (counterfactual play) at the same
  per-combination simulation budget, L <= 300 (ours: its first 300 transitions per combination). (2) **Principle (written into CLAUDE.md for both
  machines): inside each of Tables I-IV every method uses the same amount of training data; different tables may differ** (Table I / II: the
  matched per-step subset K = 2500; Table III: equal simulation budget, 300 per combination; Table IV: the best ours variant for every row).
  Consequence for DAgger (E45): a DAgger model enters Table I only at the same total data as the other rows (teacher subset reduced so that
  teacher + DAgger = the matched amount), or every baseline gets the same extra amount; otherwise it is a separately labelled row.
- **E47 (12-01 23:10, user) DAgger size and mix.** Measured: 9.1 decisions and about 206 simulated transitions per DAgger trial (105 trials).
  Part a (600 trials, 600 combinations) gives only about 124 k transitions, so part b (DAGGER62_R1b.json, 800 trials: the 606 remaining
  combinations, then 194 second roots round-robin over objects; roots 960600+) follows automatically: 1 400 trials, all 1 206 training
  combinations covered, about 290 k transitions. **Training set of the DAgger model (user): resample DAgger : matched teacher subset = 3 : 7,
  total = the matched amount (about 0.94 M samples, as O62m / per-step models / DP's roots)** so it enters Table I at equal data (E46). Cutoff
  Wed 07:00: whatever DAgger data exist then are used; if they are fewer than 30 % of the total, the DAgger share is what exists (stated), the
  total stays equal. D1 moves to about 11:00-12:00.
- **E48 (12-01 23:20, user; revises E47) DAgger mix and compute hours.** (1) DAgger round 1 = every training combination exactly once (1 206
  trials: part a 600 + part b 606; the 194 second roots of E47 dropped before part b started). (2) DAgger-model training set = all DAgger
  data + the matched teacher subset reduced by the same number of samples, so the total equals the matched amount (about 0.94 M; DAgger share
  about 25 %); the removed teacher samples are taken uniformly: every combination loses the same number k = ceil(N_dagger / 1 206) of random
  samples (seeded), keeping the remainder balanced. (3) Compute: day = 09:00-18:00 (workstation CPU <= 70 %, GPU full); all other hours the
  workstation may use all compute; the laptop always uses what it has.
- **E49 (12-01 23:25, user, on the laptop) Laptop takes MPC load (B) first, then Table III training on its GPU (A).** (B) The laptop CPU runs
  closed-loop MPC runs handed over by the workstation (whole runs or disjoint trial slices via wscheck61 --subset, never the same tag on both
  machines); all trained models are copied to the laptop (results/phase_6_2/models_ws, 18 models, 175 MB, 23:25). Priority B over A: when
  both compete for the laptop (heat), MPC runs first. Laptop CPU split while coverage play still runs: coverage 12 workers + MPC 6 units
  (total 18 of 20 threads); after coverage ends MPC gets up to 18 units. (A) After E3.1 ends, the Table III OMO-WM models (E3.3) train on
  the laptop GPU (data already on the laptop), unless that throttles the MPC runs by more than about 20 %. E30 stays: the laptop launches only
  laptop jobs; the workstation decides which runs it hands over and writes them into the laptop Inbox.
- **E50 (12-02 00:03, user) Flow-matching closed loop before D1.** Run E16h1_F62m_s0 (GiC-style flow matching s0, H = 1, same controller,
  scripts/v62/wscheck_fm62.py) on TEST62 and compare paired with the matched OMO-WM (219 / 360). If clearly better: our method adopts the
  flow-matching objective (the DDIM model becomes an objective ablation), and the Table II GiC row is redefined closer to the original paper
  after checking it; if equal or worse: keep DDIM and report the offline result as measured. Started 00:04 with 3 units, 10 units after the
  spread run ends.
- **E51 (12-02 03:48, rule of E50 applied; user asleep) Flow-matching closed loop equals DDIM -> keep DDIM (option 1).** E16h1_F62m_s0 =
  220 / 360 vs matched OMO-WM (DDIM) 219 / 360, paired 29 vs 28, p = 1.0 (no difference); per split it is better on ood_tool (41 vs 39) and
  unseen (43 vs 39), worse in-domain (45 vs 50). The offline advantage of flow matching (RESULTS_62 2e) does not translate into closed-loop
  success at H = 1. Per E50: our method keeps the DDIM objective; Table II reports the GiC-style row's offline advantage as measured (with the
  closed-loop equality alongside); no redefinition of the GiC row needed. D1 candidates left: default, H = 2 (running), DAgger (07:00).
- **E52 (12-02 04:48) H = 2 gives no gain.** E16h2_O62m_s0 = 209 / 360 vs H = 1 219 / 360 (paired 24 vs 34, p = 0.24), fewer successes also on
  repose (46 vs 52 of 119), the task H = 2 was expected to help. With the matched OMO-WM, looking one skill ahead on predicted states does not
  help (plausibly the second-step predictions from predicted, not observed, states are too uncertain). D1 candidates left: the default
  (H = 1, DDIM, matched) and the DAgger model (training at 07:00). Table I keeps H = 1 as the planner; the paper's H statement goes to
  PAPER_CHANGES (D-P1).
- **E53 (12-02 08:30) DAgger final: no gain.** E16h1_O62d_s0 (DDIM, matched total, 22.8 % DAgger rows, half-capped per combination) =
  220 / 360 (in_domain 45, unseen 44, heldout 48, ood_tool 38, ood_object 45 of 72) vs matched DDIM 219 / 360 (paired 27 vs 26, p = 1.0) and
  vs flow matching 220 / 360 (29 vs 29, p = 1.0). Kept as an ablation row; no FM-DAgger unless the user asks.
- **D1 / E54 (12-02 08:15, user decision) our method = flow-matching model F62m** (matched data, H = 1, same architecture, features, planner
  as O62m; objective rectified flow, 10 Euler steps). Reason (user): better offline prediction (RESULTS_62 2e/2f) at equal closed-loop success
  (220 vs 219 / 360). Consequences: Table I seed queue switched to F62m_s1/s2 (scripts/v62/seedq62.sh, via wscheck_fm62.py; DDIM O62m_s1/s2
  moved to the end as the objective ablation; the 79 finished O62m_s1 trials are kept and resumed later); Table IV trial job q62sel.sh loads
  the fmrun62 patches (FM sampler for o_fm models); Table III models use fm62 (laptop); the DDIM OMO-WM becomes an objective-ablation row and
  the GiC row of Tables I/II must be redefined (pending user choice); paper method text -> PAPER_CHANGES.
- **E55 (12-02 08:40-08:44, user) priorities and table definitions after D1.** (1) Order: Tables III and IV with flow matching first; then Table I
  seeds 1-2 in the order ours F62m, per-step DiT and PETS, Diffusion Policy, oracle, DDIM ablation; Table II over 5 training seeds (s3, s4
  trained with the same recipes, scripts/v62/gpuq62.sh); bonus if time: all-data DDIM and DAgger seeds 1-2. The order may be adapted to
  machine constraints to finish early, but every table stays internally fair (same data amount, test set, test protocol). (2) GiC row removed
  (option a): ours is described as using the flow-matching objective of Grounded in Contact; the DDIM model is the objective-ablation row.
  (3) Table I rows "uncertainty-aware selection" and "H = 2 beam" dropped (kept in RESULTS as measured). (4) Coverage need not reach exactly
  300 per combination: stopped 08:42 (min 275.4, 593 / 1206 combinations at 300); E3.2 uses per combination the budget coverage actually
  reached (capped at 300) for both schemes, so the comparison stays at equal simulation budget per combination.
- **E56 (12-02 08:55, user) seed order and machine coordination** (EXECUTION_62 U.22-23). One seed of every table first (Table III seed 0 with
  FM on coverage vs counterfactual-play data, Table IV seed 0 with FM); afterwards extra seeds in the order Table IV -> I -> III -> II (Table II
  to 5 seeds). Lower-priority jobs only fill idle compute and yield. Before any run each machine announces "starting <tag>" in its STATUS
  section and checks the other's; sync every 5 minutes. Workstation consequence 08:56: Table I seed queue reduced to filler (2 units) next to
  Table IV seed 0; the GPU queue for Table II seeds 3-4 yields to Table III seed-0 training when the laptop's shards arrive.
- **E57 (12-02 09:44, user) new baseline row "per-step flow-matching WM"** (Tables I and II), scheduled after Tables III / IV seed 0. Same
  network, data, heads and training budget as the per-step diffusion WM P62_l1dit; only the continuous objective is rectified flow and the
  sampler Euler with the same number of network calls (4 at planning), mirroring ours (FM) vs the DDIM ablation. Code: scripts/v62/l1fm62.py;
  l158.L1DiT.sample gets an Euler branch used only when l161.load finds the model marker "l1fm62" (old models unchanged). Seed 0 on the
  workstation GPU after the six Table III models (gpuq62.sh), then evalood61 / rank62; closed loop E21h1_P62_l1fm_s0 on TEST62 (wscheck61,
  same controller as E17h1) after Table IV seed 0 and Table III seed 0 closed loop; further seeds follow the E56 order.
- **E58 (12-02 10:10) Table IV selection: tasks without a valid goal under any configuration are excluded** from the selection means (2 of 24
  selection tasks: N08 reorient 970003, T10 repose 971011 -- NO_GOAL for all 84 configurations, i.e. the task's goal draw itself fails,
  independent of tool, grasp and support). Same rule as TEST62 (only trials with a valid goal are scored); recorded in select.json
  "dropped_no_valid_goal". A configuration that cannot pose a valid goal for a kept task scores +inf for it (never selected). Also fixed
  at 09:20: sel62 drew goals with an empty fixture list, which crashed the repose tilt-goal branch; it now passes mpc61's off-table
  "none" box (support-independent goal unchanged).
- **E60 (12-02 13:32, user via the laptop) Table IV needs >= 150 scored trials per row.** Selection stays frozen (select.json of seeds 0 / 1
  unchanged). 108 new evaluation tasks (54 per category) drawn by the frozen rule (object objs[i % n], task TASKS[i % 3], i = 36..89) in the new
  root range 977036-977089 (box) / 978036-978089 (non-box) -- the laptop's proposed 976000+ would have collided with the frozen non-box range
  976000-976035 -- with given configurations from a separate seeded generator (6205); frozen in docs/cross_effector_wm_6_2/SEL62_EVAL_EXT.json
  (scripts/v62/sel62.py tasks-ext) before any run. 180 evaluation tasks in total (about 157 valid at the seed-0 rate). Seed 0: joint pass
  extended (SEL62_JOINT_F62m_s0, 648 new one-decision trials), then execution of 5 x 108 new trials under the same tag; seed 1 uses the same
  180 tasks. Scoring rule as RESULTS 5 (pending the user).
- **E62 (12-02 17:08, user) Table III L100 over three training seeds; then goal-free play collection if time remains.** Seeds 1-2 of
  F62t3_{cov,ours}_L100 (fm62, same tab3 shards and recipe as seed 0) trained on the workstation GPU ahead of the Table II filler models;
  closed loop E31h1_F62t3_{cov,ours}_L100_s{1,2} on all five TEST62 splits (480 trials each, same scorer), each starting as soon as its
  model exists (6 units each; more after 18:00). Goal-free play (scripts/v62/gf62.py, untested) is the last item.
- **E64 (12-02 17:33, user) Table IV redesign** (supersedes the E58 / E60 / E63 design; its results stay in RESULTS 5 as measured): all 67
  training tool-grasps; one fixed step8 for every trial (long axis perpendicular to the table edge, centre x 0.10 m, near end 5 cm inside the
  edge); selection by success of FULL controller executions, not by predicted cost; 2 x 2 table, rows joint tool + grasp / tool-only (grasp
  random), columns per-category (box / small / medium; non-box split at the median middle hull extent 8.12 cm) / cross-category; laptop
  answers 17:40 adopted (evaluation on new seeded tasks, 60 per category, rows + random tool-grasp baseline, paired; tie rule; winner's-curse
  report). Code scripts/v62/sel64.py, q64sel.sh, wscheck_sel64.py; tasks frozen in docs/cross_effector_wm_6_2/SEL64.json after the step smoke.
- **E65 (12-02 17:48, user via the laptop) cheaper sel64 selection:** 50 selection tasks per (tool-grasp, category) (67 x 150 = 10 050
  executions); selection runs use a 16-decision cap, K = 4 samples and 5 Euler steps (fmrun62 FM_K / FM_STEPS, set by sel64.run for "s64"
  suites only), same candidate pool, identical for every configuration; evaluation keeps the Table I planner (48 decisions, K = 8, 10 steps).
- **E66 (12-02 19:28, user) per-step flow matching before per-step diffusion; per-step diffusion last.** Table I seed queue order now
  F62m_s1, F62m_s2, O62m_s1, O62m_s2, then P62_l1dit_s1 / s2 last; the per-step FM baseline P62_l1fm_s0 trains as soon as either 17 GB GPU
  memory or (>= 6 GB GPU and >= 32 GB host RAM) is free -- in the latter case with the training tables in host memory (L1FM_HOST=1: same
  batches and arithmetic, only slower); its closed loop E21h1_P62_l1fm_s0 (TEST62, 10 units) starts automatically when the model exists.
  GPU queue: per-step Table II seeds (P62_l1dit / l1mlp s3, s4) only after P62_l1fm_s0.
- **E67 (12-02 19:39, user) seeds:** oracle stays at ONE seed (its "seed" would only be the planner sampling seed); Table IV (E64 design)
  seeds 1 and 2 have priority among the extra seeds (models F62m_s1 / s2, same tasks, same split of work: laptop tools 1-6); per-step flow
  matching gets 3 training seeds (Table II, and seeds 1-2 also closed loop for Table I, before the per-step diffusion seeds). Workstation
  queues: scripts/v62/sel64q.sh (Table IV seeds 0 -> 1 -> 2: own share, then help the laptop share from its end, select, evaluate),
  gpuq62.sh (P62_l1fm_s0..s2 before every per-step diffusion / PETS job; offline metrics for s1-s2), seedq62.sh (... O62m_s1/s2,
  P62_l1fm_s1/s2, then P62_l1dit_s1/s2 last; waits for each model).
- **E68 (12-02 20:08, user) Table III scope:** L200 and L300 are not extended further (seed 0 results stay as measured); L100 gets three
  training seeds with BOTH offline metrics (evalood61 + rank62, results/phase_6_2/evalood_tab3, rank_tab3_l100) and closed-loop planning on
  all five TEST62 splits; goal-free play only if time remains at the end.
- **E69 (12-02 20:14, user) Table II at most 3 seeds; GPU jobs queued in advance and allowed to jump ahead when resources allow.** No seed 3 / 4
  work any more (F62m_s3 / s4 and O62m_s3, already trained, are kept but not reported in the main table). GPU queues: gpuq2_62.sh (Table III
  L100: the last model + offline metrics of seeds 1-2) and l1fmq62.sh (per-step flow matching s0-s2, polls every minute and starts as soon
  as GPU >= 17 GB or GPU >= 6 GB + host >= 32 GB are free, in parallel with gpuq2; then its offline metrics). gpuq62.sh retired.
  P62_l1fm_s0 started 20:13 in host-memory mode.
- **E70 (12-02 21:12, user) Table IV is more important than the per-step FM seeds:** P62_l1fm_s1 / s2 (training, and therefore their Table I
  closed loops) start only after Table IV seed 1 is evaluated (l1fmq62.sh waits for results/phase_6_2/sel64/F62m_s1/table.txt); P62_l1fm_s0
  continues (step 8000 of 80 000 at 21:07). This keeps host RAM free for the E64 MPC trials.
- **E71 (12-03 19:05, user) Goal-free play at L100 on spare compute, both machines** (Table III row "goal-free play", not bold; E35 / E37 / E62
  last item). Collector scripts/v62/gf62.py (coverage play with uniform start and skill choice), same per-combination simulation budget as the
  L100 coverage / ours subsets (BUDGET62_ours500.json, stop layer 100 = 5.58 M simulated steps over 1 206 combinations). collect62.py / orch62.sh
  got P62_DIR / P62_UNIT / P62_JOB / P62_ORCH (defaults = coverage play, unchanged); worker scripts/v62/q62gf.sh; data results/phase_6_2/gf.
  No peer-state sync: the combinations are split by list instead (sorted cell ids, index % 3 != 0 -> workstation, 804 cells,
  GF62_CELLS_ws.json, root base 110000; index % 3 == 0 -> laptop, 402 cells, GF62_CELLS_laptop.json, root base 130000). Smoke test passed 19:03
  (005g2_T07, 2 roots, 20 transitions, results/phase_6_2/gf_smoke). Lowest priority: Table IV seed 2 keeps its units; goal-free workers use the rest.
  Resume after a power loss (state rebuilt from disk): workstation `P62_ORCH=p62g_orch P62_DIR=results/phase_6_2/gf P62_UNIT=p62g_w_ P62_JOB=scripts/v62/q62gf.sh P62_ROOT_BASE=110000 P62_MAX_LAYER=100 P62_CELLS=docs/cross_effector_wm_6_2/GF62_CELLS_ws.json P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json bash scripts/v62/orch62.sh start`; laptop the same with 130000 / laptop.
  Still to do after collection: laptop data -> workstation, tab3_62 subsets / shards for a third scheme "gf" at L100, F62t3_gf_L100_s0-s2
  (same 40k recipe), offline metrics and closed loop on TEST62 (same scorer as RESULTS 4f).
