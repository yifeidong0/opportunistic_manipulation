# Phase 3.3 plan — free exploration night: raise physical-grasp success toward 80 % (seen and held-out grasps)

Written 2026-11-08 22:25 CET (user request 22:05; t0 22:09; budget 11 h → ≈ 09:10). Branch nov_5_contact_graph_2_13. Predecessor: Phase 3.2 (REPORT_32.md).

## User request (paraphrased)
Free exploration night. Only goal: increase manipulation success toward 80 %, for seen (ID) and held-out (OOD) grasp families. Physical grasp only (no frozen
tool). Phase 3.2 is the baseline. From the 3.2 videos: face changes are still hard — the tool often finds the right edge for toppling but does not push long
or hard enough to complete the flip; fixtures are not exploited enough for flips; the world model's predictions are inaccurate. Smoke-test several
improvement ideas on a small evaluation set, then run the best on the 3.2 benchmark and compare with the 3.2 success rates. Methods must stay general
(usable for other tasks; no fitting to this benchmark). Overall mosaic: ≈ 20 min at 1.0×, diverse rollouts, first 2/3 successes then failures (written
into CLAUDE.md). Mind memory (Chrome is open).

## Baseline facts (Phase 3.2 physical, w32, 795 valid trials)
SR 48.9 % (seen 49.4, held-out 48.4). By goal stratum: reposition 86.5 % (229), yaw reorientation 70.6 % (153), yaw repose 41.7 % (120), **face
reorientation 15.0 % (160), face repose 6.8 % (133)**. Failures: drops 119 (15 % of valid trials; 64 % show > 5 mm in-hand slip 20 ticks before the drop),
time-outs at 600 ticks 222 (mostly face goals, median best error 135°: no progress), object lost 48. On face goals only 14 % of executed primitives tilt
the object > 20° at any moment, and 40 % of those that tilt > 15° fall back > 10° (3.2 records). The IK filter keeps ~15 % of proposals.

## Protocol
- **Development set** (`scripts/v33/devset33.py` → `DEVSET_33.json`, sha 921c7094fd38): the 3.2 scene generator with a new salt (scenes disjoint
  from the benchmark), same 15 objects, 8 constraint types, task-family mix (per 6 trials: reorientation yaw/face, reposition ×2, repose yaw/face),
  grasps = seen-split bank grasps that are NOT benchmark matrix grasps (held-out families never used in development). 17 tools × ≤ 2 grasps × 6 = 198
  trials; slot 0 (first grasp per tool, 99 trials) = quick screen.
- **Screening**: one mechanism per variant against b32 (the 3.2 method) on the same trials (paired); keep a mechanism if the paired difference is positive
  and not driven by one stratum's loss; combine kept mechanisms; confirm the combination on the full dev set.
- **Final test**: the best combination on the full Phase 3.2 benchmark (MANIFEST_32, 1,176 trials, physical), paired against the 3.2 physical records
  (same trials, same saved-state procedure). The benchmark has been evaluated before (3.2) and is labelled *previously evaluated*; no tuning on it.
  Primary metric: SR over valid trials (30° / 3 cm, 3 settled ticks, tool retained), seen and held-out reported separately; McNemar + paired bootstrap.
- Decision threshold for "improvement": paired Δ > 0 with a 95 % interval excluding 0 on the benchmark. 80 % is a target, not a claim.

## Mechanisms to screen (general: read measured state, geometry and model predictions only; no names, no task classes)
1. **Commit-through execution** (c1): extend a contact leg while the measured goal error is still falling and the object still moves.
2. **Fixture affordance proposals** (f1): Phase 2.9 drive / brace / slide / pivot samples from the scene boxes in the pool (25 %).
3. **Measured slip guard** (s1): back off and re-plan when the realized grasp slips quickly while touching (drops are preceded by slip).
4. **Release-aware world-model scoring** (w1): the rollout continues after the primitive with the tool backing off; cost at the end.
5. Planned next: optimistic ensemble aggregation for rare events (tips) instead of pessimistic CVaR; depth-2 world-model lookahead (preparatory moves such
   as pushing the object to a fixture before tipping it are invisible to a one-primitive horizon); world-model fine-tuning on on-policy MPC data.

## Expected failure modes
Mechanisms that help face goals hurt yaw / reposition (extra motion, more drops); small dev set → noisy (±5 pp); the benchmark run takes ≈ 3-4 h.
