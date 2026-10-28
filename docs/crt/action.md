Conclusion: finish E1 with three seeds, then test teacher information where the search is the bottleneck (E5) and fix the planner limits behind the plate, ball and wall failures — not learning, and not more teacher polish until the roles are re-checked.

1. **(now, running)** Finish v2 seeds 1–2 (queue ends ≈ 17:30) and rewrite sections 1, 3.4–3.7 and 6 from the full tables. Criterion: every box task × arm has 3 seeds per student, so the two-stage bootstrap sees seed-to-seed variation; report whether any paired arm − goal interval lies above 0.
2. **(next)** E5 scene family with a growing number of goal sequences (extra fixtures, depth 5) at a fixed screening budget. Criterion: the go / no-go in section 7.
3. **(next)** Plate: allow one contact switch inside a merged pivot chain (split the action at the balance point and hold the object with the second contact), or a local contact optimiser for that action. Criterion: a plan with LP-feasible contacts for the jaw and the pusher, and ≥ 1/12 held-out success.
4. **(next)** Ball and walls: inspect the failed climbs (which contact slips, where the ball rolls back) and give the wall pusher compliance (the GCT executor's force-limited mode) instead of jamming. Criterion: ≥ 3/12 for one ball student; the wall student tips the box without a force flag on ≥ 1/12.
5. **(this week)** Re-check the role abstraction on the human-speed teachers (3.2): adapt the velocity window or thresholds until the fast and slow teachers give the same role phases, then use the fast teachers in v3. Criterion: identical coarse role sequences for 7/7 tasks, wrist speeds in the DexCanvas band, jerk in the band for ≥ 6/7.
6. **(this week)** E4 hardware check of the stop tip and the staged-stop flip.

**Done in this round:** the v1 code review (25 confirmed findings fixed, v1 stopped); working tile and bar teachers (8/8 each); the climb-path and wall-pivot planner fixes; the human-speed teacher variant (all 7 teachers in the human wrist-speed band, success kept).

**Do not build yet:** a learned role-allocation model or RL shaping from teacher roles (no teacher arm has shown a gain); D (ring) before E1 and E5 are settled; more teacher programs before the role abstraction is checked at human speed.
