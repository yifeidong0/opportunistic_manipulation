# Phase 3.8 — Run log and effort ledger

## Effort accounting (updated in place; required by CLAUDE_INSTRUCTIONS_38 §0)
| quantity | value | note |
|---|---|---|
| instructions received | 2026-11-12 21:12 CET | docs/cross_effector_wm_3_8/CLAUDE_INSTRUCTIONS_38.md + METHODOLOGY_AND_VALIDATION_38.md |
| active work start | 2026-11-12 21:15 CET | session running unattended (user instruction 21:0x: "execute next phase auto 20 hours") |
| active orchestration/experiment time | 0.0 h | counted only while the session is working (waits on queues not counted) |
| CPU-worker hours | 0.0 | sum over guarded workers, from unit logs |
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
