# Paper changes collected during Phase 6.2 (to give to the user after all runs end, Fri 12-04 03:00)

Started 2026-12-01 10:50 CET. Reference: paper/rss.pdf (11-30 23:32, committed 12-01 as the master plan). Each item: where, what the
paper says now, what the experiments actually do, suggested change. Numbers are filled in only from verified results (RESULTS_62.md).

| # | Where | Paper now | As run in Phase 6.2 | Suggested change |
|---|---|---|---|---|
| P1 | Sec. IV-C, Sec. V "Other experiments" | defaults H = 4, N = 24, K = 8 | H = 2 with beam: step 1 = full feasible pool (median about 16 feasible candidates in Phase 6.1 checks, v3 to be measured), K = 8; B = 3 best first skills expanded with N2 = 12, K2 = 4; OMO-WM also at H = 1 | state the beam search under Eq. (4); defaults H = 2, B = 3, N2 = 12, K = 8 / 4; H ablation {1, 2} |
| P2 | Sec. V H2, Table III | budgets 1,000 to 2,000 transitions per combination | 100 to 400 per combination of coverage play; ours matched by equal simulated control steps | rewrite the budget sentence; define the simulation budget |
| P3 | Sec. V H2 | coverage-driven play described in one clause | start = least-visited of 8 proposals over (support face, yaw, position, support context); skill = need / novelty; geometric off-table guard; goal-free; only executed skills recorded | one sentence of design + "same generator, scenes, controller" |
| P4 | Sec. VI-A setup | 14 tools, their grasps and the 10 objects form 603 combinations; up to 2,000 per combination (about 1.2 M) | 19 training objects, 1 206 combinations; totals per version (laptop v1 0.43 M, v3 0.74 M; workstation v2 0.78 M, v3 2.72 M usable transitions, estimates 12-01) | update counts from the final data card |
| P5 | Sec. VI-A setup | "data collection speed on [cpu workstation] with 29 parallel envs is around 40k transitions per hour" | to verify from the workstation's state.json (laptop: about 25 k per hour with 18 workers, Phase 6.1) | replace with measured rates |
| P6 | Table II | Contact (%) undefined; "Grounded in Contact" | Contact = accuracy of the predicted support-face change; GiC row = our flow-matching re-implementation on the same inputs and data | define the column; label the row as re-implementation |
| P7 | Sec. IV-B training | "We reweight training samples to increase the representation of support-face changes" | all v3 + v2 data of both machines (about 90 % of the collected data); batches weighted on the input side (face changes 25 % of each batch, combination weight n^-0.5, older-generator data 0.5); per-step baselines on the largest subset that fits memory, with a matched OMO-WM for the H2 comparison | describe the weighting and the per-step subset |
| P8 | Sec. V H3, Table IV | candidate set from training and unseen tool pools; "than selecting these factors independently" | training tools only (14 tools x 2 grasps x 3 supports); categories box / non-box; rows given / tool only / joint | align the H3 sentence with the rows; state the tool set |
| P9 | Sec. V H1, Table I | Diffusion Policy "trained on teacher-executed skills (model-free)", "evaluated as end-to-end" | diffusion over skill parameters of teacher-executed skills, samples snapped to the nearest feasible candidate of the same pool | describe the projection to the feasible pool |
| P10 | Table I caption | 72 trials per split, 3 seeds | seed 0 for all rows first; seeds 1-2 as far as the deadline allows | report the seeds actually run per row |
| P11 | Sec. IV-C tool selection, Eq. (5) | best achievable predicted cost under each configuration | scored with the same H = 2 planner objective from the start state; tool / grasp shared per category, support per task | add the category-level selection rule |
| P12 | Table I / II rows (E41) | one OMO-WM row | OMO-WM row = matched model (same subset as the per-step models); all-data model as an extra row "OMO-WM (all data)" | add the extra row and a footnote on the matched data |
| P13 | Sec. V H1 discussion (finding, 12-01 15:55, RESULTS_62 section 2) | -- | all-data OMO-WM offline errors: face-change AUROC 0.926 in-domain v3, 0.87-0.91 on unseen combination / OOD tool / held-out physics, but 0.755 on OOD objects (face-change rotation error 88 deg = near the no-motion baseline 90.5) | report the OOD-object gap honestly as the main limitation of H1 so far |

Fill policy (directive 14): numbers go into paper/main.tex when the table's main row for that experiment is final; Table II waits for the
matched OMO-WM row (O62m_s0) and the Spearman / regret columns (rank62), Table I for the H = 2 protocol rows.

