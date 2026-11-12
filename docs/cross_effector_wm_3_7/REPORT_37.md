# Phase 3.7 — Report: dual-graph play and hierarchical tool-conditioned world models

Updated: 2026-11-12 02:13 CET. **Status: IN PROGRESS (12-hour allocation 01:25–13:25 CET on 2026-11-12). Every number is final for its stated denominator; partial cells say so.** RESULTS_37.md holds the tables, FAILURES_37.md the failure records, RUN_LOG_37.md the ledger, METHOD_37.md the exact method.

## 0. Question and setting (two-minute version)
Phase 3.6 left a planner (ours36: geometry-filtered candidates, a tick-level learned dynamics ensemble W36-G, scene-edge risk, orientation-first staging) at 46 % on the 288-trial low-fixture smoke set and 65 % on the core set, with face changes (tipping an object onto another support face with a held tool over a ≤ 10 mm fixture or none) as the dominant failure. Phase 3.7 asks whether a second, slower level of learned dynamics — a **primitive-conditioned macro model** that predicts where a whole executor primitive leaves the object — together with **contact-feedback execution** and **reset-based play that targets under-covered contact transitions** improves measured manipulation, and whether a diffusion macro model beats an ensemble MLP. Scope locks: rigid tool attachment per episode, 0 or 1 fixture ≤ 10 mm, no task-success head anywhere.

## 1. Answers (to be completed; each answer names its evidence)
1. **Dual-graph collection (DG37 vs GR37 vs U at matched ticks)** — PENDING (collection running).
2. **Does L2 predict / compose primitive outcomes better than unrolling L1?** — v0: **No** (RESULTS §3): the macro MLP equals no-motion on held-out settled rotation (32.3° vs 31.7°; face changes 68.2° vs 67.8°) while the tick model unrolled over the recorded actions reaches 24.7° / 47.3° and ranks same-start branches at ρ 0.36 (MLP 0.05). Two corrective rounds (body-frame inputs/targets; planned tick commands as input) and a diffusion family change the picture by < 2° and leave ranking at ρ ≤ 0.12: on this executor and data, the macro outcome is not predictable from (state, primitive parameters) beyond the mean, whereas the realised tick actions carry it. Gate B failed; the large benchmark is not run.
3. **Does contact feedback rather than hierarchy account for the control gain?** — There is no control gain to attribute so far: on the 48-trial prefix the inherited event-guarded executor loses 4 successes (20 → 16, p 0.22; fewer object losses 9 → 5 but three yaw tasks broken), the L1 depth-2 look-ahead with the same executor is level (18 / 47). Hierarchy arms pending (RESULTS §4).
4. **Uncertainty** — PENDING.
5. **Diffusion vs ensemble** — Equal and equally uninformative once the sampler was fixed (RESULTS §3); the ensemble is 5–10× faster per row. Control comparison pending.
6. **Same frozen WM for multiple goals and selection** — not reached yet.
7. **Limits** — to be written.
