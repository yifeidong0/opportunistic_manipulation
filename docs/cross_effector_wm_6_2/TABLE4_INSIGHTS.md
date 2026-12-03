# Table IV selection data: which tools and grasps work (analysis, 2026-12-03 23:40 CET, laptop)

**Source.** The three Table IV selection runs `SEL64_SEL_F62m_s0`, `_s1` and `_s2` (E64), read without modification.
- Each run executes all 67 training tool-grasp configurations (14 everyday objects used as tools, up to 5 grasps each) on the same 150 selection tasks (50 per object category: box, medium, small; tasks alternate reorient / reposition / repose).
- Each seed uses its own trained model (F62m_s0/s1/s2) and the selection planner (16 decisions, K = 4).
- Fixture: one 8 mm step for every trial.
- Outcome rule: `sel64.outcome`. A task without a valid goal or start is excluded.
- Valid executions: 25 842 of 30 150. A task appears in all three seeds, so the seeds are not independent samples of tasks.
- Code: `scripts/v62/tab4_insight62.py`. Output: `results/phase_6_2/sel64/insight/insight.json`.

**Grasp families** (GRASPS_61; scripts/v31):
- **T** = transverse: the tool's long axis lies across the fingers. **A** = axial: the long axis lies along the approach direction.
- **handle** = grasped near the handle end, so the conventional working end is exposed. **head** = grasped near the head, so the unconventional end is exposed. **mid** = grasped in the middle, so both ends are exposed.
- **Tip reach** = distance from the grasp to the exposed working tip. **Grasp width** = finger opening, i.e. the tool's thickness at the grasp.

## Main findings

1. **Tool identity has a small but reproducible effect.**
   - Pooled tool success ranges from 59.0 % (mustard bottle) to 68.4 % (cracker box).
   - The tool ranking agrees across model seeds: Spearman 0.80-0.88 for each pair of seeds.
   - The 10 best configurations by seed 0 score 66.6 % and 68.4 % in seeds 1 and 2; the 10 worst score 57.9 % and 58.4 %. A gap of about 9 pp replicates with independently trained models.
   - Caveat: the tasks are the same in every seed. The split-half reliability of the configuration ranking over *tasks* is lower (Spearman 0.50), so the ranking of individual configurations is only moderately stable on new tasks.
2. **Configuration explains little of the outcome; the task explains most of it.**
   - A two-way decomposition of the per-execution success, averaged over seeds, gives configuration 0.8 % of the variance, task 73.9 %, and interaction plus seed 25.3 %.
   - Of the variance between configurations, 40 % lies between tools and 60 % between grasps of the same tool.
3. **Geometry predicts the bad configurations.**
   - Compact tools with wide flat or rounded contact faces lead (cracker box, soup can, sponge, pear). Slender or long tools trail (screwdriver, fork, scissors, banana, mustard bottle).
   - Grasp width correlates with configuration success (Spearman +0.39, n = 67). Tip reach correlates slightly negatively (-0.14).
   - The five T-handle grasps with tip reach above 15 cm average 56.5 %, versus 64.3 % for the other 62 configurations. Four of the five worst configurations are of this kind; the fifth worst (mug g2) is also a long T-handle grasp, with 12 cm reach.
   - By grasp family: A-handle 66.0 % (20 configurations), A-head 64.3 % (8), T-mid 64.0 % (5), T-head 63.6 % (16), T-handle 60.8 % (18).
   - Plausible mechanism (hypothesis, not tested): a long transverse lever amplifies small grasp slip and wrist error at the tip, and a thin tip gives a small contact patch for pushing and pivoting. An OLS fit of success on width, reach and the T-handle indicator explains R² = 0.33 of the variance between configurations.
4. **The model and planner adapt the skill mix to the tool.**
   - Round tools (softball, tennis ball, apple) rely more on tabletop pivots and pokes: tpivot 24-27 %, poke 16-17 %, yaw arc 8-12 % of decisions.
   - Elongated tools (fork, screwdriver, scissors, banana) use yaw arcs more: 25-26 %.
   - This is the same planner with no tool-specific rule, so the skill mix emerges from the learned outcome predictions.
5. **Tools are complementary per task.**
   - With per-task success counted as at least 2 of 3 seeds, the best single configuration (soup can g3) solves 93 of 130 valid tasks.
   - Six greedily chosen configurations solve 111. Some configuration solves 116; 14 tasks are solved by none.
   - Most tasks are solved by most configurations (56 of 130 tasks by 80-99.9 % of them). The tool matters on a minority of tasks, and on those it matters a lot.
