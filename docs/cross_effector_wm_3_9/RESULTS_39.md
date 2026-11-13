# Phase 3.9 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-14 00:55 CET. Status legend: FINAL, PARTIAL (n of N), PENDING, FAILED.

## 1. Benchmark FULL39 (FINAL, MANIFEST_39_full.json, scripts/v39/manifest39.py)
521 fresh trials (36 cells × 15 draws, salt :39; 19 thin-upright goals removed before any outcome). DEV39 = 180 (5 per cell by sha256(id + ":39dev")); LOCKED39 = 341, untouched. DEV39 marginals: fixtures none 60 / low_wall 45 / low_step 37 / low_block 28 / low_rail 10; heights 0 mm 60 / 2 mm 33 / 5 mm 36 / 8 mm 31 / 10 mm 20; strata reorientation/yaw 31, reorientation/face 29, repose/yaw 33, repose/face 27, reposition 60; 36 objects, 20 tools, 118 distinct grasps (G39-new 124 trials, CATALOG_35 40, reference 16). Randomized physics (min / median / max over DEV39): object mass 0.01 / 0.18 / 3.22 kg; density 152 / 412 / ≈ 1,000 kg/m³; scale, frictions as drawn (PLAN §2 ranges).

## 2. Grasp bank G39 (FINAL, CATALOG_39.json)
233 grasps on the 20 core tools (CATALOG_35's 76 plus 157 new), families A-handle, T-handle, T-head, A-head, T-mid; sugar box and tomato soup can have one feasible family (7 and 10 grasps).

## 3. Play P39 — PENDING
## 4. Models — PENDING
## 5. DEV39 evaluations — PENDING
## 6. LOCKED39 final comparison — PENDING
