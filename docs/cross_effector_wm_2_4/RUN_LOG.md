# Phase 2.4 run log
| time | event |
|---|---|
| 23:04 | branch from 94e56ed; routes R0-R2 launched |
| 23:11 | load 29 / slice 15 GB with 23 jobs: paused R1b (execution knobs) and R6 (library pass); they restart after the R1/R3 sweeps |
| 00:05 | R1 (planner knobs) and R3 (refine / recovery) sweep cells mostly finished: 22 variants × 60 trials; range 53–78 %; best hyb_h45 35/45 (3 cells), hyb_noabort and hyb_wl03 43/60 (72 %); 2.3 reference 60/61 %. Differences below ~12 points are noise (60 trials). |
| 00:10 | Oracle ladder B24 @300 (same 24 proposals, simulator ranking, 10 starts): apple 29/30, marker 25/30, sugar box 18/30 → 72/90 = 80 %; flip90 17/30 (57 %). Oracle C48 (richer proposals, 5 starts) 41/60 = 68 %, flip 6/20: richer proposals do not help the oracle. Flip taxonomy of oracle failures: sugar box 'no_tilt' in 3/10, i.e. none of ~200 proposals per trial tilts the cube → proposal-space limit, not ranking. |
| 00:14 | Bug: candidate traces of skill-* policies were written only when the contact executor was on (indentation slip from 2.3). Fixed in planning/evaluation.py; dual model/oracle scoring verified (24 candidates per decision). |
| 00:20 | Launched WM ranking-accuracy diagnostic (jobs/p24_rank.txt, 9 effectors × 5 starts, model-only g2wide, every decision oracle-scored, parallel 2) and flip-recall of g2wide on unused G3/G4 play (p24_fliprecall_g2wide). Page gets a 'World-model accuracy' section (open-loop error, flip recall, ranking vs oracle). |
