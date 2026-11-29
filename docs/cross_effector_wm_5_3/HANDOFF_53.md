# Phase 5.3 handoff

Updated: 2026-11-25 03:42. Status: COMPLETE. Nothing is running. Final collector V13 (RESULTS §R, §S); world models §I; MPC panels §K (K.3–K.7); pages: 5.3 https://claude.ai/artifact/EKKx2mYucpCgweW2AFtVHi, 5.2 https://claude.ai/artifact/3TcyckDumJEUmjYwduK2Xn. Next ideas: REPORT_53 §4. Extension in progress (03:46): Phase 5 x0-DiT trained on the V12c data (results/phase_5_3/wm/models/V12c_dit; unit bdex-p53_dit_V12c), then gate52 (kind dit) and MPC panels as WM-V12c-DiT (mpc52 --dit; units bdex-p53_mpc_DIT_*).

## Code
- scripts/v53/play53.py (Collector53 on play52.Collector52; variants V1 / V2 / V3 / V2r33 / V3r33 / V4 registered in results/phase_5_3/registry/variants53.json), chain53.sh, stats53.py; metrics52.py now also reports contact-conditioned face changes / transitions (fields face_changes_contact*, support_transitions_contact_distinct, support_transition_contact_auc).

## Resume
- Smoke: `JOBS="V3:0:600:results/phase_5_3/runs/smoke/V3_s0 ..." bash scripts/v53/chain53.sh`; dev: 10,000 ticks, seeds 0 and 1 per variant → results/phase_5_3/runs/dev/<V>_s<seed>; metrics: `python scripts/v52/metrics52.py --runs results/phase_5_3/runs/dev --budget 10000 --out results/phase_5_3/analysis/dev` then `python3 scripts/v53/stats53.py --metrics results/phase_5_3/analysis/dev/metrics.json results/phase_5_2/analysis/dev2/metrics.json --out results/phase_5_3/analysis/dev`.


## State at 2026-11-25 00:24
- Best so far: V10u (yield bandit with priors + uniform exploration) 4.00 ± 1.60 contact face changes / 1k at 10k (2 seeds), V10 3.45; V9c 2.80 (source selection only; confirmation running → results/phase_5_3/runs/confirm/V9c_s<0,1,2>). Round 6 adds successor value + stronger novelty (V11, V11c).
- Next: (1) score round 6 (`metrics52 --runs results/phase_5_3/runs/dev --budget 10000 --out results/phase_5_3/analysis/dev`, then stats53); (2) confirmation of the best bandit variant: three units `JOBS="<V>:<s>:40000:results/phase_5_3/runs/confirm/<V>_s<s>" bash scripts/v53/chain53.sh`; (3) metrics52 on results/phase_5_3/runs/confirm at 40k + stats53 against results/phase_5_2/analysis/confirm/metrics.json; (4) `ARM=<V> bash scripts/v53/wm53.sh` in env opman_gpu (one GPU job); (5) MPC: `TAG=WM-<V> ENS=results/phase_5_3/wm/models/<V> ROOTS=100-123 OUT=results/phase_5_2/mpc/dev24 EXTRA='--rank-all --log' bash scripts/v52/mpc_chain52.sh` and the same with ROOTS=200-295 OUT=results/phase_5_2/mpc/confirm96 EXTRA='--log' (the 5.2 baselines, random and sim panels are reused; same roots); (6) videos: allvid52 --runs results/phase_5_3/runs/confirm/<V>_s0 (16×, ≤ 40 MB), compare52 with the 5.2 seed-0 runs, mpcvid52 spec/grid on confirm96 with --arms WM-U52 WM-Ours52 WM-<V> sim; (7) docs + page (site53 from site52) + interesting_results/53.


## State at 2026-11-25 01:31
- Units: bdex-p53_mpc_V10u_{dev,c96}, bdex-p53_mpc_V11_{dev,c96} (running), bdex-p53_conf_V12c_{0,1,2} (seed 2 waits for a worker), bdex-p53_wm_V12c (waits for the 3 runs), bdex-p53_mpc_V12c_{dev,c96} (wait for the model), bdex-p53_mpcvid (waits for WM-V10u c96 = 96).
- Remaining after those: `python scripts/v52/mpc52.py --out results/phase_5_2/mpc/confirm96 --table` and dev24 → RESULTS_53 §K.3–K.5; lying53.py on results/phase_5_3/runs/confirm → §O for V12c; V12c gate rows → §I.4; `bash scripts/v53/copy_interesting53.sh`; `python3 scripts/v53/site53.py` → results/phase_5_3/artifact; publish results/phase_5_2/artifact/index.html and results/phase_5_3/artifact/index.html as NEW private artifacts (files in batches ≤ 64 MB, total ≤ 256 MB each) when no unit is running; memory note phase53; final REPORT_53 §0.


