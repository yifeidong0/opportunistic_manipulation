# Phase 5.5 handoff

Updated: 2026-11-26 07:27 CET. Read this first after a context loss or power loss. Nothing is committed (user rule); all state is on disk.

## State

- **Phase 5.5 complete.** REPORT_55.md answers PLAN_55 §13; RESULTS_55.md holds every table (generated from results/phase_5_5/analysis).
- Primary: sealed Test55 common prefix (roots 500–547 × 3 tasks) for all seven arms. Secondary: all 96 roots for the five learner arms. Re-run analyses: `bash scripts/v55/test55an.sh` (primary) and the tab55 command in RESULTS_55 (secondary).
- All models frozen (results/phase_5_5/registry/frozen55.json). No unit is running; the thermal supervisor was stopped and its pause files removed.
- Evidence: results/phase_5_5/videos (page_videos.json lists each video, its section and caption), results/phase_5_5/figures, page https://claude.ai/artifact/BFKv7fqcHM6dP25ycryUbL (built from results/phase_5_5/artifact by scripts/v55/site55.py), copies in interesting_results/55 (README).

## Resume

Nothing needs resuming. To regenerate evidence: `python3 scripts/v55/figs55.py`; `python3 scripts/v55/site55.py`; `bash scripts/v55/copy_interesting55.sh <artifact URL>`. Video specs are in results/phase_5_5/videos/spec_*.json (render with `python scripts/v55/mpcvid55.py grid --spec ... --out ...`).

## Key paths

- Plan: docs/cross_effector_wm_5_5/PLAN_55.md; lessons: LESSONS_PHASES_2_TO_5.md; decisions: DECISIONS_55.md.
- Code: scripts/v55/ (mpc55 = frozen T0 runner; mpc55x = T1 flags; q55.sh / q55x.sh queues; dpdata55, traindp55, dprun55, dpq55.sh; train55 + rank55 + wmjobs55.sh; tab55; gate0_55; manifest55; mkstarts55; thermal55b.sh), src/opportunistic_play/phase55/ (snap55, dp55).
- Registry: results/phase_5_5/registry/{contracts55.json, panels55.json}; audit: results/phase_5_5/analysis/replay_audit55.json.
- Data: results/phase_5_5/data/t0 (T0 trials), data/t1 (T1 trials), data/branches/* (branch stores), data/dp/*.npz (policy datasets).
- Models: results/phase_5_5/models/dp/*, results/phase_5_5/wm/models/*.

## Next steps

1. Next phase (REPORT_55 §7): face-change outcome head and residual refinement head on the same-root teacher candidate groups; first run the single-component Route B ablations (mixture only, precision only, ranking only) that were not completed tonight.
2. Before reusing the Diffusion Policy route, diagnose its wrong-face failures on repose and the DAgger policy's physical losses (79 of 288 on the full panel).
