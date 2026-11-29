# Phase 5.4 handoff

Updated: 2026-11-25 23:14 CET. Read `PLAN_54.md` (registered design), `RUN_LOG_54.md` (chronology), `RESULTS_54.md` (measured results).

## Code
- `scripts/v54/scene54.py` rail layout (import before play52 / play53 / mpc52); `physics54.py` physics registry; `prune54.py` storage cleanup (dry run default).
- `scripts/v54/play54.py` collectors Uniform54 / Graph54 / Balanced54; `chain54.sh` resumable sequential runs (`JOBS="arm:seed:ticks:out ..."`).
- `scripts/v54/mpc54.py` three-task MPC (reorient / reposition / repose; pools fixed / full; selectors random / wm / sim; `--rank-all --record` for on-policy sets; `--risk` A6 variants).
- `src/opportunistic_play/phase54/model54.py` Data54 (terminal labels, primitive tokens, local geometry, outcome modes), Ens54 (heads tick / term / mix / shared), Predictor54; `scripts/v54/train54.py` trainer; `scripts/v54/gate54.py` offline gate redirected to results/phase_5_4; `scripts/v54/wm54.sh` Phase 5.2-recipe training + gate.

## Resume
- Play collection: re-run the six `bdex-p54_c<i>` chains with the same JOBS (see RUN_LOG 13:11); completed runs are skipped, interrupted runs resume from their registry.
- Training: `TAG=Base54 RUNS="results/phase_5_4/runs/main/Balanced54_s0 results/phase_5_4/runs/main/Balanced54_s1 results/phase_5_4/runs/main/Balanced54_s2" BASELINES=1 bash scripts/v54/wm54.sh` (resumes ckpt.pt).

## State at 13:22
- Running: six play chains (first runs ≈ 88 %). Next: Base54 training + gate; development panels (3 tasks × 24 roots: Base54, simulator selector fixed / full pool, random) with `--rank-all --record`.

## State at 13:50
- Running: simulator / random / full-pool simulator panels (dev24, `bdex-p54_devS_<task>`), Base54 development records with branch store (`bdex-p54_devB_<task>`, then DAgger round 1 on roots 1000–1023), GPU queue `bdex-p54_trainq1` (A2–A5 screens), then trainq2 (Uniform54 / Graph54 models), trainq2b (A5 DiT), trainq3 (A1_r1), trainq4 (A1_r2 + variants); DAgger round 2 `bdex-p54_dagr2_<task>` waits for A1_r1; screening panels `bdex-p54_scr_<task>` wait for the simulator panels.
- Every queue is resumable: re-launching the same JOBS skips finished roots / models (root_XXX.json, metrics.json are the records).
- Tables: `python scripts/v54/tab54.py --panel results/phase_5_4/mpc/dev24`; offline: `python scripts/v54/gate54.py --table --set eval`; settled-end: `python scripts/v54/onpol54.py --set sealed --models ens52:<model dir> ...`; on-policy frozen sets: `python scripts/v54/onpol54.py --models ...` (after the Base54 development records finish).

## State at 15:08
- Protocol: all closed-loop panels from 15:05 use `restore_canonical_v1` (RESULTS §G); the canonical development panel is `results/phase_5_4/mpc/dev24c/<task>/<controller>` (sim, sim_full and Base54_rec are links to the canonical --rank-all runs in dev24). Live-protocol panels are in analysis/scratch/p54_live_protocol_1505 (not used).
- Running: `bdex-p54_scrA_<task>` (Base54, random, A2_term, A5_mix, A3_hybrid_term, A3_hybrid), `bdex-p54_scrB_{reorient,repose}` (A5_shared, A3_prim, A4_full, A2_term_win, Uniform54, Graph54; reposition runs all twelve in scrA); GPU `bdex-p54_trainq2b` (A5 DiT) → `trainq2c` (data-size DS_f0125 / f025 / f05) → `trainq3` (A1_r1 on Balanced54 + round-1 branches) → `trainq4` (A1_r2, A1_selected, A1_random, A1_matchedcount after round 2); CPU `bdex-p54_dagr2_<task>` (round 2 with A1_r1 on roots 1024–1047) start when A1_r1 exists and the scrB queue of the task has ended.
- Resume any queue by relaunching it with the same JOBS (finished roots / models are skipped). Tables: `python scripts/v54/tab54.py --panel results/phase_5_4/mpc/dev24c`.

