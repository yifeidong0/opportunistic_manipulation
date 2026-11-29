# Phase 5.3 plan — efficient contact-transition coverage for play data (overnight iteration, 2026-11-24 23:35 → 2026-11-25 09:00)

User directive (23:25): until 09:00, iterate on the Phase 5.2 collection problem — cover as many states, actions, object-motion modes and contact transitions (above all stable face changes and the three extrinsic-dexterity pivots: table, fixture, table edge) as possible per simulation budget; borrow implementation ideas from the related work listed in the Phase 5.1 spec; iterate the current collector and also try different approaches; for the most promising methods and the baselines, measure downstream MPC success and save many (size-limited) rollout videos; clean early-phase videos (done 23:30: 34.4 GB, manifest results/cleanup_videos_2026-11-24.txt; interesting_results untouched). Guiding idea: random exploration + pivot / face-change primitives (three extrinsic-dexterity routes) making up 1/3–1/2 of the data; diversity, efficiency, connectivity; contact transitions are the key feature.

## Fixed system and budget accounting (unchanged from 5.2)
Box 036_wood_block, screwdriver grasp g0, interior 8 mm step (layout52), finite table edge; Phase 3.11 executor; charged ticks = every simulated tick (rollouts, restores, root validation, settling, verification). Metrics = metrics52 + the contact-conditioned face-change count (5.2 §D.1) as the primary efficiency metric.

## What 5.2 taught (starting point)
1. Stable face changes with tool contact per 1,000 ticks: uniform 1.37, graph continuation 1.44, coverage-only 1.15, staged routes 1.85 (3 seeds × 40k). Routes help but 70 % of the budget on routes bought only +35 %; many route attempts (fixture: 5–19 face changes per 100–190 attempts) are wasted.
2. 10–25 % of the staged collector's registered face changes were constructed pre-pivot sources toppling without contact → constructed sources must be settled and verified stable before use.
3. Coverage-only play keeps the widest orientation / signature coverage (transient states); the staged collector has the most stable orientation cells and distinct support transitions (16 vs 8–15).
4. The table pivot from reached sources yields 10–18 % face changes per attempt, from constructed partial tilts 30–60 %; fixture pivots rarely complete; edge flips are the most reliable per attempt but need a transport first.
5. Downstream: the world model trained on staged data is the best of the four offline and in the 24-root MPC panel (12 / 24 face changes vs 9–10), but far below the simulator oracle.

## Hypotheses for 5.3
- H1 (transition targeting): selecting the (source support face → target face) pair with the fewest contact face changes and proposing the pivot whose axis class moves toward that face raises distinct contact transitions per tick over the staged collector (≥ +30 % distinct transitions at 10k, ≥ +25 % contact face changes / 1k).
- H2 (stable constructed sources): settling and verifying constructed pre-pivot sources removes the no-contact artefact and raises the contact face-change yield per route tick.
- H3 (cell archive, Go-Explore / KPIECE): source selection by 1/√(visits) over discrete cells (support face × orientation 30° bin × proximity class) with an 'exterior' bonus (few distinct outgoing transitions) keeps orientation coverage at the coverage-only level while routes take 1/3–1/2 of the ticks.
- H4 (downstream): the data of the best 5.3 collector trains a better world model (face-change subset, ranking) and a better MPC (face-change success on the 24 / 96-root panels) than the 5.2 staged data at the same budget.

## Variants (all on play52 machinery; registered before the dev runs)
- V0 = Ours52 (frozen 5.2 collector, reference) and the 5.2 baselines U52 / G3R52 / Cov51R52 (confirmation runs reused).
- V1 'RandPivot': uniform play 50 % + pivot families 50 % (tpivot / hpivot / eflip5 with their transports when the pre-pivot condition is unmet) from uniformly chosen stable archived states; no coverage machinery; constructed sources off. The user's baseline idea.
- V2 'TransTarget': V1 + transition targeting (H1): pick the least-covered plausible (face → face) pair, choose the source among archived stable states on that face (1/√visits), choose the pivot family and axis sign toward the target face; routes 50 %.
- V3 'TransTarget+Cells': V2 + Go-Explore cell archive for the non-route half (H3) + stable-verified constructed sources ≤ 25 % of route ticks (H2).
- V4 'StagedFix': Ours52 with stable-verified constructed sources and route share 0.5 (minimal fix of 5.2).
Decision on dev (10k ticks, seeds 0 and 1 each, ≈ 2 min per run): rank by contact face changes / 1k, distinct contact transitions, stable orientation cells, reached cells, loss; carry the best two (plus V0 / U52 as references) to confirmation (3 seeds × 40k), then WM (wm52 recipe, w512, pose-weighted repair settings if 5.2 r1 is better) and MPC (mpc52: oracle reused, 24 dev + 96 confirmation roots), videos (play videos at 16×, ≤ 40 MB each; MPC same-trial grids at 1.0×), docs and page.

## Schedule (target)
23:35–00:20 implement play53 variants + stability verification; dev runs 10k × 2 seeds × 4 variants (≈ 20 min of simulator time in parallel).
00:20–01:00 analyse, one iteration round (e.g. route share 1/3 vs 1/2, archive weights), second dev round.
01:00–02:30 confirmation 3 seeds × 40k for the best two (parallel chains).
02:30–04:30 WM training (GPU) + gates; MPC dev24 + confirm96 for the best two (+ reuse 5.2 baselines).
04:30–08:00 videos, analysis, docs; 08:00–09:00 page (new private artifact), interesting_results/53, handoff.
