# Phase 3.5 handoff

Updated: 2026-11-11 07:45 CET (final). Status: **PHASE CLOSED. Pre-registered: H1 rejected (t35 531 vs a1f 548, p = 0.033), H2 rejected in the negative direction (TG below fixed, selection suite stopped at 2,599/4,132 runs). Extension (post-hoc on the previously evaluated core): a2rk = Phase 3.3 candidate pre-filter restored (`kin: true`, missing from every pre-extension Phase 3.5 controller) + orientation-first staged joint goals = 638/1,039 = 61.4 % vs a1f 52.7 % (p < 0.001); 65 % not reached. Stage-B variants level or worse; a1k-alone ablation complete (72 vs a2rk 104 on the 339 repose trials, p = 0.002: staging adds on top of the filter stage); a3e (a2rk + world-model edge cost) level on the 288 development cells (188 vs a1k 183, p = 0.36) with half the object losses, not run on the core. Videos: 5 mosaics QA-passed, copies in interesting_results/305. Start the next phase from a2rk, confirmed on untouched seeds first (METHOD_35.md §3b, REPORT_35.md §3.8, FAILURES_35.md §5).** Artifact page: https://claude.ai/artifact/XHV6hhNcP4j39NwGxsJgLY (version 6, 2026-11-11 07:50 CET). (attachment v2 since 13:45; v1 results archived under eval_v1 / play_v1).

## Running queues (all through scripts/guard; records are atomic, finished work is never redone)
| Queue | Job list | Output | Resume |
|---|---|---|---|
| core baseline a1f | jobs/p35_core_a1f.txt (260 jobs × 4 trials) | results/phase_3_5/eval/core/a1f/ | `scripts/guard/launch.sh q35_core_a1f_v2b 1G -- python scripts/guard/queue.py jobs/p35_core_a1f.txt --parallel 11 --min-free-gb 6` |
| smoke a1f (done) / smoke t35d | jobs/p35_smoke_a1f.txt, jobs/p35_smoke_t35d.txt | results/phase_3_5/eval/smoke/{a1f,t35d}/ | same launcher with the job file; or regenerate with `python scripts/v35/jobs35.py --set smoke --ctrl <ctrl> --chunk 4 --out <file>` (skips done records) |
| play U/G/GB | jobs/p35_play.txt (36 contexts, PLAY_CONTEXTS_35.json) | results/phase_3_5/play/<arm>/s1/<ctx>/ (index.json status RUNNING/COMPLETE; scenes resume from index.json) | `scripts/guard/launch.sh q35_play_v2 1G -- python scripts/guard/queue.py jobs/p35_play.txt --parallel 14 --global-prefix p35_ --min-free-gb 8` |
| gate seed repeats | manual (results/phase_3_5/gate_ids.txt) | results/phase_3_5/eval/gate/t35d_s{1,2}/ | `eval35.py --ctrl t35d --set smoke --ids $(cat results/phase_3_5/gate_ids.txt) --seed S --out results/phase_3_5/eval/gate/t35d_sS` |

A queue's `.done` file only tracks launched jobs; the truth is the record files. Relaunching a queue re-runs only jobs whose records are missing (eval35 skips existing records; play35 resumes from index.json).

## Frozen so far
CATALOG_35.json, MANIFEST_35_{full,selection,smoke,dev}.json, SPLITS_35.json, PLAN_35.md, CONTROLLERS_35.json (a1f = legacy baseline; t35d = development skill controller, not frozen).

## Freeze plan (16:00)
Inner controller chosen by the declared dev rule (paired smoke success) among a1f, t35c (class-gated skill) and w35gb (a1f planner + W35gb) once results/phase_3_5/eval/smoke/w35gb is complete; W35 pooled / U / G models are evaluated by `scripts/v35/wmeval35.py` (matched held-out set) and, time permitting, a smoke run after the freeze (ablation, not selection). Selection suite: `results/phase_3_5/scores/plan_primary.json` (arms fixed / random / geo / TG, 4,133 unique runs) then plan_secondary.json (T / G / catfix); jobs via `python scripts/v35/jobs35.py --set selection --ctrl <frozen> --plan <plan> --out jobs/p35_sel.txt`; tasks are ordered by a salted hash so any completed prefix is a balanced subset; pending counts are reported.

