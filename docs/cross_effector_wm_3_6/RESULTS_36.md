# Phase 3.6 results

Generated 2026-11-11 15:26 CET at commit `1b5edff9` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `ours36`; parents for the development ablations: ours36 -> ours36_w32, ours36_u -> ours36, ours36_e0 -> ours36_w32, ours36_e05 -> ours36_w32, ours36_nostage -> ours36_w32, ours36_legacyfilter -> ours36_w32, ours36_rand -> ours36_w32, pddm36 -> a2rk_ref, kpam36 -> a2rk_ref.

## Status

| set | controller | records | manifest | status |
|---|---|---|---|---|
| smoke | a2rk_ref | 288 | 288 | final |
| smoke | ours36 | 44 | 288 | partial (44 of 288) |
| smoke | ours36_e0 | 44 | 288 | partial (44 of 288) |
| smoke | ours36_legacyfilter | 48 | 288 | partial (48 of 288) |
| smoke | ours36_nostage | 47 | 288 | partial (47 of 288) |
| smoke | ours36_u | 45 | 288 | partial (45 of 288) |
| smoke | ours36_w32 | 288 | 288 | final |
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
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 38 | 68 | 75 | 22 | 1 | 407 | 0 | final |
| ours36 | 20/44 = 45.5 % | [31.7, 59.9] | 9 | 8 | 15 | 0 | 1 | 398 | 244 | partial (44 of 288) |
| ours36_e0 | 20/44 = 45.5 % | [31.7, 59.9] | 11 | 8 | 16 | 0 | 0 | 477 | 244 | partial (44 of 288) |
| ours36_legacyfilter | 23/48 = 47.9 % | [34.5, 61.7] | 10 | 3 | 17 | 3 | 2 | 446 | 240 | partial (48 of 288) |
| ours36_nostage | 20/47 = 42.6 % | [29.5, 56.7] | 10 | 5 | 20 | 1 | 1 | 431 | 241 | partial (47 of 288) |
| ours36_u | 24/45 = 53.3 % | [39.1, 67.1] | 11 | 6 | 15 | 0 | 0 | 387 | 243 | partial (45 of 288) |
| ours36_w32 | 127/288 = 44.1 % | [38.5, 49.9] | 39 | 37 | 120 | 3 | 0 | 394 | 0 | final |

Pending (no records): kpam36, ours36_e05, ours36_rand, pddm36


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
| a2rk_ref | 121/288 = 42.0 % | [36.5, 47.8] | 68 | final |
| ours36 | 20/44 = 45.5 % | [31.7, 59.9] | 8 | partial (44 of 288) |
| ours36_e0 | 20/44 = 45.5 % | [31.7, 59.9] | 8 | partial (44 of 288) |
| ours36_legacyfilter | 23/48 = 47.9 % | [34.5, 61.7] | 3 | partial (48 of 288) |
| ours36_nostage | 20/47 = 42.6 % | [29.5, 56.7] | 5 | partial (47 of 288) |
| ours36_u | 24/45 = 53.3 % | [39.1, 67.1] | 6 | partial (45 of 288) |
| ours36_w32 | 127/288 = 44.1 % | [38.5, 49.9] | 37 | final |

Pending (no records): kpam36, ours36_e05, ours36_rand, pddm36


**Paired ours36 vs a2rk_ref (SMOKE36, 44 common trials):** ours36 20/44 = 45.5 % vs a2rk_ref 22/44 = 50.0 %; Δ -4.5 pp; discordant 1/3; exact McNemar p = 0.625.
Objects lost on the common trials: ours36 8, a2rk_ref 11.

