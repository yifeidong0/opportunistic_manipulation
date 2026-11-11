# Phase 3.6 results

Generated 2026-11-11 13:40 CET at commit `033164a1` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `ours36`; parents for the development ablations: ours36 -> ours36_w32, ours36_u -> ours36, ours36_e0 -> ours36_w32, ours36_e05 -> ours36_w32, ours36_nostage -> ours36_w32, ours36_legacyfilter -> ours36_w32, ours36_rand -> ours36_w32, pddm36 -> a2rk_ref, kpam36 -> a2rk_ref.

## Status

| set | controller | records | manifest | status |
|---|---|---|---|---|
| smoke | a2rk_ref | 90 | 288 | partial (90 of 288) |
| smoke | ours36_w32 | 87 | 288 | partial (87 of 288) |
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
| a2rk_ref | 47/90 = 52.2 % | [42.0, 62.2] | 18 | 18 | 16 | 7 | 1 | 395 | 198 | partial (90 of 288) |
| ours36_w32 | 46/87 = 52.9 % | [42.5, 63.0] | 16 | 10 | 29 | 1 | 0 | 393 | 201 | partial (87 of 288) |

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
| a2rk_ref | 47/90 = 52.2 % | [42.0, 62.2] | 18 | partial (90 of 288) |
| ours36_w32 | 46/87 = 52.9 % | [42.5, 63.0] | 10 | partial (87 of 288) |

Pending (no records): kpam36, ours36, ours36_e0, ours36_e05, ours36_legacyfilter, ours36_nostage, ours36_rand, ours36_u, pddm36


**Paired ours36_w32 vs a2rk_ref (SMOKE36, 87 common trials):** ours36_w32 46/87 = 52.9 % vs a2rk_ref 44/87 = 50.6 %; Δ +2.3 pp; discordant 4/2; exact McNemar p = 0.688.
Objects lost on the common trials: ours36_w32 10, a2rk_ref 18.

| by | level | n | ours36_w32 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 43 | 23/43 = 53.5 % | 25/43 = 58.1 % | -4.7 | 0/2 | 0.500 |
| context | none | 44 | 23/44 = 52.3 % | 19/44 = 43.2 % | +9.1 | 4/0 | 0.125 |
| family/stratum | reorientation/face | 24 | 5/24 = 20.8 % | 5/24 = 20.8 % | +0.0 | 1/1 | 1.000 |
| family/stratum | reorientation/yaw | 16 | 16/16 = 100.0 % | 16/16 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 27 | 5/27 = 18.5 % | 3/27 = 11.1 % | +7.4 | 3/1 | 0.625 |
| family/stratum | reposition/None | 20 | 20/20 = 100.0 % | 20/20 = 100.0 % | +0.0 | 0/0 | 1.000 |


## 4. MPC36 filter counters (sums over records whose planner reports f_* counters)

| set | controller | records | proposed | prescore rej. | workspace rej. | sweep rej. | kin rej./seen | kept | fallback ws/sweep/kin | f_empty per trial | mean f_ms per call | edge hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smoke | ours36_w32 | 86 | 100492 | 0.8 % | 5.5 % | 0.0 % | 5060/22154 | 17094 | 0/0/0 | 0.07 | 604 | 3692 |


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