## State at 2026-11-25 01:57
- Running: bdex-p53_wm_V12c (GPU; then gates), bdex-p53_mpc_V12c_{dev,c96}, bdex-p53_mpcvid (5.3 same-trial grid WM-U52 | WM-Ours52 | WM-V10u | sim on confirm96), bdex-p53_vid_V12c (play video), bdex-p53_viz3 (figures with V12c).
- Then: V12c gate rows → RESULTS §I.4; `python scripts/v52/mpc52.py --out results/phase_5_2/mpc/confirm96 --table` → §K.5; `bash scripts/v53/copy_interesting53.sh`; `python3 scripts/v53/site53.py`; publish results/phase_5_2/artifact/index.html (221 MB of video, 22 files) and results/phase_5_3/artifact/index.html as NEW private artifacts in ≤ 64 MB batches when no unit runs; final REPORT_53 §0 / §4; memory note phase53 (written).


## State at 2026-11-25 02:17 — closeout checklist
- [x] RESULTS_53 §A–§O, REPORT_53 §0–§4, registry rounds 1–7, memory note phase53.
- [ ] bdex-p53_mpcvid → results/phase_5_3/videos/mpc_same_trials.mp4 (WM-U52 | WM-Ours52 | WM-V10u | sim; 24 roots; the V12c model finished after the spec was built — regenerate with --arms WM-U52 WM-Ours52 WM-V12c sim if time permits).
- [ ] `python3 scripts/v53/site53.py` → results/phase_5_3/artifact; `bash scripts/v53/copy_interesting53.sh <url>`; publish results/phase_5_2/artifact/index.html and results/phase_5_3/artifact/index.html as new private artifacts (files in ≤ 64 MB batches, ≤ 256 MB each); write the URLs into REPORT_52 / REPORT_53 and interesting_results READMEs.

## State at 2026-11-25 05:03
- Running: bdex-p53_dit_Ours52 (GPU, DiT on the 5.2 staged data, 3,450 / 6,000 steps), bdex-p53_mpc_DIT_c96 (WM-V12c-DiT, 41 / 96), bdex-p53_mpc_DIT13_{dev,c96} (WM-V13-DiT, 5 / 24 and 9 / 96), bdex-p53_mpc_DIT52_{dev,c96} (waiters for the Ours52 DiT gate).
- Then: `python scripts/v52/mpc52.py --out results/phase_5_2/mpc/confirm96 --table` and the same for dev24 → RESULTS §K.8 (paired contrasts: scratch pair53.py, or the --table contrasts vs sim / WM-U52 / random); Ours52 DiT gate row → §I.9; REPORT §0 "Downstream" + §4; `python3 scripts/v53/site53.py`; republish https://claude.ai/artifact/EKKx2mYucpCgweW2AFtVHi (text only, files already uploaded); `bash scripts/v53/copy_interesting53.sh`; memory note. If a panel is incomplete at 08:30, report it as partial with its count.

## State at 2026-11-25 06:19
- RESULTS §I.9 and §K.8 written (DiT control gate; DiT panels: V12c-DiT final 96 / 96, V13-DiT partial 62 / 96, Ours52-DiT partial 20 / 96). Units still running: bdex-p53_mpc_DIT13_c96, bdex-p53_mpc_DIT52_{dev,c96}; they append root files only, nothing else depends on them.
- To finish the two partial panels after they complete: `P39_CTX=p52 PYTHONPATH=src python scripts/v52/mpc52.py --out results/phase_5_2/mpc/confirm96 --table` (and dev24) and replace the partial rows / contrasts in §K.8 (paired contrasts vs any controller: the `pair53.py` helper logic in §K.7 — bootstrap over common DONE roots + exact sign test). Then rebuild `python3 scripts/v53/site53.py` and republish https://claude.ai/artifact/EKKx2mYucpCgweW2AFtVHi.
- 06:20 Page rebuilt (results/phase_5_3/artifact/index.html, 190 MB of video already uploaded) with §I.9 / §K.8; the republish to https://claude.ai/artifact/EKKx2mYucpCgweW2AFtVHi was denied by the Claude Code auto-mode permission classifier — republish it (Artifact publish with that url, text only) once the user allows it. interesting_results/53 refreshed.

## State at 2026-11-25 07:04 — closing
- RESULTS §K.8 final for WM-V12c-DiT and WM-V13-DiT (96 / 96 each); WM-Ours52-DiT 53 / 96 (unit bdex-p53_mpc_DIT52_c96 still running, appends root files only). To finalise that row later: the two `mpc52.py --table` commands above, then replace the WM-Ours52-DiT row and its contrasts in §K.8; rebuild the page with `python3 scripts/v53/site53.py` and republish (Artifact publish of results/phase_5_3/artifact/index.html with url https://claude.ai/artifact/EKKx2mYucpCgweW2AFtVHi; the automatic republish was denied by the permission classifier in this session).
- Everything else of Phase 5.3 is complete and on disk: RESULTS §A–§T, §I.1–I.9, §K.2–K.8, §S/S.2; REPORT §0–§4; registry rounds 1–9; interesting_results/53 refreshed; docs are not committed (user rule: no commits unless asked).

- 2026-11-25 13:53: WM-Ours52-DiT 96 / 96 complete; RESULTS_53 §K.8 final row and contrasts added. Phase 5.3 has no running units.
