# Phase 6.2 forecast: when every bold row finishes (seed 0, three seeds), resource use, schedule to Friday

**Updated 2026-12-01 22:05 CET (workstation).** Estimates, not results. They are built from rates measured today (below) and the cost
estimates in EXECUTION_62 section 3; the E0.4 timing pilot replaces the CPU estimates once it has run. This file supersedes the timeline
in EXECUTION_62 section 4 where they differ; the experiment IDs, protocol and scope stay in EXECUTION_62. Deadline: every training and
evaluation run ends Fri 2026-12-04 03:00 CET.

## 00. Plan from 12-01 22:00 to the deadline Fri 12-04 13:00 (user E45; supersedes the schedules below where they differ)

**Principle:** fix the best variant of our method first (decision D1); experiments that depend on it wait; independent ones use idle compute now.

| Depends on D1 (wait) | Independent (run now) |
|---|---|
| final Table I baseline settings (if H = 2 wins: oracle, per-step DiT, PETS-style rerun at H = 2; DP is horizon-free) | Table II offline metrics (GiC training + eval, PETS-style, rank62 rho / regret) |
| Table I seeds 1-2 (under the final planner) | Diffusion Policy code + training (+ its TEST62 run) |
| Table III planning success E3.5 (best planner) | Table III data E3.1 and model training E3.3 (offline part) |
| Table IV tool selection (best model + planner) | sel62 / SEL62 code for Table IV |
| final videos | goal-free play (lowest priority, idle CPU only) |

**Decision D1 (Wed about 12:00):** best of default (O62m_s0, H = 1: 219 / 360), (1) spread, (2) H = 2, (3) DAgger model, and combinations
(e.g. DAgger + H = 2). TEST62 then counts as used for this selection (stated in the paper).

| When | Workstation CPU | GPU | Laptop |
|---|---|---|---|
| Tue 22-Wed 03 | (1) spread (ETA about 01:00), (2) H = 2 (ETA about 03:00), PETS-style end -> DAgger collection 12 units | GiC s1-s2 (to about 22:40) -> DP once dp62 exists | coverage, workers up at night |
| Wed 03-06 | DAgger done -> shards; results of (1), (2) to RESULTS | train matched + DAgger OMO-WM | coverage |
| Wed 06-12 | DAgger model on TEST62 (H = 1); if H = 2 helps also DAgger + H = 2 | Table II offline: GiC, PETS-style, DAgger model, rank62 | coverage |
| Wed 12 | **D1** recorded in DECISIONS | | |
| Wed pm-night | if H = 2: oracle / per-step DiT / PETS-style at H = 2 (about 250 CPU-h); write sel62 / SEL62 | DP training if not done | coverage |
| Thu | **Table IV** (84 configurations x 24 selection tasks, selection, 360 execution trials; 60-80 CPU-h); Table III E3.3 on completed layers (L100-L300), L500 when E3.1 ends | Table III models (8 per seed) | coverage -> E3.2 subsets |
| Thu night-Fri 13 | Table III E3.5 (best planner); Table I seeds 1-2 (ours and per-step DiT first, then PETS-style; oracle has no learned model) | seeds / leftovers | E3.5 share, seeds |

Risks: E3.1 (about 10 k transition-equivalents per hour, 363 k left) may end Thu morning -> Table III starts on completed budgets; H = 2
baselines are the largest CPU item if H = 2 wins; goal-free play and a second DAgger round only with spare compute after D1.

## 0. Update 12-01 12:45 (user decisions E33-E35)

- E3.1 target raised to **500 per combination in total, collected on both machines** (603 000 transitions; about 121 000 done at 12:45, about
  482 000 left). Rates: laptop 9.1-9.8 k/h (18 workers); workstation 20 workers assumed similar per worker (about 10 k/h; first measured hour
  replaces this). **Both machines full-time: about 20 k/h -> E3.1 ends Wed 12-02 about 13:00.** If the workstation hands its CPU to Table I when
  the H = 2 planner arrives (about Tue 23:00): about 280 000 left for the laptop alone -> Thu about 05:00.
