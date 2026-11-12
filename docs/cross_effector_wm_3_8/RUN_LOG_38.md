# Phase 3.8 — Run log and effort ledger

## Effort accounting (updated in place; required by CLAUDE_INSTRUCTIONS_38 §0)
| quantity | value | note |
|---|---|---|
| instructions received | 2026-11-12 21:12 CET | docs/cross_effector_wm_3_8/CLAUDE_INSTRUCTIONS_38.md + METHODOLOGY_AND_VALIDATION_38.md |
| active work start | 2026-11-12 21:15 CET | session running unattended (user instruction 21:0x: "execute next phase auto 20 hours") |
| active orchestration/experiment time | 1.35 h (21:15–22:35) | counted only while the session is working (waits on queues not counted) |
| CPU-worker hours | 0.6 (three Gate A rounds, 6 workers × ≈ 8 min; pilot collection running on 9 workers since 22:05) | sum over guarded workers, from unit logs |
| GPU-hours | 0.0 | from guarded GPU units |
| suspension / idle | 0.0 h | laptop suspend, detected by clock jumps |
| minimum active effort (20 h) reached | no | |

## Runtime and model (instructions §0, "coding-model fallback")
- Session model: claude-fable-5-1 ("Fable 5.1"), effort medium (set by the user with /effort before the phase started; ~/.claude/settings.json: model "fable", modelSettings fable effort medium, claude-opus-5-5 effort xhigh). Claude Code 2.1.318.
- Fallback prepared: the runtime already maps claude-opus-5-5 to effort "xhigh" in ~/.claude/settings.json. A running session cannot switch its own model; if the Fable quota is exhausted the resume action is to start a new session with `claude --model claude-opus-5-5` (effort xhigh is then applied from settings) and read HANDOFF_38.md first. No alias is invented; "xhigh" is a value the installed runtime accepts (it is present in the user's settings).

## Resources at start (21:15)
20 CPU threads, 31 GB RAM (26 GB free), RTX 3080 Laptop 8 GB, disk 28 GB free of 938 GB (97 % used; older phases' results occupy most of it and are not touched). Guard policy: all jobs through scripts/guard/launch.sh + scripts/guard/queue.py with --min-free-gb 14; ≤ 11 CPU workers; one GPU job at a time. Disk forecast for 3.8 (reserve 14 GB → ≈ 12 GB usable): play archives + trajectories ≤ 3 GB, models ≤ 1 GB, evaluation records ≤ 1 GB, thumbnails ≤ 1 GB, videos ≤ 5 GB (native CRF 23, parts). Rendering is streamed per episode; thumbnails cached by node id.

## Entries
## 2026-11-12 21:15 — start
- Instructions read in full. Three code audits launched in parallel (physical layer; benchmark/eval; models/planners) to verify the §2 table of claimed Phase 3.7 limitations against source before any design. Docs skeleton created; source isolation: new code goes to scripts/v38/ and src/opportunistic_play/phase38/, Phase 3.6/3.7 modules are imported unchanged.

## 2026-11-12 21:24 — plan frozen, manifest
- PLAN_38.md frozen (hypotheses H1–H6, gates A–D, splits, statistics) from the three audits; FULL38 = 1,033 fresh trials (47 thin-upright removed), SMOKE38_DEV = 360 (10 per cell), LOCKED38 = 673 (docs/cross_effector_wm_3_8/MANIFEST_38_full.json, SMOKE38_DEV_ids.txt, LOCKED38_ids.txt).
## 2026-11-12 21:30–22:00 — primitive library v38 and Gate A probe (three rounds)
- src/opportunistic_play/phase38/prims38.py (closed-loop executor, six families), exec38.py (execution wrapper, tick logging in the Phase 3.1 shard format), scripts/v38/probe38.py (Gate A probe), roots38.py (root library, untested yet). Debugging on hammer × pudding box with rendered frames: four controller bugs fixed in sequence (approach-normal sign, position servo → feed-rate control, tangential direction, object-anchored pivot/arc).
- Gate A round v0 (8 contexts × {fixture 10 mm, 5 mm, none} × 6 scenes × up to 3 per family): tpivot 29 / 432 face changes, hpivot 30 / 268, poke 14 / 430, slide 10 / 432, seat 223 / 278 handoffs (results/phase_3_8/probe/gateA_v0). Dominant pivot failures: wrong_moment (stale world pivot after sliding), stalled, lost contact; median support slide 50 mm — low fixtures do not arrest sliding for most of these flat objects.
- Round v1 (object-anchored geometry, moment test with F > 3 N for 4 ticks): tpivot 49 / 432, hpivot 41 / 189 (T17 and T9 contexts 5–6 of 6–9); new failure "cube_lost" (84) because the feed keeps pushing a sliding object off the table; wrong_moment still 145 (tool bearing down on the top edge).
- Round v2 launched 21:58: slide guard (release when the support slid > 80 mm with < 10° rotation), wrong-moment recovery (lower the anchor 12 mm, twice, before aborting), contact height capped at 0.85 H. Related work read for the reset design: OmniReset (arXiv 2603.15789), recorded in PLAN §3.4.
## 2026-11-12 22:10 — Gate A round v2, collector, kill test, pilot launch
- Gate A v2 (RESULTS §2): tpivot 38 / 432, hpivot 49 / 261 completed support-face changes (count criterion met), poke 9 / 432, slide 8 / 430, seat handoffs 224 / 268; no object lost. Dominant pivot failure is now "slid" (the object translates; physical for flat objects on a free table). Executor frozen at this version for the pilot (sha in every record).
- scripts/v38/play38.py (arms A–E, roots38 families, archive restore with validity check, G_dyn/G_prim bookkeeping) smoke-tested on one context: 4 scenes, 1,844 ticks in 55 s (≈ 33 ticks/s/worker), roots 7 / 8 accepted (balanced, near, partial, ordinary, seated, face), 14 face changes.
- Kill/resume test (instructions §12): unit p38_killtest SIGKILLed after 75 s with 2 scenes written (3,466 ticks, no temp files left); relaunch resumed at scene 3 and completed 5,475 ticks with the same scene seeds — passed.
- Pilot collection launched 22:05: q38_pilot, jobs/p38_play_pilot.txt = 5 arms × 16 contexts (docs/cross_effector_wm_3_8/PILOT_CONTEXTS_38.json; the 4 Phase 3.7 held-out contexts excluded) × 6,000 charged ticks, 9 workers. scripts/v38/seg38.py written (segment dataset, 160 inputs / 27 targets / endpoint class / 5 flags, split by root family).
## 2026-11-12 22:18 — model pipeline written and smoke-tested while the pilot runs
- scripts/v38/seg38.py → seg38_smokeA (arm A only, 16 contexts complete): 2,437 segments (train 1,897 / val 540; 11 objects, 14 tools). src/opportunistic_play/phase38/macro38.py = L2-38 (GeomWM31 feature builder with contact-local features, own PointEnc weights, ensemble of 5 with root bootstrap, 27 Gaussian targets + endpoint class + flags); scripts/v38/gateB38.py train/eval; 6-epoch GPU smoke on arm A: val settled-rotation error 21.9° (face rows 76.9°, n = 19), endpoint-type accuracy 0.83 — pipeline check only, not a result.
- src/opportunistic_play/phase38/imagine38.py = L1 closed-loop imagination (executor on predicted observations, one executor per member). Test on one context with W36-G (trained on the old executor): 0.2–0.8 s per primitive on CPU, endpoint types reproduced (handoff / released) and settled-rotation errors 3.5–20° on non-tipping primitives, large on tips — expected before L1 is retrained on v38 data. scripts/v38/train38_l1.py = train31 without the tool-relative loss. scripts/v38/gr38.py = collector comparison (per-1,000-tick metrics, Wilcoxon over contexts).
## 2026-11-12 22:35 — planner and evaluation loop run end to end; graph-grid figure
- src/opportunistic_play/planning/mpc38.py (Planner38: ours38 / flat38 / longflat38), scripts/v38/eval38.py (eval36 loop with v38 primitives; ours36 delegated to eval36.run on the 3.8 trials), docs/cross_effector_wm_3_8/CONTROLLERS_38.json. Pipeline smoke on two SMOKE38_DEV face trials with placeholder models (W36-G as L1, 6-epoch L2 on arm A; never a result): ours38 14–15 primitives per trial, 6–7 s per decision (depth-2 L2 + L1 imagination of ≤ 18 candidates), IK reconstruction 385 checks / 0 failures; flat38 5–6 s per decision; both trials unsolved by both (expected with untrained models). Records in results/phase_3_8/eval/smoke_test (excluded from every table).
- scripts/v38/gridfig38.py (user request 22:19): 10 × 10 grid of 100 representative archived configurations per context (k-means medoids with roots forced in, PCA + Hungarian layout, red frames on root / reset-target states, dashed light edges for executed primitives). Test on the smoke collection: results/phase_3_8/figures/grid/smokeE.png (53 entries). Queue q38_gridE (16 pilot contexts of arm E) armed to start after the pilot; the 20 figures need the full 32-context round.
- METHOD_38.md first full version written (22:25). Pilot at 76 / 80 jobs.
