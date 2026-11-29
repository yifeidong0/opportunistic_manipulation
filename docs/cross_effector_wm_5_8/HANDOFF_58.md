# Phase 5.8 handoff

Updated: 2026-11-28 00:39 CET. Plan: EXECUTION_58.md (user). Decisions: DECISIONS_58.md (I1-I23). Final decision: DECISION_58.md. Report:
REPORT_58.md. Chronology: RUN_LOG_58.md. Nothing is committed (user rule).

## State: Phase 5.8 complete; no job running

All gates final, all videos rendered (copies in interesting_results/58), page published: https://claude.ai/artifact/B3hxyCmksKZvw4TN76U6V8 (private; versions 1-2, 2026-11-28 00:39). Phase 6 NOT started (user, 11-28: do not start Phase 6 yet).

Result in one paragraph: at matched data (17 020 Gate A candidates) the per-tick MLP world model (56/72) and the outcome DiT (56/72) beat the
outcome MLP (46/72) on fresh confirmation trials; the hybrid DiT reached 53/72; no learned arm passed non-regression against the Phase 5.7
reference (60/72, trained on 90 206 candidates). Geometry inputs did not improve in-domain or held-out closed loop. Decision: Phase 6 plans
with the outcome model (O-DiT, no geometry; conditional on a paired comparison with the C_all recipe at equal data and GPU inference).

## Remaining steps

None for Phase 5.8. Optional: O-DiT offline evaluation in eval58 format (bash scripts/guard/launch.sh p58_evalq2 1G --env opman -- bash scripts/v58/evalq58b.sh); the report uses the O-DiT numbers from the gate-calibration run on the same candidates. Rebuild the page after any report change (python3 scripts/v58/site58.py), then republish the same file in two publishes (the videos exceed 64 MB per publish).

## Resume commands (each skips finished work)

```
bash scripts/guard/launch.sh p58_vid_confrep 3G --env opman -- env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v58/vidcmp58.py grid --spec results/phase_5_8/videos/spec_conf_repose_same.json --out results/phase_5_8/videos/conf_repose.mp4
python3 scripts/v58/fig58.py; python3 scripts/v58/manifest6.py; python3 scripts/v58/site58.py
```
Experiment queues (all complete; rerunning them is a no-op): smokeq58.sh, gbclq58.sh, gbclqa58.sh, confq58.sh.

## Key files

- Tables: results/phase_5_8/analysis/{gateA_offline*.json, gateA_hybrid.json, smoke58_*, smokechk_*, gateB_offline.json, gateB_closed*.{json,md}, conf58_*}
- Phase 6 configuration (selected predictor, frozen factor definitions, checkpoint / data / code hashes, used root suites): results/phase_5_8/manifests/phase6_config.json
- Arms: results/phase_5_8/manifests/{smoke58_arms.txt, conf58_arms.txt}; root suites: splits58.json
- Videos: results/phase_5_8/videos (copies in interesting_results/58); figures: results/phase_5_8/figures