- CPU-hour budget, Tue 13:00 to Fri 03:00 (worker-hours): available about 1 400 (workstation, 22-24) + 1 100 (laptop, 18) = 2 500. Needed: E3.1
  rest about 910, Table I s0 450, Table IV s0 55, Table III planning 3 seeds 135, Table I s1-2 900, Table IV s1-2 110 = **about 2 560** (no margin).
  **Goal-free play (Table III row 1, not bold) adds about 1 140 to layer 500 or about 450 to layer 200: it does not fit next to three seeds of
  every bold row**; options for the user in section 6.
- Lane B GPU queue now: O62m_s1 (40k) -> E1.1 s0 main OMO-WM (after the W1 rerun) -> O62m_s2 (40k) (scripts/v62/laneb62.sh).


| Milestone | Forecast (current plan) | Forecast if the workstation joins coverage play now (proposal P1) | Binding constraint |
|---|---|---|---|
| All model trainings of Tables I, II (3 seeds) | Wed 12-02 about 10:00 | same | dp62 / fm62 code (laptop, planned Tue night) and the shared GPU |
| Table I seed 0 (5 rows), Table II seed 0 | Wed about 20:00 | same | H = 2 planner code (laptop, target Tue evening), then about 450 CPU-h on 22 workstation workers |
| Table IV seed 0 | Wed about 23:00 | same | sel62 code; 55 CPU-h |
| Table III seed 0 | Thu 12-03 about 12:00 | **Wed about 21:00** | E3.1 coverage play reaches layer 400 (laptop alone: Thu about 04:00) |
| **Every bold row with seed 0** | **Thu about 12:00** | **Wed about 23:00** | Table III |
| Table III seeds 1-2 | Thu about 19:00 | Thu about 06:00 | E3.3 GPU (16 models), E3.5 laptop CPU |
| Table I seeds 1-2 (about 900 CPU-h) | **does not fully fit by Fri 03:00** (about 920 CPU-h free on both machines, no margin): OMO-WM, oracle, per-step DiT complete; PETS-style and DP partly | fits with about 200 CPU-h margin (laptop CPU free about 11 h earlier) | CPU-h after Table I seed 0 |
| Table IV seeds 1-2 (110 CPU-h) | partly | fits | CPU-h |
| **Every bold row with three seeds** | **not reachable by Fri 03:00 without P1** (2 of 5 Table I rows and Table IV partial) | **Fri about 01:00** (2 h margin) | CPU-h; code arrival |

Main risk in both columns: the planner and baseline code (H = 2 planner, score62, dp62, fm62, rank62, sel62) is still being written on
the laptop. Every hour it slips moves Table I / II / IV by about one hour.

## 2. Is all compute used? (12-01 12:10)

