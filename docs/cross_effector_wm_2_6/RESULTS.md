# Phase 2.6 results — grasp pose of the held tool (2026-10-31)

Page: https://claude.ai/artifact/4djFyTGLcb3W7Hwus8Czmk · branch `oct_31_grasp_variants_2_6` · zero-shot: library L40, model W40 and planner exactly as in Phase 2.5 (no play with any variant grasp) · 10 training tools (2 per hull family) × 4 hull-derived grasps · 5 starts × 3 goals · 300 steps.

## 1. Executive verdict
**The pipeline is largely grasp-invariant zero-shot; only the deep grasp costs real success.** Same tools, default grasp (Phase 2.5): 124/150 (83 %). Variants: side 112/135 (83 %, ±0), mid 120/150 (80 %, −3), flip 120/150 (80 %, −3), deep 107/150 (71 %, −12). Flip90 per variant (corrected 2026-10-31 19:55, the default was first misreported as 41/50): side 29/45, mid 33/50, flip 34/50, deep 25/50 vs 33/50 default. The go/no-go for collecting variant play (≥ 15-point drop on a variant) is not met; no adaptation step is triggered. Novelty threat: none — this is a robustness measurement. Main risk: 15 trials per cell; only the by-variant totals (135–150 trials) are reliable.

## 2. Hypothesis
*Because the model and library are conditioned on TCP-frame tool geometry, a changed grasp is just a new tool shape and transfers like an unseen tool.* Supported for side, mid and flip; partly refuted for deep, where the tool protrudes 40 mm less and the finger bodies, not the tool, meet the cube and the step.

## 3. Measured results (hybrid, k/15 per tool; flip90 k/5 in brackets)
| tool | family | default (2.5) | deep | mid | flip | side |
|---|---|---|---|---|---|---|
| tomato soup can | cylinder | 12 | 14 (4) | 12 (2) | 13 (4) | 13 (4) |
| large marker | cylinder | 13 | 11 (2) | 11 (3) | 12 (2) | 13 (3) |
| mustard bottle | irregular | 12 | 8 (1) | 7 (1) | 9 (3) | n/a |
| spoon | elongated | 9 | 10 (1) | 11 (2) | 9 (2) | 11 (2) |
| medium clamp | elongated | 12 | 13 (3) | 10 (2) | 12 (3) | 13 (3) |
| cups c / cups e | round | 14 / 14 | 12 (4) / 13 (3) | 15 (5) / 14 (5) | 13 (4) / 13 (3) | 13 (4) / 13 (3) |
| lego duplo c / d / f | box | 14 / 12 / 12 | 9 (3) / 8 (1) / 9 (3) | 13 (4) / 15 (5) / 12 (4) | 12 (4) / 15 (5) / 12 (4) | 12 (3) / 11 (3) / 13 (4) |
| **all** | | **124/150 (83 %)** | **107/150 (71 %)** | **120/150 (80 %)** | **120/150 (80 %)** | **112/135 (83 %)** |

## 4. Reading (author inference)
- **deep** loses on box tools (lego duplo 8–9/15) and the mustard bottle: with 70 mm inside the jaw the protrusion drops to 40–60 mm, the finger pads and gripper body approach the cube first, and the library records (retrieved by local contact geometry) promise effects the shorter lever does not realise. The world model receives the correct descriptor but was never trained on near-zero protrusion contacts.
- **mid** and **flip** change which end works but keep the lever length; the planner finds equivalent contacts. mid even helps the lego duplo and cups (symmetric, both ends usable).
- **side** is neutral: the second-smallest extent as grasp axis changes the closing-axis faces, which the contact-screw proposals treat symmetrically.

## 5. Decisions
- No variant play collected (go/no-go not met). The deep-grasp drop is recorded as the boundary of grasp invariance: protrusion ≲ 60 mm with the tool body inside the finger envelope.
- Next (not run): protrusion-matched retrieval (the Phase 2.5 recommendation for long tools) is the same fix predicted to help short grasps; one experiment covers both.
