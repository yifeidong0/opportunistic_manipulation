# Phase 2.3 plan — contact-phase control, fixture-aware play, transferable exploration (2026-10-30, branch `oct_30_cross_effector_wm_2_3`)
Brief: `docs/oct30_play_wm/PHASE_2_3_CLAUDE_CODE.md`. Baseline commit (Phase 2.2 final): b8909ba. All Phase 2/2.1/2.2 results stay untouched;
new results under `results/oplay23`; new page `artifacts/cross-effector-wm-2-3`.

## Frozen reference (Phase 2.2, measured, 300 control steps)
library-only G1–G4 63 % in-domain (76/120) / 57 % held-out (43/75); library G1–G3 55 % / 67 %; hybrid 52 % / 56 % (62 / 65 % at 400,
65 / 72 % at 600); oracle 69 % in-domain. flip90: 12/40 (library G1–G4), 10/40 (hybrid @600).

## Hypotheses (from the brief)
H1 fixture-contact coverage · H2 contact-phase feedback · H3 geometric (contact-precondition) transfer · H4 efficient new-effector
exploration · H5 contact-aware dynamics only if A–C show a prediction bottleneck.

## Sequential gates (one factor at a time)
0. Baseline / instrumentation: contact channels audit, deterministic smoke reproduction of a 300-step cell, failure taxonomy of
   flip attempts (30 failed / 30 successful).
1. Fixture-aware reset + exploration (start-state mixture, fixture pose sampling) at equal play ticks; metrics: useful fixture-mediated
   events per 1 000 ticks, safe flips per 1 000 ticks, contact-mode transitions, replay success.
2. Event-guarded contact executor with frozen proposals; flip90 on easy / hard effectors; matched oracle.
3. Contact-conditioned library records + retrieval + reachability screen; candidate funnel.
4. Active new-effector play curves at 0 / 1k / 3k / 8k / 16k own ticks vs random / QD / seeded replay.
5. WM contact heads only if prediction/ranking is the remaining bottleneck.
6. Combine validated components; full fixed protocol + fixture variation.

## Rules
No named flip / pivot / step templates; no object or tool names in the algorithm; model_only has w_library = 0 (asserted);
300 steps is the primary score, 600 the diagnostic; counts with every rate; pending cells labelled on the page.
