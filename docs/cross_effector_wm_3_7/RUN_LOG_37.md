# Phase 3.7 — Run log and allocation ledger

## Ledger
| event | wall clock (CET) | note |
|---|---|---|
| Phase 3.6 closure validated | 2026-11-12 01:20 | PHASE36_HANDOFF.json written; no bdex units; artifact 5rMytw6C7YJgsixVEuu47d |
| allocation start | 2026-11-12 01:25 | 12 h → checkpoint 13:25 |
| last queue drained | 2026-11-12 05:52 | q37_s288_a2 + q37_s288_b; no bdex units since |
| phase closed | 2026-11-12 05:56 | docs final, page built; ≈ 4.6 h of the 12 h used; CPU: 9–11 guarded workers (eval, play, video), GPU: five short macro-model trainings (p37_gateB…gateB8) |

## Entries
## 2026-11-12 01:25 — start
- Read CLAUDE_INSTRUCTIONS_37.md and the methodology page; inventoried play36 records (episodes = primitive segments with start/end/settled poses, θ, outcome flags), GR archives (snapshots, lineage), MPC33 depth-2 L1 search (d2w, not enabled in ours36), Phase 2.3 ContactPhaseExecutor (per-tick filter), eval36 loop. PLAN_37 frozen.

## 01:28 — segment dataset
- seg37.py: 23,664 segments (train 16,269 / val 4,486 / unseen-context 2,909; 2,870 face changes), 188 features, 27 targets; G_prim statistics per arm (RESULTS §2).
## 01:33–01:42 — Gate B v0 and DG37 launch
- p37_gateB (GPU): mlp_s0/s1 (60 epochs), diff_s0/s1 (200 epochs); evaluation crashed in the L1 unroll on zero-tick segments → guard added, p37_gateB2 completed 01:42 (gateB.json). Result: L1-unrolled 24.7° / face 47.3° / ρ 0.36; L2-MLP v0 = no-motion level; L2-DIFF v0 broken (RESULTS §3). DG37 collection q37_dg_play ×5 launched 01:36 (play37dg.py; 1-scene smoke run OK, macro bucket counted as b_hold).
## 01:42–01:46 — controllers and the planner-side feature mismatch
- eval37.py (copy of eval36 + contact-feedback hook + MPC37 class swap), CONTROLLERS_37.json (ours36_cf, hmlp37, hdiff37, flath2_cf, hmlp37_nocf, hmlp37_noepi), jobs37.py (48-id stratified prefix, hash order). Single-trial smoke runs of all four arms completed (66–88 s per trial).
- hmlp37 trace: macro sequence costs ≈ 2.8 × 10⁵, member spread 3,098°, no second-level candidates — z-score diagnostic shows the contact-token block at |z| = 10⁶ (near-constant training features divided by a 1e-6 std). Fix: input std floor 0.1 + clipping ±6; body-frame inputs/targets; diffusion x0 clipping + ᾱ floor 1e-3. v1 models training (p37_gateB4). Queue q37_p48_flat (ours36_cf + flath2_cf on the 48 prefix, 6 workers) launched 01:45; hierarchy arms wait for v1.

## 2026-11-12 02:13 — Gate B v1 / v2 and the flat control arms
- gateB_v1 (01:59) and gateB_v2 (02:11): macro models remain at the no-motion level (RESULTS §3); Gate B failed in three rounds. L2 for the hierarchy arms chosen by the predeclared primary metric before any hierarchical record: mlp_s1_b (ensemble arm), diff_s1_b @ 10 steps (diffusion arm); CONTROLLERS_37 updated; q37_p48_hier ×6 launched 02:13 (96 trials). Diagnosis job p37_gateB6 (data-size curve) launched.
- Flat arms on the 48 prefix: ours36 20 / ours36_cf 16 / flath2_cf 18 (RESULTS §4). DG37: 15 / 32 contexts complete (restore validity 99.4 %).

## 2026-11-12 02:35 — hierarchy arms on the prefix, Gate C not promoted, 288 expansion
- q37_p48_hier finished 02:33: hmlp37 18 / 48, hdiff37 19 / 48 (RESULTS §4); Gate C bar not met; data-size curve flat (RESULTS §5).
- Launched q37_s288_a (6 workers): the four arms on the remaining 240 SMOKE36 ids each + hmlp37_noepi / hmlp37_nocf on the 48 prefix (352 jobs). DG37 25 / 32 complete; a watcher rebuilds seg37 with DG, runs gr37.py, launches the matched U+GR vs U+DG retraining (gateB5.sh) and a second 5-worker queue on the same job file when DG finishes.

## 2026-11-12 02:54 — DG37 complete; matched retraining
- DG37 32 / 32 complete 02:43; gr37.py coverage: DG < GR on rare transitions and distinct edges (RESULTS §2b). seg37 rebuild first silently failed (a comment inserted into a one-liner removed the holdout definition — fixed; the first matched-retraining job p37_gateB7 therefore trained U+DG on U only and is discarded); rebuilt 02:53 with DG (31,769 segments), p37_gateB8 relaunched (U+GR vs U+DG, 2 seeds → gateB_dg.json).
- Oracle diagnostic orc37 (privileged simulator ranking of the shared candidate pool, 12 candidates / decision) running on the 32 face-change prefix ids (q37_orc ×2); 288 expansion at 135 / 288 for ours36_cf, hierarchy arms queued behind.

## 2026-11-12 03:00 — H1 primary null (gateB_dg.json): U+GR and U+DG macro models identical (≤ 0.5°). Note: macro37 eval loads U/G/GR rows only, so DG validation rows are not in the common test set (stated in RESULTS §2b).

## 2026-11-12 03:22 — oracle probe and 288 contact-feedback result
- orc37 32 / 32 done 03:21: 4 / 32 like ours36 (RESULTS §6) → proposal coverage is the bottleneck. ours36_cf complete on 288: 120 vs 133 (p 0.019). Video rendering q37_vid ×2 launched (jobs/p36v_cmp37.txt); expansion of flath2_cf / hmlp37 / hdiff37 continues on 9 workers.

## 2026-11-12 03:32 — comparison video
- cmp37 (ours36 / ours36_cf / hmlp37, 10 rows of the 48 prefix) rendered twice (second time with readable column titles added to video36.METHOD, additive only), QA 63/63, 392.6 s at 1.0×, copied to interesting_results/307/videos/. Expansion queues: ours36_cf 288 done; flath2_cf / hmlp37 / hdiff37 + prefix ablations running on 9 workers (ETA ≈ 05:30).

## 2026-11-12 05:52 — 288 expansion complete; phase closed
- q37_s288_a2 / q37_s288_b drained 05:52: flath2_cf 122, hmlp37 123, hdiff37 123 / 288 vs ours36 133 (raw p 0.080 / 0.064 / 0.110; cf 120, p 0.019); Holm over the P0 family: nothing significant (RESULTS §4b). Prefix ablations hmlp37_noepi 19, hmlp37_nocf 17 / 48. failures37.py regenerated FAILURES_37 on the 288 ids. REPORT answers 1–7 and §3 closure written; METHOD "changes since"; HANDOFF set to closed. Page rebuilt with scripts/v37/site37.py (§4b and closure sections added to the builder) and published 05:55 while no bdex unit was active: https://claude.ai/artifact/YRS5gvGK4sL54aQtYqjS6g (v1).
