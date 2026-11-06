# Phase 2.14 run log

- 11:34 t0. Machine idle (no bdex units), 63 GB disk, slice 19 GB max; torch CPU-only although an RTX 3080 (8 GB) is present.
- 11:40–12:05 assets audited (12 objects load; 6 tools build incl. scissors / knife / large clamp); Phase 2.13 timings read (4k-tick session 190–250 s at 10–11 units; MPC trial 72 s; WM 600 steps ≈ 1.5 h).
- 12:10 DESIGN_214.json frozen (27 contexts: 18 primary balanced sparse + 9 OOD; seeds 1–3; 6,000 ticks; 12 decisions per scene; archive priority weights; transfer windows; MPC manifest rules).
- 11:52 smoke: U scene = 5,931 ticks / 65 s / 576 MB RSS → budget amended to 12,000 (DECISIONS 2), design re-frozen.
- 11:52 predictor fitted on the 869 executed mapped edges of the Phase 2.13 G1 logs (useful rate 0.50; held-out fifth AUC 0.59 vs 0.45 descriptor baseline) and frozen (PREDICTOR_214.json).
- 11:55 smoke gate (results/phase_2_14/smoke/report.json): identical layout and start across the four arms; charged ticks = sum over records = last edge for every arm; 12 decisions per scene; RSS 576 MB; archive 48–63 entries / 10–14 nodes / 8–10 restores per scene; priority terms logged; **restoration determinism on 20 entries: max |A − B| = 0 after 20 ticks**. The resume check failed only because the test's 800-tick budget was already met after one scene (nothing to resume); re-run with a 9,000-tick budget (p214_smoke2).
- 11:57 primary panel launched: U / G0c / Ua / Gg × seeds 1–3 × 18 primary contexts (216 sessions, 12 units, parallel 11; jobs/p214_panel.txt, queue bdex-q214_panel). MPC manifest build running (manifest214.py).
- 11:57 G0c development runs for the Gt pilot launched (seeds 11–12, 6 contexts of tools T0–T1; root results/phase_2_14/dev; queue bdex-q214_dev).
- 12:01 corrected resume check passed: killed after 1 scene / 5,374 ticks, continued to 2 scenes / 9,668 ticks, no scene repeated, archive reloaded with 110 entries → smoke gate 22 checks, 0 failures (SMOKE_214.json).
- 12:14 MPC manifest frozen (MANIFEST_214.json): 308 trials in 27 contexts (70 of 378 slots had no valid goal layout after 8 × 40 sampler attempts, mostly the pudding box and lego brick with the low step / turned wall; listed in the manifest); 132 support-face, 88 repose; starts flat 142 / tippable 118 / class unavailable 48; roles primary 210, OOD tool 42, OOD object 56.
- 12:49 pilot launched 12:44 (8 units, parallel 4). Descriptor baseline score rescaled (DECISIONS 3); descriptor units restarted 12:49. Panel: U 14, G0c 15, Ua 14, Gg 9 of 54 contexts each at 12:36; 0 wall cuts; load 13; slice 8.4 GB.
