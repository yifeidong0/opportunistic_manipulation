# Phase 5.3 results (verified numbers only)

Updated: 2026-11-25 03:41. COMPLETE (extension round included: six-seed comparison §S, pooled world model §I.6 / §K.7).

## A. References at 10,000 ticks (seed 0; Phase 5.2 development runs re-scored with the contact-conditioned metrics; results/phase_5_3/analysis/ref10k)
| collector | contact face changes / 1k | distinct contact transitions | stable orientation cells | orientation cells | reached cells | eff. signatures / 1k | loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cov51R52 (coverage-only) | 2.80 | 10 | 32 | 42 | 159 | 20.6 | 0.08 |
| Ours52 (staged, mean of pre / post repair runs) | 2.15 | 11 | 32 | 39 | 137 | 17.3 | 0.04 |
| U52 (uniform) | 1.60 | 2 | 26 | 32 | 164 | 18.3 | 0.07 |
| G3R52 (graph continuation) | 1.50 | 5 | 28 | 35 | 181 | 20.4 | 0.08 |
Confirmation references (3 seeds × 40k, 5.2 §D.1): contact face changes / 1k — U52 1.37, G3R52 1.44, Cov51R52 1.15, Ours52 1.85; distinct contact transitions 8.0 / 11.7 / 14.0 / 13.7.

## B. Development round 1 (2026-11-24 23:52; 10,000 ticks, seeds 0 and 1; results/phase_5_3/runs/dev, analysis/dev; references = 5.2 development runs, seed 0 only, re-scored)
Variants: V1 random + pivots (route share 0.5, pivot family by source geometry, no coverage machinery); V2 = V1 + transition targeting (least-covered face→face pair, 1/√visits source, pivot direction toward the target face with a hard 45° alignment filter); V3 = V2 + Go-Explore cells for the exploration share + stable-verified constructed sources; V2r33 / V3r33 = route share 0.34; V4 = Ours52 with stable constructed families and route share 0.5.

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cov51R52 | 1 | 2.80 ± 0.00 | 28.0 ± 0.0 | 10.0 ± 0.0 | 5.5 ± 0.0 | 29.0 ± 0.0 | 6.0 ± 0.0 | 42.0 ± 0.0 | 32.0 ± 0.0 | 23.4 ± 0.0 | 159.0 ± 0.0 | 2.0 ± 0.0 | 207 ± 0 | 20.6 ± 0.0 | 0.00 ± 0.00 | 0.077 ± 0.000 | 179 ± 0 |
| Ours52 | 2 | 2.15 ± 0.45 | 21.5 ± 4.5 | 11.0 ± 2.0 | 4.9 ± 0.4 | 24.0 ± 2.0 | 7.0 ± 0.0 | 39.0 ± 0.0 | 32.0 ± 1.0 | 21.2 ± 0.0 | 137.0 ± 3.0 | 5.0 ± 0.0 | 173 ± 2 | 17.3 ± 0.2 | 0.01 ± 0.00 | 0.044 ± 0.011 | 160 ± 2 |
| V2 | 2 | 1.60 ± 0.10 | 16.0 ± 1.0 | 8.5 ± 1.5 | 4.5 ± 0.5 | 16.0 ± 1.0 | 5.0 ± 1.0 | 32.5 ± 0.5 | 27.0 ± 1.0 | 18.8 ± 0.1 | 134.0 ± 5.0 | 0.0 ± 0.0 | 136 ± 11 | 13.5 ± 1.0 | 0.04 ± 0.02 | 0.058 ± 0.022 | 130 ± 6 |
| V3r33 | 2 | 1.60 ± 0.30 | 16.0 ± 3.0 | 8.5 ± 2.5 | 4.2 ± 1.4 | 16.0 ± 3.0 | 6.0 ± 1.0 | 42.5 ± 0.5 | 37.0 ± 2.0 | 23.3 ± 0.3 | 112.0 ± 2.0 | 0.5 ± 0.5 | 159 ± 2 | 15.8 ± 0.1 | 0.03 ± 0.01 | 0.058 ± 0.016 | 150 ± 0 |
| U52 | 1 | 1.60 ± 0.00 | 16.0 ± 0.0 | 2.0 ± 0.0 | 1.6 ± 0.0 | 16.0 ± 0.0 | 3.0 ± 0.0 | 32.0 ± 0.0 | 26.0 ± 0.0 | 19.8 ± 0.0 | 164.0 ± 0.0 | 0.0 ± 0.0 | 183 ± 0 | 18.3 ± 0.0 | 0.02 ± 0.00 | 0.071 ± 0.000 | 165 ± 0 |
| G3R52 | 1 | 1.50 ± 0.00 | 15.0 ± 0.0 | 5.0 ± 0.0 | 3.4 ± 0.0 | 15.0 ± 0.0 | 5.0 ± 0.0 | 35.0 ± 0.0 | 28.0 ± 0.0 | 21.7 ± 0.0 | 181.0 ± 0.0 | 0.0 ± 0.0 | 205 ± 0 | 20.4 ± 0.0 | 0.01 ± 0.00 | 0.078 ± 0.000 | 181 ± 0 |
| V2r33 | 2 | 1.30 ± 0.60 | 13.0 ± 6.0 | 6.5 ± 0.5 | 3.7 ± 0.0 | 13.0 ± 6.0 | 6.0 ± 0.0 | 32.0 ± 4.0 | 26.0 ± 2.0 | 18.1 ± 1.8 | 137.5 ± 7.5 | 0.0 ± 0.0 | 140 ± 4 | 13.9 ± 0.5 | 0.03 ± 0.00 | 0.040 ± 0.014 | 135 ± 6 |
| V4 | 2 | 1.25 ± 0.25 | 12.5 ± 2.5 | 5.5 ± 1.5 | 2.6 ± 1.2 | 15.0 ± 4.0 | 5.5 ± 0.5 | 34.0 ± 2.0 | 26.5 ± 2.5 | 19.2 ± 0.8 | 142.0 ± 2.0 | 3.5 ± 0.5 | 180 ± 0 | 17.7 ± 0.0 | 0.02 ± 0.00 | 0.056 ± 0.008 | 164 ± 2 |
| V3 | 2 | 1.20 ± 0.60 | 12.0 ± 6.0 | 6.0 ± 2.0 | 2.9 ± 1.4 | 12.0 ± 6.0 | 5.5 ± 0.5 | 41.5 ± 5.5 | 32.0 ± 1.0 | 23.2 ± 0.4 | 116.0 ± 11.0 | 1.0 ± 0.0 | 168 ± 10 | 16.7 ± 0.9 | 0.01 ± 0.01 | 0.078 ± 0.025 | 150 ± 2 |
| V1 | 2 | 1.15 ± 0.45 | 11.5 ± 4.5 | 3.5 ± 0.5 | 2.1 ± 0.4 | 11.5 ± 4.5 | 4.0 ± 0.0 | 30.0 ± 1.0 | 26.0 ± 2.0 | 16.6 ± 1.1 | 158.0 ± 4.0 | 0.0 ± 0.0 | 166 ± 2 | 16.5 ± 0.2 | 0.03 ± 0.00 | 0.048 ± 0.003 | 158 ± 2 |

**Verdict: no round-1 variant beats the 5.2 references** (contact face changes / 1k: V2 and V3r33 1.60 = uniform play 1.60; Ours52 2.15; coverage-only 2.80 on its single seed). Diagnosis from the pooled per-family yields of all 5.3 development runs (contact face changes per attempt from stable sources): edge flip 32 % (51 / 157, executed directly from free states — no edge transport needed), table pivot 12 % (35 / 297; three quarters of the attempts never tilt beyond 15°: the broad-side box slides instead of tipping), step pivot 14 % (21 / 147) after a seat transport that itself produces no face change (142 / 171 handoffs), pushes / yaw arcs 2–4 %. The hard alignment filter of V2 discarded most pivot samples (fallback counters 5–24 per run) and the targeted direction hit its target face only 1–3 times per run. Constructed sources restricted to the stable families contribute nothing (V3 vs V2). Round 2 therefore (a) draws the route family explicitly with the edge flip first (eflip5 0.5 / tpivot 0.3 / fixture chain 0.2), (b) continues a seat handoff immediately with the step pivot, (c) softens the alignment filter, (d) keeps the exploration half uniform (V5) or cell-based (V6), (e) tests route share 0.34 (V5r33) and a no-targeting version (V7: eflip5 0.6 / tpivot 0.4).

## C. Development round 2 and the yield structure (2026-11-25 00:01)
Round-2 variants (edge flip executed directly from stable states, seat→step-pivot chain continuation, soft alignment; V5 uniform exploration, V6 cells, V5r33 route share 0.34, V7 no targeting): contact face changes / 1k — V7 1.80 ± 0.50, V6 1.75 ± 0.25, V5r33 1.60 ± 0.50, V5 1.45 ± 0.45 (2 seeds each) vs Ours52 2.15 ± 0.45 and coverage-only 2.80 (one seed; its 40k confirmation mean was 1.15). Still no gain; the new variants execute fewer transitions per 10k ticks (110–125 vs 160–180) because edge flips are long (≈ 180 ticks).

Full table (all rounds + references):

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cov51R52 | 1 | 2.80 ± 0.00 | 28.0 ± 0.0 | 10.0 ± 0.0 | 5.5 ± 0.0 | 29.0 ± 0.0 | 6.0 ± 0.0 | 42.0 ± 0.0 | 32.0 ± 0.0 | 23.4 ± 0.0 | 159.0 ± 0.0 | 2.0 ± 0.0 | 207 ± 0 | 20.6 ± 0.0 | 0.00 ± 0.00 | 0.077 ± 0.000 | 179 ± 0 |
| Ours52 | 2 | 2.15 ± 0.45 | 21.5 ± 4.5 | 11.0 ± 2.0 | 4.9 ± 0.4 | 24.0 ± 2.0 | 7.0 ± 0.0 | 39.0 ± 0.0 | 32.0 ± 1.0 | 21.2 ± 0.0 | 137.0 ± 3.0 | 5.0 ± 0.0 | 173 ± 2 | 17.3 ± 0.2 | 0.01 ± 0.00 | 0.044 ± 0.011 | 160 ± 2 |
| V7 | 2 | 1.80 ± 0.50 | 18.0 ± 5.0 | 4.5 ± 0.5 | 2.3 ± 0.5 | 18.0 ± 5.0 | 5.0 ± 0.0 | 22.5 ± 0.5 | 20.5 ± 0.5 | 14.9 ± 0.3 | 118.5 ± 9.5 | 0.0 ± 0.0 | 112 ± 10 | 11.2 ± 1.0 | 0.06 ± 0.01 | 0.024 ± 0.002 | 114 ± 10 |
| V6 | 2 | 1.75 ± 0.25 | 17.5 ± 2.5 | 8.0 ± 1.0 | 4.0 ± 0.1 | 18.5 ± 3.5 | 6.0 ± 0.0 | 36.5 ± 2.5 | 29.0 ± 3.0 | 20.2 ± 1.1 | 122.0 ± 7.0 | 0.0 ± 0.0 | 130 ± 8 | 12.9 ± 0.8 | 0.03 ± 0.01 | 0.068 ± 0.000 | 120 ± 7 |
| V2 | 2 | 1.60 ± 0.10 | 16.0 ± 1.0 | 8.5 ± 1.5 | 4.5 ± 0.5 | 16.0 ± 1.0 | 5.0 ± 1.0 | 32.5 ± 0.5 | 27.0 ± 1.0 | 18.8 ± 0.1 | 134.0 ± 5.0 | 0.0 ± 0.0 | 136 ± 11 | 13.5 ± 1.0 | 0.04 ± 0.02 | 0.058 ± 0.022 | 130 ± 6 |
| V3r33 | 2 | 1.60 ± 0.30 | 16.0 ± 3.0 | 8.5 ± 2.5 | 4.2 ± 1.4 | 16.0 ± 3.0 | 6.0 ± 1.0 | 42.5 ± 0.5 | 37.0 ± 2.0 | 23.3 ± 0.3 | 112.0 ± 2.0 | 0.5 ± 0.5 | 159 ± 2 | 15.8 ± 0.1 | 0.03 ± 0.01 | 0.058 ± 0.016 | 150 ± 0 |
| V5r33 | 2 | 1.60 ± 0.50 | 16.0 ± 5.0 | 7.5 ± 1.5 | 3.4 ± 0.2 | 16.0 ± 5.0 | 5.5 ± 0.5 | 30.0 ± 5.0 | 24.0 ± 3.0 | 17.1 ± 2.7 | 116.0 ± 3.0 | 0.0 ± 0.0 | 110 ± 2 | 10.9 ± 0.1 | 0.08 ± 0.00 | 0.048 ± 0.015 | 111 ± 2 |
| U52 | 1 | 1.60 ± 0.00 | 16.0 ± 0.0 | 2.0 ± 0.0 | 1.6 ± 0.0 | 16.0 ± 0.0 | 3.0 ± 0.0 | 32.0 ± 0.0 | 26.0 ± 0.0 | 19.8 ± 0.0 | 164.0 ± 0.0 | 0.0 ± 0.0 | 183 ± 0 | 18.3 ± 0.0 | 0.02 ± 0.00 | 0.071 ± 0.000 | 165 ± 0 |
| G3R52 | 1 | 1.50 ± 0.00 | 15.0 ± 0.0 | 5.0 ± 0.0 | 3.4 ± 0.0 | 15.0 ± 0.0 | 5.0 ± 0.0 | 35.0 ± 0.0 | 28.0 ± 0.0 | 21.7 ± 0.0 | 181.0 ± 0.0 | 0.0 ± 0.0 | 205 ± 0 | 20.4 ± 0.0 | 0.01 ± 0.00 | 0.078 ± 0.000 | 181 ± 0 |
| V5 | 2 | 1.45 ± 0.45 | 14.5 ± 4.5 | 6.5 ± 1.5 | 2.6 ± 0.5 | 14.5 ± 4.5 | 5.5 ± 0.5 | 28.5 ± 0.5 | 23.0 ± 1.0 | 16.5 ± 0.1 | 129.5 ± 4.5 | 0.0 ± 0.0 | 127 ± 3 | 12.7 ± 0.3 | 0.06 ± 0.03 | 0.053 ± 0.010 | 125 ± 4 |
| V2r33 | 2 | 1.30 ± 0.60 | 13.0 ± 6.0 | 6.5 ± 0.5 | 3.7 ± 0.0 | 13.0 ± 6.0 | 6.0 ± 0.0 | 32.0 ± 4.0 | 26.0 ± 2.0 | 18.1 ± 1.8 | 137.5 ± 7.5 | 0.0 ± 0.0 | 140 ± 4 | 13.9 ± 0.5 | 0.03 ± 0.00 | 0.040 ± 0.014 | 135 ± 6 |
| V4 | 2 | 1.25 ± 0.25 | 12.5 ± 2.5 | 5.5 ± 1.5 | 2.6 ± 1.2 | 15.0 ± 4.0 | 5.5 ± 0.5 | 34.0 ± 2.0 | 26.5 ± 2.5 | 19.2 ± 0.8 | 142.0 ± 2.0 | 3.5 ± 0.5 | 180 ± 0 | 17.7 ± 0.0 | 0.02 ± 0.00 | 0.056 ± 0.008 | 164 ± 2 |
| V3 | 2 | 1.20 ± 0.60 | 12.0 ± 6.0 | 6.0 ± 2.0 | 2.9 ± 1.4 | 12.0 ± 6.0 | 5.5 ± 0.5 | 41.5 ± 5.5 | 32.0 ± 1.0 | 23.2 ± 0.4 | 116.0 ± 11.0 | 1.0 ± 0.0 | 168 ± 10 | 16.7 ± 0.9 | 0.01 ± 0.01 | 0.078 ± 0.025 | 150 ± 2 |
| V1 | 2 | 1.15 ± 0.45 | 11.5 ± 4.5 | 3.5 ± 0.5 | 2.1 ± 0.4 | 11.5 ± 4.5 | 4.0 ± 0.0 | 30.0 ± 1.0 | 26.0 ± 2.0 | 16.6 ± 1.1 | 158.0 ± 4.0 | 0.0 ± 0.0 | 166 ± 2 | 16.5 ± 0.2 | 0.03 ± 0.00 | 0.048 ± 0.003 | 158 ± 2 |

