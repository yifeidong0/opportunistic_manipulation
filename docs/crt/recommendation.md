*Interim, 2026-10-28 09:00, from v2 seed 0; revisit when seeds 1–2 finish.*

**Recommendation: keep the stable-state pipeline (A) as the vehicle, make contact-role reassignment the primary claim, and test teacher information only where the search is the bottleneck (E5) before investing more in it.**

| rank | direction | reason from the evidence | measurable success criterion |
|---|---|---|---|
| 1 | **A + role reassignment as the claim** | the stop / staged-stop / tool results are large and clean (A1 jaw: 0/12 open table → 12/12 with a stop; A2: 12/12 with two staged stops), and the planner finds them from the goal alone | on seeds 0–2, every fixture student beats its open-table counterpart on ≥ 2 of A1–A3 with a paired run-level interval above 0 |
| 2 | **E5: teacher information where the search is too large** | at 3–15 goal sequences per box cell the goal-only search already screens the useful sequences, so a ranking prior has little room (inference); the subgoals prior even hurt on A2 | in a scene with ≥ 50 goal sequences per cell (more fixtures, depth 5), a teacher arm beats goal only by > 0.15 at a budget that screens ≤ 10 % of the sequences |
| 3 | **C (contact-implicit transitions) for the plate only** | the plate fails because one action needs a contact switch; a local optimiser over contacts inside an action is the direct fix | a feasible plan and ≥ 1/12 held-out success for the plate jaw or pusher |
| – | D (RL with teacher shaping), E (learned role prior) | not before a teacher arm shows any gain | – |

*Disagreement to keep visible:* the planner stages are close to CMGMP and SCSP (section 4); if E5 also shows no teacher gain, the honest paper is "goal-driven contact-role reassignment with fixtures and tools, validated against physics-valid dexterous demonstrations", not "transfer from demonstrations".
