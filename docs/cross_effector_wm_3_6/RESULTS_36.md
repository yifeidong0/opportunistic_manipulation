# Phase 3.6 results

Generated 2026-11-11 13:05 CET at commit `52277e34` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `ours36`; parents for the development ablations: ours36 -> ours36_w32, ours36_u -> ours36, ours36_e0 -> ours36_w32, ours36_e05 -> ours36_w32, ours36_nostage -> ours36_w32, ours36_legacyfilter -> ours36_w32, ours36_rand -> ours36_w32, pddm36 -> a2rk_ref, kpam36 -> a2rk_ref.

## Status

| set | controller | records | manifest | status |
|---|---|---|---|---|
| smoke | a2rk_ref | 13 | 288 | partial (13 of 288) |
| smoke | ours36_w32 | 14 | 288 | partial (14 of 288) |
| core | all other controllers | 0 | 1029 | pending |
| smoke | all other controllers | 0 | 288 | pending |
| cross_dev | all other controllers | 0 | 999 | pending |
| cross_test | all other controllers | 0 | 500 | pending |
| deploy | all other controllers | 0 | 256 | pending |
| catalog | all other controllers | 0 | 206 | pending |
| factorial | all other controllers | 0 | 864 | pending |


## 1. Per set and controller (counts over records present; a subset is never a full result)

**CORE36** (manifest 1029 trials):

pending (no records)

**SMOKE36** (manifest 288 trials):

| controller | success | Wilson 95 % CI | invalid starts | objects lost | timeouts (failed, no reason) | workspace stops | unsafe force | mean plan_ms | pending | status |
|---|---|---|---|---|---|---|---|---|---|---|
| a2rk_ref | 8/13 = 61.5 % | [35.5, 82.3] | 1 | 2 | 1 | 2 | 0 | 352 | 275 | partial (13 of 288) |
| ours36_w32 | 6/14 = 42.9 % | [21.4, 67.4] | 1 | 3 | 4 | 1 | 0 | 375 | 274 | partial (14 of 288) |

Pending (no records): kpam36, ours36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, pddm36


**CROSS_DEV36** (manifest 999 trials):

pending (no records)

**CROSS_TEST36** (manifest 500 trials):

pending (no records)

**DEPLOY36** (manifest 256 trials; deploy counts the records present per controller directory, see section 7 for the per-arm denominators):

pending (no records)

**CATALOG36** (manifest 206 trials):

pending (no records)

**FACTORIAL36** (manifest 864 trials; factorial ids are <base_id>__<cond> for the 3 derived conditions):

pending (no records)

## 2. CORE36: paired comparisons against the reference (a2rk_ref) on common trials

pending (no a2rk_ref records in CORE36)

## 3. SMOKE36 (development set; paired against a2rk_ref and against each variant's parent)

| controller | success | 95 % CI | objects lost | status |
|---|---|---|---|---|
| a2rk_ref | 8/13 = 61.5 % | [35.5, 82.3] | 2 | partial (13 of 288) |
| ours36_w32 | 6/14 = 42.9 % | [21.4, 67.4] | 3 | partial (14 of 288) |

Pending (no records): kpam36, ours36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, pddm36


**Paired ours36_w32 vs a2rk_ref (SMOKE36, 12 common trials):** ours36_w32 6/12 = 50.0 % vs a2rk_ref 7/12 = 58.3 %; Δ -8.3 pp; discordant 0/1; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_w32 1, a2rk_ref 2.

| by | level | n | ours36_w32 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 8 | 4/8 = 50.0 % | 5/8 = 62.5 % | -12.5 | 0/1 | 1.000 |
| context | none | 4 | 2/4 = 50.0 % | 2/4 = 50.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/face | 2 | 0/2 = 0.0 % | 0/2 = 0.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 5 | 5/5 = 100.0 % | 5/5 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 4 | 0/4 = 0.0 % | 1/4 = 25.0 % | -25.0 | 0/1 | 1.000 |
| family/stratum | reposition/None | 1 | 1/1 = 100.0 % | 1/1 = 100.0 % | +0.0 | 0/0 | 1.000 |


## 4. MPC36 filter counters (sums over records whose planner reports f_* counters)

| set | controller | records | proposed | prescore rej. | workspace rej. | sweep rej. | kin rej./seen | kept | fallback ws/sweep/kin | f_empty per trial | mean f_ms per call | edge hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smoke | ours36_w32 | 14 | 17405 | 0.8 % | 9.1 % | 0.0 % | 875/3660 | 2785 | 0/0/0 | 0.29 | 518 | 781 |


## 5. FACTORIAL36: effector (tool / bare) x fixture (low fixture / none), paired by base trial

pending (no factorial manifest or no factorial records)

## 6a. CROSS_TEST36 panels (task group x configuration under the frozen inner controller)

pending (no records)

## 6b. CROSS_DEV36 panels (task group x configuration under the frozen inner controller)

pending (no records)

## 7. DEPLOY36: selector arms on the common denominator (tasks where every arm has a record)

pending (results/phase_3_6/selection/plan.json absent)

## 8. CATALOG36: per tool success (every usable tool instance, grasps cycled)

pending (no catalog records)