| by | level | n | ours36 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 28 | 14/28 = 50.0 % | 16/28 = 57.1 % | -7.1 | 1/3 | 0.625 |
| context | none | 16 | 6/16 = 37.5 % | 6/16 = 37.5 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/face | 11 | 1/11 = 9.1 % | 1/11 = 9.1 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 7/8 = 87.5 % | 8/8 = 100.0 % | -12.5 | 0/1 | 1.000 |
| family/stratum | repose/face | 15 | 2/15 = 13.3 % | 3/15 = 20.0 % | -6.7 | 1/2 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36 vs ours36_w32 (SMOKE36, parent, 44 common trials):** ours36 20/44 = 45.5 % vs ours36_w32 22/44 = 50.0 %; Δ -4.5 pp; discordant 1/3; exact McNemar p = 0.625.
Objects lost on the common trials: ours36 8, ours36_w32 6.

| by | level | n | ours36 | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 28 | 14/28 = 50.0 % | 15/28 = 53.6 % | -3.6 | 1/2 | 1.000 |
| context | none | 16 | 6/16 = 37.5 % | 7/16 = 43.8 % | -6.2 | 0/1 | 1.000 |
| family/stratum | reorientation/face | 11 | 1/11 = 9.1 % | 1/11 = 9.1 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 7/8 = 87.5 % | 8/8 = 100.0 % | -12.5 | 0/1 | 1.000 |
| family/stratum | repose/face | 15 | 2/15 = 13.3 % | 3/15 = 20.0 % | -6.7 | 1/2 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_e0 vs a2rk_ref (SMOKE36, 44 common trials):** ours36_e0 20/44 = 45.5 % vs a2rk_ref 22/44 = 50.0 %; Δ -4.5 pp; discordant 0/2; exact McNemar p = 0.500.
Objects lost on the common trials: ours36_e0 8, a2rk_ref 11.

| by | level | n | ours36_e0 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 28 | 15/28 = 53.6 % | 16/28 = 57.1 % | -3.6 | 0/1 | 1.000 |
| context | none | 16 | 5/16 = 31.2 % | 6/16 = 37.5 % | -6.2 | 0/1 | 1.000 |
| family/stratum | reorientation/face | 11 | 1/11 = 9.1 % | 1/11 = 9.1 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 7/8 = 87.5 % | 8/8 = 100.0 % | -12.5 | 0/1 | 1.000 |
| family/stratum | repose/face | 15 | 2/15 = 13.3 % | 3/15 = 20.0 % | -6.7 | 0/1 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_e0 vs ours36_w32 (SMOKE36, parent, 44 common trials):** ours36_e0 20/44 = 45.5 % vs ours36_w32 22/44 = 50.0 %; Δ -4.5 pp; discordant 0/2; exact McNemar p = 0.500.
Objects lost on the common trials: ours36_e0 8, ours36_w32 6.

| by | level | n | ours36_e0 | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 28 | 15/28 = 53.6 % | 15/28 = 53.6 % | +0.0 | 0/0 | 1.000 |
| context | none | 16 | 5/16 = 31.2 % | 7/16 = 43.8 % | -12.5 | 0/2 | 0.500 |
| family/stratum | reorientation/face | 11 | 1/11 = 9.1 % | 1/11 = 9.1 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 7/8 = 87.5 % | 8/8 = 100.0 % | -12.5 | 0/1 | 1.000 |
| family/stratum | repose/face | 15 | 2/15 = 13.3 % | 3/15 = 20.0 % | -6.7 | 0/1 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_legacyfilter vs a2rk_ref (SMOKE36, 48 common trials):** ours36_legacyfilter 23/48 = 47.9 % vs a2rk_ref 23/48 = 47.9 %; Δ +0.0 pp; discordant 0/0; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_legacyfilter 3, a2rk_ref 11.

