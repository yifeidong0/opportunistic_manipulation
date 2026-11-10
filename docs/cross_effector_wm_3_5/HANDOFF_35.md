# Phase 3.5 handoff

Updated: 2026-11-10 13:23 CET. Status: **RUNNING** (attachment v2 since 13:45; v1 results archived under eval_v1 / play_v1) (hour 1 of 15; deadline 2026-11-11 03:12 CET).

## Running queues (all through scripts/guard; records are atomic, finished work is never redone)
| Queue | Job list | Output | Resume |
|---|---|---|---|
| core baseline a1f | jobs/p35_core_a1f.txt (260 jobs × 4 trials) | results/phase_3_5/eval/core/a1f/ | `scripts/guard/launch.sh q35_core_a1f_v2 1G -- python scripts/guard/queue.py jobs/p35_core_a1f.txt --parallel 8 --global-prefix p35_ --min-free-gb 8` |
| smoke a1f (done) / smoke t35d | jobs/p35_smoke_a1f.txt, jobs/p35_smoke_t35d.txt | results/phase_3_5/eval/smoke/{a1f,t35d}/ | same launcher with the job file; or regenerate with `python scripts/v35/jobs35.py --set smoke --ctrl <ctrl> --chunk 4 --out <file>` (skips done records) |
| play U/G/GB | jobs/p35_play.txt (36 contexts, PLAY_CONTEXTS_35.json) | results/phase_3_5/play/<arm>/s1/<ctx>/ (index.json status RUNNING/COMPLETE; scenes resume from index.json) | `scripts/guard/launch.sh q35_play_v2 1G -- python scripts/guard/queue.py jobs/p35_play.txt --parallel 14 --global-prefix p35_ --min-free-gb 8` |
| gate seed repeats | manual (results/phase_3_5/gate_ids.txt) | results/phase_3_5/eval/gate/t35d_s{1,2}/ | `eval35.py --ctrl t35d --set smoke --ids $(cat results/phase_3_5/gate_ids.txt) --seed S --out results/phase_3_5/eval/gate/t35d_sS` |

A queue's `.done` file only tracks launched jobs; the truth is the record files. Relaunching a queue re-runs only jobs whose records are missing (eval35 skips existing records; play35 resumes from index.json).

## Frozen so far
CATALOG_35.json, MANIFEST_35_{full,selection,smoke,dev}.json, SPLITS_35.json, PLAN_35.md, CONTROLLERS_35.json (a1f = legacy baseline; t35d = development skill controller, not frozen).

## Next
1. Collection finishes → `wmdata` symlinks + W35 training (scripts/v31/train31.py on the GPU env opman_gpu, tool tables cached first).
2. O35 skill outcome model from the teacher branches; planner integration (two-stage mode planning); dev selection matrix; freeze at 20:12.
3. Full core run of the frozen controller, selection arms, analysis, videos, page.
