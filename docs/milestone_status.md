# Milestone status (borrowed-dexterity branch)

Status tags: DESIGNED, IMPLEMENTED, TESTED, VALIDATED_IN_SIM, VALIDATED_ON_ROBOT.

| Ticket | Status | Evidence |
|---|---|---|
| S0 harness: orphan branch, xArm7+UFACTORY agent, procedural tools, generic env, IK executor, tool changer, telemetry, videos | VALIDATED_IN_SIM | oracle rollouts with videos (`results/smoke/`, `results/bench_v*/**/videos`) |
| S1-T1 SlotExtractAlign-v0 | VALIDATED_IN_SIM | thin hook extracts B in 10/10 seeds (v0); two-stage success hook → wide spatula; RESULTS.md §2 |
| S1-T3 RecessedDialAndSlide-v0 | VALIDATED_IN_SIM | blade-in-groove rotation 64° → 1.1°, slide to 4 mm of the end; sweep RESULTS.md §2 |
| S1-T2 EdgeLiftAndSeat-v0 | VALIDATED_IN_SIM | offset pick lifts B (≥ 20° mid-motion) and seats it on the leaning support (95–125°); sweep RESULTS.md §2 |
| S1 sweeps (every screened-in tool × grasp executed) | TESTED | `results/bench_v0`, `results/bench_v1`, `results/bench_heldout`; `scripts/analyze_bench.py` |
| S2 geometry-derived patches, groove detection, exposure test | IMPLEMENTED | `affordances/candidates.py`; tests `tests/test_planner.py` |
| S2 YCB / curated meshes | DESIGNED | not started |
| S3 StageSpec schema, validator, oracle specs | TESTED | `stages/`; `tests/test_stages.py` (all tasks × 5 seeds valid; invented force magnitude rejected) |
| S3 language-model decomposition | DESIGNED | no API key in this environment (D-11) |
| S4 joint tool/patch/grasp grounding + baselines | TESTED | offline policy evaluation `scripts/eval_policies.py` (RESULTS.md §3) |
| S5 learned scorer, held-out tools | TESTED | leave-one-seed-out / leave-one-tool-out / held-out inventory (RESULTS.md §3–4) |
| S6 video prior / reconstruction / RL | DESIGNED + prototype | `docs/VIDEO_TO_SIM_DIRECTION.md`; synthetic 3DGS toolchain test (RESULTS.md §5) |