| by | level | n | ours36_legacyfilter | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 29 | 17/29 = 58.6 % | 17/29 = 58.6 % | +0.0 | 0/0 | 1.000 |
| context | none | 19 | 6/19 = 31.6 % | 6/19 = 31.6 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/face | 12 | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 9 | 9/9 = 100.0 % | 9/9 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 17 | 3/17 = 17.6 % | 3/17 = 17.6 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_legacyfilter vs ours36_w32 (SMOKE36, parent, 48 common trials):** ours36_legacyfilter 23/48 = 47.9 % vs ours36_w32 23/48 = 47.9 %; Δ +0.0 pp; discordant 1/1; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_legacyfilter 3, ours36_w32 6.

| by | level | n | ours36_legacyfilter | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 29 | 17/29 = 58.6 % | 16/29 = 55.2 % | +3.4 | 1/0 | 1.000 |
| context | none | 19 | 6/19 = 31.6 % | 7/19 = 36.8 % | -5.3 | 0/1 | 1.000 |
| family/stratum | reorientation/face | 12 | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 9 | 9/9 = 100.0 % | 9/9 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 17 | 3/17 = 17.6 % | 3/17 = 17.6 % | +0.0 | 1/1 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_nostage vs a2rk_ref (SMOKE36, 47 common trials):** ours36_nostage 20/47 = 42.6 % vs a2rk_ref 23/47 = 48.9 %; Δ -6.4 pp; discordant 0/3; exact McNemar p = 0.250.
Objects lost on the common trials: ours36_nostage 5, a2rk_ref 11.

| by | level | n | ours36_nostage | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 29 | 14/29 = 48.3 % | 17/29 = 58.6 % | -10.3 | 0/3 | 0.250 |
| context | none | 18 | 6/18 = 33.3 % | 6/18 = 33.3 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/face | 12 | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 9 | 9/9 = 100.0 % | 9/9 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 16 | 0/16 = 0.0 % | 3/16 = 18.8 % | -18.8 | 0/3 | 0.250 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_nostage vs ours36_w32 (SMOKE36, parent, 47 common trials):** ours36_nostage 20/47 = 42.6 % vs ours36_w32 23/47 = 48.9 %; Δ -6.4 pp; discordant 0/3; exact McNemar p = 0.250.
Objects lost on the common trials: ours36_nostage 5, ours36_w32 6.

| by | level | n | ours36_nostage | ours36_w32 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 29 | 14/29 = 48.3 % | 16/29 = 55.2 % | -6.9 | 0/2 | 0.500 |
| context | none | 18 | 6/18 = 33.3 % | 7/18 = 38.9 % | -5.6 | 0/1 | 1.000 |
| family/stratum | reorientation/face | 12 | 1/12 = 8.3 % | 1/12 = 8.3 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 9 | 9/9 = 100.0 % | 9/9 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 16 | 0/16 = 0.0 % | 3/16 = 18.8 % | -18.8 | 0/3 | 0.250 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_u vs a2rk_ref (SMOKE36, 45 common trials):** ours36_u 24/45 = 53.3 % vs a2rk_ref 24/45 = 53.3 %; Δ +0.0 pp; discordant 2/2; exact McNemar p = 1.000.
Objects lost on the common trials: ours36_u 6, a2rk_ref 10.

| by | level | n | ours36_u | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 29 | 16/29 = 55.2 % | 17/29 = 58.6 % | -3.4 | 1/2 | 1.000 |
| context | none | 16 | 8/16 = 50.0 % | 7/16 = 43.8 % | +6.2 | 1/0 | 1.000 |
| family/stratum | reorientation/face | 10 | 1/10 = 10.0 % | 1/10 = 10.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 8/8 = 100.0 % | 8/8 = 100.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 15 | 3/15 = 20.0 % | 3/15 = 20.0 % | +0.0 | 2/2 | 1.000 |
| family/stratum | reposition/None | 12 | 12/12 = 100.0 % | 12/12 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_u vs ours36 (SMOKE36, parent, 43 common trials):** ours36_u 22/43 = 51.2 % vs ours36 20/43 = 46.5 %; Δ +4.7 pp; discordant 2/0; exact McNemar p = 0.500.
Objects lost on the common trials: ours36_u 6, ours36 8.

