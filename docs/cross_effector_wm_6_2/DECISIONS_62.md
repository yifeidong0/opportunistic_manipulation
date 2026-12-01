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
