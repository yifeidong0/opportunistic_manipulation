# Phase 2.8 handoff

Written for whoever continues this work in a new session.

## State

- Branch `oct_31_general_objects_2_8`. Frozen configuration in `docs/cross_object_2_8/FROZEN.json`, selected from dev runs only.
- Final evaluation runs as a guarded chain: `bdex-p28_finalize2` calls `scripts/p28_autorun.py` with stages ours_s0, b0_s0, ours_s1, b0_s1 in `docs/cross_object_2_8/AUTORUN.json`. Finished stages are recorded in `results/logs/p28_autorun_state.json`; job files keep `.done` lists, so a restart resumes.
- Results: `results/oplay28/final/<run>/<object>/<tool>/eval.json`, videos beside them for ours_s0.
- Page: `artifacts/cross-object-2-8/index.html`, published at https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ.

## Rebuild the page and report

1. `PYTHONPATH=src python -m opportunistic_play.reporting.aggregate28`
2. `PYTHONPATH=src python scripts/p28_media.py results/oplay28/final/ours_s0` through `scripts/guard/launch.sh`
3. `python scripts/p28_results.py`
4. `python scripts/p28_publist.py` prints the file map for the Artifact publish call.

## Rules that must survive

- Sealed objects are used up by this run. A later method needs a new sealed set.
- All jobs through `scripts/guard`. At most 4 planner evaluations, 6 play or practice jobs, 1 long GPU job.
- Compare only runs after the IK fix (2026-10-31 22:35). Earlier numbers understate every planner.
- Do not trust a background wait to keep a session alive: arm long chains as guarded units. The session stopped at 23:58 on 2026-10-31 and the machine idled for 5 hours.

## Next steps

See RESULTS.md sections 6-8.
