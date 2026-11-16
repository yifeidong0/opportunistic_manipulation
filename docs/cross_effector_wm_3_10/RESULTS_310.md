# Phase 3.10 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-16 14:31 CET. Status legend: FINAL, PARTIAL (n of N), PENDING, FAILED. Physics: every Phase 3.10 number uses convex-decomposition collision (OPLAY_OBJ_COLLISION=decomp, asserted by scripts/v310/eval310.py); no Phase 3.9 hull-physics number is pooled with them.

## 0. Pre-registration (written 13:29, before any development result of a Phase 3.10 controller)
- **Panels.** DEV310 (108 trials, 3 per cell of the 36-cell generator, salt ':310') + DEVFACE310 (71 support-face-change trials, salt ':310face'): development; the primary development stratum is the 102 face-change trials of both. HOLD310 (177 trials, 5 per cell): untouched until Gate D, evaluated once. SMOKE310 (36) and SPARE310 (27): smoke and videos only. TRAIN310 (295, training objects and tools only): counterfactual training roots, never evaluated.
- **Arms.** anchor310 = the frozen Phase 3.9 controller ours39 unchanged (corrected geometry); flat310 = anchor without the macro model in the route step (L1 imagination on every route candidate, no uncertainty gate); oracle310 = PRIVILEGED same-pool route ranking by simulated outcomes; ours310 = anchor with the macro model fine-tuned on corrected-geometry counterfactual candidate sets with a ranking-consistency loss; ours310_ft = the same fine-tuning without the ranking loss (ablation).
- **Gate B (offline, held-out CF310 roots).** ours310's macro model improves same-state top-1 regret and top-2 recall of the measured-best candidate over the anchor's macro model.
- **Gate C (closed loop, development).** Primary contrast: ours310 vs anchor310, settled success on the 102 face-change development trials, exact two-sided McNemar on paired trials, seed 0. Promotion requires more face-change successes than anchor310 and object loss on all 179 development trials not higher than anchor310's by more than 3 percentage points (non-inferiority margin). Oracle gap closure (ours − anchor) / (oracle − anchor) on face trials, reported only if oracle > anchor.
- **Gate D (holdout, once).** The configuration frozen after Gate C (ours310 if promoted, otherwise reported as not promoted) vs anchor310 on HOLD310, seeds 0 and 1; primary: settled success over both seeds, trial-clustered exact sign-flip test; secondary: face-change subset; oracle310 seed 0 on HOLD310 face-change trials as a diagnostic. No optional stopping; complete and partial denominators reported.

## 1. Gate A — corrected physical and evaluation contracts (FINAL, 13:27)
### 1.1 Object geometry (scripts/v310/geom_audit310.py → results/phase_3_10/audit/geom_audit310.json)
All 36 benchmark objects of Phases 3.5–3.9 collide as convex pieces (7 YCB from ManiSkill's decomposed collision meshes, 29 scanned objects decomposed with CoACD, 1–32 pieces); no object falls back to a single hull. A PhysX raycast probe on the simulator's own collision shapes (object upright on the table, 11 × 11 downward rays over its footprint, decomposition scene vs legacy one-hull scene) finds openings or top-surface concavity reachable from above on 24 objects (≥ 5 mm below the hull surface on ≥ 3 % of the rays); for the plant pot 117 of 121 rays enter the cavity, up to 84 mm below the hull rim. The geometric multi-body rule (scan surface splits into ≥ 2 separated bodies, each ≥ 5 % of 60,000 surface samples) excludes one scan (three separated bodies: 72 %, 15 %, 12 %); it is not drawn in any Phase 3.10 panel. Mass rule: density × decomposition volume (Phase 3.9: × hull volume); at equal density the new mass is 0.24–1.12 × the old one (median 0.94; the smallest ratios are the hollow figures and the pot).
### 1.2 Table, workspace and edge routes (code audit)
The table is a 2 m × 2 m box (top at z = 0) under the whole workspace; an object counts as lost when |x| or |y| exceeds 0.42 m, and the TCP must stay in x ∈ [−0.42, 0.18] m, y ∈ [−0.36, 0.36] m. The physical table edge (±1 m) is out of reach, and the 0.42 m loss boundary is not a table edge. Table-edge flipping therefore needs a declared finite-table scene identical across arms; it was **not implemented** in this run (scope decision, §7).
### 1.3 Exact-state restore (scripts/v310/restore310.py → results/phase_3_10/audit/restore310*.json)
| check | result |
|---|---|
| restored measurement vs saved (object pose and twist, TCP, joints, tool pose) | identical (max difference 0) on 6 / 6 states |
| same candidate pool executed twice from the restored state (4 states, 64 candidates) | 14 / 64 differ by > 10 e38 units (e38 = goal error, deg + 600 × m), 5 / 64 change endpoint label, 8 / 64 change the face-change label |
| … with a one-tick primer / a contact-breaking primer (object lifted 1 m for one tick) / PhysX pack-unpack / sleeping disabled | no improvement (identical outcomes 5 / 16, 3 / 16, 6 / 16, 5 / 16 on the hardest state) |
| closed-loop evaluation from reset, repeated in a second process (anchor310, 2 trials) | identical (same success tick 92 and 507, same final errors) |
| shadow audit (every route pool executed and restored inside a closed-loop run) | perturbs the rest of the run: 1 of 2 smoke trials changed outcome |

Reading: the saved state does not capture all simulator/controller state that a contact-rich rollout depends on (cause not identified; contact caches, sleep counters and the controller target are excluded by the tests above). Evaluation records are reproducible, but every same-state quantity — the oracle's ranking, shadow audits and counterfactual labels — is a single sample of a history-dependent outcome. Phase 3.10 therefore reports oracle310 as a noisy single-sample oracle, measures label noise at scale (CF310 test-retest, §3), and does not use shadow-audited runs for the paired closed-loop contrasts.

## 2. Development panel (PARTIAL, 14:29; scripts/v310/anal310.py → results/phase_3_10/analysis/summary310.json)
Validity: the standing pre-registered rule (settled, no drift before contact, ≥ 1.5 tolerances from the goal: 45°, 7.5 cm) marks 5 repose trials invalid identically for every arm (start already within 7.5 cm of the goal position); counts below are over valid trials.
| arm | face-change trials (records / 102) | settled successes / valid | object lost |
|---|---|---|---|
| anchor310 | 24 | 5 / 19 | 2 |
| flat310 | 23 | 2 / 17 | 6 |
| oracle310 (PRIVILEGED) | 19 | 6 / 14 | 4 |
Paired so far (exact McNemar): flat310 vs anchor310 0 / 2 wins / losses on 17 common trials; oracle310 vs anchor310 3 / 0 on 14. PARTIAL — no conclusion.

## 3. Counterfactual candidate sets CF310 (PARTIAL, 14:29)
154 / 295 training roots; 824 same-state groups, 5625 executed candidates, 5026 archived states, 301,560 charged ticks; 472 candidate executions changed the support face. Next-node rule used: best child 380, uniform global reset 265, least visited 153. Test-retest at scale: 1420 candidates executed twice from the same saved state; 42 (3.0 %) changed by > 10 e38 units, 16 changed endpoint label, 19 changed the face-change label (lower than the 14 / 64 at trial start states in §1.3).