**Yield structure (pooled over every 5.2 and 5.3 run of this system, stable sources, contact face changes per attempt; results/phase_5_3/analysis/dev):**
| source face × family | attempts | face changes | ticks / attempt | face changes / 1k route ticks | main destinations |
|---|---:|---:|---:|---:|---|
| −c0 (on its end) × table pivot | 15 | 14 (93 %) | 41 | 22.9 | −c2, +c1, −c1 |
| +c0 (on its end) × table pivot | 99 | 90 (91 %) | 46 | 19.8 | +c1, −c1, −c2 |
| +c0 × push / yaw arc | 179 | 55 (31 %) | 48 | 6.4 | −c2, +c2 |
| +c2 (broad side, start) × edge flip | 566 | 239 (42 %) | 180 | 2.35 | +c0 (183), +c1, −c1 |
| +c2 × step pivot | 228 | 30 (13 %) | 47 | 2.8 | +c1 |
| +c2 × table pivot | 651 | 30 (5 %) | 39 | 1.2 | +c1 |
| ±c1 (long narrow side) × any pivot | 300 | 4–9 % | 37–188 | 0.3–1.2 | — |
| −c2 (broad side, upside down) × any pivot | 121 | 3–11 % | 36–216 | 0.5–1.7 | — |
Reading: pivots are cheap only from the END face (the 8.6 × 5.4 cm footprint; ≈ 20 contact face changes per 1,000 route ticks, 10× the best collector's overall rate), which is itself reached mostly by the edge flip from the broad side (42 %, 180 ticks). From the long narrow sides and the upside-down broad side every pivot family is poor (3–13 %). The table pivot from the start face slides instead of tipping (5 %). A collector that learns these yields online and spends its route budget on the cheap (face, family) arms while weighting rarely-left faces for coverage is round 3 (V8: Thompson-sampling bandit over (face, family), V8c with cell-based exploration, V8h with route share 0.67).

## D. Development round 3 — uninformed yield bandit (2026-11-25 00:08)
V8 / V8c / V8h (Thompson sampling over (face, family) from uninformative priors, novelty = 1 / (1 + contact transitions out of the face)): 1.30 ± 0.40 / 1.40 ± 0.30 / 1.25 ± 0.35 contact face changes per 1k — worse than round 2. Only 11–29 bandit pulls were executed per 10k run: the novelty term sent the bandit to faces where every pivot family fails (±c1, −c2), Thompson sampling from flat priors cannot learn within ~20 pulls, and proposal sets for those arms were often empty (counted neither as pulls nor as failures). Stable orientation cells did rise (35–37 vs 32), i.e. the exploration of hard faces buys orientation coverage, not transitions. Round 4 (V9 / V9c / V9h) uses the pooled yield table as a Beta prior (5 pseudo-observations), pair-level novelty with a floor of 0.3, and counts empty proposal sets as failures.

## E. Development round 4 — knowledge-guided bandit (2026-11-25 00:15)
| variant | contact face changes / 1k (2 seeds) | distinct contact transitions | stable faces | stable orientation cells | reached cells | eff. signatures / 1k | loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| V9c (yield-prior bandit, route share 0.5, cell-based exploration) | **2.80 ± 0.10** (28, 27) | 11.0 | 7.0 | 34.0 | 132.5 | 14.4 | 0.083 |
| V9 (same, uniform exploration) | 2.05 ± 0.65 (28, 14) | 7.5 | 5.0 | 33.0 | 134.5 | 13.9 | 0.062 |
| V9h (route share 0.67) | 1.85 ± 0.35 | 6.5 | 5.0 | 37.5 | 137.0 | 13.9 | 0.034 |
| Ours52 (5.2 reference, 2 runs) | 2.15 ± 0.45 | 11.0 | 7.0 | 32.0 | 137.0 | 17.3 | 0.044 |
| Cov51R52 (5.2 reference, 1 run) | 2.80 | 10.0 | 6.0 | 32.0 | 159.0 | 20.6 | 0.077 |
| U52 (1 run) | 1.60 | 2.0 | 3.0 | 26.0 | 164.0 | 18.3 | 0.071 |
The learned arms behave as the yield table predicts (V9c seed 0: +c0 / −c0 table pivots 4 / 5 successes, −c0 edge flips 3 / 4; the end-face cycle +c2 → ±c0 → {±c1, ±c2} appears in the transition counts), but only 14–20 bandit arms were executed per run (see the diagnostic below); most of the gain over V9 comes from the cell-based exploration half. V9c is carried to confirmation (3 seeds × 40,000 ticks, launched 00:15); the next round targets the low pull rate.

## F. Development round 5 — bandit arms actually executed (2026-11-25 00:23)
Bug found after round 4: proposals for the bandit (and chain) buckets fell back to uniform family draws, so rounds 2–4 only tested face-weighted source selection. With the fix (V10 = V9c config, V10u = uniform exploration): contact face changes / 1k **4.00 ± 1.60 (V10u: 57, 24)** and 3.45 ± 1.55 (V10: 43, 20) — 1.6–1.9× the 5.2 staged collector (2.15) and 2.5× uniform play (1.60) — with 55–85 bandit pulls per run; the +c0 table-pivot arm succeeds 51 / 54 and 32 / 33 times in the seed-0 runs. Costs: distinct contact transitions fall to 6–8 (the cheap end-face arm is exploited; the pair-level novelty with floor 0.3 does not suppress it) and the seed-1 runs reach the end face late (the bandit prefers the cheaper step pivot from the broad side over the edge flip that leads to the end face). Round 6 adds a successor value to each arm (prior value of the destination face's best pivot) and a stronger novelty decay (power 2, floor 0.05): V11 (uniform exploration) and V11c (cells).

## G. Confirmation of V9c — three seeds × 40,000 ticks against the 5.2 confirmation collectors (2026-11-25 00:27; results/phase_5_3/runs/confirm, analysis/confirm; 5.2 runs re-scored with the contact metrics in results/phase_5_2/analysis/confirm2)
V9c = face-prior source selection (Thompson sampling over (face, family) arms with yield priors chooses the SOURCE face; because of the proposal-routing bug the executed family was a uniform library draw) + Go-Explore cell archive for the exploration half; route share 0.5; no constructed sources. Code: results/phase_5_3/registry/variants53.json round 4 (play53 sha at launch).

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V9c | 3 | 3.24 ± 0.07 | 129.7 ± 2.6 | 18.3 ± 0.5 | 11.2 ± 0.5 | 130.0 ± 2.8 | 7.0 ± 0.8 | 96.7 ± 10.3 | 67.3 ± 3.3 | 58.6 ± 6.0 | 529.3 ± 9.6 | 0.0 ± 0.0 | 596 ± 12 | 14.8 ± 0.3 | 0.04 ± 0.01 | 0.073 ± 0.012 | 534 ± 11 |
| Ours52 | 3 | 1.85 ± 0.18 | 74.0 ± 7.3 | 13.7 ± 1.7 | 8.3 ± 0.8 | 85.3 ± 10.2 | 6.0 ± 0.0 | 87.0 ± 2.4 | 63.0 ± 2.2 | 51.1 ± 2.7 | 452.7 ± 20.2 | 17.3 ± 0.9 | 711 ± 8 | 17.7 ± 0.2 | 0.01 ± 0.00 | 0.057 ± 0.005 | 630 ± 5 |
| G3R52 | 3 | 1.44 ± 0.35 | 57.7 ± 14.0 | 11.7 ± 1.9 | 7.7 ± 1.0 | 58.0 ± 14.4 | 6.3 ± 0.9 | 82.0 ± 5.0 | 54.0 ± 5.0 | 51.4 ± 4.9 | 588.3 ± 26.0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 0.03 ± 0.01 | 0.080 ± 0.003 | 601 ± 22 |
| U52 | 3 | 1.37 ± 0.11 | 54.7 ± 4.5 | 8.0 ± 0.8 | 4.8 ± 0.9 | 55.3 ± 4.9 | 5.7 ± 0.5 | 61.0 ± 2.4 | 45.3 ± 2.6 | 38.4 ± 2.4 | 541.7 ± 24.9 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 0.06 ± 0.01 | 0.046 ± 0.001 | 594 ± 38 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 46.0 ± 12.7 | 14.0 ± 4.9 | 9.8 ± 3.7 | 54.3 ± 15.2 | 6.0 ± 0.0 | 98.3 ± 12.7 | 61.3 ± 2.5 | 64.6 ± 4.1 | 605.3 ± 36.6 | 10.3 ± 3.3 | 854 ± 32 | 21.2 ± 0.8 | 0.00 ± 0.00 | 0.075 ± 0.009 | 745 ± 16 |

Reading: V9c yields **3.24 ± 0.07 contact face changes per 1,000 ticks** (129.7 ± 2.6 per 40k run) vs 1.85 ± 0.18 for the 5.2 staged collector (+75 %), 1.44 graph continuation (+125 %), 1.37 uniform (+137 %) and 1.15 coverage-only (+182 %); the most distinct contact transitions (18.3 vs 13.7 / 11.7 / 8.0 / 14.0), the most stable orientation cells (67.3 vs 63.0 / 54.0 / 45.3 / 61.3), contact-transition AUC 11.2 vs 8.3 / 7.7 / 4.8 / 9.8, orientation AUC 58.6 (coverage-only 64.6 leads; staged 51.1), reached cells 529 (coverage-only 605, graph 588, uniform 542, staged 453). Costs: effective signatures per 1k 14.8 (lowest; coverage-only 21.2) and loss 0.073 (+2.7 pp over uniform's 0.046, within the +5 pp bar). Against the 5.2 bars (vs U52 and G3R52): face changes / 1k +137 % / +125 % (bar +50 %: met), orientation + contact-transition AUC +62 % / +18 % (bar +25 %: met vs uniform, not vs graph continuation), effective signatures −6 % / −12 % (bar +20 %: not met), loss +2.7 pp (met). Seed-to-seed spread is small (± 0.07 / 1k).

## H. Development round 6 (2026-11-25 00:31)
V11 (successor value + novelty power 2 / floor 0.05, uniform exploration): 2.95 ± 0.45 contact face changes / 1k (34, 25), 9 distinct contact transitions, 40 stable orientation cells (highest), loss 0.024 (lowest); V11c (cells): 2.05 ± 0.55. The successor value makes the bandit reach the end face more reliably (both V11 seeds pull +c0 table pivots 16 / 18 and 11 / 12) but it also spends pulls on the low-yield step pivots from −c2 / +c2 (5 / 16, 2 / 13). Ranking at 10k by contact face changes / 1k: V10u 4.00 > V10 3.45 > V11 2.95 > V9c 2.80 > Ours52 2.15; by distinct contact transitions V9c 11 = Ours52 11 > V11 9 > V10 8 > V10u 6. Confirmation (3 × 40k): V9c done (§G), V10u launched 00:31, V11 queued behind it.

## I. World model trained on the V9c confirmation data (2026-11-25 00:41; scripts/v53/wm53.sh: 5.2 recipe w512 × 5 at 6,000 steps → V9c_53, repair-w1 recipe → V9c_53r1; same sealed evaluation collection and gate script as 5.2; results/phase_5_2/wm/gate)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| G3R52_best | 191 | 15.1 / 20.9 / 22.8 | 67.4 / 16.4 | 2.8 / 3.8 | 32.1 / 33.7 / 15.0 / 16.9 | 19.0 / 42.6 | 0.86 / 0.56 | 0.50 / 0.11 / 0.122 | 0.78 / 0.97 / 0.74 | 0.25 / 12.1 / 0.40 / 0.98 (43) | 8.3 | 0.69 | 8.85 | 8507300 | best.pt |
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| V9c_53_best | 191 | 14.3 / 20.5 / 22.8 | 62.9 / 17.1 | 3.0 / 4.3 | 30.5 / 28.8 / 19.2 / 18.7 | 21.1 / 31.7 | 0.91 / 0.79 | 0.42 / 0.06 / 0.100 | 0.75 / 0.97 / 0.71 | 0.19 / 14.1 / 0.33 / 0.93 (43) | 9.4 | 0.64 | 7.89 | 8507300 | best.pt |
| V9c_53r1_best | 191 | 14.1 / 20.4 / 22.3 | 65.2 / 16.2 | 3.0 / 4.3 | 31.0 / 26.8 / 21.1 / 18.1 | 20.5 / 31.7 | 0.90 / 0.76 | 0.38 / 0.05 / 0.114 | 0.73 / 0.97 / 0.69 | 0.30 / 11.0 / 0.44 / 0.91 (43) | 8.5 | 0.66 | 8.60 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: the V9c data does not give a better fresh world model offline: all-chunk rotation error 22.8° (5.2 staged data 19.4°, graph continuation 22.8°), face-change subset 62.9° (staged 62.2°), same-start regret 14.1° (staged 10.1°); the repair recipe improves the ranking (regret 11.0°, ρ 0.30) but not the face-change subset (65.2°). The historical ensemble remains better on every metric. Closed-loop panels with V9c_53 (dev24 and confirm96, same roots as 5.2) are running.

## J. Confirmation of V10u — three seeds × 40,000 ticks (2026-11-25 00:52; results/phase_5_3/runs/confirm/V10u_s*, analysis/confirm)
V10u = yield-prior Thompson bandit over (source face, pivot family) arms executing the chosen family directly (bug-fixed code, registry round 5), route share 0.5, uniform exploration for the other half, no constructed sources, no transition targeting.

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V10u | 3 | 5.92 ± 0.48 | 237.0 ± 19.0 | 14.3 ± 2.4 | 9.3 ± 1.0 | 238.7 ± 19.8 | 6.3 ± 0.9 | 72.0 ± 3.7 | 56.7 ± 2.6 | 45.9 ± 3.9 | 582.7 ± 13.5 | 0.0 ± 0.0 | 662 ± 9 | 16.5 ± 0.3 | 0.03 ± 0.01 | 0.040 ± 0.006 | 598 ± 6 |
| V9c | 3 | 3.24 ± 0.07 | 129.7 ± 2.6 | 18.3 ± 0.5 | 11.2 ± 0.5 | 130.0 ± 2.8 | 7.0 ± 0.8 | 96.7 ± 10.3 | 67.3 ± 3.3 | 58.6 ± 6.0 | 529.3 ± 9.6 | 0.0 ± 0.0 | 596 ± 12 | 14.8 ± 0.3 | 0.04 ± 0.01 | 0.073 ± 0.012 | 534 ± 11 |
| V11 | 3 | 3.06 ± 0.31 | 35.3 ± 4.2 | 8.3 ± 0.5 | 7.2 ± 0.4 | 35.3 ± 4.2 | 5.0 ± 0.0 | 35.7 ± 2.4 | 28.0 ± 2.2 | 30.9 ± 2.4 | 171.0 ± 7.8 | 0.0 ± 0.0 | 178 ± 6 | 15.2 ± 0.6 | 0.03 ± 0.01 | 0.046 ± 0.019 | 170 ± 7 |
| Ours52 | 3 | 1.85 ± 0.18 | 74.0 ± 7.3 | 13.7 ± 1.7 | 8.3 ± 0.8 | 85.3 ± 10.2 | 6.0 ± 0.0 | 87.0 ± 2.4 | 63.0 ± 2.2 | 51.1 ± 2.7 | 452.7 ± 20.2 | 17.3 ± 0.9 | 711 ± 8 | 17.7 ± 0.2 | 0.01 ± 0.00 | 0.057 ± 0.005 | 630 ± 5 |
| G3R52 | 3 | 1.44 ± 0.35 | 57.7 ± 14.0 | 11.7 ± 1.9 | 7.7 ± 1.0 | 58.0 ± 14.4 | 6.3 ± 0.9 | 82.0 ± 5.0 | 54.0 ± 5.0 | 51.4 ± 4.9 | 588.3 ± 26.0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 0.03 ± 0.01 | 0.080 ± 0.003 | 601 ± 22 |
| U52 | 3 | 1.37 ± 0.11 | 54.7 ± 4.5 | 8.0 ± 0.8 | 4.8 ± 0.9 | 55.3 ± 4.9 | 5.7 ± 0.5 | 61.0 ± 2.4 | 45.3 ± 2.6 | 38.4 ± 2.4 | 541.7 ± 24.9 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 0.06 ± 0.01 | 0.046 ± 0.001 | 594 ± 38 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 46.0 ± 12.7 | 14.0 ± 4.9 | 9.8 ± 3.7 | 54.3 ± 15.2 | 6.0 ± 0.0 | 98.3 ± 12.7 | 61.3 ± 2.5 | 64.6 ± 4.1 | 605.3 ± 36.6 | 10.3 ± 3.3 | 854 ± 32 | 21.2 ± 0.8 | 0.00 ± 0.00 | 0.075 ± 0.009 | 745 ± 16 |

Reading: **5.92 ± 0.48 contact face changes per 1,000 ticks (237 ± 19 per 40k run)** — 3.2× the 5.2 staged collector (1.85), 4.3× uniform play (1.37), 1.8× V9c (3.24) — with the lowest loss rate of all collectors (0.040), 583 reached cells (more than the staged collector's 453) and 16.5 effective signatures per 1k (between uniform 15.7 and staged 17.7). Its coverage is narrower than V9c's: 14.3 distinct contact transitions (V9c 18.3, staged 13.7), 56.7 stable orientation cells (V9c 67.3, staged 63.0, uniform 45.3), orientation AUC 45.9 (V9c 58.6). The bandit exploits the cheap end-face pivots (one arm supplies most face changes); the remaining transitions come from the uniform half. Against the 5.2 bars vs U52 / G3R52: face changes / 1k +332 % / +311 % (met), orientation + contact-transition AUC +28 % / −7 % (met vs uniform only), effective signatures +5 % / −2 % (not met), loss −0.6 pp (met). V10u is the efficiency winner, V9c the diversity winner; both go to the downstream comparison.

## K. MPC confirmation panel with the V9c world model (2026-11-25 01:02; results/phase_5_2/mpc/confirm96/WM-V9c; same 96 untouched roots, goals, candidate pool, limits and success rules as the Phase 5.2 panel; the 5.2 controllers, random and the privileged simulator selector are the same records)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| WM-V9c | 96 | 19 / 96 (20 %) | 29 / 96 | 51 / 96 (53 %) | 51 | 17 | 19 / 23 of 48 | 0 / 28 of 48 | 45.5 | 10.2 | 7.5 (5.6) | 340 | None 432, edge 1, fixture 86, table 200 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Paired contrasts for WM-V9c (exact sign test; bootstrap 95 % CI):
- success WM-V9c − sim over 96 common roots: -35.4 pp [95 % bootstrap -46.9, -24.0] (4 wins / 38 losses / 54 ties; exact sign test p = 0.000).
- face_change WM-V9c − sim over 96 common roots: -35.4 pp [95 % bootstrap -46.9, -24.0] (4 wins / 38 losses / 54 ties; exact sign test p = 0.000).
- success WM-V9c − WM-U52 over 96 common roots: +13.5 pp [95 % bootstrap +5.2, +22.9] (17 wins / 4 losses / 75 ties; exact sign test p = 0.007).
- face_change WM-V9c − WM-U52 over 96 common roots: +19.8 pp [95 % bootstrap +6.2, +33.3] (33 wins / 14 losses / 49 ties; exact sign test p = 0.008).
- success WM-V9c − random over 96 common roots: +14.6 pp [95 % bootstrap +7.3, +22.9] (15 wins / 1 losses / 80 ties; exact sign test p = 0.001).
- face_change WM-V9c − random over 96 common roots: +35.4 pp [95 % bootstrap +24.0, +45.8] (37 wins / 3 losses / 56 ties; exact sign test p = 0.000).

Reading: the world model trained on the V9c data reaches a stable face change on 51 / 96 roots and the goal on 19 / 96 — second to the graph-continuation data model (53 / 21) and clearly above the 5.2 staged-data model (41 / 13), uniform data (32 / 6; +19.8 pp face changes, +13.5 pp successes, p ≤ 0.008) and random (17 / 5); 17 losses (staged 24). This closed-loop ordering does not follow the offline gate (the V9c model was worse offline than the staged model on every rotation metric), which repeats the 5.2 observation that the sealed-chunk metrics are weak predictors of closed-loop success; orientation-only goals 19 / 48 successes (graph continuation 19, staged 11), full-pose goals 0 / 48 (every learned model ≤ 3 / 48; simulator 16 / 48). The V10u-data model's panel is running.

## L. Confirmation of V11 and the full 40k comparison (2026-11-25 01:07)
V11 = V10u + successor value of the destination face + stronger pair-level novelty (power 2, floor 0.05); uniform exploration.

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V10u | 3 | 5.92 ± 0.48 | 237.0 ± 19.0 | 14.3 ± 2.4 | 9.3 ± 1.0 | 238.7 ± 19.8 | 6.3 ± 0.9 | 72.0 ± 3.7 | 56.7 ± 2.6 | 45.9 ± 3.9 | 582.7 ± 13.5 | 0.0 ± 0.0 | 662 ± 9 | 16.5 ± 0.3 | 0.03 ± 0.01 | 0.040 ± 0.006 | 598 ± 6 |
| V9c | 3 | 3.24 ± 0.07 | 129.7 ± 2.6 | 18.3 ± 0.5 | 11.2 ± 0.5 | 130.0 ± 2.8 | 7.0 ± 0.8 | 96.7 ± 10.3 | 67.3 ± 3.3 | 58.6 ± 6.0 | 529.3 ± 9.6 | 0.0 ± 0.0 | 596 ± 12 | 14.8 ± 0.3 | 0.04 ± 0.01 | 0.073 ± 0.012 | 534 ± 11 |
| V11 | 3 | 2.58 ± 0.38 | 103.3 ± 15.1 | 18.0 ± 2.2 | 10.4 ± 1.2 | 103.3 ± 15.1 | 7.3 ± 0.5 | 72.0 ± 3.3 | 53.0 ± 2.2 | 45.6 ± 2.6 | 569.0 ± 15.1 | 0.0 ± 0.0 | 652 ± 35 | 16.2 ± 1.0 | 0.03 ± 0.01 | 0.048 ± 0.003 | 588 ± 23 |
| Ours52 | 3 | 1.85 ± 0.18 | 74.0 ± 7.3 | 13.7 ± 1.7 | 8.3 ± 0.8 | 85.3 ± 10.2 | 6.0 ± 0.0 | 87.0 ± 2.4 | 63.0 ± 2.2 | 51.1 ± 2.7 | 452.7 ± 20.2 | 17.3 ± 0.9 | 711 ± 8 | 17.7 ± 0.2 | 0.01 ± 0.00 | 0.057 ± 0.005 | 630 ± 5 |
| G3R52 | 3 | 1.44 ± 0.35 | 57.7 ± 14.0 | 11.7 ± 1.9 | 7.7 ± 1.0 | 58.0 ± 14.4 | 6.3 ± 0.9 | 82.0 ± 5.0 | 54.0 ± 5.0 | 51.4 ± 4.9 | 588.3 ± 26.0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 0.03 ± 0.01 | 0.080 ± 0.003 | 601 ± 22 |
| U52 | 3 | 1.37 ± 0.11 | 54.7 ± 4.5 | 8.0 ± 0.8 | 4.8 ± 0.9 | 55.3 ± 4.9 | 5.7 ± 0.5 | 61.0 ± 2.4 | 45.3 ± 2.6 | 38.4 ± 2.4 | 541.7 ± 24.9 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 0.06 ± 0.01 | 0.046 ± 0.001 | 594 ± 38 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 46.0 ± 12.7 | 14.0 ± 4.9 | 9.8 ± 3.7 | 54.3 ± 15.2 | 6.0 ± 0.0 | 98.3 ± 12.7 | 61.3 ± 2.5 | 64.6 ± 4.1 | 605.3 ± 36.6 | 10.3 ± 3.3 | 854 ± 32 | 21.2 ± 0.8 | 0.00 ± 0.00 | 0.075 ± 0.009 | 745 ± 16 |

Reading: V11 is the balanced variant — 2.58 ± 0.38 contact face changes / 1k (+39 % over the 5.2 staged collector), 18.0 distinct contact transitions (V9c 18.3, staged 13.7), the most stable support faces (7.3), loss 0.048, reached cells 569 — but it gives up more than half of V10u's face-change rate (5.92) for that diversity, and its orientation coverage (53 stable cells) is below V9c's (67) and the staged collector's (63). Summary of the three confirmed 5.3 collectors against the 5.2 ones: efficiency V10u ≫ V9c > V11 > staged > graph > uniform > coverage-only; transition diversity V9c ≈ V11 > V10u ≈ staged ≈ coverage-only > graph > uniform; stable orientation coverage V9c > staged > coverage-only > V10u > graph > V11 > uniform; losses V10u < uniform < V11 < staged < V9c ≈ coverage-only < graph.

### I.2 World model trained on the V10u confirmation data (same chain, tags V10u_53 / V10u_53r1)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| V10u_53_best | 191 | 14.8 / 18.9 / 20.1 | 64.8 / 13.7 | 3.2 / 3.9 | 32.6 / 24.6 / 14.9 / 15.3 | 17.5 / 33.7 | 0.93 / 0.80 | 0.46 / 0.02 / 0.073 | 0.79 / 0.97 / 0.68 | 0.26 / 9.1 / 0.44 / 0.86 (43) | 9.0 | 0.48 | 8.78 | 8507300 | best.pt |
| V10u_53r1_best | 191 | 14.0 / 19.1 / 20.5 | 71.3 / 13.2 | 3.1 / 3.9 | 35.6 / 23.9 / 14.8 / 15.3 | 17.1 / 38.2 | 0.93 / 0.76 | 0.54 / 0.02 / 0.061 | 0.79 / 0.96 / 0.69 | 0.38 / 6.6 / 0.49 / 0.91 (43) | 8.8 | 0.51 | 8.61 | 8507300 | best.pt |
| V9c_53_best | 191 | 14.3 / 20.5 / 22.8 | 62.9 / 17.1 | 3.0 / 4.3 | 30.5 / 28.8 / 19.2 / 18.7 | 21.1 / 31.7 | 0.91 / 0.79 | 0.42 / 0.06 / 0.100 | 0.75 / 0.97 / 0.71 | 0.19 / 14.1 / 0.33 / 0.93 (43) | 9.4 | 0.64 | 7.89 | 8507300 | best.pt |
| V9c_53r1_best | 191 | 14.1 / 20.4 / 22.3 | 65.2 / 16.2 | 3.0 / 4.3 | 31.0 / 26.8 / 21.1 / 18.1 | 20.5 / 31.7 | 0.90 / 0.76 | 0.38 / 0.05 / 0.114 | 0.73 / 0.97 / 0.69 | 0.30 / 11.0 / 0.44 / 0.91 (43) | 8.5 | 0.66 | 8.60 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: the V10u data gives the best fresh ranking model: with the repair recipe, same-start top-1 regret 6.6° and ρ 0.38 (historical ensemble 6.5° / 0.50; 5.2 staged data 7.5° / 0.26 after repair), top-1 recall 0.49, but its face-change-subset rotation error (64.8° / 71.3°) and all-chunk error (20.1°) are not better than the staged-data model's (62.2° / 19.4°). No fresh model beats the historical ensemble on the registered proceed rule; closed-loop panels run with the 6,000-step models as in 5.2.

### K.2 Development panel (24 roots, --rank-all) with the V9c model (2026-11-25 01:12)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 24 | 5 / 24 (21 %) | 5 / 24 | 10 / 24 (42 %) | 9 | 7 | 5 / 5 of 12 | 0 / 5 of 12 | 61.1 | 7.2 | 7.1 (3.6) | 328 | None 94, fixture 31, table 46 | 0.02 |
| WM-G3R52 | 24 | 4 / 24 (17 %) | 5 / 24 | 10 / 24 (42 %) | 10 | 7 | 3 / 3 of 12 | 1 / 7 of 12 | 49.9 | 8.8 | 6.6 (4.8) | 284 | None 79, fixture 21, table 58 | 0.02 |
| WM-Ours52 | 24 | 6 / 24 (25 %) | 7 / 24 | 12 / 24 (50 %) | 12 | 4 | 5 / 7 of 12 | 1 / 5 of 12 | 45.7 | 11.1 | 7.9 (5.8) | 278 | None 120, fixture 25, table 45 | 0.02 |
| WM-U52 | 24 | 3 / 24 (12 %) | 6 / 24 | 9 / 24 (38 %) | 9 | 6 | 3 / 3 of 12 | 0 / 6 of 12 | 55.0 | 9.1 | 7.3 (8.0) | 273 | None 122, fixture 23, table 31 | 0.02 |
| WM-V9c | 24 | 3 / 24 (12 %) | 4 / 24 | 8 / 24 (33 %) | 7 | 4 | 3 / 3 of 12 | 0 / 5 of 12 | 68.7 | 11.4 | 8.0 (7.3) | 383 | None 111, fixture 23, table 59 | 0.02 |
| random | 24 | 2 / 24 (8 %) | 2 / 24 | 3 / 24 (12 %) | 3 | 8 | 2 / 2 of 12 | 0 / 1 of 12 | 88.4 | 27.0 | 7.4 (6.0) | 270 | None 114, fixture 13, table 51 | – |
| sim | 24 | 15 / 24 (62 %) | 23 / 24 | 23 / 24 (96 %) | 23 | 1 | 11 / 11 of 12 | 4 / 12 of 12 | 4.2 | 5.5 | 7.1 (5.3) | 297 | None 109, fixture 16, table 45 | – |

WM-Ours52: online regret of its own selector 26.41 (median 1.02, n = 159 decision states).
WM-V9c: online regret of its own selector 28.54 (median 4.13, n = 180 decision states).
Reading: on the 24 development roots the V9c model is the worst learned selector (8 / 24 face changes) while on the 96 confirmation roots it is second best (51 / 96): 24-root panels do not rank learned selectors (every pairwise interval spans zero); only the 96-root panel is used for conclusions.

### I.3 World model trained on the V11 confirmation data (2026-11-25 01:22; all 5.3 and reference rows)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| V10u_53_best | 191 | 14.8 / 18.9 / 20.1 | 64.8 / 13.7 | 3.2 / 3.9 | 32.6 / 24.6 / 14.9 / 15.3 | 17.5 / 33.7 | 0.93 / 0.80 | 0.46 / 0.02 / 0.073 | 0.79 / 0.97 / 0.68 | 0.26 / 9.1 / 0.44 / 0.86 (43) | 9.0 | 0.48 | 8.78 | 8507300 | best.pt |
| V11_53_best | 191 | 13.2 / 17.8 / 19.1 | 61.6 / 13.0 | 3.1 / 3.9 | 28.1 / 23.5 / 16.1 / 15.1 | 17.0 / 30.0 | 0.91 / 0.77 | 0.29 / 0.02 / 0.101 | 0.76 / 0.96 / 0.68 | 0.21 / 12.3 / 0.40 / 0.84 (43) | 7.2 | 0.49 | 9.81 | 8507300 | best.pt |
| V11_53r1_best | 191 | 13.3 / 17.5 / 18.8 | 61.4 / 12.7 | 3.1 / 4.0 | 27.2 / 22.9 / 15.9 / 15.0 | 16.9 / 28.6 | 0.92 / 0.80 | 0.25 / 0.02 / 0.100 | 0.73 / 0.96 / 0.67 | 0.23 / 8.6 / 0.47 / 0.84 (43) | 6.9 | 0.42 | 8.71 | 8507300 | best.pt |
| V9c_53_best | 191 | 14.3 / 20.5 / 22.8 | 62.9 / 17.1 | 3.0 / 4.3 | 30.5 / 28.8 / 19.2 / 18.7 | 21.1 / 31.7 | 0.91 / 0.79 | 0.42 / 0.06 / 0.100 | 0.75 / 0.97 / 0.71 | 0.19 / 14.1 / 0.33 / 0.93 (43) | 9.4 | 0.64 | 7.89 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: the V11 data gives the best fresh model on the all-chunk rotation error (19.1° / 18.8°) and the face-change subset (61.6° / 61.4°; staged 62.2°, V10u 64.8°, V9c 62.9°), the V10u data the best fresh ranking (regret 6.6° with the repair recipe); none beats the historical ensemble (14.9° / 55.9° / 6.5°).

## M. End-face audit — which face changes are being produced (2026-11-25 01:23; scripts/v53/lying53.py; results/phase_5_3/analysis/confirm/lying.md, end_face_share.json)
The play videos show the yield bandit pivoting a box that is STANDING ON ITS END (support +c0 / −c0, the 8.6 × 5.4 cm footprint): from that pose a 45-tick push knocks it onto one of four sides with 91–93 % success — the 'cheap arm' of §C. Splitting every confirmed collector's contact face changes by end-face involvement (3 seeds × 40k):

| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V11 | 3 | 2.58 ± 0.38 | 1.54 ± 0.28 | 0.43 ± 0.15 | 0.61 ± 0.12 | 24.3 ± 5.0 | 18.0 ± 2.2 | 7.0 ± 0.8 |
| Ours52 | 3 | 1.85 ± 0.18 | 0.83 ± 0.13 | 0.45 ± 0.12 | 0.58 ± 0.15 | 23.0 ± 6.2 | 13.7 ± 1.7 | 5.0 ± 1.4 |
| U52 | 3 | 1.37 ± 0.11 | 0.33 ± 0.20 | 0.57 ± 0.17 | 0.47 ± 0.19 | 18.7 ± 7.4 | 8.0 ± 0.8 | 3.7 ± 0.5 |
| V9c | 3 | 3.24 ± 0.07 | 2.61 ± 0.19 | 0.25 ± 0.09 | 0.40 ± 0.13 | 16.0 ± 5.1 | 18.3 ± 0.5 | 5.7 ± 1.7 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 0.56 ± 0.31 | 0.22 ± 0.07 | 0.38 ± 0.12 | 15.0 ± 5.0 | 14.0 ± 4.9 | 6.0 ± 2.2 |
| G3R52 | 3 | 1.44 ± 0.35 | 0.65 ± 0.27 | 0.42 ± 0.05 | 0.38 ± 0.15 | 15.0 ± 6.2 | 11.7 ± 1.9 | 5.3 ± 1.2 |
| V10u | 3 | 5.92 ± 0.48 | 5.29 ± 0.36 | 0.38 ± 0.13 | 0.26 ± 0.05 | 10.3 ± 1.9 | 14.3 ± 2.4 | 4.3 ± 0.5 |

Reading: **the efficiency gains of V10u and V9c are knock-overs of the standing box** — 89 % and 80 % of their contact face changes start from an end face (V11 60 %, 5.2 staged 45 %, uniform 24 %). On lying-to-lying face changes — the box moving between its broad side and its long narrow sides, i.e. the transitions the reorientation tasks of Phase 5.2 need — no 5.3 collector beats the 5.2 staged collector: V11 0.61 ± 0.12 / 1k, staged 0.58 ± 0.15, uniform 0.47 ± 0.19, V9c 0.40, V10u 0.26 (the bandit's budget is drawn away from them). Distinct lying-to-lying transitions: V11 7.0, coverage-only 6.0, V9c 5.7, graph 5.3, staged 5.0, V10u 4.3, uniform 3.7. Standing the box up (to an end face: 0.22–0.57 / 1k) is produced mostly by the edge flip from the broad side and is similar across collectors. Consequence: the bandit as scored (face changes per tick) is gamed by the physically easy knock-over; the objective for the next round is lying-to-lying coverage. Round 7 (V12 / V12c) restricts the bandit's source faces to the lying faces.

## N. Development round 7 — bandit restricted to lying source faces (2026-11-25 01:30; 10k ticks, seeds 0 and 1)
| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V10 | 2 | 3.45 ± 1.55 | 1.85 ± 1.55 | 0.30 ± 0.20 | 1.30 ± 0.20 | 13.0 ± 2.0 | 8.0 ± 1.0 | 3.5 ± 0.5 |
| V12c | 2 | 1.50 ± 0.40 | 0.10 ± 0.10 | 0.20 ± 0.20 | 1.20 ± 0.10 | 12.0 ± 1.0 | 6.0 ± 3.0 | 4.5 ± 1.5 |
| V11c | 2 | 2.05 ± 0.55 | 0.80 ± 0.00 | 0.25 ± 0.15 | 1.00 ± 0.40 | 10.0 ± 4.0 | 8.0 ± 2.0 | 3.5 ± 1.5 |
| Ours52 | 2 | 2.15 ± 0.45 | 0.70 ± 0.10 | 0.55 ± 0.15 | 0.90 ± 0.20 | 9.0 ± 2.0 | 11.0 ± 2.0 | 5.0 ± 1.0 |
| U52 | 1 | 1.60 ± 0.00 | 0.00 ± 0.00 | 0.70 ± 0.00 | 0.90 ± 0.00 | 9.0 ± 0.0 | 2.0 ± 0.0 | 1.0 ± 0.0 |
| V11 | 2 | 2.95 ± 0.45 | 1.55 ± 0.35 | 0.60 ± 0.00 | 0.80 ± 0.10 | 8.0 ± 1.0 | 9.0 ± 2.0 | 3.5 ± 1.5 |
| V12 | 2 | 1.40 ± 0.40 | 0.00 ± 0.00 | 0.60 ± 0.10 | 0.80 ± 0.30 | 8.0 ± 3.0 | 4.0 ± 0.0 | 2.5 ± 0.5 |
| V8c | 2 | 1.40 ± 0.30 | 0.55 ± 0.25 | 0.20 ± 0.10 | 0.65 ± 0.15 | 6.5 ± 1.5 | 8.5 ± 1.5 | 4.5 ± 1.5 |
| V4 | 2 | 1.25 ± 0.25 | 0.30 ± 0.30 | 0.35 ± 0.05 | 0.60 ± 0.10 | 6.0 ± 1.0 | 5.5 ± 1.5 | 2.5 ± 0.5 |
| V3 | 2 | 1.20 ± 0.60 | 0.45 ± 0.45 | 0.20 ± 0.20 | 0.55 ± 0.05 | 5.5 ± 0.5 | 6.0 ± 2.0 | 3.5 ± 0.5 |
| V5 | 2 | 1.45 ± 0.45 | 0.25 ± 0.15 | 0.65 ± 0.35 | 0.55 ± 0.05 | 5.5 ± 0.5 | 6.5 ± 1.5 | 3.0 ± 0.0 |
| V5r33 | 2 | 1.60 ± 0.50 | 0.40 ± 0.00 | 0.70 ± 0.50 | 0.50 ± 0.00 | 5.0 ± 0.0 | 7.5 ± 1.5 | 3.0 ± 0.0 |
| V2 | 2 | 1.60 ± 0.10 | 0.60 ± 0.20 | 0.55 ± 0.35 | 0.45 ± 0.05 | 4.5 ± 0.5 | 8.5 ± 1.5 | 3.0 ± 0.0 |
| V1 | 2 | 1.15 ± 0.45 | 0.20 ± 0.10 | 0.50 ± 0.10 | 0.45 ± 0.25 | 4.5 ± 2.5 | 3.5 ± 0.5 | 1.5 ± 0.5 |
| V9 | 2 | 2.05 ± 0.65 | 1.30 ± 0.70 | 0.30 ± 0.20 | 0.45 ± 0.25 | 4.5 ± 2.5 | 7.5 ± 0.5 | 2.5 ± 0.5 |
| V9h | 2 | 1.85 ± 0.35 | 1.10 ± 0.60 | 0.30 ± 0.00 | 0.45 ± 0.25 | 4.5 ± 2.5 | 6.5 ± 0.5 | 2.5 ± 1.5 |
| V3r33 | 2 | 1.60 ± 0.30 | 0.80 ± 0.10 | 0.40 ± 0.30 | 0.40 ± 0.10 | 4.0 ± 1.0 | 8.5 ± 2.5 | 2.5 ± 0.5 |
| V6 | 2 | 1.75 ± 0.25 | 0.90 ± 0.20 | 0.45 ± 0.05 | 0.40 ± 0.00 | 4.0 ± 0.0 | 8.0 ± 1.0 | 2.0 ± 0.0 |
| Cov51R52 | 1 | 2.80 ± 0.00 | 1.90 ± 0.00 | 0.50 ± 0.00 | 0.40 ± 0.00 | 4.0 ± 0.0 | 10.0 ± 0.0 | 2.0 ± 0.0 |
| G3R52 | 1 | 1.50 ± 0.00 | 0.50 ± 0.00 | 0.60 ± 0.00 | 0.40 ± 0.00 | 4.0 ± 0.0 | 5.0 ± 0.0 | 1.0 ± 0.0 |
| V8h | 2 | 1.25 ± 0.35 | 0.60 ± 0.10 | 0.30 ± 0.20 | 0.35 ± 0.05 | 3.5 ± 0.5 | 8.5 ± 1.5 | 2.0 ± 1.0 |
| V9c | 2 | 2.80 ± 0.10 | 2.05 ± 0.35 | 0.40 ± 0.00 | 0.35 ± 0.25 | 3.5 ± 2.5 | 11.0 ± 0.0 | 2.0 ± 1.0 |
| V2r33 | 2 | 1.30 ± 0.60 | 0.55 ± 0.35 | 0.45 ± 0.25 | 0.30 ± 0.00 | 3.0 ± 0.0 | 6.5 ± 0.5 | 2.0 ± 0.0 |
| V8 | 2 | 1.30 ± 0.40 | 0.60 ± 0.40 | 0.45 ± 0.15 | 0.25 ± 0.15 | 2.5 ± 1.5 | 8.0 ± 1.0 | 2.5 ± 1.5 |
| V10u | 2 | 4.00 ± 1.60 | 3.45 ± 1.55 | 0.35 ± 0.15 | 0.20 ± 0.10 | 2.0 ± 1.0 | 6.0 ± 0.0 | 1.0 ± 0.0 |
| V7 | 2 | 1.80 ± 0.50 | 0.50 ± 0.20 | 1.25 ± 0.45 | 0.10 ± 0.10 | 1.0 ± 1.0 | 4.5 ± 0.5 | 0.5 ± 0.5 |

Reading: with the end faces removed from the bandit's source set, V12c (cells for the exploration half) produces **1.20 ± 0.10 lying-to-lying contact face changes / 1k** (12, 11 per run) vs 0.90 ± 0.20 for the 5.2 staged collector, 0.90 uniform (one run), 0.80 V11 and 0.20 V10u; V12 (uniform exploration) 0.80. Total contact face changes fall to 1.5 / 1k because the knock-over arm is gone. The development evidence is two seeds; V12c goes to confirmation (3 × 40k) with its world model and MPC panels queued behind it.

### K.3 96-root confirmation panel with every 5.3 world model (2026-11-25 01:36; results/phase_5_2/mpc/confirm96; identical roots, goals, pools, limits, success rules; 5.2 rows unchanged)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| WM-V10u | 96 | 19 / 96 (20 %) | 30 / 96 | 56 / 96 (58 %) | 52 | 26 | 19 / 27 of 48 | 0 / 29 of 48 | 41.5 | 10.3 | 7.2 (4.1) | 316 | None 306, fixture 103, table 281 | 0.02 |
| WM-V11 | 96 | 11 / 96 (11 %) | 17 / 96 | 35 / 96 (36 %) | 35 | 12 | 10 / 16 of 48 | 1 / 19 of 48 | 64.7 | 9.0 | 7.8 (5.8) | 335 | None 429, fixture 112, table 212 | 0.02 |
| WM-V9c | 96 | 19 / 96 (20 %) | 29 / 96 | 51 / 96 (53 %) | 51 | 17 | 19 / 23 of 48 | 0 / 28 of 48 | 45.5 | 10.2 | 7.5 (5.6) | 340 | None 432, edge 1, fixture 86, table 200 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Paired contrasts (exact sign test; bootstrap 95 % CI):
- success WM-V10u − sim over 96 common roots: -35.4 pp [95 % bootstrap -45.8, -25.0] (2 wins / 36 losses / 58 ties; exact sign test p = 0.000).
- face_change WM-V10u − sim over 96 common roots: -30.2 pp [95 % bootstrap -41.7, -19.8] (4 wins / 33 losses / 59 ties; exact sign test p = 0.000).
- success WM-V10u − WM-U52 over 96 common roots: +13.5 pp [95 % bootstrap +4.2, +22.9] (17 wins / 4 losses / 75 ties; exact sign test p = 0.007).
- face_change WM-V10u − WM-U52 over 96 common roots: +25.0 pp [95 % bootstrap +11.5, +37.5] (36 wins / 12 losses / 48 ties; exact sign test p = 0.001).
- success WM-V11 − WM-U52 over 96 common roots: +5.2 pp [95 % bootstrap -2.1, +12.5] (9 wins / 4 losses / 83 ties; exact sign test p = 0.267).
- face_change WM-V11 − WM-U52 over 96 common roots: +3.1 pp [95 % bootstrap -9.4, +16.7] (22 wins / 19 losses / 55 ties; exact sign test p = 0.755).
- success WM-V9c − WM-U52 over 96 common roots: +13.5 pp [95 % bootstrap +5.2, +22.9] (17 wins / 4 losses / 75 ties; exact sign test p = 0.007).
- face_change WM-V9c − WM-U52 over 96 common roots: +19.8 pp [95 % bootstrap +6.2, +33.3] (33 wins / 14 losses / 49 ties; exact sign test p = 0.008).
- success WM-V10u − random over 96 common roots: +14.6 pp [95 % bootstrap +7.3, +22.9] (15 wins / 1 losses / 80 ties; exact sign test p = 0.001).
- face_change WM-V10u − random over 96 common roots: +40.6 pp [95 % bootstrap +28.1, +52.1] (45 wins / 6 losses / 45 ties; exact sign test p = 0.000).
- success WM-V11 − random over 96 common roots: +6.2 pp [95 % bootstrap -1.0, +13.5] (10 wins / 4 losses / 82 ties; exact sign test p = 0.180).
- face_change WM-V11 − random over 96 common roots: +18.8 pp [95 % bootstrap +5.2, +32.3] (31 wins / 13 losses / 52 ties; exact sign test p = 0.010).

Reading: the model trained on the V10u data (89 % knock-over face changes) reaches a stable face change on **56 / 96** roots — the most of any learned selector (graph-continuation data 53, V9c 51, coverage-only 41, staged 41, V11 35, uniform 32; simulator 85) — and the goal on 19 / 96 (graph 21, V9c 19, coverage-only 17, staged 13, V11 11, uniform 6), with the most losses of the learned selectors (26; staged 24). Against uniform data: +25 pp face changes (p = 0.001), +13.5 pp successes (p = 0.007). The V11 data (balanced coverage) gives the weakest 5.3 model in closed loop (35 / 96, 11 / 96; not distinguishable from uniform data), although it was the best fresh model offline on the face-change subset — the offline rotation metrics again fail to predict closed-loop ranking. Full-pose goals remain at 0–3 / 48 for every learned model. Development panels (24 roots) for the 5.3 models are in §K.2 / K.4 and do not rank the learned selectors.

### K.4 Development panel (24 roots, every candidate simulated) with every 5.3 model (2026-11-25 02:21, final)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 24 | 5 / 24 (21 %) | 5 / 24 | 10 / 24 (42 %) | 9 | 7 | 5 / 5 of 12 | 0 / 5 of 12 | 61.1 | 7.2 | 7.1 (3.6) | 328 | None 94, fixture 31, table 46 | 0.02 |
| WM-G3R52 | 24 | 4 / 24 (17 %) | 5 / 24 | 10 / 24 (42 %) | 10 | 7 | 3 / 3 of 12 | 1 / 7 of 12 | 49.9 | 8.8 | 6.6 (4.8) | 284 | None 79, fixture 21, table 58 | 0.02 |
| WM-Ours52 | 24 | 6 / 24 (25 %) | 7 / 24 | 12 / 24 (50 %) | 12 | 4 | 5 / 7 of 12 | 1 / 5 of 12 | 45.7 | 11.1 | 7.9 (5.8) | 278 | None 120, fixture 25, table 45 | 0.02 |
| WM-U52 | 24 | 3 / 24 (12 %) | 6 / 24 | 9 / 24 (38 %) | 9 | 6 | 3 / 3 of 12 | 0 / 6 of 12 | 55.0 | 9.1 | 7.3 (8.0) | 273 | None 122, fixture 23, table 31 | 0.02 |
| WM-V10u | 24 | 5 / 24 (21 %) | 5 / 24 | 12 / 24 (50 %) | 11 | 5 | 5 / 7 of 12 | 0 / 5 of 12 | 58.1 | 9.4 | 7.2 (4.4) | 327 | None 73, fixture 20, table 80 | 0.02 |
| WM-V11 | 24 | 3 / 24 (12 %) | 4 / 24 | 9 / 24 (38 %) | 9 | 6 | 2 / 5 of 12 | 1 / 4 of 12 | 56.6 | 7.2 | 7.3 (7.3) | 324 | None 87, fixture 34, table 54 | 0.02 |
| WM-V12c | 24 | 5 / 24 (21 %) | 7 / 24 | 14 / 24 (58 %) | 14 | 3 | 5 / 6 of 12 | 0 / 8 of 12 | 48.2 | 10.1 | 8.0 (5.6) | 334 | None 142, fixture 23, table 28 | 0.01 |
| WM-V9c | 24 | 3 / 24 (12 %) | 4 / 24 | 8 / 24 (33 %) | 7 | 4 | 3 / 3 of 12 | 0 / 5 of 12 | 68.7 | 11.4 | 8.0 (7.3) | 383 | None 111, fixture 23, table 59 | 0.02 |
| random | 24 | 2 / 24 (8 %) | 2 / 24 | 3 / 24 (12 %) | 3 | 8 | 2 / 2 of 12 | 0 / 1 of 12 | 88.4 | 27.0 | 7.4 (6.0) | 270 | None 114, fixture 13, table 51 | – |
| sim | 24 | 15 / 24 (62 %) | 23 / 24 | 23 / 24 (96 %) | 23 | 1 | 11 / 11 of 12 | 4 / 12 of 12 | 4.2 | 5.5 | 7.1 (5.3) | 297 | None 109, fixture 16, table 45 | – |

Reading: as in §K.2, the 24-root panel does not rank the learned selectors (every pairwise difference is inside its paired interval); it is kept for the online-regret diagnostics.

## O. Confirmation of V12c — three seeds × 40,000 ticks, with the end-face split (2026-11-25 01:57; results/phase_5_3/runs/confirm/V12c_s*; registry round 7)
V12c = yield-prior bandit whose SOURCE faces are restricted to the lying faces (±c1, ±c2), executing the chosen pivot family directly, with pair-level novelty (power 2, floor 0.05) and a Go-Explore cell archive for the exploration half; route share 0.5; no constructed sources.

All collectors at 40k (registered and contact-conditioned metrics):

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V10u | 3 | 5.92 ± 0.48 | 237.0 ± 19.0 | 14.3 ± 2.4 | 9.3 ± 1.0 | 238.7 ± 19.8 | 6.3 ± 0.9 | 72.0 ± 3.7 | 56.7 ± 2.6 | 45.9 ± 3.9 | 582.7 ± 13.5 | 0.0 ± 0.0 | 662 ± 9 | 16.5 ± 0.3 | 0.03 ± 0.01 | 0.040 ± 0.006 | 598 ± 6 |
| V9c | 3 | 3.24 ± 0.07 | 129.7 ± 2.6 | 18.3 ± 0.5 | 11.2 ± 0.5 | 130.0 ± 2.8 | 7.0 ± 0.8 | 96.7 ± 10.3 | 67.3 ± 3.3 | 58.6 ± 6.0 | 529.3 ± 9.6 | 0.0 ± 0.0 | 596 ± 12 | 14.8 ± 0.3 | 0.04 ± 0.01 | 0.073 ± 0.012 | 534 ± 11 |
| V11 | 3 | 2.58 ± 0.38 | 103.3 ± 15.1 | 18.0 ± 2.2 | 10.4 ± 1.2 | 103.3 ± 15.1 | 7.3 ± 0.5 | 72.0 ± 3.3 | 53.0 ± 2.2 | 45.6 ± 2.6 | 569.0 ± 15.1 | 0.0 ± 0.0 | 652 ± 35 | 16.2 ± 1.0 | 0.03 ± 0.01 | 0.048 ± 0.003 | 588 ± 23 |
| Ours52 | 3 | 1.85 ± 0.18 | 74.0 ± 7.3 | 13.7 ± 1.7 | 8.3 ± 0.8 | 85.3 ± 10.2 | 6.0 ± 0.0 | 87.0 ± 2.4 | 63.0 ± 2.2 | 51.1 ± 2.7 | 452.7 ± 20.2 | 17.3 ± 0.9 | 711 ± 8 | 17.7 ± 0.2 | 0.01 ± 0.00 | 0.057 ± 0.005 | 630 ± 5 |
| V12c | 3 | 1.49 ± 0.30 | 59.7 ± 11.9 | 19.3 ± 5.8 | 10.6 ± 1.8 | 59.7 ± 11.9 | 7.0 ± 1.6 | 80.0 ± 7.1 | 60.7 ± 0.9 | 49.8 ± 5.1 | 576.7 ± 63.9 | 0.0 ± 0.0 | 648 ± 56 | 16.0 ± 1.5 | 0.03 ± 0.01 | 0.059 ± 0.024 | 591 ± 61 |
| G3R52 | 3 | 1.44 ± 0.35 | 57.7 ± 14.0 | 11.7 ± 1.9 | 7.7 ± 1.0 | 58.0 ± 14.4 | 6.3 ± 0.9 | 82.0 ± 5.0 | 54.0 ± 5.0 | 51.4 ± 4.9 | 588.3 ± 26.0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 0.03 ± 0.01 | 0.080 ± 0.003 | 601 ± 22 |
| U52 | 3 | 1.37 ± 0.11 | 54.7 ± 4.5 | 8.0 ± 0.8 | 4.8 ± 0.9 | 55.3 ± 4.9 | 5.7 ± 0.5 | 61.0 ± 2.4 | 45.3 ± 2.6 | 38.4 ± 2.4 | 541.7 ± 24.9 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 0.06 ± 0.01 | 0.046 ± 0.001 | 594 ± 38 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 46.0 ± 12.7 | 14.0 ± 4.9 | 9.8 ± 3.7 | 54.3 ± 15.2 | 6.0 ± 0.0 | 98.3 ± 12.7 | 61.3 ± 2.5 | 64.6 ± 4.1 | 605.3 ± 36.6 | 10.3 ± 3.3 | 854 ± 32 | 21.2 ± 0.8 | 0.00 ± 0.00 | 0.075 ± 0.009 | 745 ± 16 |

End-face split (lying→lying = neither the source nor the destination is an end face):

| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V12c | 3 | 1.49 ± 0.30 | 0.34 ± 0.16 | 0.33 ± 0.06 | 0.82 ± 0.10 | 32.7 ± 4.2 | 19.3 ± 5.8 | 10.0 ± 1.6 |
| V11 | 3 | 2.58 ± 0.38 | 1.54 ± 0.28 | 0.43 ± 0.15 | 0.61 ± 0.12 | 24.3 ± 5.0 | 18.0 ± 2.2 | 7.0 ± 0.8 |
| Ours52 | 3 | 1.85 ± 0.18 | 0.83 ± 0.13 | 0.45 ± 0.12 | 0.58 ± 0.15 | 23.0 ± 6.2 | 13.7 ± 1.7 | 5.0 ± 1.4 |
| U52 | 3 | 1.37 ± 0.11 | 0.33 ± 0.20 | 0.57 ± 0.17 | 0.47 ± 0.19 | 18.7 ± 7.4 | 8.0 ± 0.8 | 3.7 ± 0.5 |
| V9c | 3 | 3.24 ± 0.07 | 2.61 ± 0.19 | 0.25 ± 0.09 | 0.40 ± 0.13 | 16.0 ± 5.1 | 18.3 ± 0.5 | 5.7 ± 1.7 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 0.56 ± 0.31 | 0.22 ± 0.07 | 0.38 ± 0.12 | 15.0 ± 5.0 | 14.0 ± 4.9 | 6.0 ± 2.2 |
| G3R52 | 3 | 1.44 ± 0.35 | 0.65 ± 0.27 | 0.42 ± 0.05 | 0.38 ± 0.15 | 15.0 ± 6.2 | 11.7 ± 1.9 | 5.3 ± 1.2 |
| V10u | 3 | 5.92 ± 0.48 | 5.29 ± 0.36 | 0.38 ± 0.13 | 0.26 ± 0.05 | 10.3 ± 1.9 | 14.3 ± 2.4 | 4.3 ± 0.5 |

Reading: V12c is the collector for the reorientation-relevant transitions: **0.82 ± 0.10 lying-to-lying contact face changes per 1,000 ticks** (32.7 per run) vs 0.58 ± 0.15 for the 5.2 staged collector (+41 %), 0.61 V11, 0.47 uniform (+74 %), 0.38–0.40 coverage-only / graph / V9c, 0.26 V10u, with **10.0 ± 1.6 distinct lying-to-lying transitions** per run (staged 5.0, V11 7.0, coverage-only 6.0, uniform 3.7), 19.3 distinct contact transitions overall (the most), 60.7 stable orientation cells (staged 63.0, coverage-only 61.3), loss 0.059 (staged 0.057). Its total contact face-change rate (1.49 / 1k) is below the staged collector's (1.85) because it no longer harvests knock-overs of the standing box (0.34 / 1k from end faces vs 0.83 staged, 5.29 V10u). Against the 5.2 bars vs uniform / graph continuation on the registered count it would fail the +50 % face-change bar (+9 % / +3 %); on the lying-to-lying count it is +74 % / +116 %. Seed spread of the lying-to-lying rate: 0.10 / 1k (0.15 for the staged collector).

### I.4 World model trained on the V12c confirmation data (2026-11-25 02:01)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_r1_best | 191 | 13.4 / 17.5 / 18.9 | 58.9 / 13.2 | 2.8 / 3.7 | 26.4 / 21.8 / 12.9 / 16.3 | 17.2 / 27.7 | 0.93 / 0.73 | 0.38 / 0.02 / 0.086 | 0.78 / 0.97 / 0.75 | 0.26 / 7.5 / 0.40 / 0.93 (43) | 6.6 | 0.50 | 8.96 | 8507300 | best.pt |
| V10u_53r1_best | 191 | 14.0 / 19.1 / 20.5 | 71.3 / 13.2 | 3.1 / 3.9 | 35.6 / 23.9 / 14.8 / 15.3 | 17.1 / 38.2 | 0.93 / 0.76 | 0.54 / 0.02 / 0.061 | 0.79 / 0.96 / 0.69 | 0.38 / 6.6 / 0.49 / 0.91 (43) | 8.8 | 0.51 | 8.61 | 8507300 | best.pt |
| V12c_53_best | 191 | 13.6 / 19.0 / 20.4 | 66.3 / 13.8 | 3.0 / 4.1 | 30.0 / 25.9 / 16.2 / 16.0 | 18.3 / 31.6 | 0.91 / 0.78 | 0.25 / 0.02 / 0.099 | 0.71 / 0.96 / 0.69 | 0.38 / 6.4 / 0.51 / 0.95 (43) | 8.0 | 0.54 | 9.17 | 8507300 | best.pt |
| V12c_53r1_best | 191 | 13.3 / 18.5 / 20.3 | 66.4 / 13.7 | 3.1 / 4.2 | 29.0 / 25.3 / 20.1 / 15.7 | 18.5 / 29.6 | 0.91 / 0.76 | 0.21 / 0.01 / 0.096 | 0.71 / 0.96 / 0.67 | 0.36 / 6.3 / 0.51 / 0.93 (43) | 7.4 | 0.51 | 8.74 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: the V12c data gives the best same-start ranking of every fresh model — top-1 regret 6.4° (6,000-step recipe) / 6.3° (repair recipe), i.e. marginally below the historical ensemble's 6.5° (ρ 0.36–0.38 vs 0.50, top-1 0.51 vs 0.58) — while its rotation errors (20.4° all, 66.3° face-change subset) are no better than the other fresh models. Under the registered proceed rule (beat no-motion and the historical ensemble on the face-change subset OR on same-start ranking, scored by top-1 regret) the V12c models pass on the ranking criterion by 0.1–0.2°, which is inside the seed-to-seed noise of this metric (the same architecture on the 5.2 staged data moved from 10.1° to 7.5° with the repair recipe); it is reported as marginal, not as a clear pass. The closed-loop panel with V12c_53 is running.

### K.5 96-root confirmation panel with the V12c world model — final table of every controller (2026-11-25 02:16)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| WM-V10u | 96 | 19 / 96 (20 %) | 30 / 96 | 56 / 96 (58 %) | 52 | 26 | 19 / 27 of 48 | 0 / 29 of 48 | 41.5 | 10.3 | 7.2 (4.1) | 316 | None 306, fixture 103, table 281 | 0.02 |
| WM-V11 | 96 | 11 / 96 (11 %) | 17 / 96 | 35 / 96 (36 %) | 35 | 12 | 10 / 16 of 48 | 1 / 19 of 48 | 64.7 | 9.0 | 7.8 (5.8) | 335 | None 429, fixture 112, table 212 | 0.02 |
| WM-V12c | 96 | 22 / 96 (23 %) | 38 / 96 | 62 / 96 (65 %) | 61 | 15 | 20 / 29 of 48 | 2 / 33 of 48 | 39.0 | 9.6 | 7.4 (5.0) | 321 | None 486, fixture 106, table 122 | 0.01 |
| WM-V9c | 96 | 19 / 96 (20 %) | 29 / 96 | 51 / 96 (53 %) | 51 | 17 | 19 / 23 of 48 | 0 / 28 of 48 | 45.5 | 10.2 | 7.5 (5.6) | 340 | None 432, edge 1, fixture 86, table 200 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Paired contrasts for WM-V12c (exact sign test; bootstrap 95 % CI):
- success WM-V12c − sim over 96 common roots: -32.3 pp [95 % bootstrap -43.8, -20.8] (4 wins / 35 losses / 57 ties; exact sign test p = 0.000).
- face_change WM-V12c − sim over 96 common roots: -24.0 pp [95 % bootstrap -35.4, -12.5] (6 wins / 29 losses / 61 ties; exact sign test p = 0.000).
- success WM-V12c − WM-U52 over 96 common roots: +16.7 pp [95 % bootstrap +7.3, +26.0] (19 wins / 3 losses / 74 ties; exact sign test p = 0.001).
- face_change WM-V12c − WM-U52 over 96 common roots: +31.2 pp [95 % bootstrap +18.8, +43.8] (38 wins / 8 losses / 50 ties; exact sign test p = 0.000).
- success WM-V12c − random over 96 common roots: +17.7 pp [95 % bootstrap +8.3, +27.1] (21 wins / 4 losses / 71 ties; exact sign test p = 0.001).
- face_change WM-V12c − random over 96 common roots: +46.9 pp [95 % bootstrap +35.4, +58.3] (50 wins / 5 losses / 41 ties; exact sign test p = 0.000).
- success WM-V12c − WM-Ours52 over 96 roots: +9.4 pp [95 % bootstrap +0.0, +18.8] (16 wins / 7 losses / 73 ties; exact sign test p = 0.093)
- face_change WM-V12c − WM-Ours52 over 96 roots: +21.9 pp [95 % bootstrap +9.4, +35.4] (33 wins / 12 losses / 51 ties; exact sign test p = 0.002)
- success WM-V12c − WM-G3R52 over 96 roots: +1.0 pp [95 % bootstrap -9.4, +11.5] (14 wins / 13 losses / 69 ties; exact sign test p = 1.000)
- face_change WM-V12c − WM-G3R52 over 96 roots: +9.4 pp [95 % bootstrap -3.1, +22.9] (26 wins / 17 losses / 53 ties; exact sign test p = 0.222)
- success WM-V12c − WM-V10u over 96 roots: +3.1 pp [95 % bootstrap -8.3, +13.5] (15 wins / 12 losses / 69 ties; exact sign test p = 0.701)
- face_change WM-V12c − WM-V10u over 96 roots: +6.2 pp [95 % bootstrap -8.3, +19.8] (27 wins / 21 losses / 48 ties; exact sign test p = 0.471)
- success WM-V12c − WM-V9c over 96 roots: +3.1 pp [95 % bootstrap -7.3, +12.5] (13 wins / 10 losses / 73 ties; exact sign test p = 0.678)
- face_change WM-V12c − WM-V9c over 96 roots: +11.5 pp [95 % bootstrap -1.0, +24.0] (25 wins / 14 losses / 57 ties; exact sign test p = 0.108)

Reading: the world model trained on the V12c data (lying-source bandit + cell archive) has the **highest counts of every learned selector on the untouched 96-root panel** (its lead over the graph-continuation, V10u and V9c data models is inside the paired intervals; the lead over the staged and uniform data models is not): 62 / 96 stable face changes (graph-continuation data 53, V10u 56, V9c 51, staged 41, uniform 32), 22 / 96 goal successes (graph 21, V10u 19, V9c 19, coverage-only 17, staged 13, V11 11, uniform 6), 38 / 96 rotation-only successes (next best 30), the lowest final rotation error (39°), and 15 losses (staged 24, V10u 26). Against the 5.2 staged-data model: +21.9 pp face changes and +9.4 pp successes (paired, above); against uniform data +31 pp / +17 pp (p ≤ 0.001); against random +47 pp / +18 pp. The privileged simulator ranking of the same candidates remains far ahead (85 / 53). Full-pose goals: 2 / 48 (every learned model ≤ 3 / 48).

## P. Parameter diagnostic of pivots from lying faces (2026-11-25 02:33; 7,428 attempts pooled over every 5.3 run and the 5.2 confirmation runs; success = lying-to-lying contact face change)
| family | attempts | success | what predicts success (bins with ≥ 8 attempts) |
|---|---:|---:|---|
| table pivot | 3,096 | 116 (4 %) | peak tilt median 1° (the box slides): no dependence on arc (Phi 60–120°: 3–4 %), speed, preload or contact height; **step gap**: < 5 mm 7 %, 5–20 mm 6 %, 2–5 cm 5 %, 5–10 cm 2 %, > 10 cm 0 % — the pivot completes only when the step blocks the slide |
| step pivot | 1,944 | 179 (9 %) | **planned moment arm**: 8–12 cm 22 % (92 / 413), 16–20 cm 16 % (54 / 345), 12–16 cm 8 %, > 20 cm 1 % (8 / 836); face +c2 15 % vs ±c1 2–3 %; faster strokes slightly better (ms 0.7–1.0: 12 % vs 8 %) |
| edge flip | 2,388 | 216 (9 %) lying-to-lying (most flips land the box on an end face) | gap to the step 5–20 mm 17 % vs 7–10 % elsewhere; no Phi dependence |
Reading: the table pivot from a lying face is not a usable primitive on this box–tool pair (the box slides) unless the step blocks it; the step pivot's completion depends strongly on the planned moment arm (the library samples arms up to 30 cm, and 43 % of its samples fall in the 1 % bin above 20 cm). Round 8 (V13 / V13u = V12c with a moment-arm filter on pivot proposals and table pivots only against the step) tests whether proposal-level filtering raises the lying-to-lying rate.

## Q. Development round 8 — moment-arm-filtered pivots (2026-11-25 02:38; 10k ticks, seeds 0 and 1)
| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13 | 2 | 2.60 ± 0.00 | 0.20 ± 0.20 | 0.25 ± 0.05 | 2.15 ± 0.15 | 21.5 ± 1.5 | 7.5 ± 0.5 | 5.5 ± 0.5 |
| V10 | 2 | 3.45 ± 1.55 | 1.85 ± 1.55 | 0.30 ± 0.20 | 1.30 ± 0.20 | 13.0 ± 2.0 | 8.0 ± 1.0 | 3.5 ± 0.5 |
| V12c | 2 | 1.50 ± 0.40 | 0.10 ± 0.10 | 0.20 ± 0.20 | 1.20 ± 0.10 | 12.0 ± 1.0 | 6.0 ± 3.0 | 4.5 ± 1.5 |
| V11c | 2 | 2.05 ± 0.55 | 0.80 ± 0.00 | 0.25 ± 0.15 | 1.00 ± 0.40 | 10.0 ± 4.0 | 8.0 ± 2.0 | 3.5 ± 1.5 |
| Ours52 | 2 | 2.15 ± 0.45 | 0.70 ± 0.10 | 0.55 ± 0.15 | 0.90 ± 0.20 | 9.0 ± 2.0 | 11.0 ± 2.0 | 5.0 ± 1.0 |
| U52 | 1 | 1.60 ± 0.00 | 0.00 ± 0.00 | 0.70 ± 0.00 | 0.90 ± 0.00 | 9.0 ± 0.0 | 2.0 ± 0.0 | 1.0 ± 0.0 |
| V11 | 2 | 2.95 ± 0.45 | 1.55 ± 0.35 | 0.60 ± 0.00 | 0.80 ± 0.10 | 8.0 ± 1.0 | 9.0 ± 2.0 | 3.5 ± 1.5 |
| V12 | 2 | 1.40 ± 0.40 | 0.00 ± 0.00 | 0.60 ± 0.10 | 0.80 ± 0.30 | 8.0 ± 3.0 | 4.0 ± 0.0 | 2.5 ± 0.5 |
| V8c | 2 | 1.40 ± 0.30 | 0.55 ± 0.25 | 0.20 ± 0.10 | 0.65 ± 0.15 | 6.5 ± 1.5 | 8.5 ± 1.5 | 4.5 ± 1.5 |
| V4 | 2 | 1.25 ± 0.25 | 0.30 ± 0.30 | 0.35 ± 0.05 | 0.60 ± 0.10 | 6.0 ± 1.0 | 5.5 ± 1.5 | 2.5 ± 0.5 |
| V3 | 2 | 1.20 ± 0.60 | 0.45 ± 0.45 | 0.20 ± 0.20 | 0.55 ± 0.05 | 5.5 ± 0.5 | 6.0 ± 2.0 | 3.5 ± 0.5 |
| V5 | 2 | 1.45 ± 0.45 | 0.25 ± 0.15 | 0.65 ± 0.35 | 0.55 ± 0.05 | 5.5 ± 0.5 | 6.5 ± 1.5 | 3.0 ± 0.0 |
| V13u | 2 | 1.05 ± 0.05 | 0.05 ± 0.05 | 0.50 ± 0.10 | 0.50 ± 0.10 | 5.0 ± 1.0 | 4.0 ± 1.0 | 2.5 ± 1.5 |
| V5r33 | 2 | 1.60 ± 0.50 | 0.40 ± 0.00 | 0.70 ± 0.50 | 0.50 ± 0.00 | 5.0 ± 0.0 | 7.5 ± 1.5 | 3.0 ± 0.0 |
| V2 | 2 | 1.60 ± 0.10 | 0.60 ± 0.20 | 0.55 ± 0.35 | 0.45 ± 0.05 | 4.5 ± 0.5 | 8.5 ± 1.5 | 3.0 ± 0.0 |
| V1 | 2 | 1.15 ± 0.45 | 0.20 ± 0.10 | 0.50 ± 0.10 | 0.45 ± 0.25 | 4.5 ± 2.5 | 3.5 ± 0.5 | 1.5 ± 0.5 |
| V9 | 2 | 2.05 ± 0.65 | 1.30 ± 0.70 | 0.30 ± 0.20 | 0.45 ± 0.25 | 4.5 ± 2.5 | 7.5 ± 0.5 | 2.5 ± 0.5 |
| V9h | 2 | 1.85 ± 0.35 | 1.10 ± 0.60 | 0.30 ± 0.00 | 0.45 ± 0.25 | 4.5 ± 2.5 | 6.5 ± 0.5 | 2.5 ± 1.5 |
| V3r33 | 2 | 1.60 ± 0.30 | 0.80 ± 0.10 | 0.40 ± 0.30 | 0.40 ± 0.10 | 4.0 ± 1.0 | 8.5 ± 2.5 | 2.5 ± 0.5 |
| V6 | 2 | 1.75 ± 0.25 | 0.90 ± 0.20 | 0.45 ± 0.05 | 0.40 ± 0.00 | 4.0 ± 0.0 | 8.0 ± 1.0 | 2.0 ± 0.0 |
| Cov51R52 | 1 | 2.80 ± 0.00 | 1.90 ± 0.00 | 0.50 ± 0.00 | 0.40 ± 0.00 | 4.0 ± 0.0 | 10.0 ± 0.0 | 2.0 ± 0.0 |
| G3R52 | 1 | 1.50 ± 0.00 | 0.50 ± 0.00 | 0.60 ± 0.00 | 0.40 ± 0.00 | 4.0 ± 0.0 | 5.0 ± 0.0 | 1.0 ± 0.0 |
| V8h | 2 | 1.25 ± 0.35 | 0.60 ± 0.10 | 0.30 ± 0.20 | 0.35 ± 0.05 | 3.5 ± 0.5 | 8.5 ± 1.5 | 2.0 ± 1.0 |
| V9c | 2 | 2.80 ± 0.10 | 2.05 ± 0.35 | 0.40 ± 0.00 | 0.35 ± 0.25 | 3.5 ± 2.5 | 11.0 ± 0.0 | 2.0 ± 1.0 |
| V2r33 | 2 | 1.30 ± 0.60 | 0.55 ± 0.35 | 0.45 ± 0.25 | 0.30 ± 0.00 | 3.0 ± 0.0 | 6.5 ± 0.5 | 2.0 ± 0.0 |
| V8 | 2 | 1.30 ± 0.40 | 0.60 ± 0.40 | 0.45 ± 0.15 | 0.25 ± 0.15 | 2.5 ± 1.5 | 8.0 ± 1.0 | 2.5 ± 1.5 |
| V10u | 2 | 4.00 ± 1.60 | 3.45 ± 1.55 | 0.35 ± 0.15 | 0.20 ± 0.10 | 2.0 ± 1.0 | 6.0 ± 0.0 | 1.0 ± 0.0 |
| V7 | 2 | 1.80 ± 0.50 | 0.50 ± 0.20 | 1.25 ± 0.45 | 0.10 ± 0.10 | 1.0 ± 1.0 | 4.5 ± 0.5 | 0.5 ± 0.5 |

Reading: V13 (lying-source bandit + cell archive + pivot proposals resampled until the planned moment arm is 8–12 or 16–20 cm, table pivots only against the step) gives **2.15 ± 0.15 lying-to-lying contact face changes / 1k** (23, 20 per run; V12c 1.20, 5.2 staged 0.90, uniform 0.90); its step-pivot arm from the broad side completes 10 / 26 and 11 / 39 (vs 13 % unfiltered), 262–278 proposals per run were discarded by the filter before simulation (no cost). V13u (uniform exploration instead of cells) 0.50: the cell archive supplies the seated / near-step sources the filtered pivots need. Confirmation (3 × 40k), world model and MPC panels launched 02:38.

## R. Confirmation of V13 — three seeds × 40,000 ticks (2026-11-25 02:49; results/phase_5_3/runs/confirm/V13_s*; registry round 8)
V13 = V12c (lying-source yield bandit + Go-Explore cell archive, route share 0.5) + pivot proposals resampled until the planned moment arm is 8–12 or 16–20 cm + table pivots only against the step (gap < 2 cm).

| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V10u | 3 | 5.92 ± 0.48 | 237.0 ± 19.0 | 14.3 ± 2.4 | 9.3 ± 1.0 | 238.7 ± 19.8 | 6.3 ± 0.9 | 72.0 ± 3.7 | 56.7 ± 2.6 | 45.9 ± 3.9 | 582.7 ± 13.5 | 0.0 ± 0.0 | 662 ± 9 | 16.5 ± 0.3 | 0.03 ± 0.01 | 0.040 ± 0.006 | 598 ± 6 |
| V9c | 3 | 3.24 ± 0.07 | 129.7 ± 2.6 | 18.3 ± 0.5 | 11.2 ± 0.5 | 130.0 ± 2.8 | 7.0 ± 0.8 | 96.7 ± 10.3 | 67.3 ± 3.3 | 58.6 ± 6.0 | 529.3 ± 9.6 | 0.0 ± 0.0 | 596 ± 12 | 14.8 ± 0.3 | 0.04 ± 0.01 | 0.073 ± 0.012 | 534 ± 11 |
| V11 | 3 | 2.58 ± 0.38 | 103.3 ± 15.1 | 18.0 ± 2.2 | 10.4 ± 1.2 | 103.3 ± 15.1 | 7.3 ± 0.5 | 72.0 ± 3.3 | 53.0 ± 2.2 | 45.6 ± 2.6 | 569.0 ± 15.1 | 0.0 ± 0.0 | 652 ± 35 | 16.2 ± 1.0 | 0.03 ± 0.01 | 0.048 ± 0.003 | 588 ± 23 |
| V13 | 3 | 2.27 ± 0.28 | 90.7 ± 11.1 | 16.7 ± 1.2 | 9.7 ± 0.5 | 91.0 ± 10.7 | 7.0 ± 0.8 | 85.0 ± 5.1 | 64.0 ± 4.5 | 52.2 ± 3.2 | 568.3 ± 52.9 | 0.0 ± 0.0 | 661 ± 46 | 16.4 ± 1.2 | 0.03 ± 0.00 | 0.066 ± 0.025 | 590 ± 55 |
| Ours52 | 3 | 1.85 ± 0.18 | 74.0 ± 7.3 | 13.7 ± 1.7 | 8.3 ± 0.8 | 85.3 ± 10.2 | 6.0 ± 0.0 | 87.0 ± 2.4 | 63.0 ± 2.2 | 51.1 ± 2.7 | 452.7 ± 20.2 | 17.3 ± 0.9 | 711 ± 8 | 17.7 ± 0.2 | 0.01 ± 0.00 | 0.057 ± 0.005 | 630 ± 5 |
| V12c | 3 | 1.49 ± 0.30 | 59.7 ± 11.9 | 19.3 ± 5.8 | 10.6 ± 1.8 | 59.7 ± 11.9 | 7.0 ± 1.6 | 80.0 ± 7.1 | 60.7 ± 0.9 | 49.8 ± 5.1 | 576.7 ± 63.9 | 0.0 ± 0.0 | 648 ± 56 | 16.0 ± 1.5 | 0.03 ± 0.01 | 0.059 ± 0.024 | 591 ± 61 |
| G3R52 | 3 | 1.44 ± 0.35 | 57.7 ± 14.0 | 11.7 ± 1.9 | 7.7 ± 1.0 | 58.0 ± 14.4 | 6.3 ± 0.9 | 82.0 ± 5.0 | 54.0 ± 5.0 | 51.4 ± 4.9 | 588.3 ± 26.0 | 0.0 ± 0.0 | 678 ± 28 | 16.9 ± 0.7 | 0.03 ± 0.01 | 0.080 ± 0.003 | 601 ± 22 |
| U52 | 3 | 1.37 ± 0.11 | 54.7 ± 4.5 | 8.0 ± 0.8 | 4.8 ± 0.9 | 55.3 ± 4.9 | 5.7 ± 0.5 | 61.0 ± 2.4 | 45.3 ± 2.6 | 38.4 ± 2.4 | 541.7 ± 24.9 | 0.0 ± 0.0 | 631 ± 44 | 15.7 ± 1.1 | 0.06 ± 0.01 | 0.046 ± 0.001 | 594 ± 38 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 46.0 ± 12.7 | 14.0 ± 4.9 | 9.8 ± 3.7 | 54.3 ± 15.2 | 6.0 ± 0.0 | 98.3 ± 12.7 | 61.3 ± 2.5 | 64.6 ± 4.1 | 605.3 ± 36.6 | 10.3 ± 3.3 | 854 ± 32 | 21.2 ± 0.8 | 0.00 ± 0.00 | 0.075 ± 0.009 | 745 ± 16 |

End-face split:

| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13 | 3 | 2.27 ± 0.28 | 0.41 ± 0.10 | 0.29 ± 0.08 | 1.57 ± 0.30 | 63.0 ± 11.9 | 16.7 ± 1.2 | 7.7 ± 1.2 |
| V12c | 3 | 1.49 ± 0.30 | 0.34 ± 0.16 | 0.33 ± 0.06 | 0.82 ± 0.10 | 32.7 ± 4.2 | 19.3 ± 5.8 | 10.0 ± 1.6 |
| V11 | 3 | 2.58 ± 0.38 | 1.54 ± 0.28 | 0.43 ± 0.15 | 0.61 ± 0.12 | 24.3 ± 5.0 | 18.0 ± 2.2 | 7.0 ± 0.8 |
| Ours52 | 3 | 1.85 ± 0.18 | 0.83 ± 0.13 | 0.45 ± 0.12 | 0.58 ± 0.15 | 23.0 ± 6.2 | 13.7 ± 1.7 | 5.0 ± 1.4 |
| U52 | 3 | 1.37 ± 0.11 | 0.33 ± 0.20 | 0.57 ± 0.17 | 0.47 ± 0.19 | 18.7 ± 7.4 | 8.0 ± 0.8 | 3.7 ± 0.5 |
| V9c | 3 | 3.24 ± 0.07 | 2.61 ± 0.19 | 0.25 ± 0.09 | 0.40 ± 0.13 | 16.0 ± 5.1 | 18.3 ± 0.5 | 5.7 ± 1.7 |
| Cov51R52 | 3 | 1.15 ± 0.32 | 0.56 ± 0.31 | 0.22 ± 0.07 | 0.38 ± 0.12 | 15.0 ± 5.0 | 14.0 ± 4.9 | 6.0 ± 2.2 |
| G3R52 | 3 | 1.44 ± 0.35 | 0.65 ± 0.27 | 0.42 ± 0.05 | 0.38 ± 0.15 | 15.0 ± 6.2 | 11.7 ± 1.9 | 5.3 ± 1.2 |
| V10u | 3 | 5.92 ± 0.48 | 5.29 ± 0.36 | 0.38 ± 0.13 | 0.26 ± 0.05 | 10.3 ± 1.9 | 14.3 ± 2.4 | 4.3 ± 0.5 |

Reading: **1.57 ± 0.30 lying-to-lying contact face changes per 1,000 ticks (63 ± 12 per run)** — 2.7× the 5.2 staged collector (0.58 ± 0.15), 3.3× uniform play (0.47 ± 0.19), 1.9× V12c (0.82 ± 0.10) — with 7.7 ± 1.2 distinct lying-to-lying transitions (V12c 10.0, staged 5.0), 16.7 distinct contact transitions overall, 64 stable orientation cells (staged 63), 568 reached cells (staged 453), effective signatures 16.4 / 1k (staged 17.7), loss 0.066 (staged 0.057, uniform 0.046). Its total contact face-change rate (2.27 / 1k) now also exceeds the staged collector's (1.85) although it takes only 0.41 / 1k from end faces (staged 0.83). V12c keeps more distinct lying-to-lying pairs (10 vs 7.7): the moment-arm filter concentrates the budget on the step pivot from the broad side. V13 is the final promoted collector of this phase; its world model and MPC panels are running.

### I.5 World model trained on the V13 confirmation data (2026-11-25 02:54)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| V12c_53_best | 191 | 13.6 / 19.0 / 20.4 | 66.3 / 13.8 | 3.0 / 4.1 | 30.0 / 25.9 / 16.2 / 16.0 | 18.3 / 31.6 | 0.91 / 0.78 | 0.25 / 0.02 / 0.099 | 0.71 / 0.96 / 0.69 | 0.38 / 6.4 / 0.51 / 0.95 (43) | 8.0 | 0.54 | 9.17 | 8507300 | best.pt |
| V13_53_best | 191 | 13.0 / 17.8 / 18.9 | 60.3 / 13.0 | 3.1 / 4.1 | 28.7 / 20.8 / 12.6 / 16.0 | 17.0 / 28.7 | 0.94 / 0.80 | 0.38 / 0.01 / 0.076 | 0.75 / 0.97 / 0.71 | 0.35 / 10.7 / 0.49 / 0.86 (43) | 8.1 | 0.53 | 8.63 | 8507300 | best.pt |
| V13_53r1_best | 191 | 13.3 / 19.4 / 21.0 | 62.4 / 15.1 | 3.2 / 4.3 | 30.1 / 25.2 / 14.6 / 17.4 | 19.3 / 29.8 | 0.91 / 0.74 | 0.21 / 0.03 / 0.102 | 0.59 / 0.97 / 0.61 | 0.28 / 8.9 / 0.51 / 0.93 (43) | 5.9 | 0.56 | 9.86 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |
Reading: the V13 data gives the best fresh model on the all-chunk rotation error (18.9°), the face-change subset (60.3°; staged 62.2°, V11 61.6°), the fixture-route subset (20.8°) and support-face classification (accuracy 0.94, macro-F1 0.80), with a worse same-start ranking than the V12c model (regret 10.7° vs 6.4°; repair recipe 8.9°); it still does not beat the historical ensemble (14.9° / 55.9° / 6.5°). Closed-loop panels are running.

### K.6 96-root confirmation panel with the V13 world model — final table of every controller (2026-11-25 03:10)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| WM-V10u | 96 | 19 / 96 (20 %) | 30 / 96 | 56 / 96 (58 %) | 52 | 26 | 19 / 27 of 48 | 0 / 29 of 48 | 41.5 | 10.3 | 7.2 (4.1) | 316 | None 306, fixture 103, table 281 | 0.02 |
| WM-V11 | 96 | 11 / 96 (11 %) | 17 / 96 | 35 / 96 (36 %) | 35 | 12 | 10 / 16 of 48 | 1 / 19 of 48 | 64.7 | 9.0 | 7.8 (5.8) | 335 | None 429, fixture 112, table 212 | 0.02 |
| WM-V12c | 96 | 22 / 96 (23 %) | 38 / 96 | 62 / 96 (65 %) | 61 | 15 | 20 / 29 of 48 | 2 / 33 of 48 | 39.0 | 9.6 | 7.4 (5.0) | 321 | None 486, fixture 106, table 122 | 0.01 |
| WM-V13 | 96 | 20 / 96 (21 %) | 26 / 96 | 52 / 96 (54 %) | 51 | 20 | 18 / 25 of 48 | 2 / 27 of 48 | 45.6 | 9.8 | 7.2 (5.2) | 266 | None 369, fixture 118, table 206 | 0.01 |
| WM-V9c | 96 | 19 / 96 (20 %) | 29 / 96 | 51 / 96 (53 %) | 51 | 17 | 19 / 23 of 48 | 0 / 28 of 48 | 45.5 | 10.2 | 7.5 (5.6) | 340 | None 432, edge 1, fixture 86, table 200 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Paired contrasts for WM-V13:
- success WM-V13 − sim over 96 common roots: -34.4 pp [95 % bootstrap -45.8, -22.9] (5 wins / 38 losses / 53 ties; exact sign test p = 0.000).
- face_change WM-V13 − sim over 96 common roots: -34.4 pp [95 % bootstrap -45.8, -22.9] (5 wins / 38 losses / 53 ties; exact sign test p = 0.000).
- success WM-V13 − WM-U52 over 96 common roots: +14.6 pp [95 % bootstrap +5.2, +24.0] (19 wins / 5 losses / 72 ties; exact sign test p = 0.007).
- face_change WM-V13 − WM-U52 over 96 common roots: +20.8 pp [95 % bootstrap +7.3, +34.4] (34 wins / 14 losses / 48 ties; exact sign test p = 0.006).
- success WM-V13 − random over 96 common roots: +15.6 pp [95 % bootstrap +8.3, +22.9] (16 wins / 1 losses / 79 ties; exact sign test p = 0.000).
- face_change WM-V13 − random over 96 common roots: +36.5 pp [95 % bootstrap +25.0, +47.9] (40 wins / 5 losses / 51 ties; exact sign test p = 0.000).
- success WM-V13 − WM-Ours52 over 96 roots: +7.3 pp [95 % bootstrap -2.1, +17.7] (16 wins / 9 losses / 71 ties; p = 0.230)
- face_change WM-V13 − WM-Ours52 over 96 roots: +11.5 pp [95 % bootstrap -1.0, +24.0] (26 wins / 15 losses / 55 ties; p = 0.117)
- success WM-V13 − WM-G3R52 over 96 roots: -1.0 pp [95 % bootstrap -10.4, +9.4] (12 wins / 13 losses / 71 ties; p = 1.000)
- face_change WM-V13 − WM-G3R52 over 96 roots: -1.0 pp [95 % bootstrap -13.5, +11.5] (18 wins / 19 losses / 59 ties; p = 1.000)
- success WM-V13 − WM-V12c over 96 roots: -2.1 pp [95 % bootstrap -12.5, +8.3] (12 wins / 14 losses / 70 ties; p = 0.845)
- face_change WM-V13 − WM-V12c over 96 roots: -10.4 pp [95 % bootstrap -24.0, +3.1] (17 wins / 27 losses / 52 ties; p = 0.174)
- success WM-V13 − WM-V10u over 96 roots: +1.0 pp [95 % bootstrap -9.4, +10.4] (11 wins / 10 losses / 75 ties; p = 1.000)
- face_change WM-V13 − WM-V10u over 96 roots: -4.2 pp [95 % bootstrap -17.7, +9.4] (19 wins / 23 losses / 54 ties; p = 0.644)

Reading: the V13-data model reaches 52 / 96 stable face changes and 20 / 96 goal successes — level with the graph-continuation data model (53 / 21) and the V10u model (56 / 19), below the V12c model's 62 / 22 (−10 pp face changes, inside the paired interval), and above the 5.2 staged-data model (41 / 13; +11.5 pp face changes, +7 pp successes, p = 0.12 / 0.23) and uniform data (32 / 6; +21 / +15 pp, p ≤ 0.007). Across the four 5.3 collectors the closed-loop ranking of their world models is V12c ≥ V10u ≈ V13 ≈ graph-continuation > V9c > staged ≫ uniform; no model approaches the privileged simulator (85 / 53), and the differences among the top four are inside their paired intervals.

### I.6 Pooled world model — V13 + V12c + 5.2 staged data (2026-11-25 03:16; 9 runs, 4,387 train episodes / 253,946 train ticks, 3× a single collector's data; same recipe w512 × 5, 6,000 steps; tag POOL_53)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| POOL_53_best | 191 | 12.6 / 17.7 / 18.9 | 59.3 / 13.2 | 2.8 / 3.7 | 27.9 / 21.1 / 13.2 / 16.1 | 17.0 / 29.0 | 0.90 / 0.56 | 0.33 / 0.01 / 0.090 | 0.79 / 0.97 / 0.77 | 0.29 / 10.1 / 0.51 / 0.91 (43) | 5.1 | 0.38 | 9.86 | 8507300 | best.pt |
| V12c_53_best | 191 | 13.6 / 19.0 / 20.4 | 66.3 / 13.8 | 3.0 / 4.1 | 30.0 / 25.9 / 16.2 / 16.0 | 18.3 / 31.6 | 0.91 / 0.78 | 0.25 / 0.02 / 0.099 | 0.71 / 0.96 / 0.69 | 0.38 / 6.4 / 0.51 / 0.95 (43) | 8.0 | 0.54 | 9.17 | 8507300 | best.pt |
| V13_53_best | 191 | 13.0 / 17.8 / 18.9 | 60.3 / 13.0 | 3.1 / 4.1 | 28.7 / 20.8 / 12.6 / 16.0 | 17.0 / 28.7 | 0.94 / 0.80 | 0.38 / 0.01 / 0.076 | 0.75 / 0.97 / 0.71 | 0.35 / 10.7 / 0.49 / 0.86 (43) | 8.1 | 0.53 | 8.63 | 8507300 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: three times more data of the right kind improves the fresh model only slightly offline (all-chunk 18.9°, face-change subset 59.3° — the best fresh value — pos40 3.7 cm, regret 10.1°, top-1 0.51, ensemble spread 5.1° vs 7–9°); the historical multi-object ensemble with geometry inputs stays ahead (14.9° / 55.9° / 6.5°). Data quantity within this single-system scalar-token recipe is not what closes the offline gap. Its closed-loop panels (WM-POOL) are queued behind the extra confirmation seeds.

## S. Six-seed comparison of the final collector with the 5.2 staged collector (2026-11-25 03:26; seeds 0–5 × 40,000 ticks; the 5.2 seeds 3–5 were run by the frozen play52 code into results/phase_5_3/runs/confirm_more; analysis/confirm6)
| arm | n | contact face changes / 1k | contact face changes | distinct contact transitions | contact-transition AUC | registered face changes | stable support faces | orientation cells | stable orientation cells | orient AUC | reached cells | constructed-only cells | signature cells | eff. signatures / 1k | near-dup | loss | executed transitions (edges) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V13 | 6 | 2.25 ± 0.24 | 90.2 ± 9.5 | 17.0 ± 1.2 | 10.1 ± 0.7 | 90.5 ± 9.5 | 6.8 ± 0.7 | 85.7 ± 6.2 | 65.2 ± 3.7 | 54.7 ± 5.9 | 563.7 ± 46.2 | 0.0 ± 0.0 | 655 ± 47 | 16.3 ± 1.2 | 0.03 ± 0.00 | 0.065 ± 0.020 | 584 ± 47 |
| Ours52 | 6 | 1.96 ± 0.21 | 78.5 ± 8.2 | 14.7 ± 2.0 | 8.8 ± 0.9 | 93.3 ± 14.2 | 6.3 ± 0.5 | 87.5 ± 2.8 | 63.2 ± 2.5 | 52.5 ± 2.9 | 448.8 ± 15.8 | 16.5 ± 1.7 | 699 ± 16 | 17.4 ± 0.4 | 0.01 ± 0.00 | 0.051 ± 0.009 | 623 ± 16 |

| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13 | 6 | 2.25 ± 0.24 | 0.42 ± 0.07 | 0.35 ± 0.10 | 1.49 ± 0.28 | 59.7 ± 11.3 | 17.0 ± 1.2 | 7.5 ± 1.0 |
| Ours52 | 6 | 1.96 ± 0.21 | 0.83 ± 0.23 | 0.47 ± 0.11 | 0.67 ± 0.15 | 26.7 ± 6.0 | 14.7 ± 2.0 | 6.5 ± 1.9 |

Per-seed lying-to-lying rates / 1k — V13: 1.95, 1.23, 1.55, 1.23, 1.75, 1.25; staged (Ours52): 0.55, 0.40, 0.78, 0.78, 0.68, 0.82; one-sided Mann–Whitney U (V13 > staged) p = 0.0025. Over six seeds V13 produces 1.49 ± 0.28 lying-to-lying contact face changes / 1k vs 0.67 ± 0.15 for the staged collector (2.2×; every V13 seed exceeds every staged seed), 2.25 ± 0.24 contact face changes / 1k overall vs 1.96 ± 0.21, 17.0 vs 14.7 distinct contact transitions, 7.5 ± 1.0 vs 6.5 ± 1.9 distinct lying-to-lying transitions (the staged collector's spread widens with six seeds), 65 vs 63 stable orientation cells, 564 vs 449 reached cells, loss 0.065 ± 0.020 vs 0.051 ± 0.009.

### K.7 96-root confirmation panel with the pooled world model (2026-11-25 03:41; WM-POOL = model trained on V13 + V12c + staged data; same panel)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| WM-Cov51R52 | 96 | 17 / 96 (18 %) | 21 / 96 | 41 / 96 (43 %) | 40 | 16 | 14 / 19 of 48 | 3 / 22 of 48 | 61.7 | 11.1 | 7.8 (5.5) | 329 | None 402, fixture 130, table 217 | 0.02 |
| WM-G3R52 | 96 | 21 / 96 (22 %) | 27 / 96 | 53 / 96 (55 %) | 53 | 17 | 19 / 20 of 48 | 2 / 33 of 48 | 46.4 | 9.0 | 7.5 (5.1) | 301 | None 415, fixture 93, table 209 | 0.02 |
| WM-Ours52 | 96 | 13 / 96 (14 %) | 18 / 96 | 41 / 96 (43 %) | 40 | 24 | 11 / 19 of 48 | 2 / 22 of 48 | 60.2 | 8.4 | 7.4 (6.1) | 273 | None 486, fixture 81, table 148 | 0.02 |
| WM-POOL | 96 | 15 / 96 (16 %) | 25 / 96 | 53 / 96 (55 %) | 51 | 17 | 13 / 20 of 48 | 2 / 33 of 48 | 46.7 | 8.6 | 7.5 (5.1) | 312 | None 408, fixture 128, table 181 | 0.01 |
| WM-U52 | 96 | 6 / 96 (6 %) | 8 / 96 | 32 / 96 (33 %) | 32 | 19 | 6 / 10 of 48 | 0 / 22 of 48 | 70.5 | 7.6 | 8.1 (5.0) | 304 | None 514, fixture 120, table 143 | 0.02 |
| WM-V10u | 96 | 19 / 96 (20 %) | 30 / 96 | 56 / 96 (58 %) | 52 | 26 | 19 / 27 of 48 | 0 / 29 of 48 | 41.5 | 10.3 | 7.2 (4.1) | 316 | None 306, fixture 103, table 281 | 0.02 |
| WM-V11 | 96 | 11 / 96 (11 %) | 17 / 96 | 35 / 96 (36 %) | 35 | 12 | 10 / 16 of 48 | 1 / 19 of 48 | 64.7 | 9.0 | 7.8 (5.8) | 335 | None 429, fixture 112, table 212 | 0.02 |
| WM-V12c | 96 | 22 / 96 (23 %) | 38 / 96 | 62 / 96 (65 %) | 61 | 15 | 20 / 29 of 48 | 2 / 33 of 48 | 39.0 | 9.6 | 7.4 (5.0) | 321 | None 486, fixture 106, table 122 | 0.01 |
| WM-V13 | 96 | 20 / 96 (21 %) | 26 / 96 | 52 / 96 (54 %) | 51 | 20 | 18 / 25 of 48 | 2 / 27 of 48 | 45.6 | 9.8 | 7.2 (5.2) | 266 | None 369, fixture 118, table 206 | 0.01 |
| WM-V9c | 96 | 19 / 96 (20 %) | 29 / 96 | 51 / 96 (53 %) | 51 | 17 | 19 / 23 of 48 | 0 / 28 of 48 | 45.5 | 10.2 | 7.5 (5.6) | 340 | None 432, edge 1, fixture 86, table 200 | 0.02 |
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |


Paired contrasts for WM-POOL:
- success WM-POOL − sim over 96 common roots: -39.6 pp [95 % bootstrap -51.0, -28.1] (4 wins / 42 losses / 50 ties; exact sign test p = 0.000).
- face_change WM-POOL − sim over 96 common roots: -33.3 pp [95 % bootstrap -44.8, -21.9] (4 wins / 36 losses / 56 ties; exact sign test p = 0.000).
- success WM-POOL − WM-U52 over 96 common roots: +9.4 pp [95 % bootstrap +1.0, +18.8] (14 wins / 5 losses / 77 ties; exact sign test p = 0.064).
- face_change WM-POOL − WM-U52 over 96 common roots: +21.9 pp [95 % bootstrap +8.3, +35.4] (34 wins / 13 losses / 49 ties; exact sign test p = 0.003).
- success WM-POOL − random over 96 common roots: +10.4 pp [95 % bootstrap +2.1, +19.8] (14 wins / 4 losses / 78 ties; exact sign test p = 0.031).
- face_change WM-POOL − random over 96 common roots: +37.5 pp [95 % bootstrap +26.0, +49.0] (41 wins / 5 losses / 50 ties; exact sign test p = 0.000).
- success WM-POOL − WM-Ours52 over 96 roots: +2.1 pp [95 % bootstrap -7.3, +11.5] (12 wins / 10 losses / 74 ties; p = 0.832)
- face_change WM-POOL − WM-Ours52 over 96 roots: +12.5 pp [95 % bootstrap +0.0, +25.0] (27 wins / 15 losses / 54 ties; p = 0.088)
- success WM-POOL − WM-V12c over 96 roots: -7.3 pp [95 % bootstrap -16.7, +2.1] (8 wins / 15 losses / 73 ties; p = 0.210)
- face_change WM-POOL − WM-V12c over 96 roots: -9.4 pp [95 % bootstrap -22.9, +3.1] (16 wins / 25 losses / 55 ties; p = 0.211)
- success WM-POOL − WM-V13 over 96 roots: -5.2 pp [95 % bootstrap -13.5, +3.1] (6 wins / 11 losses / 79 ties; p = 0.332)
- face_change WM-POOL − WM-V13 over 96 roots: +1.0 pp [95 % bootstrap -9.4, +11.5] (14 wins / 13 losses / 69 ties; p = 1.000)
- success WM-POOL − WM-G3R52 over 96 roots: -6.2 pp [95 % bootstrap -16.7, +4.2] (11 wins / 17 losses / 68 ties; p = 0.345)
- face_change WM-POOL − WM-G3R52 over 96 roots: +0.0 pp [95 % bootstrap -10.4, +11.5] (15 wins / 15 losses / 66 ties; p = 1.000)
Reading: the pooled model (three times the training ticks) reaches 53 / 96 face changes and 15 / 96 successes — level with the single-collector models of graph-continuation and V13 data, below the V12c-data model (62 / 22; −9 / −7 pp, inside the paired intervals) and above the staged and uniform data models (+12.5 / +22 pp face changes). More data of the same kind under this scalar-token recipe does not move the closed-loop success; the gap to the privileged simulator (85 / 53) is a model / representation limit, not a data-quantity one.

## T. Round 9 — bandit reward restricted to lying-to-lying face changes (2026-11-25 03:46; null)
V14 (= V13 with a flip onto an end face counted as a bandit failure) reproduces V13 exactly on both development seeds (same random stream, identical transitions): from lying sources the pivot families that the bandit pulls (step and table pivots) land on lying faces whenever they complete, and the edge-flip arm was never selected, so the reward change never fires. No confirmation run; V13 remains the final collector.

### I.7 Phase 5 x0-DiT trained on the V12c data (2026-11-25 04:02; scripts/v5/train5.py --model dit --pred x0, 6,000 steps, 9.8 M parameters, 11 min on the GPU; 8 samples per chunk at the gate; the route descriptor is not an input of the DiT)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| POOL_53_best | 191 | 12.6 / 17.7 / 18.9 | 59.3 / 13.2 | 2.8 / 3.7 | 27.9 / 21.1 / 13.2 / 16.1 | 17.0 / 29.0 | 0.90 / 0.56 | 0.33 / 0.01 / 0.090 | 0.79 / 0.97 / 0.77 | 0.29 / 10.1 / 0.51 / 0.91 (43) | 5.1 | 0.38 | 9.86 | 8507300 | best.pt |
| V12c_53_best | 191 | 13.6 / 19.0 / 20.4 | 66.3 / 13.8 | 3.0 / 4.1 | 30.0 / 25.9 / 16.2 / 16.0 | 18.3 / 31.6 | 0.91 / 0.78 | 0.25 / 0.02 / 0.099 | 0.71 / 0.96 / 0.69 | 0.38 / 6.4 / 0.51 / 0.95 (43) | 8.0 | 0.54 | 9.17 | 8507300 | best.pt |
| V12c_dit_53_best | 191 | 12.7 / 16.7 / 18.2 | 62.4 / 11.9 | 2.8 / 3.7 | 26.0 / 22.9 / 13.7 / 14.6 | 15.4 / 32.9 | 0.93 / 0.80 | 0.38 / 0.01 / 0.080 | 0.77 / 0.98 / 0.73 | 0.38 / 8.3 / 0.53 / 0.91 (43) | 6.1 | 0.47 | 7.75 | 9789265 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: on the same V12c data the DiT is better than the ensemble offline on the rotation metrics (all-chunk 18.2° vs 20.4°, face-change subset 62.4° vs 66.3°, reached-source subset 15.4° vs 18.3°, support macro-F1 0.80 vs 0.78) and slightly worse on same-start ranking (regret 8.3° vs 6.4°), reproducing the Phase 5 finding (DiT better offline on the box); it still does not reach the historical ensemble (14.9° / 55.9° / 6.5°). Its closed-loop panels (WM-V12c-DiT, mpc52 --dit) are running.

### S.2 Six seeds for V12c as well (2026-11-25 04:32; V12c seeds 3–5 added in results/phase_5_3/runs/confirm_more)
| collector | runs | contact face changes / 1k | from an end face / 1k | to an end face / 1k | lying→lying / 1k | lying→lying per run | distinct contact transitions | distinct lying→lying transitions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V13 | 6 | 2.25 ± 0.24 | 0.42 ± 0.07 | 0.35 ± 0.10 | 1.49 ± 0.28 | 59.7 ± 11.3 | 17.0 ± 1.2 | 7.5 ± 1.0 |
| V12c | 6 | 1.70 ± 0.33 | 0.51 ± 0.20 | 0.35 ± 0.06 | 0.84 ± 0.15 | 33.7 ± 5.9 | 19.7 ± 4.1 | 9.7 ± 1.5 |
| Ours52 | 6 | 1.96 ± 0.21 | 0.83 ± 0.23 | 0.47 ± 0.11 | 0.67 ± 0.15 | 26.7 ± 6.0 | 14.7 ± 2.0 | 6.5 ± 1.9 |

Reading: with six seeds V12c keeps the most distinct lying-to-lying transitions (9.7 ± 1.5 vs 7.5 V13, 6.5 staged) at 0.84 ± 0.15 lying-to-lying face changes / 1k (staged 0.67 ± 0.15, V13 1.49 ± 0.28): V13 is the rate winner, V12c the diversity winner; both exceed the 5.2 staged collector on both counts.

### I.8 x0-DiT trained on the V13 data (2026-11-25 04:41; same recipe as §I.7)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| V12c_53_best | 191 | 13.6 / 19.0 / 20.4 | 66.3 / 13.8 | 3.0 / 4.1 | 30.0 / 25.9 / 16.2 / 16.0 | 18.3 / 31.6 | 0.91 / 0.78 | 0.25 / 0.02 / 0.099 | 0.71 / 0.96 / 0.69 | 0.38 / 6.4 / 0.51 / 0.95 (43) | 8.0 | 0.54 | 9.17 | 8507300 | best.pt |
| V12c_dit_53_best | 191 | 12.7 / 16.7 / 18.2 | 62.4 / 11.9 | 2.8 / 3.7 | 26.0 / 22.9 / 13.7 / 14.6 | 15.4 / 32.9 | 0.93 / 0.80 | 0.38 / 0.01 / 0.080 | 0.77 / 0.98 / 0.73 | 0.38 / 8.3 / 0.53 / 0.91 (43) | 6.1 | 0.47 | 7.75 | 9789265 | best.pt |
| V13_53_best | 191 | 13.0 / 17.8 / 18.9 | 60.3 / 13.0 | 3.1 / 4.1 | 28.7 / 20.8 / 12.6 / 16.0 | 17.0 / 28.7 | 0.94 / 0.80 | 0.38 / 0.01 / 0.076 | 0.75 / 0.97 / 0.71 | 0.35 / 10.7 / 0.49 / 0.86 (43) | 8.1 | 0.53 | 8.63 | 8507300 | best.pt |
| V13_dit_53_best | 191 | 11.9 / 15.4 / 17.0 | 57.4 / 11.3 | 2.9 / 3.8 | 26.4 / 17.9 / 15.6 / 14.0 | 14.4 / 30.5 | 0.92 / 0.70 | 0.46 / 0.02 / 0.082 | 0.78 / 0.97 / 0.76 | 0.53 / 4.5 / 0.70 / 0.93 (43) | 6.9 | 0.40 | 6.93 | 9789265 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
Reading: the DiT trained on the V13 data is the best fresh model on every metric and the first to beat the historical ensemble on the sealed set's same-start ranking: top-1 regret 4.5° (historical 6.5°, V12c ensemble 6.4°), Spearman ρ 0.53 (0.50), top-1 recall 0.70 (0.58); its rotation errors (17.0° all, 57.4° face-change subset, 14.4° on reached sources) approach but do not reach the historical ensemble's (14.9° / 55.9° / 14.6°). Under the registered proceed rule (beat no-motion and the historical ensemble on the face-change subset OR on same-start ranking) it passes clearly on ranking. Its closed-loop panels (WM-V13-DiT) are running.

### I.9 x0-DiT trained on the Phase 5.2 staged data — the matched model-class control (2026-11-25 06:18; tag Ours52_dit_53; same recipe as §I.7; results/phase_5_2/wm/gate/eval__Ours52_dit_53_best.json)
| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |
|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|
| Ours52_best | 191 | 13.8 / 18.3 / 19.4 | 62.2 / 13.2 | 2.7 / 3.7 | 28.1 / 23.1 / 13.5 / 16.1 | 17.4 / 29.5 | 0.90 / 0.60 | 0.33 / 0.02 / 0.087 | 0.80 / 0.97 / 0.76 | 0.25 / 10.1 / 0.40 / 0.95 (43) | 7.1 | 0.54 | 8.05 | 8507300 | best.pt |
| Ours52_dit_53_best | 191 | 11.5 / 15.3 / 16.8 | 54.6 / 11.3 | 2.5 / 3.3 | 22.0 / 21.5 / 14.6 / 13.7 | 14.8 / 26.9 | 0.93 / 0.73 | 0.50 / 0.01 / 0.071 | 0.79 / 0.97 / 0.73 | 0.37 / 6.6 / 0.58 / 0.93 (43) | 5.9 | 0.31 | 7.85 | 9789265 | best.pt |
| V12c_dit_53_best | 191 | 12.7 / 16.7 / 18.2 | 62.4 / 11.9 | 2.8 / 3.7 | 26.0 / 22.9 / 13.7 / 14.6 | 15.4 / 32.9 | 0.93 / 0.80 | 0.38 / 0.01 / 0.080 | 0.77 / 0.98 / 0.73 | 0.38 / 8.3 / 0.53 / 0.91 (43) | 6.1 | 0.47 | 7.75 | 9789265 | best.pt |
| V13_dit_53_best | 191 | 11.9 / 15.4 / 17.0 | 57.4 / 11.3 | 2.9 / 3.8 | 26.4 / 17.9 / 15.6 / 14.0 | 14.4 / 30.5 | 0.92 / 0.70 | 0.46 / 0.02 / 0.082 | 0.78 / 0.97 / 0.76 | 0.53 / 4.5 / 0.70 / 0.93 (43) | 6.9 | 0.40 | 6.93 | 9789265 | best.pt |
| l1_38b | 191 | 9.8 / 13.6 / 14.9 | 55.9 / 9.0 | 1.9 / 3.0 | 16.1 / 25.1 / 5.0 / 12.0 | 14.6 / 16.4 | – / – | 0.54 / 0.00 / 0.059 | – / – / – | 0.50 / 6.5 / 0.58 / 1.00 (43) | 2.3 | 0.32 | 10.19 | 5 | – |
| nomotion | 191 | 14.3 / 19.8 / 21.3 | 80.6 / 12.8 | 4.4 / 6.3 | 33.7 / 27.0 / 14.0 / 16.2 | 19.6 / 30.2 | 0.90 / 0.72 | 0.00 / 0.00 / 0.126 | 0.00 / 0.00 / 0.00 | 0.02 / 17.0 / 0.30 / 0.88 (43) | 0.0 | -0.06 | 6.15 | – | – |

Reading: on the 5.2 staged data itself the DiT is the best fresh model offline — all-chunk rot40 16.8° (ensemble on the same data 19.4°), face-change subset 54.6° (62.2°; and below the historical ensemble's 55.9° for the first time), reached-source subset 14.8° (17.4°), face recall 0.50 (0.33), same-start ranking regret 6.6° / top-1 0.58 (10.1° / 0.40). Across the three data sets (§I.7, §I.8, this section) the DiT improves the offline metrics by a similar margin regardless of which collector produced the data, so the offline gain is a model-class effect, not a data effect. It passes the registered proceed rule on the face-change subset (54.6° < 55.9°, < no-motion 80.6°).

### K.8 96-root confirmation panel with the x0-DiT world models (2026-11-25 07:04; WM-V12c-DiT and WM-V13-DiT final 96 / 96; WM-Ours52-DiT completed 96 / 96 after closing (final row added 2026-11-25 13:53); same roots, goals, candidate pool, limits and success rules as every other row; mpc52 --dit, 8 samples per candidate chunk)
| controller | roots | success | rotation-only success (rot ≤ 15°) | face-change success | goal face reached | lost | orientation-only: success / face | full-pose: success / face | final rot (°) | final pos (cm, full-pose) | decisions (to success) | ticks | routes selected | latency (s) |
|---|---:|---|---|---|---|---:|---|---|---:|---:|---|---:|---|---:|
| random | 96 | 5 / 96 (5 %) | 5 / 96 | 17 / 96 (18 %) | 15 | 36 | 5 / 10 of 48 | 0 / 7 of 48 | 82.9 | 19.2 | 7.5 (4.6) | 266 | None 467, edge 1, fixture 51, table 198 | – |
| sim | 96 | 53 / 96 (55 %) | 82 / 96 | 85 / 96 (89 %) | 84 | 1 | 37 / 38 of 48 | 16 / 47 of 48 | 15.9 | 7.6 | 6.7 (4.9) | 262 | None 379, fixture 84, table 177 | – |
|---|---:|---:|---:|---:|

Paired contrasts (bootstrap over common DONE roots; exact sign test):
- success WM-V12c-DiT − WM-V12c over 96 roots: −2.1 pp [95 % bootstrap −12.5, +8.3] (13 wins / 15 losses / 68 ties; p = 0.851); face_change −13.5 pp [−27.1, +1.0] (18 / 31 / 47; p = 0.085).
- success WM-V12c-DiT − WM-V13 over 96 roots: +0.0 pp [−12.5, +11.5] (16 / 16 / 64; p = 1.000); face_change −3.1 pp [−18.8, +12.5] (25 / 28 / 43; p = 0.784).
- success WM-V12c-DiT − WM-Ours52 over 96 roots: +7.3 pp [−3.1, +17.7] (17 / 10 / 69; p = 0.248); face_change +8.3 pp [−5.2, +20.8] (26 / 18 / 52; p = 0.291).
- success WM-V12c-DiT − WM-G3R52 over 96 roots: −1.0 pp [−11.5, +9.4] (12 / 13 / 71; p = 1.000); face_change −4.2 pp [−16.7, +8.3] (18 / 22 / 56; p = 0.636).
- success WM-V12c-DiT − WM-U52 over 96 roots: +14.6 pp [+6.2, +22.9] (17 / 3 / 76; p = 0.003); face_change +17.7 pp [+4.2, +31.2] (32 / 15 / 49; p = 0.019).
- success WM-V12c-DiT − sim over 96 roots: −34.4 pp [−45.8, −22.9] (5 / 38 / 53; p < 0.001); face_change −37.5 pp [−49.0, −26.0] (5 / 41 / 50; p < 0.001).
- success WM-V13-DiT − WM-V13 over 96 roots: −9.4 pp [−18.8, −1.0] (6 / 15 / 75; p = 0.078); face_change −9.4 pp [−22.9, +4.2] (19 / 28 / 49; p = 0.243).
- success WM-V13-DiT − WM-V12c over 96 roots: −11.5 pp [−21.9, −1.0] (8 / 19 / 69; p = 0.052); face_change −19.8 pp [−34.4, −5.2] (16 / 35 / 45; p = 0.011).
- success WM-V13-DiT − WM-Ours52 over 96 roots: −2.1 pp [−10.4, +6.2] (8 / 10 / 78; p = 0.815); face_change +2.1 pp [−11.5, +15.6] (23 / 21 / 52; p = 0.880).
- success WM-V13-DiT − WM-V12c-DiT over 96 roots: −9.4 pp [−19.8, +1.0] (9 / 18 / 69; p = 0.122); face_change −6.2 pp [−19.8, +7.3] (19 / 25 / 52; p = 0.451).
- success WM-V13-DiT − WM-U52 over 96 roots: +5.2 pp [−3.1, +13.5] (11 / 6 / 79; p = 0.332); face_change +11.5 pp [−3.1, +26.0] (31 / 20 / 45; p = 0.161). WM-V13-DiT − random: success +6.2 pp (p = 0.210), face_change +27.1 pp [+14.6, +39.6] (p < 0.001). WM-V13-DiT − sim: success −43.8 pp, face_change −43.8 pp (p < 0.001).
- success WM-Ours52-DiT − WM-Ours52 over 96 roots (final): +3.1 pp [−5.2, +11.5] (11 / 8 / 77; p = 0.648); face_change +9.4 pp [−3.1, +20.8] (22 / 13 / 61; p = 0.175). WM-Ours52-DiT − WM-V12c-DiT: success −4.2 pp (p = 0.557), face_change +1.0 pp (p = 1.000). WM-Ours52-DiT − WM-U52: success +10.4 pp [+1.0, +19.8] (p = 0.041), face_change +18.8 pp (p = 0.011). WM-Ours52-DiT − sim: success −38.5 pp, face_change −36.5 pp (p < 0.001).

Development panel (24 roots, every candidate simulated at every decision; the per-controller online regret is the stage-cost gap between the chosen candidate and the simulated best, in degrees):
| WM-Ours52 | 24 | 6 / 24 (25 %) | 7 / 24 | 12 / 24 (50 %) | 12 | 4 | 5 / 7 of 12 | 1 / 5 of 12 | 45.7 | 11.1 | 7.9 (5.8) | 278 | None 120, fixture 25, table 45 | 0.02 |
| WM-U52 | 24 | 3 / 24 (12 %) | 6 / 24 | 9 / 24 (38 %) | 9 | 6 | 3 / 3 of 12 | 0 / 6 of 12 | 55.0 | 9.1 | 7.3 (8.0) | 273 | None 122, fixture 23, table 31 | 0.02 |
| WM-V12c | 24 | 5 / 24 (21 %) | 7 / 24 | 14 / 24 (58 %) | 14 | 3 | 5 / 6 of 12 | 0 / 8 of 12 | 48.2 | 10.1 | 8.0 (5.6) | 334 | None 142, fixture 23, table 28 | 0.01 |
| WM-V13 | 24 | 4 / 24 (17 %) | 6 / 24 | 11 / 24 (46 %) | 11 | 9 | 4 / 5 of 12 | 0 / 6 of 12 | 53.8 | 8.6 | 7.1 (5.0) | 279 | None 88, fixture 24, table 58 | 0.01 |
| sim | 24 | 15 / 24 (62 %) | 23 / 24 | 23 / 24 (96 %) | 23 | 1 | 11 / 11 of 12 | 4 / 12 of 12 | 4.2 | 5.5 | 7.1 (5.3) | 297 | None 109, fixture 16, table 45 | – |

| selector | online regret of its own selector, mean (median) | decision states |
|---|---:|---:|
| WM-V12c-DiT | 37.4 (10.0) | 148 |
| WM-V13-DiT | 31.0 (3.9) | 166 |
| WM-Ours52-DiT | 96 | 16 / 96 (17 %) | 23 / 96 | 50 / 96 (52 %) | 48 | 23 | 14 / 22 of 48 | 2 / 28 of 48 | 45.7 | 9.1 | 7.5 (6.3) | 302 | None 446, edge 1, fixture 123, table 154 | 8.59 |
| WM-V12c (ensemble) | 25.2 (4.8) | 171 |
| WM-V13 (ensemble) | 29.6 (4.5) | 152 |
| WM-Ours52 (ensemble) | 26.4 (1.0) | 159 |
| WM-U52 (ensemble) | 27.0 (3.5) | 164 |

Reading: the DiT's offline advantage (§I.7–I.9: better rotation errors on every data set; §I.8: ranking regret 4.5° vs 6.5°) does not transfer to the closed loop, on any of the three data sets. V12c data: DiT 20 / 96 successes and 49 / 96 stable face changes against the ensemble's 22 / 62 (−2.1 / −13.5 pp, p = 0.085 for face changes), and 35 / 96 lost boxes against 15 / 96. V13 data: DiT 11 / 96 and 43 / 96 against the ensemble's 20 / 52 (−9.4 / −9.4 pp; p = 0.078 / 0.243), 22 lost against 20. Staged 5.2 data (final, 96 roots): DiT 16 / 96 successes and 50 / 96 face changes against the ensemble's 13 / 41 (+3.1 / +9.4 pp, n.s.). The DiT trained on the best-ranking data (V13, §I.8) is the worst closed-loop DiT, so same-start ranking on the sealed set does not predict closed-loop selection either. The extra losses of the V12c-data DiT are consistent with sampled-x0 predictions under-estimating how far large-motion candidates throw the box. On the development panel every DiT has a higher mean online regret than its ensemble counterpart (V12c data 37.4° vs 25.2°, V13 31.0° vs 29.6°, staged 27.8° vs 26.4°) and costs ≈ 11 s per decision on the CPU (8 samples × 150 candidates) against 0.01 s. The DiTs on the 5.3 data still beat the uniform-data ensemble and random by the ensembles' margins only for the V12c data (+14.6 pp success, +17.7 pp face changes vs WM-U52, p ≤ 0.019); the V13-data DiT does not (+5.2 / +11.5 pp, n.s.). Verdict: the model class changes the offline metrics but not the closed-loop success; the learned-selector ceiling in this panel (≈ 20–22 / 96 successes, 50–62 / 96 face changes) is unchanged and the gap to the privileged simulator selector (53 / 85) remains.
