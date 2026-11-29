# Phase 5.5b, part 2: training-data composition (face-change and refinement data)

Written: 2026-11-26 13:52 CET, before any data-composition result. User requests of 13:15, 13:45 and 13:50 (paraphrased): add face-change samples to the training set by sampling configurations and interacting with known primitives, emphasising three extrinsic-dexterity situations (table edge, fixture edge, table–fixture junction), plus more diverse face changes from the privileged controller; add planner push / yaw refinement data on diverse orientations; keep the total training set at the current order of magnitude (about 19 949 candidates); run a two-dimensional ablation of the face-change share (0–50 %) and the refinement share (about 10–50 %), the rest being other data, and find the best composition.

## Hypotheses

- **D1 (face-change share).** At a fixed training-set size, raising the share of distinct face-change candidates from the natural 3 % to 25–50 % raises held-out face-change detection (average precision, recall at the argmax, landing face right) without degrading non-flip error by more than 1° median.
- **D2 (refinement share).** At a fixed size, raising the share of push / yaw candidates collected on all six support faces lowers the refinement and other-motion error on held-out post-face-change states and raises closed-loop placement success.
- **D3 (interaction).** The best composition is interior (neither dimension at its extreme), because the "other" data (pivots, seats, losses) are needed for the remaining outcomes.

## Data

- Start configurations (scripts/v55b/mkstarts55b.py, validated by the Phase 3.8 root validator and visual QA results/phase_5_5b/smoke/startqa.png): `tedge` (footprint 2.5 cm beyond to 2 cm inside the table edge), `redge` (one edge resting on the 10 mm rail, measured rail contact), `junc` (flat, one bottom edge 0.5–2 mm from the rail side), `refine` (any face, anywhere ≥ 3 cm from rail and edge; goal = same face, yaw ±5–45°, COM 2–12 cm).
- Collection (scripts/v55b/genteach55b.sh → scripts/v55b/mpc55f.py, a copy of the Phase 5.5 runner): the T1 teacher records every simulated candidate of each decision group (the same record format as all training data). Face-change families use the `flipseek` pool (16 candidates per decision: edge flip / table pivot / fixture pivot drawn 0.5 / 0.3 / 0.2), refinement uses the `refineseek` pool (multi-scale goal-directed slides, yaw arcs, random slides and pokes). The smoke test with the ordinary full pool gave only 3–8 % face changes at edge states, hence the seek pools.
- Privileged-controller face changes: the T1flip groups (T1 teacher, face-change goals, training roots 1501–1649 odd; 878 face changes in 14 783 candidates).
- Training ids 1500–1999 (inside the training-root range); held-out ids ≥ 5 000 000 in separate directories (edge-state and refinement-state groups, and a closed-loop placement panel), never trained on.

## Candidate categories and the grid

Every recorded candidate is exactly one of: **face change** (settled support face differs from the decision face, not lost), **refinement** (push or yaw family — slide, poke, yaw arc — without face change or loss), **other** (everything else: pivots, seats, edge flips without face change, losses). Each training set has N candidates drawn without replacement from the pooled training data (amended 14:38, DECISIONS E17: main grid N = 10 000 over the full range; size check N = 20 000 for face-change shares {0, 3, 25} % at refinement 30 %, the cells that the collected data support at that size) (old Phase 5.5 training groups, T1flip, new groups): face-change share f ∈ {0, 3, 25, 50} %, refinement share g ∈ {10, 30, 50} %, other 100 − f − g %; 12 cells. Same model and recipe for every cell (planning-consistent face head, ensemble of 3, 6 000 steps) with UNIFORM sampling (no face-change oversampling), so the data share is the only change. Reference: the existing pc_face (natural data, 25 % batch oversampling).

## Evaluation (fixed before results)