6. **Task type dominates.**
   - Reposition succeeds in 77 %, reorient in 63 % and repose in 48 % of executions.
   - Every tool keeps this order, and the tool spread is largest on repose (39-54 %).

## Per-tool success (pooled over grasps, tasks and seeds)

| Rank | Tool | Grasps | Success (pooled) | % | Grasp range % | box / medium / small % | reorient / reposition / repose % | seed 0 / 1 / 2 % | Most-used skills (share of decisions) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 003_cracker_box | 3 | 759 / 1110 | 68.4 | 67-70 | 68 / 70 / 67 | 65 / 83 / 53 | 68 / 68 / 69 | slide 37 %, yawarc 22 %, tpivot 19 % |
| 2 | 005_tomato_soup_can | 5 | 1290 / 1926 | 67.0 | 65-72 | 64 / 70 / 68 | 68 / 79 / 51 | 67 / 66 / 68 | slide 39 %, tpivot 22 %, yawarc 17 % |
| 3 | 026_sponge | 5 | 1288 / 1929 | 66.8 | 64-69 | 62 / 70 / 69 | 65 / 78 / 54 | 67 / 67 / 66 | slide 38 %, yawarc 23 %, tpivot 19 % |
| 4 | 016_pear | 5 | 1278 / 1938 | 65.9 | 61-69 | 62 / 67 / 68 | 64 / 81 / 50 | 66 / 66 / 66 | slide 39 %, tpivot 21 %, yawarc 18 % |
| 5 | 054_softball | 5 | 1233 / 1926 | 64.0 | 60-66 | 58 / 67 / 66 | 61 / 77 / 50 | 65 / 65 / 62 | slide 41 %, tpivot 27 %, poke 17 % |
| 6 | 056_tennis_ball | 5 | 1236 / 1935 | 63.9 | 63-65 | 59 / 67 / 65 | 62 / 78 / 48 | 64 / 64 / 64 | slide 41 %, tpivot 25 %, poke 16 % |
| 7 | 013_apple | 5 | 1233 / 1932 | 63.8 | 59-67 | 57 / 70 / 64 | 61 / 77 / 50 | 63 / 64 / 64 | slide 40 %, tpivot 24 %, poke 16 % |
| 8 | 043_phillips_screwdriver | 5 | 1227 / 1929 | 63.6 | 62-65 | 60 / 67 / 64 | 65 / 77 / 46 | 63 / 63 / 65 | slide 36 %, yawarc 25 %, tpivot 19 % |
| 9 | 030_fork | 5 | 1228 / 1938 | 63.4 | 61-65 | 59 / 68 / 63 | 63 / 78 / 45 | 63 / 64 / 64 | slide 35 %, yawarc 25 %, tpivot 20 % |
| 10 | 037_scissors | 5 | 1214 / 1938 | 62.6 | 59-66 | 61 / 61 / 66 | 61 / 78 / 46 | 63 / 62 / 63 | slide 36 %, yawarc 25 %, tpivot 20 % |
| 11 | 073-b_lego_duplo | 5 | 1206 / 1935 | 62.3 | 60-65 | 61 / 63 / 63 | 59 / 76 / 48 | 62 / 62 / 63 | slide 39 %, tpivot 21 %, yawarc 20 % |
| 12 | 025_mug | 5 | 1186 / 1926 | 61.6 | 54-67 | 57 / 66 / 62 | 61 / 75 / 45 | 63 / 61 / 61 | slide 38 %, tpivot 24 %, yawarc 16 % |
| 13 | 011_banana | 4 | 942 / 1548 | 60.9 | 54-66 | 59 / 64 / 59 | 63 / 73 / 43 | 59 / 63 / 61 | slide 36 %, yawarc 26 %, tpivot 20 % |
| 14 | 006_mustard_bottle | 5 | 1140 / 1932 | 59.0 | 54-67 | 54 / 62 / 60 | 59 / 75 / 39 | 59 / 59 / 59 | slide 37 %, tpivot 21 %, yawarc 21 % |

**Top 10**

