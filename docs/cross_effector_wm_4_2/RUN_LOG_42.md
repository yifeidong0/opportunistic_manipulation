# Phase 4.2 run log (newest at the bottom)

Updated: 2026-11-23 23:26 CET. Phase 4.2 runs in the same night as Phase 4.1 (user 2026-11-23 22:45: "execute phase 4.1 4.2 tonight auto. make best use of compute"); it starts on the GPU after the Phase 4.1 chain and uses the Phase 4.1 data schema, splits, metrics and gates.

## Registered defaults (decided without the user)
- Tonight = a reduced data-scaling diagnosis (PLAN_42 §2 second paragraph): the frozen Phase 4.1 winner configuration D trained from scratch (3,000 steps, seed 0) on nested volume levels X0.03 / X0.1 / X0.3 / X1 of the Phase 4.1 development pool (scene-hash subsets; X0.6 skipped for time) and on volume-controlled diversity levels C1 / C3 / C5 / C10 at a fixed 1,500 training episodes (the only total a single configuration can supply; the plan's X0.3-C5 default is infeasible with existing data). Not tonight: the matched-input ensemble E, three seeds, per-configuration-controlled diversity, Stage C corner cells, the closed-loop matrix (no Phase 4.1 model may pass its gates), the simulator upper bound S.
- The X1 level of the plan (1,500 episodes per configuration, 300 support-change attempts, 75 matched roots) is NOT reached by tonight's pool; achieved counts are reported per level (results/phase_4_2/manifests/x42.json). "X1" tonight = the whole admitted training pool.
- Evaluation of every cell on the Phase 4.1 promotion set and test set with scripts/v41/gate41.py (same chunks, same baselines).

## Timeline
- 23:26 scripts/v42/manifests42.py and chain42.sh written; manifests are built after the matched-sibling collection has finished (they include its scenes); the chain waits for results/phase_4_1/models/.chain_done.
- 06:36 Collection complete (216 contexts / 39,538 episodes); Phase 4.2 manifests built on the full pool (scripts/v42/manifests42.py → results/phase_4_2/manifests/); chain42 launched (waits for results/phase_4_1/models/.chain_done; D = the promoted Phase 4.1 variant's configuration; 2,000 steps per cell, X0.03 / 0.1 / 0.3 / 1 then C1 / 3 / 5 / 10).
- 10:16 PAUSED by the user: 'pause the Phase 4.2 sweep, move to Phase 5'. State: manifests built (x42 / c42, subsets); chain42 had started D_x0.03_s0 at 09:16 (paused by the thermal supervisor almost immediately, a few hundred steps at most, ckpt.pt kept); no cell finished, no evaluation. Resume: delete results/phase_4_2/models/.paused and relaunch the supervisor (it launches chain42, which skips finished cells).
