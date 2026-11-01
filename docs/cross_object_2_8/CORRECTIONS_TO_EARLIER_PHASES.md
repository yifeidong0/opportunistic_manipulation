# Corrections found in the Phase 2.8 audit (2026-10-31 19:55)
| claim as written | where | measured | effect |
|---|---|---|---|
| test tools' play excluded from every 2.5 library and model | 2.5 page, memory, summaries | potted meat can and peach records are in L40 via seeded libraries (WM clean) | clean 8 tools: hybrid 98/120 (82 %), library 81/120 (68 %), sim 103/120 (86 %) instead of 125 / 101 / 130 of 150 |
| default-grasp flip90 41/50 | 2.6 RESULTS | 33/50 | mid / flip / side lose no flips; deep 25/50 |
| roll variants intersect the fingers in simulation | 2.6 PLAN, page, summaries | never tested | claim withdrawn, variants simply not evaluated |
| 12 of 19 oracle flip failures never tilted nor reached the step | 2.5 log, page, summaries | 10 of 19 | mechanism unchanged, count corrected |
| 16 000 ticks yield 1 100–1 300 records, ~1 100 face changes per tool | FULL_METHOD | 433 own records, 7 face changes (cracker box) | play is far sparser than stated: effects per tick are the real bottleneck |
| persistence "far worse" at 15 steps | FULL_METHOD | 9.09° vs 6.36° | validation is dominated by resting frames; the rollout metrics overstate contact accuracy |

## Silent arm freeze (found 2026-10-31 22:35)

The IK solver can report failure on a full 30 mm step at some tilted tool poses, and the controller then holds still with no contact and no force. Every intention from such a pose ended as stalled. The bug predates Phase 2.8, so success numbers of earlier phases understate those planners. The 2.7 hybrid on the 2.8 dev suite gave 12/36 before the fix. After the fix, with the same library and model, it gave 30/72. Those two numbers use different trial counts and the second also uses the stricter start rule, so the comparison is indicative only. The 42 % stalled play ticks reported for 2.7 are probably linked to this, not proven.
