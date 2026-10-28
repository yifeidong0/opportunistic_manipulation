Conclusion: finish the information comparison with enough seeds to separate the arms, then spend the next week on more teachers per task and a hardware check — not on learning.

1. **(now)** Let the v1 runs finish (box tasks three seeds, tile / plate / bar / ball goal arms, tile and plate teacher arms); report pooled success with Wilson intervals and rollouts to the first success. Criterion: every arm × task cell has ≥ 24 held-out rollouts.
2. **(next)** Teachers that still fail (tile, bar): the tile is pulled out and turned over, but a one-hand flip leaves the palm under the tile, so it must be dropped and then misses the slot; the bar is never lifted (no DexCanvas pinch fits a 2.8 cm bar firmly). Criterion: nominal demonstration reaches the goal and ≥ 0.5 robust success on 8 noisy starts.
3. **(next)** Human-like wrist motion for the teachers. Tried during this run: a faster hand (1 m/s) and 0.65× approach phases bring the peak wrist speed to the human range (0.68–0.84 m/s) but break three of five teachers and leave the median speed and jerk unchanged — the slow, force-limited object-following phases dominate. Next: plan the object-following phases with human velocity profiles and blend phases instead of stopping. Criterion: wrist peak speed, median speed and log dimensionless jerk inside the DexCanvas 10th–90th percentile band (scripts/crt/humanlike.py), success unchanged.
4. **(next)** A third seed for every task, and the teacher arms for the tile / bar / ball once their teachers exist.
5. **(this week)** E3 — five perturbed teachers per task, to separate "this demonstration" from "this kind of information".
6. **(this week)** E4 hardware check of the two simplest reassignments.

**Do not build yet:** a learned role-allocation model (no evidence yet that roles matter beyond ranking); contact-implicit optimisation for transitions (the short physics checks are sufficient at this scale); D (ring) before E1–E2 are settled.
