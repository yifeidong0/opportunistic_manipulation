# Phase 2.2 run log (2026-10-30)
| time | event |
|---|---|
| 09:58 | branch created; PLAN.md; generic contact-screw generator, effect library, collector / planner / CLI hooks written |
| 10:00 | smoke tests: 600-tick generic play on apple (11 primitives, 8 effect bins, 5 s wall); generic oracle + library-only planners run |
| 10:03 | play pass G1 launched: 15 training effectors x 16000 ticks, independent, seed 31 (`jobs/p22_play_g1.txt`) |
| 10:20 | page v1 published https://claude.ai/artifact/HjXExa98wYLi2rbb97HUK9 ; aggregate22 + refresh loop running; chain waits for G1 |
| 10:24 | G1 first effectors: apple 28 flips / 65 effect bins / 63 rotations ≥ 45° in 16 000 ticks (180 s wall); chain 2 (eval B, few-shot play, OOD) armed on the fine-tuned model |
| 10:26 | G1 done (15 effectors, 180–210 s wall each): 3 700 primitives, flips found generically (apple 28, soup can 15, sugar box 13, spoon 11 ...); models bigft (fine-tune) + big (scratch) training; eval A (library / oracle / random, generic proposals) running |
| 10:45 | eval A first cells: library selector @200 apple 6/15, sugar box 2/15; drift after success and unsafe-force stops seen -> planner now holds at goal (≤ 12°), force-aware prior (library force > 50 N penalised), downward presses capped at 8 mm depth (applies to cells launched later: eval B / OOD) |
