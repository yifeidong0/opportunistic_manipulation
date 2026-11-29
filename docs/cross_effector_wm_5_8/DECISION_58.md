# Phase 5.8 decision: predictor for Phase 6

Decided: 2026-11-28 00:30 CET, after Gate C (all records final). Evidence: REPORT_58.md; configuration: results/phase_5_8/manifests/phase6_config.json.

## Decision

**Phase 6 plans with a primitive outcome model, not with the per-tick world model or the hybrid.** The family is the **DiT outcome model
without geometry input (O-DiT, G0)**, trained on all Phase 6 training data, with the Phase 5.7 reference recipe (C_all: outcome MLP on all
data) as the paired reference arm. The controller stays Ours 5.6 unchanged. The per-tick world model (L1-MLP) is kept as a diagnostic and
ablation arm, not as the planner.

This follows the plan's rule (EXECUTION_58 Gate C): no per-tick or hybrid arm passed the non-regression gate against the reference, so
outcome-model planning is frozen for Phase 6 and L1 is recorded as an unvalidated hypothesis. The paper's technical claim stays
"outcome-model planning with a per-tick diagnostic"; the hierarchical-world-model claim is not supported by this phase.

## Why the DiT outcome model rather than the MLP

- Data-matched on fresh trials, O-DiT beat O-MLP: 56 vs 46 of 72 (+13.9 pp, root-bootstrap 95 % [+2.8, +25.0], discordant 13 / 3,
  p = 0.021).
- On the held-out tool–object combination (wood block + flat screwdriver), O-DiT succeeded in 26/36 vs O-MLP 18/36 (discordant 10 / 2,
  p = 0.039, exploratory); offline face-change AUROC 0.82 vs 0.44.
- Conditions: (i) O-DiT has not been compared with the reference at equal (all) data; Phase 6 must run that paired comparison first. The
  reference, with 5.3x more data, still leads O-DiT on the block system (60 vs 56 of 72). (ii) DiT inference takes about 10 s per decision on
  one CPU thread, so Phase 6 needs GPU inference or fewer sampling steps. If either condition fails, Phase 6 falls back to the C_all recipe.

## Hypotheses

| Hypothesis | Status | Evidence (fresh confirmation unless stated) |
|---|---|---|
| A per-tick world model improves closed-loop planning over an outcome model trained on the same data | **Inconclusive** | L1-MLP 56 vs O-MLP 46 of 72 (+13.9 pp, [+1.4, +26.4], p = 0.053), but L1-MLP = O-DiT (56 vs 56, discordant 7 / 7); offline L1 ranks no better than O and detects face changes worse (AUROC 0.66 vs 0.85) |
| The per-tick world model (or hybrid) keeps the Phase 5.7 reference level | **Falsified at this data scale** | L1-MLP 56, H-DiT 53, O-DiT 56 vs reference 60 of 72; all fail the non-regression rule (trials, repose drop > 10 pp; H-DiT also losses +3) |
| An L1 contact-viability screen improves the outcome model it filters | **Not supported** | H-DiT 53 vs O-DiT 56 of 72 (discordant 1 / 4); smoke H-MLP 24 = O-MLP 24 of 36; offline regret DiT 11.4 vs 11.5, MLP 12.2 vs 10.3 |
| DiT is better than a matched-size MLP | **Supported for outcome models, not for the per-tick model** | O-DiT > O-MLP (above); L1-DiT 24 vs L1-MLP 26 of 36 smoke with 8 vs 3 losses |
| Geometry inputs (global vector, PointNet, contact patch) improve transfer to a new tool–object combination | **Not supported** | in-domain closed loop within [-3.7, +0.9] pp of G0 for every level and family (108 trials); selected MLP G3 19 vs G0 18 of 36 on the held-out combination; only MLP G2 passed the offline transfer gate; geometry made the DiT worse offline |

## What Phase 6 should test first

1. O-DiT vs the C_all recipe at equal (all) data on new roots, with GPU inference; the decision to keep the DiT depends on it.
2. L1-MLP vs O-MLP vs O-DiT at matched data on more seeds: the data-matched L1 gain over the MLP outcome model is the one positive per-tick
   result, and it is borderline (p = 0.053) and not distinct from O-DiT.
3. Geometry conditioning only with many more objects and tools (three training combinations gave no signal).