- Primary, natural distribution: Dev55 / ValPred55 held-out groups (13 684 candidates, 4.4 % face changes): face-change average precision and AUROC, flip recall / precision at the argmax, landing face right, refinement / other-motion rotation error, same-root top-1 recall and regret.
- Secondary: held-out edge-state groups (face-change detection where it matters) and held-out refinement-state groups (refinement error on all faces).
- Closed loop for the best cell(s) and the reference: Dev55 (72 trials) and the placement panel (same-face position + yaw goals on all faces).
- Decision rule: the best cell maximises face-change average precision on the natural held-out set among cells whose non-flip median errors are within 1° of the best cell; ties broken by top-1 recall. One seed per cell; differences smaller than the 25 / 50 / 100 % learning-curve noise (AUROC 0.71–0.85) are not interpreted.

## Amendment 15:57 — face-change share sweep at N = 20 000 (DECISIONS E20, before any sweep result)

User (15:50): fix the training size at 20 000 and vary the face-change share from 0 to 50 %. Cells: f ∈ {0, 3, 10, 25, 50} %, N = 20 000 distinct candidates, the non-face remainder drawn uniformly from all non-face candidates (scripts/v55b/grid55b.py `--g -1`, tags f??_gnat_n20k); planning-consistent face head, ensemble of 3, 6 000 steps, uniform sampling. Data: flip-seek collection until the training pool holds ≥ 10 500 distinct face changes or 23:00 (scripts/v55b/sweep55b.sh). Evaluation: the offline held-out metrics above (natural, edge_val, refine_val) and closed loop for every cell on Dev55 (72 trials, tags S20_f??) and the placement panel (48, PL_S20_f??), against PC_face_flip, PC_face and B-combined on matched trials (exact sign test on discordant pairs; scripts/v55b/sweeptab55b.py → analysis/sweep20k.md). Hypothesis D1 is read from this sweep: success = held-out face-change AP rising with the share and Dev55 closed-loop success above PC_face_flip for some share; one seed per cell, so closed-loop differences of a few trials are not interpreted.

## Amendment 23:00 — attribution controls for the sweep (DECISIONS E23, before any control result)

Observed (22:56): no N = 20 000 sweep cell beats PC_face_flip on Dev55 (23–31 / 72 vs 36 / 72), and success shows no trend with the face share (f50 vs f00: 15 / 7 discordant, p = 0.13). The sweep cells differ from PC_face_flip in four ways at once: training size (20 000 vs 37 299), the non-face remainder (48–65 % of each cell comes from edge-state flip-seek starts, which the planner rarely visits; only 6 000–8 900 planning-distribution candidates remain), batch sampling (uniform vs 25 % face-change batches) and the face share. Four controls (scripts/v55b/ctl55b.py: same pooled cache, network, ensemble of 3, 6 000 steps, batch 256, evaluation; one seed each):

| Tag | Training data | Batch sampling | Question |
|---|---|---|---|
| C_all | all 90 206 pooled candidates (old, T1flip, edge, refine; 10 671 face changes) | 25 % face changes (pc_face recipe) | Do the new face-change data help when added rather than substituted? |
| C_plan_s1 | old + T1flip (37 299, = PC_face_flip's data), seed 1 | 25 % face changes | Retrain noise (seed and code path) of the PC_face_flip result |
| C_plan_u | old + T1flip (37 299), seed 0 | uniform | Effect of face-change batch oversampling |
| S20p_f25 | N = 20 000: 5 000 face changes from all sources + 15 000 non-face from old + T1flip only | uniform | Is the edge-state remainder what lowers the sweep cells? (compare S20_f25) |

Plus, as planned, the best N = 10 000 grid cell by the decision rule above (tag G10_<cell>). Closed loop for every arm: Dev55 (72; tags as above) and the placement panel (48; PL_<tag>), same runner and limits as the sweep. Reading rules (fixed now): a difference between two arms counts as a gain only if it is larger than the retrain difference |C_plan_s1 − PC_face_flip| on Dev55 and its exact sign test on discordant pairs gives p < 0.05; otherwise it is reported as no detectable difference. The edge-state remainder is called the cause of the sweep drop only if S20p_f25 exceeds S20_f25 under this rule.
