# Phase 2.4 plan — push MPC goal reaching (2026-10-30 21:50, branch `oct_30_cross_effector_wm_2_4`, base 94e56ed)
Targets (user): in-domain ≥ 85 %, held-out ≥ 65 % at the primary 300-control-step budget; 12-hour window; all kinds of ablations;
hyperparameters (world-model size, horizon, candidates, budget) are fair game; no object/tool names, no named flip templates.
Frozen reference (2.3 combination @300): library 60 % / 56 %, hybrid 61 % / 55 %; flip90 27 % / 35 %. Oracle (8 candidates) 69 %.

## Routes (run in parallel, decide by paired numbers)
R0 oracle ladder: A library selector vs B simulator oracle on the SAME 24 proposals (ranking headroom), B600 (time headroom).
R1 planner hyperparameters (library and hybrid): candidates, retrieval fraction, per-bin diversity, done threshold, horizon, risk, w_U, w_library.
R2 world-model capacity / unroll (GPU): width 256/512/768, members 5/7, unroll 4/8/16, all data incl. 2.3 play.
R3 retrieve-and-refine: CEM over the top retrieved candidates' parameters (generic), scored by the model or the oracle.
R4 richer generic proposal space scored by the oracle (proposal-space headroom, arm C of the roadmap).
R5 recovery / multi-stage: replan triggers on stall / tilt-stuck, settle-and-retry; variable horizon near contact switches.
R6 library growth with fixture-aware proposals (more records of the adopted kind) and library mixture ablation.
Combination of the winners → 30-trial cells in-domain and 15 per held-out effector @300 (and 600 as diagnostic).