## State at 15:50
- GPU chain (strictly sequential): trainq2c (data-size DS_f0125 / f025 / f05) → trainq3 (A1_r1) → trainq3b (seeds 1–2 of Base54, A3_hybrid_term, A5_mix) → trainq4 (A1_r2, A1_selected, A1_random, A1_matchedcount; waits for the round-2 stores) → trainq5 (Full54 candidates F_mix_A1, F_mix_hybrid_A1, F_hybrid_term_A1) → trainq6 (seeds 1–2 of A3_hybrid, A2_term).
- CPU: a6_<task> (Base54 with --risk mean / spread / cvar / guard) → seeds_<task> (panels of the seed models, waiting for each model); dagr2_<task> (round 2 with A1_r1). Six simulator workers at most.
- Screening result so far: RESULTS §I (no single component promoted on one seed; A3_hybrid_term +11.1 pp n.s.; A5_mix −13.9 pp losses, p = 0.021) and §F.2 (regression models miss 91–98 % of on-policy flips; mode classifiers AUROC 0.73).

## State at 18:17
- Done: Gates 0–4 screens (RESULTS §E–§M): no single component or combination promoted by the registered two-of-three rule; A5_mix lowers losses over 3 seeds (p = 0.011); on-policy data + mixture meets the on-policy prediction bar (−17 %); waterfall shows the learned gap is mostly precision.
- Running CPU: `bdex-p54_conf_<task>` (sealed confirmation of the FROZEN controllers Base54 → random → sim → sim_full, roots 200–295, --log; do not inspect before Full54 is frozen), `bdex-p54_screen2_<task>` (full-pool learned controllers Base54_full / F_hybrid_term_A1_full / F_mix_A1_full, then seed panels of F_mix_A1 / F_hybrid_term_A1 / A3_hybrid / A2_term, then data-size models), then `oracle2_<task>` (two-step simulator lookahead, roots 100–111, full pool), then `dit_<task>` (A5 DiT control panels; slow, resumes).
- Running GPU: `bdex-p54_trainq8` (seeds 1–2 of F_mix_A1 and F_hybrid_term_A1, then DS_* and DSF_* data-size models with the fixed sampler). Evaluations: `bdex-p54_onpolq3`.
- Freeze rule for Full54 (to be applied when the seed panels finish): the candidate with the best three-seed development success among F_mix_A1 / F_hybrid_term_A1 (and their full-pool versions), reported with the fact that no component met the promotion rule; architecture control = the A5 x0-DiT on the same data family.

## State at 19:14 — configuration frozen, confirmation running
- Frozen 19:12 (RESULTS §N): Full54 = F_hybrid_term_A1 (seed 0); architecture control = F_mix_A1; full pool: Full54_full, Base54_full, sim_full.
- Running (sealed roots 200–295 × 3 tasks, --log): `bdex-p54_conf_<task>` (Base54 ✓, random ✓, sim, sim_full), `bdex-p54_conf2_<task>` (Full54, F_mix_A1, Full54_full, Base54_full). Tabulate when complete: `python3 scripts/v54/tab54.py --panel results/phase_5_4/mpc/confirm96 --refs sim Base54 random --tags sim sim_full random Base54 Full54 F_mix_A1 Full54_full Base54_full`.
- Then (chained): `render1` (WM prediction video, on-policy documentary) → `oracle2_<task>` (two-step diagnostic, development) → `dit_<task>` (A5 DiT development panels); `screen2_<task>` after conf2 (remaining seed panels, data-size closed-loop panels).
- After the confirmation: mosaics per task (`python scripts/v54/mpcvid54.py spec --panel results/phase_5_4/mpc/confirm96/<task> --arms random Base54 Full54 sim --order-arm Full54 --max-roots 12 --out results/phase_5_4/videos/spec_<task>` then `grid --spec ..._same.json --out results/phase_5_4/videos/mpc_<task>.mp4`), `python scripts/v54/figs54.py`, `python scripts/v54/waterfall54.py`, RESULTS §P, REPORT §0/§2, `python3 scripts/v54/site54.py`, `bash scripts/v54/copy_interesting54.sh <url>`, publish a NEW private artifact.

