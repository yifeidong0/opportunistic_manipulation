# Phase 2.9 plan and preregistration

Started 2026-11-02 23:43 CET. Hard stop 2026-11-03 11:43 CET. Instruction file: `PHASE_2_9_CLAUDE.md`. Branch `nov_3_fixture_play_2_9`. Output root `results/oplay29/`.

## Hypothesis

Reorientation failures in Phase 2.8 are mainly ranking failures on rare tips: 3.8 % of tilt proposals gained more than 40 degrees and the world model predicted a median of 9.5 degrees on those. With about 180 such positives in the labelled data, no model could learn them. Interaction collected in diverse fixture scenes, with labelling aimed at tips and with settled outcomes as labels, gives ten times more positives. A model trained on them ranks tips better, and two-stage search adds states one primitive cannot reach.

The central claim is falsified if, with the same objects, tools, goals and starts, paired canonical reorient success does not rise materially, or if fixture scenes show no gain against the same planner without fixtures.

## Metrics and thresholds

Primary: success on the Phase 2.8 canonical scenes (Panel A), same 288 cells: 21 training objects 1008 trials, 15 test objects 720 trials. Same criterion: 30 deg for 3 ticks, 300 steps, robot contact first, touching table or fixture. Bars: at least 807/1008 and 577/720. Diagnostic bars: reorient at least 75 % train and 65 % test; yaw 180 no more than 3 points below 2.8.

Reference, verified against `docs/cross_object_2_8b/FINAL_TABLES.json`: train 757/1008, test 501/720, simulator ranking test 602/720. The file `RESULTS(20261102-222725).md` named in the instruction is not in the repository; `docs/cross_object_2_8b/RESULTS.md` carries the same numbers.

Secondary: Panel B, random fixture scenes, `n_fixtures` 0, 1, 2, 3 weighted equally, Phase 2.8 and 2.9 controllers on identical scenes, counted with invalid starts. Panel C: reserved fixture and start bins (`holdout` in `configs/phase29/scenes.json`), never produced for play or Panel B.

Decisions: >80 % on both splits is the aspiration. Partial success: paired canonical reorient gain with total below 80 %. Fixture benefit only against a 0-fixture control or the paired 2.8 policy in the same scenes. Canonical drop with fixture-scene gain is reported as a tradeoff, not a gain.

Sample sizes: dev suites at least 150 paired trials per comparison, because 50-trial runs cannot see 5 points (Phase 2.8 experience). Uncertainty: Wilson 95 % intervals and a cluster bootstrap by object and scene group.

## Controls

Paired 2.8 and 2.9 on every new-fixture scene. World model only, outcome model only, random proposals, simulator dynamics where compute allows. Matched-count data ablations: canonical-only against fixture-diverse; uniform against active collection. 24 one-stage candidates against multi-stage search at matched decision time. Reachability head on and off, if built.

## Expected failure modes

Tips remain rare in the data; the arm or the force reflex stops tips; fixtures jam the tool; world-model prediction stays poor at tips, so the outcome model carries the ranking; test objects are harder than training in tilt geometry.

## Rules kept

The 21/15/3 split, 8 tools, goals and criterion are unchanged. No test object enters training, tuning or fixture choice. Test evaluations run after freezing, from a separate worktree. `results/oplay28*` and `../om_locked_v2` are not touched. No name-specific logic. All jobs through `scripts/guard`.

## Resolved ranges and code paths (filled in during the run)

Numeric scene ranges and their justification: `CONFIG.md` and `configs/phase29/scenes.json`. Code: scenes `envs/scenes29.py`; play `play/play29.py`; fixture affordances `planning/affordances29.py`; outcome model `models/om29.py`; world-model training `models/train28.py` (fixture sets, shards); planner `planning/mpc29.py`; panel driver `planning/eval29.py`; tables `scripts/v2/tables29.py`. The evaluation subset actually run is declared in `FROZEN_29.json`.