| by | level | n | ours36_u | ours36 | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 28 | 15/28 = 53.6 % | 14/28 = 50.0 % | +3.6 | 1/0 | 1.000 |
| context | none | 15 | 7/15 = 46.7 % | 6/15 = 40.0 % | +6.7 | 1/0 | 1.000 |
| family/stratum | reorientation/face | 10 | 1/10 = 10.0 % | 1/10 = 10.0 % | +0.0 | 0/0 | 1.000 |
| family/stratum | reorientation/yaw | 8 | 8/8 = 100.0 % | 7/8 = 87.5 % | +12.5 | 1/0 | 1.000 |
| family/stratum | repose/face | 15 | 3/15 = 20.0 % | 2/15 = 13.3 % | +6.7 | 1/0 | 1.000 |
| family/stratum | reposition/None | 10 | 10/10 = 100.0 % | 10/10 = 100.0 % | +0.0 | 0/0 | 1.000 |


**Paired ours36_w32 vs a2rk_ref (SMOKE36, 288 common trials):** ours36_w32 127/288 = 44.1 % vs a2rk_ref 121/288 = 42.0 %; Δ +2.1 pp; discordant 14/8; exact McNemar p = 0.286.
Objects lost on the common trials: ours36_w32 37, a2rk_ref 68.

| by | level | n | ours36_w32 | a2rk_ref | Δ pp | discordant A/B | McNemar p |
|---|---|---|---|---|---|---|---|
| context | low | 144 | 61/144 = 42.4 % | 61/144 = 42.4 % | +0.0 | 5/5 | 1.000 |
| context | none | 144 | 66/144 = 45.8 % | 60/144 = 41.7 % | +4.2 | 9/3 | 0.146 |
| family/stratum | reorientation/face | 96 | 17/96 = 17.7 % | 14/96 = 14.6 % | +3.1 | 6/3 | 0.508 |
| family/stratum | reorientation/yaw | 48 | 46/48 = 95.8 % | 46/48 = 95.8 % | +0.0 | 0/0 | 1.000 |
| family/stratum | repose/face | 96 | 16/96 = 16.7 % | 13/96 = 13.5 % | +3.1 | 8/5 | 0.581 |
| family/stratum | reposition/None | 48 | 48/48 = 100.0 % | 48/48 = 100.0 % | +0.0 | 0/0 | 1.000 |


## 4. MPC36 filter counters (sums over records whose planner reports f_* counters)

| set | controller | records | proposed | prescore rej. | workspace rej. | sweep rej. | kin rej./seen | kept | fallback ws/sweep/kin | f_empty per trial | mean f_ms per call | edge hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| smoke | ours36 | 44 | 54100 | 0.8 % | 9.4 % | 0.0 % | 1779/11171 | 9392 | 0/0/0 | 0.61 | 616 | 3019 |
| smoke | ours36_e0 | 44 | 51703 | 0.8 % | 7.2 % | 0.0 % | 2489/11550 | 9061 | 0/0/0 | 1.57 | 704 | 0 |
| smoke | ours36_legacyfilter | 48 | 53200 | 0.0 % | 0.0 % | 0.1 % | 3815/14252 | 10549 | 0/0/8 | 0.02 | 972 | 2978 |
| smoke | ours36_nostage | 47 | 59119 | 0.8 % | 6.6 % | 0.0 % | 2922/12963 | 10041 | 0/0/0 | 0.11 | 731 | 1594 |
| smoke | ours36_u | 45 | 49181 | 0.8 % | 10.2 % | 0.0 % | 1626/10385 | 8759 | 0/0/0 | 0.91 | 666 | 1989 |
| smoke | ours36_w32 | 287 | 364725 | 0.8 % | 6.5 % | 0.1 % | 21706/86546 | 64840 | 0/0/0 | 0.66 | 638 | 16171 |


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