## State at 21:30
- Sealed confirmation: fixed pool complete (RESULTS §P); full pool: learned controllers complete, simulator selector (`bdex-p54_conf_repose`) at ≈ 40 / 96 on repose.
- Videos: play documentaries ✓ (Balanced54, Uniform54, Graph54; OnPolicy54 re-rendering with fixed labels in `render1`), mosaics `mosaic1` (reposition ✓, reorient) and `mosaic2` (repose), world-model video `render2` (after render1). Diagnostics: `oracle2_<task>` (two-step), `dit_<task>` (A5 DiT development panels).
- Remaining writing: RESULTS §Q (full-pool table + waterfall on the sealed roots), REPORT §0/§2 final, page (`python3 scripts/v54/site54.py`; page video budget ≤ 256 MB: keep Balanced54 + OnPolicy54 documentaries and the mosaics / WM video on the page, the other documentaries in interesting_results/54), `bash scripts/v54/copy_interesting54.sh <url>`, publish a NEW private artifact.

## State at 22:22 — phase complete
- Page (private): https://claude.ai/artifact/WoHciZZKoZR4yWUbG1RwUb (versions 1–3: page + figures + mosaics + WM video, Balanced54 documentary, OnPolicy54 documentary). Curated copies: interesting_results/54 (README lists every file and source).
- Final numbers: RESULTS §P–§Q (sealed), §E–§O (development), REPORT §0.
- (Completed 23:12, RESULTS §R.) Formerly running development diagnostics: `bdex-p54_oracle2_repose` (two-step simulator lookahead, roots 100–111) and `bdex-p54_dit_repose` (A5 DiT panel). When they finish: 
**reorient**

| controller | n | success | rot ≤ 15° | pos ok | face change | goal face | lost (physical) | tool-contact ends | safety aborts | final rot (°) | final pos (cm) | decisions | ticks | online regret mean / median (n) | latency (s) |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| sim_full | 24 | 19 / 24 (79 %) | 19 | 24 | 7 / 24 | 19 | 0 | 1 | 0 | 21.6 | – | 4.3 | 210 | 0.0 / 0.0 (97) | – |
| sim2_full | 12 | 11 / 12 (92 %) | 11 | 12 | 6 / 12 | 12 | 0 | 1 | 0 | 6.8 | – | 4.9 | 207 | 3.1 / 0.0 (59) | – |
| A5_dit | 24 | 6 / 24 (25 %) | 6 | 20 | 8 / 24 | 13 | 4 | 2 | 2 | 47.6 | – | 6.6 | 261 | – / – (0) | 16.46 |
| Base54 | 24 | 4 / 24 (17 %) | 4 | 18 | 6 / 24 | 14 | 6 | 3 | 7 | 47.2 | – | 6.5 | 259 | – / – (0) | 0.02 |

**reposition**

| controller | n | success | rot ≤ 15° | pos ok | face change | goal face | lost (physical) | tool-contact ends | safety aborts | final rot (°) | final pos (cm) | decisions | ticks | online regret mean / median (n) | latency (s) |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| sim_full | 24 | 23 / 24 (96 %) | 16 | 23 | 0 / 24 | 24 | 0 | 1 | 0 | 12.2 | 1.1 | 2.9 | 93 | 0.0 / 0.0 (64) | – |
| sim2_full | 12 | 11 / 12 (92 %) | 6 | 11 | 0 / 12 | 12 | 0 | 0 | 0 | 13.2 | 1.3 | 3.4 | 139 | 0.8 / 0.0 (41) | – |
| A5_dit | 24 | 9 / 24 (38 %) | 11 | 9 | 1 / 24 | 22 | 1 | 2 | 4 | 34.1 | 8.6 | 5.0 | 146 | – / – (0) | 21.98 |
| Base54 | 24 | 8 / 24 (33 %) | 13 | 8 | 2 / 24 | 19 | 3 | 1 | 4 | 24.7 | 8.0 | 5.0 | 163 | – / – (0) | 0.02 |