| Rank | Tool | Grasp | Grasp family (affordance) | Success | % | seed 0 / 1 / 2 % | Tip reach (m) | Grasp width (m) |
|---|---|---|---|---|---|---|---|---|
| 1 | 005_tomato_soup_can | g61_3 | A-handle (conventional tip) | 275 / 384 | 71.6 | 74 / 71 / 70 | 0.069 | 0.068 |
| 2 | 003_cracker_box | g61_0 | A-handle (conventional tip) | 262 / 375 | 69.9 | 70 / 67 / 72 | 0.173 | 0.071 |
| 3 | 016_pear | g61_4 | T-head (unconventional end) | 270 / 390 | 69.2 | 68 / 68 / 72 | 0.095 | 0.057 |
| 4 | 026_sponge | g61_1 | A-handle (conventional tip) | 265 / 384 | 69.0 | 70 / 68 / 70 | 0.073 | 0.078 |
| 5 | 026_sponge | g61_0 | T-handle (conventional end) | 267 / 387 | 69.0 | 70 / 69 / 68 | 0.083 | 0.077 |
| 6 | 003_cracker_box | g61_1 | A-handle (conventional tip) | 249 / 363 | 68.6 | 69 / 68 / 69 | 0.199 | 0.072 |
| 7 | 005_tomato_soup_can | g61_1 | A-handle (conventional tip) | 263 / 384 | 68.5 | 67 / 66 / 72 | 0.066 | 0.069 |
| 8 | 016_pear | g61_0 | T-handle (conventional end) | 264 / 387 | 68.2 | 71 / 66 / 68 | 0.064 | 0.060 |
| 9 | 013_apple | g61_3 | A-head (unconventional tip) | 261 / 387 | 67.4 | 65 / 67 / 71 | 0.054 | 0.075 |
| 10 | 013_apple | g61_2 | A-head (unconventional tip) | 258 / 384 | 67.2 | 69 / 68 / 65 | 0.048 | 0.073 |

**Bottom 10**

| Rank | Tool | Grasp | Grasp family (affordance) | Success | % | seed 0 / 1 / 2 % | Tip reach (m) | Grasp width (m) |
|---|---|---|---|---|---|---|---|---|
| 58 | 054_softball | g61_0 | A-handle (conventional tip) | 231 / 384 | 60.2 | 62 / 59 / 59 | 0.059 | 0.073 |
| 59 | 037_scissors | g61_4 | T-head (unconventional end) | 233 / 390 | 59.7 | 59 / 61 / 59 | 0.162 | 0.011 |
| 60 | 013_apple | g61_0 | T-handle (conventional end) | 230 / 387 | 59.4 | 59 / 60 / 60 | 0.077 | 0.060 |
| 61 | 037_scissors | g61_1 | T-head (unconventional end) | 230 / 387 | 59.4 | 60 / 62 / 56 | 0.164 | 0.014 |
| 62 | 011_banana | g61_2 | T-head (unconventional end) | 229 / 390 | 58.7 | 57 / 59 / 60 | 0.170 | 0.046 |
| 63 | 006_mustard_bottle | g61_3 | T-handle (conventional end) | 217 / 387 | 56.1 | 53 / 58 / 57 | 0.178 | 0.051 |
| 64 | 006_mustard_bottle | g61_4 | T-handle (conventional end) | 217 / 387 | 56.1 | 55 / 54 / 59 | 0.181 | 0.046 |
| 65 | 006_mustard_bottle | g61_0 | T-handle (conventional end) | 210 / 387 | 54.3 | 58 / 50 / 54 | 0.178 | 0.048 |
| 66 | 011_banana | g61_0 | T-handle (conventional end) | 209 / 387 | 54.0 | 56 / 54 / 52 | 0.169 | 0.043 |
| 67 | 025_mug | g61_2 | T-handle (conventional end) | 209 / 387 | 54.0 | 55 / 55 / 52 | 0.119 | 0.052 |

## H3 reframing options (for the paper; user decision pending)

The original H3 says that selecting the tool and grasp improves success. Selection gains only 2-3 pp, not significantly, and the selected configuration changes with the seed (P37, P39). Measured facts that the selection data support instead:

- **A. Robustness of tool-agnostic control.** One model and planner, with no tool-specific tuning, reaches 54-72 % with every one of 67 everyday-object tool-grasp configurations; the configuration explains under 1 % of outcome variance. The claim becomes that the outcome model lets arbitrary graspable objects serve as temporary end-effectors without per-tool engineering.
- **B. What makes a good temporary end-effector.** The tool ranking is reproducible across models: compact, wide-faced tools beat long, thin ones, and long transverse handle grasps are the worst (about 8 pp below the rest). This is a measured, interpretable geometric regularity.
- **C. Per-task complementarity.** A tool library has value per task: 6 configurations cover 111 of 130 tasks versus 93 for the best single one. Predicting the right tool per task from the world model remains open; one-step WM ranking reached ρ ≈ 0.05 in P38.

Recommendation: combine A and B as H3 ("the controller is tool-agnostic, and the residual tool effect follows contact geometry"), with C as a limitation and future work. Table IV can then show tool-level success with the selection rows below it.