| Resource | Use now | Idle | Why idle |
|---|---|---|---|
| Workstation GPU (RTX 4090, 24.6 GB, shared) | 100 % utilization, 22.8 GB: per-step DiT s0 14.2 GB, matched OMO-WM s0 5.7 GB, other project 2.2 GB | none | full |
| Workstation CPU (32 threads; our cap 24 = 75 %) | about 4 threads (OOD candidate set E2.1, 13 of 208 roots left; trainings' data loaders) | **about 20 threads** | every CPU-heavy bold experiment (MPC rollouts E1.5-E1.9, E4) waits for the H = 2 planner code; the W1 shard rerun waits for the laptop upload (about 13:00) |
| Workstation RAM (62 GB; bdex cap 52 GB) | 30 GB used | about 20 GB within the cap | - |
| Workstation disk | 83 GB free after the 12:05 cleanup | - | the planned Wed 05:00 deletion of the raw branch stores is no longer needed for disk space |
| Laptop CPU (18 workers) | 17-18 workers on E3.1 coverage play | none | - |
| Laptop GPU | idle | by user rule | GPU load halves the laptop's CPU collection |

So: the GPU and the laptop are fully used; **the workstation CPU is about 85 % idle until the planner code arrives (about 10 h)**. That
is the largest loss of compute in the plan.

## 3. Measured rates used (12-01)

| Item | Rate | Source |
|---|---|---|
| Per-step DiT training, sharing the GPU | 83 s per 1 000 steps -> 1.85 h per 80 000-step model (EXECUTION estimate solo 1.3 h) | results/logs/p62_P62_l1dit_s0.log |
| Matched OMO-WM training, sharing the GPU | 68 s per 1 000 steps -> 1.5 h per model (estimate solo 0.5 h) | results/logs/p62_O62m_s0.log |
| Per-step PETS-style ensemble | assumed 1.3 h (solo estimate 0.9 h x 1.4 sharing) | not yet measured |
| GPU memory | per-step models keep their 27.8 M transitions on the GPU (14 GB): only one per-step model at a time; an outcome model (6 GB) fits next to it | nvidia-smi |
| E3.1 coverage play, laptop | 9.2-9.8 k transitions per hour; 114 120 at 12:00; layer 400 = 1 206 x 400 = 482 400 -> about 40 h left -> Thu about 04:00 | RUN_LOG_62 |
| Laptop v3 rec upload | about 1.5 GB left at 12:08, about 50 min | STATUS_62 transfers |

## 4. Workstation queue (reordered 12-01 12:30)

GPU lane A (per-step models, one at a time, user: per-step first) -- bdex-p62_perstep chain, unchanged:

| Order | Job (Table, row) | Start | End (forecast) |
|---|---|---|---|
| A1 | E1.2 s0 per-step DiT (Table I/II "Per-step Diffusion WM") | 11:37 | Tue 13:40 |
| A2 | E1.3 s0 PETS-style (Table I "Per-step PETS-style") | 13:40 | 15:00 |
| A3-A6 | E1.2 s1, E1.3 s1, E1.2 s2, E1.3 s2 | 15:00 | Tue about 21:30 |

GPU lane B (outcome models next to lane A) -- **changed: matched OMO-WM s1 moves before the main OMO-WM**, because the main OMO-WM needs
the W1 shard rerun, which can only start after the laptop upload (about 13:00) and takes 1-2 h; lane B would otherwise idle 12:55-15:00:

| Order | Job | Start | End (forecast) |
|---|---|---|---|
| B1 | E1.1m s0 matched OMO-WM (H2a control) | 11:27 | Tue 12:55 |
| B2 | **E1.1m s1** (moved up) | 12:55 | 14:30 |
| B3 | E1.1 s0 main OMO-WM, all v3 + v2 (Table I/II/IV "OMO-WM") | after W1 rerun, about 15:00 | 16:30 (18:00 if 120 000 steps) |
| B4-B6 | E1.1m s2, E1.1 s1, E1.1 s2 | 16:30 | Tue about 23:00 |
| B7 / A7 | E1.4 Diffusion Policy s0-s2, E2.2 GiC flow matching s0-s2 (when dp62 / fm62 arrive), both lanes | Wed about 05:00 | Wed about 10:00 |
| later | E2.3 Table II metrics; E3.3 Table III models (8 per seed); E3.4 | Wed / Thu | see section 5 |

CPU (22 workers): W1 shard rerun after the upload (about 13:00-15:00); E2.1 finishing; then idle until the planner code (proposal P1).
From the planner code on: E0.4 pilot (1 h) -> E1.5 oracle s0 and E1.6 OMO-WM s0 first (the two rows the paper's H1 claim rests on), E1.9
DP, E1.7 per-step DiT, E1.8 PETS, then E4.2-E4.4 s0, then seeds 1-2 in the order OMO-WM, oracle, per-step DiT, PETS, DP.

## 5. Schedule to Friday (CET; forecast with proposal P1; "without P1" in brackets where it differs)

| When | Workstation | Laptop |
|---|---|---|
| Tue 12:30-15:00 | GPU A1-A2, B1-B2; CPU: E2.1 ends, W1 rerun after the upload; [P1: coverage workers start] | E3.1; upload to W ends about 13:00; Claude: H = 2 planner, plan seed, score62 |
| Tue 15:00-23:00 | GPU: per-step s1-s2, main OMO-WM s0-s2, matched s2; CPU: [P1: coverage] | E3.1; Claude: dp62, fm62, rank62, sel62 |
| Tue 23:00-Wed 06:00 | E0.4 pilot; Table I s0 starts (oracle, OMO-WM H = 2 and H = 1); GPU: DP and GiC s0-s2 | E3.1 |
| Wed 06:00-20:00 | Table I s0 rest (DP, per-step DiT, PETS); GPU: E2.3 Table II s0-s2 | E3.1 (P1: reaches layer 400 Wed about 17:00) -> E3.2 subsets -> shards -> copy to W |
| Wed 20:00-Thu 04:00 | Table IV s0 (55 CPU-h), then Table I s1; GPU: E3.3 (8 models per seed, two lanes, about 2.5 h per seed) | P1: E3.5 Table III planning s0, then s1-s2; [without P1: E3.1 until Thu 04:00] |
| Thu 04:00-Fri 03:00 | Table I s1-s2, Table IV s1-s2; GPU: E3.3 s1-s2 [without P1: Thu 06:00-14:00], E3.4 | Table I seed share (copied models); [without P1: E3.2-E3.5 Thu 04:00-19:00] |
| Fri 03:00 | all runs end | |

## 6. Proposals (need the user's go)

- **P1 (recommended): workstation coverage workers for E3.1 until the planner code arrives.** About 20 workstation workers (root base 90000,
  already planned in HANDOFF_62 "open decisions") run the same cov62 / collect62 code on a disjoint half of the 1 206 combinations; the laptop's
  orchestrator skips that half (laptop Claude change). Effect: E3.1 ends about 11 h earlier (Wed about 17:00), Table III with seed 0 by Wed
  night, and the laptop's 18 workers are free for Table I seeds 1-2 about 11 h earlier, which makes three seeds of every bold row fit. The
  workers stop (pause file) when the H = 2 planner arrives, so Table I is not delayed. Equal-simulation-budget accounting is unchanged
  (budget62 counts control steps per combination, wherever simulated). Check before relying on it: same simulator/package versions on both
  machines (one short smoke job compared with a laptop job).
- **P3 (user decision needed): goal-free play.** (a) layer 100-200 only, on the laptop after E3.1, at the cost of Table I seeds 1-2 for PETS-style
  and DP; (b) layer 500, only if the user accepts two seeds instead of three for some Table I rows; (c) skip. Recommendation: (a) -- Table III is a
  budget curve, the small budgets are where H2b predicts the largest gap, and the row is not bold.
- **P2: no waiting for disk.** The raw branch stores need not be deleted on Wednesday for space (83 GB free); the user deletes them after the
  laptop copy is verified, at any time.

## 7. Bonus experiments (only after the bold rows of their table have seed 0; ordered by information per cost)

| ID | What | Why | Cost |
|---|---|---|---|
| B1 | Per-step DiT at H = 1 (same trials as E1.7) | separates per-step error compounding over two skills from per-skill error (H2a mechanism) | about 40 CPU-h |
| B2 | OMO-WM data-scaling curve: 25 / 50 / 100 % of the common set, s0, offline Table II metrics only | shows whether more data still helps; reuses rank62 | 2 GPU-h |
| B3 | Table III planning at L100 (in addition to L400) | budget curve on success, not only offline metrics (E3.5 "L100 if time") | about 45 CPU-h |
| B4 | Table II metrics split by contact transition (face change vs no change) and by OOD split | where the per-step model loses | GPU minutes |

## 8. Progress report format (user, 12-01)

When the user asks for a progress report, answer in Chinese, per machine: which hypothesis (H1 / H2a / H2b / H3) is being tested, which
table and row, the experiment ID and name, the progress (steps, trials, transitions with denominators), the data it uses (set, size, seed),
and the forecast end; then what is waiting and the next decision.
