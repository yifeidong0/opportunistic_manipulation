# Phase 3.10 — Results (machine-checked numbers; every row names its denominator and status)

Updated: 2026-11-17 08:55 CET. Status legend: FINAL, PARTIAL (n of N), PENDING, FAILED. Physics: every Phase 3.10 number uses convex-decomposition collision (OPLAY_OBJ_COLLISION=decomp, asserted by scripts/v310/eval310.py); no Phase 3.9 hull-physics number is pooled with them.

## 0. Pre-registration (written 13:29, before any development result of a Phase 3.10 controller)
- **Panels.** DEV310 (108 trials, 3 per cell of the 36-cell generator, salt ':310') + DEVFACE310 (71 support-face-change trials, salt ':310face'): development; the primary development stratum is the 102 face-change trials of both. HOLD310 (177 trials, 5 per cell): untouched until Gate D, evaluated once. SMOKE310 (36) and SPARE310 (27): smoke and videos only. TRAIN310 (295, training objects and tools only): counterfactual training roots, never evaluated.
- **Arms.** anchor310 = the frozen Phase 3.9 controller ours39 unchanged (corrected geometry); flat310 = anchor without the macro model in the route step (L1 imagination on every route candidate, no uncertainty gate); oracle310 = PRIVILEGED same-pool route ranking by simulated outcomes; ours310 = anchor with the macro model fine-tuned on corrected-geometry counterfactual candidate sets with a ranking-consistency loss; ours310_ft = the same fine-tuning without the ranking loss (ablation).
- **Gate B (offline, held-out CF310 roots).** ours310's macro model improves same-state top-1 regret and top-2 recall of the measured-best candidate over the anchor's macro model.
- **Gate C (closed loop, development).** Primary contrast: ours310 vs anchor310, settled success on the 102 face-change development trials, exact two-sided McNemar on paired trials, seed 0. Promotion requires more face-change successes than anchor310 and object loss on all 179 development trials not higher than anchor310's by more than 3 percentage points (non-inferiority margin). Oracle gap closure (ours − anchor) / (oracle − anchor) on face trials, reported only if oracle > anchor.
- **Gate D (holdout, once).** The configuration frozen after Gate C (ours310 if promoted, otherwise reported as not promoted) vs anchor310 on HOLD310, seeds 0 and 1; primary: settled success over both seeds, trial-clustered exact sign-flip test; secondary: face-change subset; oracle310 seed 0 on HOLD310 face-change trials as a diagnostic. No optional stopping; complete and partial denominators reported.
- **Addendum (16:20, after Gate B, before Gate C; at this time ours310 had 18 of 102 face-change records, 3 successes of 14 valid, seen in the progress table).** (i) Secondary development arm mpc310 (anchor310 without the route step) on the 102 face-change trials, contrast vs anchor310 with the same test; it does not enter the promotion rule. (ii) Gate D arms fixed now, whatever Gate C shows: anchor310 and ours310 on all 177 HOLD310 trials, seeds 0 and 1 (if ours310 is not promoted, its holdout result is reported as a replication of the development verdict, not as a promoted configuration); oracle310 seed 0 on the HOLD310 face-change trials; mpc310 seed 0 on all HOLD310 trials (secondary). Same tests as above; no other holdout run.
## 1. Gate A — corrected physical and evaluation contracts (FINAL, 13:27)
### 1.1 Object geometry (scripts/v310/geom_audit310.py → results/phase_3_10/audit/geom_audit310.json)
All 36 benchmark objects of Phases 3.5–3.9 collide as convex pieces (7 YCB from ManiSkill's decomposed collision meshes, 29 scanned objects decomposed with CoACD, 1–32 pieces); no object falls back to a single hull. A PhysX raycast probe on the simulator's own collision shapes (object upright on the table, 11 × 11 downward rays over its footprint, decomposition scene vs legacy one-hull scene) finds openings or top-surface concavity reachable from above on 24 objects (≥ 5 mm below the hull surface on ≥ 3 % of the rays); for the plant pot 117 of 121 rays enter the cavity, up to 84 mm below the hull rim. The geometric multi-body rule (scan surface splits into ≥ 2 separated bodies, each ≥ 5 % of 60,000 surface samples) excludes one scan (three separated bodies: 72 %, 15 %, 12 %); it is not drawn in any Phase 3.10 panel. Mass rule: density × decomposition volume (Phase 3.9: × hull volume); at equal density the new mass is 0.24–1.12 × the old one (median 0.94; the smallest ratios are the hollow figures and the pot).
### 1.2 Table, workspace and edge routes (code audit)
The table is a 2 m × 2 m box (top at z = 0) under the whole workspace; an object counts as lost when |x| or |y| exceeds 0.42 m, and the TCP must stay in x ∈ [−0.42, 0.18] m, y ∈ [−0.36, 0.36] m. The physical table edge (±1 m) is out of reach, and the 0.42 m loss boundary is not a table edge. Table-edge flipping therefore needs a declared finite-table scene identical across arms; it was **not implemented** in this run (scope decision, §10).
### 1.3 Exact-state restore (scripts/v310/restore310.py → results/phase_3_10/audit/restore310*.json)
| check | result |
|---|---|
| restored measurement vs saved (object pose and twist, TCP, joints, tool pose) | identical (max difference 0) on 6 / 6 states |
| same candidate pool executed twice from the restored state (4 states, 64 candidates) | 14 / 64 differ by > 10 e38 units (e38 = goal error, deg + 600 × m), 5 / 64 change endpoint label, 8 / 64 change the face-change label |
| … with a one-tick primer / a contact-breaking primer (object lifted 1 m for one tick) / PhysX pack-unpack / sleeping disabled | no improvement (identical outcomes 5 / 16, 3 / 16, 6 / 16, 5 / 16 on the hardest state) |
| closed-loop evaluation from reset, repeated in a second process (anchor310, 2 trials) | identical (same success tick 92 and 507, same final errors) |
| shadow audit (every route pool executed and restored inside a closed-loop run) | perturbs the rest of the run: 1 of 2 smoke trials changed outcome |

Reading: the saved state does not capture all simulator/controller state that a contact-rich rollout depends on (cause not identified; contact caches, sleep counters and the controller target are excluded by the tests above). Evaluation records are reproducible, but every same-state quantity — the oracle's ranking, shadow audits and counterfactual labels — is a single sample of a history-dependent outcome. Phase 3.10 therefore reports oracle310 as a noisy single-sample oracle, measures label noise at scale (CF310 test-retest, §3), and does not use shadow-audited runs for the paired closed-loop contrasts.

## 2. Development panel (FINAL, 22:12; scripts/v310/anal310.py → results/phase_3_10/analysis/summary310.json)
Validity (the Phase 3.9 rule, unchanged): a start is flagged when the object is not settled, drifts > 1.5 cm or > 8° before the robot's first contact, or starts closer to the goal than 45° (rotation-scored goals) or 7.5 cm (position-scored goals; fixed thresholds from Phase 2.10, 1.5 × its 30° / 5 cm tolerances; the success tolerance here is 30° / 3 cm). The proximity part flags the same repose trials for every arm; the drift part depends on the arm (the time before first contact differs), so 1–3 trials per arm change flag. Paired contrasts therefore use the trials valid under both arms, and the same contrast over every trial with both records (no exclusion) is reported next to it.

(generated from summary310.json, updated 2026-11-16 22:12)

**dev_face** (102 trials)

| arm | status | settled successes / valid | object lost / valid | successes / all records | failure classes (valid trials) |
|---|---|---|---|---|---|
| anchor310 (frozen Phase 3.9 controller) | FINAL | 27 / 87 | 13 | 32 / 102 | partial progress 29, no progress 16, lost 13, workspace stop 1, unsafe force 1 |
| mpc310 (no route step) | FINAL | 25 / 88 | 17 | 32 / 102 | partial progress 29, no progress 16, lost 17, workspace stop 1 |
| flat310 (no macro-model shortlist) | FINAL | 18 / 87 | 20 | 21 / 102 | partial progress 32, no progress 16, lost 20, workspace stop 1 |
| ours310_ft (fine-tuned, physical loss) | FINAL | 18 / 86 | 19 | 23 / 102 | partial progress 33, no progress 15, lost 19, workspace stop 1 |
| ours310 (fine-tuned + ranking loss) | FINAL | 19 / 88 | 15 | 24 / 102 | partial progress 37, no progress 17, lost 15 |
| oracle310 (PRIVILEGED simulated ranking of the same pool) | FINAL | 26 / 87 | 20 | 31 / 102 | partial progress 26, no progress 14, lost 20, unsafe force 1 |

| contrast vs anchor310 (exact two-sided McNemar) | trials valid under both | anchor / arm successes | arm-only / anchor-only | p | all records: trials, arm-only / anchor-only, p |
|---|---|---|---|---|---|
| mpc310 | 87 | 27 / 25 | 4 / 6 | 0.75 | 102, 6 / 6, 1.00 |
| flat310 | 86 | 27 / 18 | 3 / 12 | 0.035 | 102, 5 / 16, 0.027 |
| ours310_ft | 85 | 27 / 18 | 2 / 11 | 0.022 | 102, 3 / 12, 0.035 |
| ours310 | 87 | 27 / 19 | 2 / 10 | 0.039 | 102, 4 / 12, 0.077 |
| oracle310 | 85 | 26 / 25 | 9 / 10 | 1.00 | 102, 11 / 12, 1.00 |

**dev_nonface** (77 trials)

| arm | status | settled successes / valid | object lost / valid | successes / all records | failure classes (valid trials) |
|---|---|---|---|---|---|
| anchor310 (frozen Phase 3.9 controller) | FINAL | 58 / 65 | 0 | 69 / 77 | partial progress 6, unsafe force 1 |
| ours310 (fine-tuned + ranking loss) | FINAL | 54 / 67 | 0 | 63 / 77 | partial progress 9, workspace stop 2, unsafe force 2 |

| contrast vs anchor310 (exact two-sided McNemar) | trials valid under both | anchor / arm successes | arm-only / anchor-only | p | all records: trials, arm-only / anchor-only, p |
|---|---|---|---|---|---|
| ours310 | 65 | 58 / 53 | 2 / 7 | 0.18 | 77, 3 / 9, 0.15 |

**dev_all** (179 trials)

| arm | status | settled successes / valid | object lost / valid | successes / all records | failure classes (valid trials) |
|---|---|---|---|---|---|
| anchor310 (frozen Phase 3.9 controller) | FINAL | 85 / 152 | 13 | 101 / 179 | partial progress 35, no progress 16, lost 13, workspace stop 1, unsafe force 2 |
| mpc310 (no route step) | PARTIAL 102 / 179 | 25 / 88 | 17 | 32 / 102 | partial progress 29, no progress 16, lost 17, workspace stop 1 |
| flat310 (no macro-model shortlist) | PARTIAL 102 / 179 | 18 / 87 | 20 | 21 / 102 | partial progress 32, no progress 16, lost 20, workspace stop 1 |
| ours310_ft (fine-tuned, physical loss) | PARTIAL 102 / 179 | 18 / 86 | 19 | 23 / 102 | partial progress 33, no progress 15, lost 19, workspace stop 1 |
| ours310 (fine-tuned + ranking loss) | FINAL | 73 / 155 | 15 | 87 / 179 | partial progress 46, no progress 17, lost 15, workspace stop 2, unsafe force 2 |
| oracle310 (PRIVILEGED simulated ranking of the same pool) | PARTIAL 102 / 179 | 26 / 87 | 20 | 31 / 102 | partial progress 26, no progress 14, lost 20, unsafe force 1 |

| contrast vs anchor310 (exact two-sided McNemar) | trials valid under both | anchor / arm successes | arm-only / anchor-only | p | all records: trials, arm-only / anchor-only, p |
|---|---|---|---|---|---|
| mpc310 | 87 | 27 / 25 | 4 / 6 | 0.75 | 102, 6 / 6, 1.00 |
| flat310 | 86 | 27 / 18 | 3 / 12 | 0.035 | 102, 5 / 16, 0.027 |
| ours310_ft | 85 | 27 / 18 | 2 / 11 | 0.022 | 102, 3 / 12, 0.035 |
| ours310 | 152 | 85 / 72 | 4 / 17 | 0.007 | 179, 7 / 21, 0.013 |
| oracle310 | 85 | 26 / 25 | 9 / 10 | 1.00 | 102, 11 / 12, 1.00 |

Reading (all development panels FINAL, 22:12). Removing the macro-model shortlist hurts (flat310 3 wins / 12 losses against the anchor, p = 0.035; objects lost 20 vs 13 of 87 valid). Removing the route step entirely costs little on face changes (mpc310 4 / 6, p = 0.75; 25 vs 27 of 87), so in this geometry the anchor's routes add at most a few face-change successes over its MPC alone, and badly ranked routes (flat310) do harm. The privileged same-pool oracle ties the anchor (9 / 10) and loses more objects (20 vs 13). Both fine-tuned macro models trail the anchor on face changes (ours310 2 / 10, p = 0.039; ours310_ft 2 / 11, p = 0.022), and ours310 also trails on the 77 non-face trials (2 / 7, p = 0.18; 53 vs 58 of 65), giving 4 / 17 over all 179 trials (p = 0.007). The drop comes with more partial-progress timeouts (46 vs 35 valid trials), not with fewer contacts. Under corrected geometry and single-sample labels (§1.3), better ranking of the existing route pool has shown no closed-loop headroom (§5, §8 explain why). Change since 18:05: the fine-tuned, oracle and mpc310 face panels and both non-face panels completed; 6 anchor non-face trials had been skipped by a duplicate job name in jobs/q310_dev.txt and were re-run at 22:07 under unique names (jobs/q310_fix.txt; same command, seed and code).

## 3. Counterfactual candidate sets CF310 (FINAL, 15:43)
295 / 295 training roots (training objects and tools only); 1608 same-state groups, 14,296 executed route candidates, 12,628 archived states, 741,418 charged simulation ticks (20.6 simulated hours at 10 Hz); 1294 candidate executions changed the support face. Next-node rule used: best child 734, uniform global reset 526, least visited 306. Test-retest: 2863 candidates executed twice from the same saved state; 76 (2.7 %) differ by > 10 e38 units, 34 change endpoint label, 34 change the face-change label — at archived play states the labels are far more reproducible than at trial start states (14 / 64, §1.3).

## 4. Gate B — same-state route ranking on held-out CF310 roots (FINAL, 15:53; NOT MET)
Validation: the CF310 groups of the 20 % of training roots held out by sha256(trial) % 5 == 0 (176 groups with ≥ 3 candidates and a measured score spread ≥ 1). Score = e38 goal error of the settled pose (degrees of rotation error when rotation is scored + 600 × metres of planar position error when position is scored, so 1 cm = 6 units and the 30° / 3 cm tolerances are 30 / 18 units; plus 30 for a lost, aborted, unsafe, timed-out or no-contact endpoint), predicted for the model's choice and measured for every candidate; regret = measured score of the model's top choice − measured best in the group. The ranking loss itself trains on the tolerance-normalised pose distance (METHOD §ours310). (Corrected 16:25: this line had called the score tolerance-normalised.) scripts/v310/train310_l2.py → results/phase_3_10/analysis/gateB310.json.
| macro model | top-1 regret (mean / median) | top-1 recall | top-2 recall | Spearman ρ |
|---|---|---|---|---|
| random choice | 25.4 | 0.13 | — | — |
| anchor's model (38b_all_s0, Phase 3.8 play data) | 16.6 / 5.8 | 0.28 | 0.48 | 0.36 |
| fine-tuned on CF310, physical loss only (310_ft_s0) | 15.1 / 5.6 | 0.26 | 0.47 | 0.36 |
| fine-tuned on CF310 + ranking loss (310_rank_s0) | 15.9 / 7.4 | 0.25 | 0.46 | 0.37 |

Paired over the same 176 groups (regret difference vs the anchor's model; 10,000 bootstrap resamples of groups; two-sided sign-flip test): 310_ft_s0 −1.4 (95 % interval −4.6 to +1.6, p = 0.38; better in 50 groups, worse in 50, tied in 76); 310_rank_s0 −0.7 (−4.6 to +3.3, p = 0.73; 54 / 56 / 66). Gate B requires lower regret **and** higher top-2 recall; both fine-tuned models have lower mean regret within noise and slightly lower top-2 recall, so the gate is not met. Training: 30 epochs from 38b_all_s0 on 12,431 training rows (1865 validation rows; 257 of the 295 roots contributed at least one group), ft 46 s and rank 245 s on GPU; the ranking loss fell from 0.91 to 0.47 on training pairs without a validation gain. Per the pre-registration the closed-loop arms ours310 and ours310_ft still run (Gate C), and the result is reported as not promoted offline. 

**Why Gate B fails — diagnostics (FINAL, 16:11; results/phase_3_10/analysis/gateB310_diag_{val,train}.json).**
| macro model | held-out groups (176): regret / top-2 recall | training groups (1108): regret / top-2 recall / Spearman ρ |
|---|---|---|
| anchor's model 38b_all_s0 | 16.6 / 0.48 | 19.4 / 0.41 / 0.34 |
| physical loss, all training roots (310_ft_s0) | 15.1 / 0.47 | 13.7 / 0.50 / 0.50 |
| … second seed (310_ft_s1) | 15.8 / 0.46 | — |
| … half of the training roots (310_ft_f50_s0) | 14.2 / 0.45 | — |
| … a quarter of the training roots (310_ft_f25_s0) | 14.7 / 0.51 | — |
| + ranking loss (310_rank_s0) | 15.9 / 0.46 | 9.3 / 0.61 / 0.65 |

Reading: the fine-tuned models learn to rank candidates on the start states they were trained on (the ranking-loss model halves the anchor model's training-group regret and doubles its Spearman correlation) but this does not transfer to held-out start states, and held-out regret does not improve from a quarter to all of the training roots (14.7, 14.2, 15.1; the two seeds of the full-data model differ by 0.7). The counterfactual data as collected (≈ 200 training roots, ≈ 8 candidates per state, single-sample labels) supports memorising per-scene outcomes, not a ranking that generalises across scenes; more data of the same kind is unlikely to change that.

## 5. Route-pool coverage (offline, CF310 measured outcomes; FINAL, 16:08; scripts/v310/cover310.py → results/phase_3_10/analysis/cover310.json)
For every same-state group the question is whether **any** executed candidate of the deployed route pool ends within the goal tolerance (settled pose; rotation within tol_deg when scored, planar position within tol_m when scored, no failure endpoint), i.e. whether perfect ranking of that pool could finish the task in one route.
| goal type of the training root | groups at the root state: any candidate within tolerance | all explored groups: any within tolerance | roots whose explored tree (6 decisions) reaches tolerance anywhere |
|---|---|---|---|
| support-face change | 3 / 85 | 49 / 489 | 19 / 86 |
| yaw reorientation | 2 / 42 | 64 / 246 | 25 / 42 |
| repose (position + yaw) | 3 / 38 | 38 / 202 | 22 / 38 |
| reposition | 21 / 90 | 192 / 529 | 71 / 91 |

At a face-change start state the measured-best route improves the goal cost at all in 43 of 85 groups and reaches tolerance in 3. The measured-best candidate is a slide in 200 of 489 face groups, a tabletop pivot in 164, a poke in 97, a seat in 17 and a hand pivot in 11. Closed-loop route use is low: anchor310 executes a route at 73 of 659 route decisions (11 %), oracle310 at 156 of 527 (30 %) and flat310 at 193 of 660 (29 %); the short-horizon MPC actions between route decisions do most of the work. Limits of this bound: the explored trees are a partial search (≤ 6 decisions, next node half the time the measured-best child), and closed-loop episodes are longer and interleave MPC actions, so tree reachability is a lower bound on what routes plus MPC can reach. It does bound single-decision ranking: with ≈ 9 candidates per face-change start state, choosing the best one rarely finishes the face change, which is consistent with the privileged same-pool oracle not beating the anchor (§2).

**In closed loop (FINAL, 22:16; cover310.json key inloop_oracle_dev_face).** oracle310 executes every pool candidate at each of its route decisions, so its development records measure coverage at the states the controller actually visits. Over the 87 valid face-change trials (102 of 102 records) and 977 route decisions, some candidate ended within 30 e38 units of the goal (= the rotation tolerance for rotation-only goals; looser where position is also scored) at 42 decisions, 4 of them at the first decision of a trial. Trials that ever offered such a candidate succeeded 21 of 30 times; the other 57 trials succeeded 5 times. The best simulated candidate beat the MPC's own predicted terminal error by more than 10 units at 288 of 977 decisions (29 %). (Superseded: the 18:05 partial values, 85 trials / 962 decisions.)

## 6. World-model accuracy on unseen corrected-geometry play (FINAL, 17:41; results/phase_3_10/videos/wm310/wm310.json + wm310_b.json)
The WM-versus-simulator video re-runs the anchor's tick model L1 (closed-loop imagination with the deployed executor, 5 members) and macro model L2 (settled-pose prediction) from the start state of recorded P310 play segments. P310 was collected under corrected geometry after both models were trained (on Phase 3.8 play), so every segment is unseen. Part 1: the 129 segments of wmvid38's validation-root subset (sha256(ctx|scene:root) % 5 == 0; 7 of 8 contexts). Part 2: 100 segments from the remaining roots, face changes first (all 100 are support-face changes; 8 contexts). 3 of 229 segments have no L1 outcome (hand-pivot entry failed in imagination) and are left out. Settled rotation error, median over segments (no-motion baseline = the measured rotation itself):
| segments | n | L1 | L2 | no motion | L1 better than no motion | L2 better than no motion |
|---|---|---|---|---|---|---|
| all | 226 | 20.8° | 31.8° | 30.2° | 151 | 130 |
| object rotated ≥ 20° | 149 | 37.8° | 51.7° | 62.6° | 114 | 106 |
| support-face change | 112 | 52.6° | 54.8° | 66.3° | 81 | 77 |

Reading: the tick model beats the no-motion baseline on two thirds of the segments; the macro model's settled pose is at the no-motion level overall and better than it on large rotations and face changes, but face-change errors stay above 50° for both models. A hypothesis consistent with this and with §2 (flat310) is that the macro model's value lies in ordering candidates and in its uncertainty gate rather than in accurate end states; it is not tested here. (Superseded at 17:41: the part-1-only table of 17:07.)

## 7. Gate C — promotion decision (FINAL, recorded 22:12, commit 840bc10b, before any holdout number was read)
Rule (§0): ours310 is promoted only if it has more face-change successes than anchor310 on the 102 development face-change trials **and** its object loss over the 179 development trials is not more than 3 percentage points above anchor310's.
- Face-change successes (87 trials valid under both): anchor310 27, ours310 19; ours310-only 2, anchor310-only 10; exact two-sided McNemar p = 0.039. Criterion **not met**.
- Object loss (152 trials valid under both of the 179): anchor310 13, ours310 15, difference +1.3 pp (margin 3 pp). Criterion met.
- **Decision: ours310 is NOT promoted.** The frozen configuration after Phase 3.10 development remains anchor310 (the Phase 3.9 controller ours39 under corrected geometry). Oracle gap closure is not reported because oracle310 does not beat anchor310 (25 vs 26 on its 85 paired trials). Per the 16:20 addendum the pre-fixed holdout runs of ours310 are reported as a replication of this development verdict, not as a promoted configuration.
- Computed by scripts/v310/anal310.py (summary310.json key gateC, status FINAL); commit of this record follows.

## 8. Failure decomposition of anchor310 face-change failures (shadow audit; FINAL, 22:07; scripts/v310/fail310.py → results/phase_3_10/analysis/fail310.json)
anchor310_shadow re-runs 15 development face-change trials that anchor310 failed, with the anchor's choices unchanged, and additionally executes every route-pool candidate from the saved state at each route decision (PRIVILEGED, diagnosis only; single samples, so labels are noisy, §1.3). "Useful" = measured e38 at least 20 units below the goal error at that decision without a failure endpoint. Earliest supported cause per failed trial:
| cause | trials (of 15) | meaning |
|---|---|---|
| coverage | 6 | no audited decision offered a useful candidate |
| pruned | 6 | a useful candidate existed but was outside the macro model's top-2 shortlist |
| gate | 2 | the learned choice was useful but the route was not executed (MPC error margin or uncertainty gate) |
| execution | 1 | a useful route was chosen and executed and the trial still failed |
| ranking, refinement | 0 | — |

Useful candidates were rare even where they existed: 1–3 of 6–21 audited decisions per trial. Reading: proposal coverage and the shortlist account for 12 of the 15 failures in equal parts; ranking inside the shortlist accounts for none. This agrees with §2 (the privileged oracle, which bypasses the shortlist, ties the anchor) only if pruned useful candidates rarely convert into a finished face change, which §5's in-loop numbers support (42 near-goal candidates in 977 decisions). The audit set is small (15 trials) and was drawn from anchor failures only; it cannot estimate how often the shortlist also prunes candidates in successful trials.

## 9. Gate D — holdout HOLD310 (FINAL, 22:14; read after Gate C was committed in 840bc10b; anal310.py keys gateD, contrasts hold_*)
177 trials (5 per generator cell), seeds 0 and 1, evaluated once with the arms fixed at 16:20. ours310 was not promoted (§7), so its rows replicate the development verdict.

**Primary (pre-registered): settled success over both seeds, ours310 vs anchor310, exact trial-clustered sign-flip test.**
| subset | trials (trial-seed pairs valid under both) | anchor310 successes | ours310 successes | trials ours better / anchor better | p | all records: pairs, anchor / ours, better / worse, p |
|---|---|---|---|---|---|---|
| all 177 trials | 151 (287) | 199 | 197 | 13 / 13 | 0.86 | 354, 241 / 236, 14 / 17, 0.54 |
| face-change subset (59) | 52 (96) | 31 | 26 | 2 / 6 | 0.23 | 118, 35 / 32, 3 / 6, 0.62 |

Per seed (exact McNemar, valid under both): seed 0 all trials anchor 99 / ours 95 of 142 (6 / 10, p = 0.45), face 15 / 12 of 48 (1 / 4, p = 0.38); seed 1 all trials 100 / 102 of 145 (11 / 9, p = 0.82), face 16 / 14 of 48 (2 / 4, p = 0.69). Object loss (valid trials): seed 0 anchor 14 of 146, ours 9 of 144; seed 1 10 of 147 and 10 of 149.

**Secondary and diagnostic arms (seed 0, exact McNemar vs anchor310, valid under both).**
| arm | trials | anchor / arm successes | arm-only / anchor-only | p | all records |
|---|---|---|---|---|---|
| mpc310 (no route step), all 177 | 145 | 100 / 102 | 8 / 6 | 0.79 | 177: 10 / 7, p = 0.63 |
| mpc310, face-change subset | 50 | 15 / 16 | 2 / 1 | 1.00 | 59: 3 / 1, p = 0.62 |
| oracle310 (PRIVILEGED), face-change subset | 50 | 15 / 17 | 6 / 4 | 0.75 | 59: 8 / 5, p = 0.58 |

Reading: on untouched trials the fine-tuned macro model ties the anchor overall (197 vs 199 of 287 pairs) and is lower on face changes (26 vs 31 of 96, p = 0.23), the same direction as development without significance; the development deficit on face changes (§7) therefore replicates in sign only. Removing the route step (mpc310) and privileged same-pool ranking (oracle310) both land within ±2 successes of the anchor on the holdout, as on development: neither better ranking of the deployed route pool nor the route step itself measurably changes success in this geometry. Holdout success rates are higher than development rates because DEV oversamples face changes (102 of 179 vs 59 of 177).

## 10. Phase verdict, plan coverage and next experiments (22:25)
**Verdict.** Phase 3.10 did not close the learned-versus-simulator planning gap by improving the learned ranking; under corrected geometry there was no same-pool gap to close. The privileged same-pool oracle ties the frozen anchor on development face changes (oracle-only 9, anchor-only 10 of 85 paired trials, p = 1.00) and on the holdout face-change trials (6 / 4 of 50, p = 0.75). Counterfactual fine-tuning of the macro model (ours310) fits training scenes, does not transfer offline (Gate B not met), is worse in closed loop on development (Gate C, not promoted) and ties on the holdout (Gate D). The route step itself adds little over its MPC (mpc310: development −2 of 87, holdout +2 of 145, both n.s.), while removing the learned shortlist from the route step hurts (flat310 3 / 12, p = 0.035). The evidence points to proposal coverage: a finishing route candidate exists at 3 of 85 face-change start states and at 42 of 977 closed-loop oracle decisions, and coverage or shortlist pruning is the earliest cause in 12 of 15 audited anchor failures. Research target (PLAN_310: ours within 5 pp of the same-pool oracle on face tasks while improving on the anchor): not met; ours is 8.3 pp below the oracle on development face changes (19 / 88 vs 26 / 87 valid) and does not improve on the anchor, which itself is level with the oracle.

**Plan coverage** (PLAN_310 sections → what ran):
| plan item | status | evidence / reason |
|---|---|---|
| §0 failure decomposition on corrected geometry | done, small | §8 (15 audited anchor failures; categories (i)–(v) plus gate) |
| oracle-rank (same pool) | done | oracle310, §2, §9 |
| oracle-search, oracle-execute | not run | the same-pool oracle showed no ranking headroom; a stronger search oracle is the first next step below |
| A1 geometry audit, A2 workspace / edge audit | done | §1.1, §1.2 |
| A3 synthesized SO(3) grasps, A4 multi-patch tools | not run | scope: grasps fixed to the anchor's capability-optimized bank grasps |
| A5 maximum-library manifest (47 tools) | not run | the anchor's grasp optimization covers the 20 core tools only |
| B table-edge route | not implemented | needs a declared finite-table scene (§1.2) |
| B exact-state simulator ranking with restore verification | done | §1.3 (restore exact; re-execution noisy, 14 / 64) |
| C corrected-geometry dual-graph play | done, small | 8 contexts, 4,000 charged ticks; documentaries only, not used for training |
| C counterfactual same-state supervision + ranking consistency | done | CF310 §3, Gate B §4 |
| C L2 distribution / mixture heads, L1 retraining | not run | Gate B failed on generalization, not on mean collapse |
| D (1) oracle comparison | done | §2, §9 |
| D (2) with vs without L2 / route layer | done | flat310, mpc310 |
| D (3) dual-graph targeted collection at matched ticks | not run | — |
| D (4) with vs without ranking consistency | done | ours310 vs ours310_ft (§2, §4): no difference that matters |
| D (5)–(8) contact feedback, grasp diversity, physical grasp, tool selection, bare gripper | not run | scope |
| two evaluation seeds for final conclusions | done | holdout seeds 0 and 1 (§9) |

**Next experiments, in order of expected information.**
1. *Proposal coverage before ranking.* Build a stronger privileged search (multi-primitive preparation and bounded parameter optimization from the saved state, PLAN oracle-search) on the development face-change trials and measure how often any reachable sequence finishes the face change. If it rarely does, the primitive repertoire (not models) is the bottleneck; if it often does, the missing candidates define what the proposer must add. Observable: finishing-candidate rate per start state vs the current 3 / 85.
2. *Repertoire extension, measured by coverage.* Add the table-edge route in a declared finite-table scene and synthesized SO(3) grasps; score each addition first by coverage under the same-pool oracle (as in §5), and only then by closed-loop success.
3. *Shortlist recall.* Six audited failures had a useful candidate outside the top-2 shortlist. A cheap test is top-k ∈ {3, 4} with the anchor's macro model on the development face trials (paired against anchor310), with object loss tracked, since flat310 showed that unfiltered routes lose objects.
4. *Label noise.* Re-execution noise at trial start states (14 / 64) bounds any same-state supervision; repeated execution per candidate (k = 3) on a subset would show whether ranking labels improve enough to matter before any further macro-model training.
Not recommended: more counterfactual data of the same kind (held-out regret flat from a quarter to all roots, §4) or further ranking losses on the current pool.

## 11. Post-hoc exploratory arm: wider shortlist (registered 22:27, after Gate D, before any record of it exists)
Motivation: in 6 of 15 audited anchor failures a useful route candidate existed but was outside the macro model's top-2 shortlist (§8). anchor310_k4 = anchor310 with a top-4 shortlist (CONTROLLERS_310.json; every other setting, model, grasp and seed unchanged; L1 re-scores 4 instead of 2 routes). Panel: the 102 development face-change trials, seed 0 (jobs/q310_k4.txt). Primary contrast: anchor310_k4 vs anchor310, settled success on trials valid under both, exact two-sided McNemar; secondary: object loss on the same trials and mean wall time. Expected observable if pruning costs face changes: more k4-only than anchor-only successes. Expected failure mode: more lost objects (flat310, which re-scores every candidate without the shortlist, lost 20 vs 13). Decision: this is development data after the holdout was read, so no promotion follows from it; a net gain of ≥ 5 paired trials with p < 0.05 and object loss within 3 pp would make the wider shortlist the first candidate for a fresh holdout in the next phase. Status: PENDING.

## 12. Post-hoc improvement round (registered 22:37, after Gate D, before any record of these arms exists; user request 22:30: improve the pipeline overnight, run to 08:00)
Because HOLD310 has been read, it is now *previously evaluated* and cannot confirm a configuration tuned after it. Confirmation therefore uses **FRESHFACE310**, a new face-change set (generation started 22:33) made with the DEVFACE310 generator and salt ':310fresh' (5 per cell, MANIFEST_310_freshface.json; scripts/v310/manifest310.py fresh; generator regression-checked against DEVFACE310). No controller sees it until the confirmation stage.
- **Screening arms** (each differs from anchor310 in one setting; CONTROLLERS_310.json): anchor310_k4 (top-4 shortlist, §11), anchor310_m48 (MPC samples 24 → 48), anchor310_kx (MPC extra kinematic proposals 232 → 464), anchor310_pool2 (route-pool quota × 2, max 48; gated code flag quota_mult in planning/mpc38.py, default unchanged). Panel: the 102 development face-change trials, seed 0. Contrast: vs anchor310, valid under both, exact McNemar; object loss tracked.
- **Noise floor** (measured, existing records): two seeds of the same anchor disagree on 7 of 48 holdout face-change trials and 25 of 142 holdout trials; on ~87 paired development face trials, seed noise alone gives a net-difference SD of about ±3.5 trials.
- **Promotion to confirmation:** net gain ≥ +5 paired face-change trials and object loss not more than 3 pp above the anchor's. If several arms qualify, the largest net gain; a combination of two qualifying settings is screened as its own arm before it can be promoted. If none qualifies by 05:00, the arm with the largest net gain is still run on FRESHFACE310, labelled *exploratory confirmation*, so the night ends with an untouched-data answer either way.
- **Result anchor310_k4 (FINAL, 01:58):** 26 / 87 vs anchor310 27 / 87 on paired valid face-change trials (k4-only 3, anchor-only 4, p = 1.00); objects lost 17 vs 13. No gain; not promoted. anchor310_m48 (FINAL, 05:44): 25 / 87 vs 27 / 87 (m48-only 10, anchor-only 12, p = 0.83), no gain. anchor310_kx and anchor310_pool2: not run (compute moved to the edge study, §17).
- **Confirmation:** candidate vs anchor310 on FRESHFACE310, seeds 0 and 1; primary: settled success over both seeds, exact trial-clustered sign-flip test (as Gate D); secondary: object loss, and the candidate vs anchor310 on the 77 development non-face trials (seed 0) as a regression check. No optional stopping; complete and partial denominators reported.

## 13. In-domain vs out-of-distribution breakdown (FINAL for the panels shown, 22:42; scripts/v310/split310.py → results/phase_3_10/analysis/split310.json)
In-domain = training-split target object **and** training-split held object (tool); out-of-distribution (OOD) = test-split object or test-split tool, never seen in any model's training data. Instance-level split: the same 35 objects and 20 tools occur across the two splits' cells, and no object category is held out. Settled successes over valid trials; paired contrasts vs anchor310 within each split (valid under both, exact McNemar).

| panel | method | in-domain: success / valid | vs anchor (W / L, p) | OOD: success / valid | vs anchor (W / L, p) |
|---|---|---|---|---|---|
| development, face changes (102) | Anchor (frozen BA-H2MPC) | 8 / 20 (40 %) | — | 19 / 67 (28 %) | — |
| development, face changes (102) | Flat (no macro model) | 7 / 21 (33 %) | 0 / 1, p=1.00 | 11 / 66 (17 %) | 3 / 11, p=0.057 |
| development, face changes (102) | Simulator oracle (PRIVILEGED) | 5 / 21 (24 %) | 0 / 4, p=0.12 | 21 / 66 (32 %) | 9 / 6, p=0.61 |
| development, face changes (102) | Adapted (fine-tuned, physical loss) | 4 / 20 (20 %) | 1 / 5, p=0.22 | 14 / 66 (21 %) | 1 / 6, p=0.12 |
| development, face changes (102) | Ours (fine-tuned + ranking loss) | 5 / 20 (25 %) | 0 / 3, p=0.25 | 14 / 68 (21 %) | 2 / 7, p=0.18 |
| development, face changes (102) | MPC only (no route step) | 8 / 20 (40 %) | 1 / 1, p=1.00 | 17 / 68 (25 %) | 3 / 5, p=0.73 |
| development, all goals (179) | Anchor (frozen BA-H2MPC) | 22 / 35 (63 %) | — | 63 / 117 (54 %) | — |
| development, all goals (179) | Ours (fine-tuned + ranking loss) | 19 / 37 (51 %) | 0 / 4, p=0.12 | 54 / 118 (46 %) | 4 / 13, p=0.049 |
| holdout seed 0 (177) | Anchor (frozen BA-H2MPC) | 23 / 32 (72 %) | — | 78 / 114 (68 %) | — |
| holdout seed 0 (177) | Ours (fine-tuned + ranking loss) | 22 / 33 (67 %) | 0 / 2, p=0.50 | 75 / 111 (68 %) | 6 / 8, p=0.79 |
| holdout seed 0 (177) | MPC only (no route step) | 23 / 32 (72 %) | 0 / 0, p=1.00 | 80 / 114 (70 %) | 8 / 6, p=0.79 |
| holdout seed 1 (177) | Anchor (frozen BA-H2MPC) | 24 / 34 (71 %) | — | 77 / 113 (68 %) | — |
| holdout seed 1 (177) | Ours (fine-tuned + ranking loss) | 25 / 34 (74 %) | 2 / 2, p=1.00 | 79 / 115 (69 %) | 9 / 7, p=0.80 |
| holdout face changes, seed 0 (59) | Anchor (frozen BA-H2MPC) | 4 / 12 (33 %) | — | 11 / 38 (29 %) | — |
| holdout face changes, seed 0 (59) | Simulator oracle (PRIVILEGED) | 7 / 13 (54 %) | 2 / 0, p=0.50 | 12 / 39 (31 %) | 4 / 4, p=1.00 |
| holdout face changes, seed 0 (59) | Ours (fine-tuned + ranking loss) | 4 / 12 (33 %) | 0 / 0, p=1.00 | 8 / 36 (22 %) | 1 / 4, p=0.38 |
| holdout face changes, seed 0 (59) | MPC only (no route step) | 4 / 12 (33 %) | 0 / 0, p=1.00 | 12 / 38 (32 %) | 2 / 1, p=1.00 |

Reading: most arms succeed more often in-domain than OOD on face changes (anchor 8 / 20 vs 19 / 67 on development; exceptions: the oracle on development, 5 / 21 vs 21 / 66, and the adapted model, 4 / 20 vs 14 / 66), but the in-domain cells are small (20–21 valid development face trials), and no arm's deficit or gain against the anchor is specific to one split: the fine-tuned macro model trails in both (development face changes 0 / 3 in-domain, 2 / 7 OOD), and the oracle and MPC-only arms tie in both. Generalization from training-split to test-split objects and tools is therefore not where the learned components gain or lose.

## 14. Post-hoc: tick model L1 adapted to corrected geometry (registered 22:47, before any data of it exists)
Rationale: the MPC carries most of the anchor's control (route executed at 11 % of decisions; MPC alone ties the anchor, §2, §9), and its tick model L1 (l1_38b) was trained on 2.66 M ticks of Phase 3.8 play with every object colliding as one convex hull. On unseen corrected-geometry play it beats a no-motion prediction on two thirds of segments but has a median settled-rotation error of 52.6° on support-face changes (§6). Hypothesis: fine-tuning L1 on corrected-geometry play lowers that error and, through the MPC, raises face-change success.
- **Data:** P310L, corrected-geometry two-graph play (play310.py, unchanged collector) in 60 contexts with training-split objects and tools only (28 Phase 3.9 play contexts that satisfy this + 32 random training-split tool / object / grasp / fixture combinations, rng 310), 4000 charged ticks each (jobs/q310_playL.txt). The 8 P310 documentary contexts are excluded, so the 226 world-model test segments of §6 stay unseen.
- **Model:** l1_310c = l1_38b fine-tuned on P310L (scripts/v38/train38_l1.py resumed from a copy of l1_38b with a fresh optimizer; settings fixed before training: 1500 steps, lr 3e-4, cosine, batch 256, kmax 16, GPU).
- **Offline gate (before any closed-loop run):** median settled-rotation error of L1 closed-loop imagination on the 226 held-out segments of §6, lower than l1_38b's on all segments and on the face-change subset, paired over segments (sign-flip test).
- **Closed loop:** anchor310_l1c = anchor310 with l1_310c as its tick model (MPC and route re-scoring); screened on the 102 development face-change trials with the §12 promotion rule; confirmation on FRESHFACE310 as in §12. If the offline gate fails, the closed-loop arm still runs once on the development panel (labelled: offline gate not met) to show whether WM accuracy and control success move together.

## 15. Where face changes fail: starts that need two tips (post-hoc diagnosis, 22:53; development and previously evaluated holdout records)
Face-change trials are binned by the start's rotation error to the goal: 45–120° can be solved by one 90° tip; ≥ 150° (object roughly upside down relative to the goal) needs two successive tips about the same horizontal axis. Settled successes / valid trials:

| panel | method | one tip (start 45–120°) | 120–150° | two tips (start ≥ 150°) |
|---|---|---|---|---|
| development face changes | anchor310 | 8 / 14 | 7 / 16 | 12 / 57 |
| development face changes | mpc310 | 8 / 14 | 6 / 16 | 11 / 58 |
| development face changes | flat310 | 8 / 15 | 5 / 16 | 5 / 56 |
| development face changes | ours310_ft | 8 / 14 | 2 / 15 | 8 / 57 |
| development face changes | ours310 | 8 / 14 | 4 / 16 | 7 / 58 |
| development face changes | oracle310 | 11 / 14 | 3 / 16 | 12 / 57 |
| holdout face changes, seed 0 | anchor310 | 6 / 11 | 1 / 9 | 8 / 30 |
| holdout face changes, seed 0 | mpc310 | 7 / 11 | 2 / 9 | 7 / 30 |
| holdout face changes, seed 0 | ours310 | 5 / 10 | 2 / 9 | 5 / 29 |
| holdout face changes, seed 0 | oracle310 | 8 / 12 | 2 / 9 | 9 / 31 |
| holdout face changes, seed 1 | anchor310 | 7 / 11 | 2 / 8 | 8 / 31 |
| holdout face changes, seed 1 | ours310 | 6 / 11 | 2 / 9 | 6 / 30 |

- **Two-tip starts dominate and limit success.** 57 of the 87 valid development face-change trials (and 30 of 50 holdout) start ≥ 150° from the goal; the anchor solves 12 / 57 of them versus 8 / 14 single-tip starts. The MPC alone and the privileged oracle are no better on two-tip starts (11 / 58, 12 / 57).
- **The learned route variants lose on exactly these trials.** On single-tip starts every deployable arm solves 8 of 14–15; on two-tip starts flat310 solves 5 / 56, ours310 7 / 58 and ours310_ft 8 / 57 against the anchor's 12 / 57. Their development deficit (§2, §7) is a multi-step deficit.
- **Not a time limit.** Of the anchor's 45 failed two-tip trials, 24 never complete the first tip; the other 21 complete it (error below 100° at a median tick 150) with a median 426 ticks left, about four times the median time a single-tip success needs (112 ticks), and still fail the second tip (37 time out, 8 lose the object). The 12 two-tip successes finish the first tip by tick 95 (median) and succeed at tick 346 (median).
- **Implication.** Face-change success is limited by the reliability of one tip from the states the controller reaches, compounded over two tips, not by the 60 s budget. This points the next experiments at single-tip reliability from intermediate (side-face) states, e.g. proposals and executor behaviour for a second tip in the same direction, rather than at ranking or speed.

## 16. Post-hoc arm: two-tip subgoal (registered 22:56, motivated by §15, before any record of it exists)
anchor310_tip = anchor310 with one added stage (scripts/v310/eval310t.py; eval310.py's loop with asserted source replacements, the base file unchanged): if the start is ≥ 135° from the goal, the MPC and the route step first pursue R_mid = Rot(a, 90°)·R_now, where a is the axis of R_goal·R_now⁻¹ (for an opposite-face goal a horizontal axis, so R_mid is the side face reached by the first of two tips about the axis that also completes the second); the stage ends when the object is within 30° of R_mid or within 110° of the goal, and re-enters (≤ 4 times) if the goal error climbs back above 150°. Repose staging is suspended while the subgoal is active; success is judged on the final goal only. No object names or labels are used. Hypothesis (§15): with an explicit single-tip target, more two-tip trials complete the first tip (24 of the anchor's 45 two-tip failures never do), raising face-change success without harming single-tip trials (the stage is inactive below 135°). Screening and promotion as in §12 (development face-change panel, seed 0; ≥ +5 net paired trials; confirmation on FRESHFACE310).
- **Outcome (PARTIAL, stopped early at 00:27 on 36 of 102 trials):** anchor310_tip 5 / 27 vs anchor310 9 / 27 on paired valid trials (tip-only 1, anchor-only 5, p = 0.22), with 9 objects lost in 27 valid trials (anchor: 13 in 87 over the full panel). Pursuing a 90° intermediate orientation makes the controller push the object harder and more often off the workspace; the trend is harmful, so the screening was stopped and its compute moved to the table-edge primitive the user asked for (§17). Records: results/phase_3_10/eval/dev/anchor310_tip (36 trials). Not a final result; no promotion.

## 17. Table-edge flipping: a new extrinsic contact (user request 2026-11-17 00:10; registered 00:31; in progress)
Question: can a real table edge supply the support that two-tip face changes lack (§15)? The edge flip pushes the object until part of it overhangs a real table edge, then pushes the overhanging part up from below so that the object tips about its inner bottom edge on the table and turns onto another face (90°; thin objects possibly further). No primitive or play data of this kind existed before tonight (the 2 m table's edge was out of reach; §1.2).
- **Scene** (src/opportunistic_play/phase310/edge310.py): finite table y ≥ −0.22 m (real edge ≈ 0.55 m from the arm base, within reach); TCP may go to z ≥ −0.08 m only outside the table footprint; object loss unchanged (falling off = failure). Physics check (scripts/v310/edgetest310.py): an object with 3.5 cm overhang and its COM 2 cm inside the edge stays; with the COM 2 or 5 cm past the edge it falls.
- **Primitive** EdgeFlip310: PUSH (the library's slide toward the edge, ≤ 4 pushes of ≤ 2 cm, contact at 15–35 % height, stopped when the COM comes within 1.7 cm of the edge or the object tilts > 8°) → LIFT_NAV (out beyond the edge, down outside the footprint, horizontally under the overhang; tool pose searched over faces, roll and 0–50° inward tilt; kinematic walk checked) → LIFT_ACQ → LIFT (contact point follows the arc about the inner bottom edge with lead and upward preload; preload ramps on stall; release when the COM passes the pivot or at the target angle) → RELEASE → SETTLE. Aborts when the COM nears the edge or the object drops.
- **Development status (smoke, 6 trials, scripted, no planner):** face changed and settled on the table in 2 of 6 after the first fixes; failures were pushes that tipped tall objects over the edge, missing lift contact and stalls; the fixes above were made on these 6 trials (development only).
- **Feasibility batch** (running, jobs/q310_ef1.txt): the scripted edge flip on all 102 development face-change trials (start COM 6 cm inside the edge): rate of face changes without falling, by one-tip / two-tip start, and change in goal error.
- **Closed loop** (scripts/v310/eval310e.py, eval310 + asserted source replacements): edge_anchor310 (anchor in the edge scene, trials relocated so the COM starts 4–10 cm inside the edge; start, goal and fixture shifted together; goals clamped ≥ 6 cm inside; trials whose fixture would pass the edge excluded) vs edge_eflip310 (the same plus the edge-flip route option with an analytic outcome model: 90° about the edge-parallel axis; executed when it beats the MPC's predicted error by 10° and the current error by 30°). Panel: the 102 development face-change trials relocated, seed 0; same paired test as §12. Learned ranking of the new family needs edge play data and is not attempted before the analytic option is shown to help. **Panel change (00:52, before any edge-panel record):** relocating the development face-change trials loses too many (a fixture would pass the edge in 26 of 49 reorientation and 25 of 53 repose trials; shifted repose goals land past the edge in 15), so the edge study uses two new no-fixture face-change sets from the same generator (scripts/v310/manifest310.py edge / edgefresh): **EDGEDEV310** (salt ':310edge', 12 per cell, 95 trials: 48 reorientation, 47 repose; 13 draws removed by the thin-upright rule) for development and **EDGEFRESH310** (salt ':310edgefresh', 8 per cell, 64 trials; 17 removed) kept untouched for confirmation. Relocation: COM 4–10 cm inside the edge (sha256 of the id); a repose goal within 6 cm of the edge has its y-displacement from the start reflected inward (then clamped if still too close). Queued 00:52: edge_anchor310 vs edge_eflip310 on EDGEDEV310, seed 0 (jobs/q310_edge.txt). Closed-loop smoke (2 trials, 00:45): the eflip option fired twice in one trial (analytic prediction 180° → 153° and 153° → 108°) and executed without error.
- **Compute (00:43):** the screening arms anchor310_kx and anchor310_pool2 are not run (deprioritized for the edge study; the queue stops once anchor310_m48 is fully launched).
- **Feasibility v1 (FINAL, 01:18; results/phase_3_10/edge/ef_v1, 102 development face-change trials, scripted edge flip from a start with the COM 6 cm inside the edge, y_frac 0.6):** face changed with the object still on the table in 17 / 102 (support turn 61–125°, mostly ≈ 90°); fell off the table in 6; no flip in the rest. Failure sources: no tool pose for the low push contact (36 not prepared), push without contact (9), no safe push / no overhang (10), lift stalls at 1–8° (11), early post-critical release at 51–69° after which the object fell back (6). A single flip reduced the goal error by more than 30° in only 7 trials and brought none within 30°: the flip axis is fixed by the edge (−x), so a flip helps only when the goal's rotation is about the edge direction; reaching such goals needs a yaw alignment before the flip (planner composition), which v1 does not do.
- **Edge flip v2** (src/opportunistic_play/phase310/edge310b.py; v1 frozen for the running closed-loop arm): push contact at 25 / 40 / 55 % height and approach yaw 0 / ±15° until the slide finds a tool pose; post-critical release only at ≥ 75°; stall preload ramp to 35 mm; lift speed cap 0.7; scripted runner y_frac 0.75. Feasibility v2 on the same 102 trials queued 01:20 (jobs/q310_ef2.txt; development tuning on the same trials, so v2's rate is an in-sample development number).
- **Support-face rule (01:26).** v1's analytic option compared full orientation errors, but a flip about the edge axis fixes the support face, not the yaw (which the MPC handles well afterwards): it turns the face now facing +y (inward) into the bottom and the top face to +y. edge_eflip310b / _c (scripts/v310/eval310e2.py, a copy of eval310e with this rule; eval310e frozen for its running arm) execute the flip when it brings the goal's bottom face ≥ 45° closer to −z; consecutive flips are allowed, so an upside-down goal takes two flips. Faces pointing along the edge (±x) need a yaw first and are left to the MPC.
- **Edge flip v3 (01:32, src/opportunistic_play/phase310/edge310c.py):** closed-loop smoke of v2 chose the flip correctly (face error 180° → 90° predicted) but the object went over the edge: the push had stopped with the COM 1.5 cm inside the edge and the tool, starting the lift navigation beside the object, nudged it. v3 keeps the COM ≥ 2.5 cm inside and backs the tool off 4 cm before rising. Queued: edge_eflip310c on EDGEDEV310, seed 0 (jobs/q310_edgec.txt), paired against edge_anchor310.
- **Edge-aware costs (02:00; src/opportunistic_play/phase310/edge310aware.py, runner scripts/v310/eval310e3.py).** Partial edge-panel numbers at 01:58 showed every arm losing many objects off the table (edge_anchor310 14 of 30 valid, edge_eflip310 11 of 29, edge_eflip310c 10 of 22) and no edge-flip win yet (0 flip-only successes): the controllers' scene-edge terms still described the old geometry (0.42 m loss radius, 2 m table), so the MPC did not know where the table ends. The declared real edge is now added to MPC36's and the route step's edge terms (same form and weights as their existing terms; geometry only). Queued 02:05: edge_anchor310a vs edge_eflip310ca (both edge-aware; the latter with edge flip v3 and the support-face rule) on EDGEDEV310, seed 0, interleaved (jobs/q310_edgea.txt). The unaware arms continue as references.
- **Feasibility v2 (partial, 33 of 102 at 02:00):** prepared 32 (v1 on the same trials 24), face changed on the table 8 (v1 7), fell 4 (v1 2).
- **Closed-loop status (PARTIAL, 02:30, EDGEDEV310 seed 0, valid trials):** edge_anchor310 7 / 47 successes, goal support face reached on the table 8, objects lost 27; edge_eflip310 (v1, full-orientation rule) 7 / 42, face 9, lost 20, 24 flips; edge_eflip310c (v3, support-face rule) 10 / 56, face 11, lost 24, 70 flips; edge-aware pair: edge_anchor310a 2 / 13, face 2, lost 4; edge_eflip310ca 1 / 13, face 4, lost 4. Paired vs the matching baseline: v1 1 / 0, v3 2 / 1, aware v3 0 / 1 (all p = 1.0). The edge-aware costs reduce losses (unaware anchor 27 of 47 vs aware 4 of 13 so far).
- **Why the flips rarely complete in closed loop:** of 74 v3 executions only 3 rotated ≥ 60°; endings: no_overhang 13 (with the 2.5 cm COM margin, objects narrower than ≈ 11 cm across the edge cannot overhang enough for the tool), unsafe / aborted pushes 14, 400-tick chunk cut 9, lift without contact 7, edge risk 6.
- **Edge flip v4 (02:32, src/opportunistic_play/phase310/edge310d.py):** prepare() refuses objects that cannot reach the minimum overhang with the margin kept; minimum overhang 1.8 cm; pushes of 3 cm, at most 5. Arm edge_eflip310da (edge-aware; runner scripts/v310/eval310e4.py swaps in v4) queued on EDGEDEV310, paired with edge_anchor310a.- **Compute reallocation (02:35):** the not-edge-aware arms (edge_anchor310, edge_eflip310, edge_eflip310c) and the scripted feasibility v2 batch are stopped (queue units only; running jobs finish; records kept, reported as PARTIAL). They are superseded by the edge-aware pair and v4; the freed slots go to the mosaic, edge_anchor310a / edge_eflip310ca / edge_eflip310da, the L1 path and anchor310_m48.

## 18. Post-hoc arm: stronger workspace keeping (registered 03:04, before any record of it)
Diagnosis: all 37 valid anchor310 records that lost the object (development 13, holdout seed 0 and 1 together 24) ended with the object leaving the 0.42 m workspace radius slowly (median speed over the last 0.5 s 5 cm/s; none fell), often toward the robot base (x = −0.42 m); object loss is the most common failure among single- and mid-tip starts (5 of 15 development, 5 of 13 and 5 of 10 holdout). The planners' workspace terms (MPC36 edge risk weight 1 with an 8 cm margin; route step w_edge 1, 8 cm) evidently do not keep objects in. anchor310_ws = anchor310 with weights 3 and margins 12 cm for both (configuration only). Screening on the 102 development face-change trials, seed 0 (jobs/q310_ws.txt), promotion rule of §12; expected observable: fewer lost objects and more successes; expected failure mode: objects held away from fixtures near the workspace edge.

**Results update (05:48).**
- **§12 screening, all final:** k4 26 vs 27 / 87 (3 / 4); m48 25 vs 27 / 87 (10 / 12); tip stopped early (5 vs 9 / 27); ws (§18) 21 / 88 vs 27 / 87 (ws-only 3, anchor-only 9, p = 0.15; objects lost 10 vs 13). No arm reaches the +5 promotion bar; per the fallback rule the arm with the largest net gain (k4, −1) runs on FRESHFACE310 as an *exploratory confirmation* (queued 05:46, jobs/q310_final.txt, seed 0, interleaved with anchor310).
- **§14 L1 corrected-geometry fine-tune:** P310L = 60 contexts, 276,096 charged ticks; l1_310c trained 1500 steps (03:56). Offline gate (results/phase_3_10/analysis/l1gate310.json; 226 held-out segments): median settled-rotation error 20.8° (l1_38b) vs 23.4° (l1_310c), paired mean +1.1° (109 better, 117 worse, sign-flip p = 0.18); support-face changes 52.6° vs 49.7°, mean +0.5° (59 / 53, p = 0.72). **Gate not met**: fine-tuning on ≈ 10 % as much corrected-geometry data as the original training set does not reduce the tick model's error on unseen corrected-geometry segments. As registered, anchor310_l1c still runs once on the development face-change panel (queued 05:46; labelled offline gate not met).
- **§17 edge study, edge-aware pair (EDGEDEV310, seed 0):** edge_anchor310a FINAL 22 / 90, objects lost 32; edge_eflip310da (v4) FINAL 22 / 90, lost 23 (flip-only 3, anchor-only 3, p = 1.00); edge_eflip310ca (v3) 19 / 86 at 92 / 95 records (2 / 3). The edge flip reduces objects pushed off the table (23 vs 32 of 90) but does not raise success. EDGEFRESH310 (64 untouched trials) runs edge_anchor310a vs edge_eflip310da once as an exploratory confirmation (queued 05:46).
- **Where the edge flip works (scripted v1 + v2 records, 06:15):** box-like objects with a broad face flip reliably (protein-powder box 4 of 6 runs, game case 4 of 6, wood block 3 of 4, ink-cartridge box 3 of 5); small objects never do (Lego Duplo bricks, foam brick, pudding box: 0 of 12 runs, mostly too small to overhang with the COM margin kept) and a tall box (cracker box, 0 of 2) tips during the push. This matches the failure accounting above and suggests gating the primitive on the object's extent across the edge and its height-to-footprint ratio, which v4 does only for the extent.
- **FRESHFACE310 exploratory confirmation, seed 0 (FINAL, 07:33):** anchor310_k4 42 vs anchor310 47 successes on 108 paired valid trials (k4-only 2, anchor-only 7, exact McNemar p = 0.18); objects lost 16 vs 16. The best-scoring screening variant does not improve on untouched trials either; seed 1 is running (protocol: seeds 0 and 1, trial-clustered sign-flip). The fresh set's success rate is higher than the development panel's (anchor 47 of 108 vs 27 of 87), partly because fewer of its starts need two tips (53 of 108 vs 57 of 87) and partly because the anchor does better within each bin there (two-tip 17 / 53 vs 12 / 57; one-tip 19 / 29 vs 8 / 14); the development face panel was harder than a fresh draw from the same generator.
- **§14 closed loop (FINAL, 07:57):** anchor310_l1c 22 vs anchor310 27 successes on 87 paired valid development face-change trials (l1c-only 7, anchor-only 12, p = 0.36; all records 27 vs 32 of 102, 9 / 14, p = 0.40); objects lost 21 vs 13. The re-fitted tick model is worse in closed loop as well as offline; not adopted.
- **§17 EDGEFRESH310 exploratory confirmation (FINAL, 07:57; 64 untouched edge trials, seed 0):** edge_eflip310da 13 vs edge_anchor310a 11 successes on 57 paired valid trials (flip-only 3, anchor-only 1, p = 0.63; all records 16 vs 14 of 64, 3 / 1); objects lost 18 vs 19. Together with EDGEDEV310 (3 / 3) the edge flip wins 6 and loses 4 paired edge trials: a direction in its favour on untouched trials, far from significant; it is not a demonstrated improvement.
- **FRESHFACE310 exploratory confirmation, both seeds (FINAL, 08:55):** anchor310_k4 82 vs anchor310 87 successes over 219 trial-seed pairs valid under both (114 trials; k4 better on 6 trials, worse on 11; exact trial-clustered sign-flip p = 0.41; all records 88 vs 94 of 240, 6 / 12, p = 0.31); seed 1 alone 40 vs 40 (7 / 7). Final verdict of the overnight round: no single-setting variant, no re-fitted tick model and no subgoal improves on the anchor, on development or on untouched trials.

## Overnight summary (08:55)
All runs are finished (no unit active). Pre-registered Phase 3.10 results are unchanged (§7, §9). The post-hoc round produced diagnoses that explain the plateau (two-tip starts §15; object loss by slow drift §18; edge-flip applicability §17) and one new primitive, the table-edge flip, which works on broad box-like objects, reduces objects pushed off the table and leans positive on untouched edge trials (6 wins / 4 losses over 147 paired edge trials, not significant). Next experiments, in order: (1) edge flip v5 with a height-to-footprint gate and a yaw-alignment step, scored first by oracle coverage on the two-tip development starts; (2) a proposal for the second tip from a side face (the shared failure of every arm); (3) only then, learning to rank the extended pool.