## Next
1. Collection finishes → `wmdata` symlinks + W35 training (scripts/v31/train31.py on the GPU env opman_gpu, tool tables cached first).
2. O35 skill outcome model from the teacher branches; planner integration (two-stage mode planning); dev selection matrix; freeze at 20:12.
3. Full core run of the frozen controller, selection arms, analysis, videos, page.

## Queues after the freeze (16:40)
| Queue | Job list | Output | Resume |
|---|---|---|---|
| core final t35 | jobs/p35_core_t35.txt | results/phase_3_5/eval/core/t35/ | `scripts/guard/launch.sh q35_core_t35 1G -- python scripts/guard/queue.py jobs/p35_core_t35.txt --parallel 5 --min-free-gb 14` |
| selection primary | jobs/p35_sel_primary.txt (regenerate: `python scripts/v35/jobs35.py --set selection --ctrl t35 --plan results/phase_3_5/scores/plan_primary.json --out jobs/p35_sel_primary.txt`, skips done) | results/phase_3_5/eval/selection/t35/<task>__<cfg>.json | `scripts/guard/launch.sh q35_sel_primary 1G -- python scripts/guard/queue.py jobs/p35_sel_primary.txt --parallel 2 --min-free-gb 14` |
| baseline mosaic | jobs/p35v_baseline.txt | results/phase_3_5/videos/baseline/ | `scripts/guard/launch.sh q35v_baseline 1G -- python scripts/guard/queue.py jobs/p35v_baseline.txt --parallel 2 --min-free-gb 14`, then `VD=results/phase_3_5/videos/baseline bash scripts/v35/stack35.sh` |

## Post-freeze (18:16): bounded-navigation variant t35b
Core t35 loses to a1f (see RUN_LOG 18:10/18:16, FAILURES_35.md §1): the skill's navigation stage consumed 100-280 ticks per attempt and a second attempt repeated the same search. t35b = t35 + `nav_budget_ticks=110`, `final_nav_abort=True` (skill_cfg keys; CFG defaults unchanged so running t35 jobs are unaffected). Rule declared before the dev run: t35b goes to the core only if it is not worse than t35c on the 75 smoke face cells; its core numbers are reported as a **post-hoc variant on a previously-evaluated suite** and never replace the pre-registered t35 result.
| Queue | Job list | Output | Resume |
|---|---|---|---|
| t35b dev (75 smoke face cells) | jobs/p35_smoke_t35b.txt | results/phase_3_5/eval/smoke/t35b/ | `scripts/guard/launch.sh q35_smoke_t35b 1G -- python scripts/guard/queue.py jobs/p35_smoke_t35b.txt --parallel 4 --min-free-gb 14` |
| t35b core (if the dev rule passes) | `python scripts/v35/jobs35.py --set core --ctrl t35b --chunk 4 --out jobs/p35_core_t35b.txt` | results/phase_3_5/eval/core/t35b/ | `scripts/guard/launch.sh q35_core_t35b 1G -- python scripts/guard/queue.py jobs/p35_core_t35b.txt --parallel 9 --min-free-gb 14` |
| videos | `python scripts/v35/plans35.py --kind main --ctrl t35 --name main` (also `compare`, `modes`), `python scripts/v35/mosaic35.py --plan results/phase_3_5/videos/<name>/plan.json` → jobs/p35v_<name>.txt | results/phase_3_5/videos/<name>/ | queue the job list, then `VD=results/phase_3_5/videos/<name> bash scripts/v35/stack35.sh`, then `python3 scripts/v35/qa35.py <name>` (baseline: done, QA 285/285) |

Analysis after any change: `OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v35/analyze35.py` (rewrites RESULTS_35.md and results/phase_3_5/analysis/summary_35.json from the records on disk).