**repose**

| controller | n | success | rot ≤ 15° | pos ok | face change | goal face | lost (physical) | tool-contact ends | safety aborts | final rot (°) | final pos (cm) | decisions | ticks | online regret mean / median (n) | latency (s) |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| sim_full | 24 | 8 / 24 (33 %) | 20 | 8 | 10 / 24 | 21 | 0 | 1 | 2 | 17.0 | 9.5 | 8.9 | 355 | 0.0 / 0.0 (192) | – |
| sim2_full | 1 | 0 / 1 (0 %) | 1 | 0 | 0 / 1 | 1 | 0 | 0 | 0 | 11.3 | 10.9 | 8.0 | 352 | 3.6 / 1.8 (8) | – |
| A5_dit | 5 | 0 / 5 (0 %) | 0 | 1 | 1 / 5 | 1 | 2 | 0 | 2 | 76.3 | 8.7 | 7.4 | 237 | – / – (0) | 26.88 |
| Base54 | 24 | 2 / 24 (8 %) | 8 | 3 | 6 / 24 | 13 | 4 | 1 | 5 | 50.7 | 13.8 | 8.0 | 281 | – / – (0) | 0.02 |

**all**

| controller | n | success | rot ≤ 15° | pos ok | face change | goal face | lost (physical) | tool-contact ends | safety aborts | final rot (°) | final pos (cm) | decisions | ticks | online regret mean / median (n) | latency (s) |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| sim_full | 72 | 50 / 72 (69 %) | 55 | 55 | 17 / 72 | 64 | 0 | 3 | 2 | 16.9 | 5.3 | 5.4 | 219 | 0.0 / 0.0 (353) | – |
| sim2_full | 25 | 22 / 25 (88 %) | 18 | 23 | 6 / 25 | 25 | 0 | 1 | 0 | 10.1 | 2.1 | 4.3 | 180 | 2.2 / 0.0 (108) | – |
| A5_dit | 53 | 15 / 53 (28 %) | 17 | 30 | 10 / 53 | 36 | 7 | 4 | 8 | 42.8 | 8.6 | 6.0 | 207 | – / – (0) | 19.94 |
| Base54 | 72 | 14 / 72 (19 %) | 25 | 29 | 14 / 72 | 46 | 13 | 5 | 16 | 40.3 | 10.8 | 6.5 | 234 | – / – (0) | 0.02 |

**Paired contrasts (all three tasks; bootstrap 95 % interval; exact sign test)**

- success sim_full − Base54 over 72 paired trials: +50.0 pp [+37.5, +62.5] (38 / 2 / 32; p = 0.000)
- face_change sim_full − Base54 over 72 paired trials: +4.2 pp [-8.3, +15.3] (11 / 8 / 53; p = 0.648)
- lost sim_full − Base54 over 72 paired trials: -18.1 pp [-26.4, -9.7] (0 / 13 / 59; p = 0.000)
- success sim2_full − Base54 over 25 paired trials: +60.0 pp [+36.0, +84.0] (17 / 2 / 6; p = 0.001)
- face_change sim2_full − Base54 over 25 paired trials: +12.0 pp [+0.0, +24.0] (3 / 0 / 22; p = 0.250)
- lost sim2_full − Base54 over 25 paired trials: -16.0 pp [-32.0, -4.0] (0 / 4 / 21; p = 0.125)
- success A5_dit − Base54 over 53 paired trials: +5.7 pp [-7.5, +18.9] (8 / 5 / 40; p = 0.581)
- face_change A5_dit − Base54 over 53 paired trials: +0.0 pp [-13.2, +13.2] (6 / 6 / 41; p = 1.000)
- lost A5_dit − Base54 over 53 paired trials: -3.8 pp [-17.0, +9.4] (6 / 8 / 39; p = 0.791), add a line to RESULTS (two-step diagnostic) and the A5_dit row to §I, rebuild results/phase_5_4/artifact/index.html 137.8 MB of video and republish the page (same file path / URL).
- Nothing is committed (user rule). Code: scripts/v54, src/opportunistic_play/phase54.
