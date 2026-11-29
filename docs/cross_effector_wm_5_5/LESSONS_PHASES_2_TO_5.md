# Lessons from Phases 2–5 for Phase 5.5

Written: 2026-11-25, using records through the completed Phase 5.4 report at 23:14 CET. Purpose: identify what to retain, what the experiments rejected, and what remains untested. This is a synthesis of phase reports and targeted implementation checks, not a reanalysis of every raw historical trial.

## 1. The recurring failure is a broken link between data, prediction, and execution

The historical record does not support one universal bottleneck. Some pools lacked useful actions even under simulator ranking. Other pools contained good actions that the learned model missed. Recent failures often reached the correct support face but missed pose tolerances. Changes in geometry, fixture height, attachment, task mix, and loss accounting also changed the problem. Success percentages across those settings are not a learning curve.

Phase 5.5 should inspect the chain explicitly:

```text
physically valid scene -> executable action -> useful multi-action route
    -> representative data -> causal prediction -> correct selection
    -> contact execution -> precise settling -> sustained goal success
```

Every major change must name which link it repairs and show a matched diagnostic. New data or model capacity cannot compensate for a broken action interface or an absent manipulation route.

## 2. Historical evidence and its operational consequence

| Phase | Evidence within that phase | Consequence for the next experiment |
|---|---|---|
| 2.1 | Primitive execution and persistent intentions improved control. The earlier planner did not propose a flip-producing play primitive and replanned before completing its contact motion. | Match data and execution primitives; make commitment/contact duration explicit. |
| 2.2–2.4 | Generic contact-screw proposals, effect retrieval, and force reflexes helped. Denser random proposal sampling did not create the missing flips. The oracle had inadvertently used fewer candidates before correction. | Separate proposal coverage from ranking; audit actual candidate counts. |
| 2.5–2.6 | Tool/grasp transfer worked in the studied cube setting, but a seeded library leaked two test tools; deep grasps were harder. | Preserve all data provenance and holdouts, including retrieval archives. Do not extrapolate a cube result to diverse targets. |
| 2.7–2.8 | Cross-object transfer initially collapsed. Kinematic filtering, improved proposal execution, and later world-model-first planning recovered performance. | Reachability and contact parameterization matter alongside predictive accuracy. |
| 2.9–2.11 | More/tip-richer data improved predictions without a reliable control gain. Some matched simulator probes were already close to learned control. Best development sweeps overstated final gains. | Diagnose the current oracle gap before collecting more data; freeze before confirmation. |
| 2.12 | Transferred contact guidance was often applied in states from which no candidate could tip. Starting near a useful contact was insufficient without a useful route. | Collect preparation states and transitions, not only contact-point perturbations at arbitrary roots. |
| 2.13 | State-aware graph continuation increased rare face-change events in replication, without a clear general coverage, transfer, WM, or MPC improvement. | A graph can select useful source states; its benefit must be measured at each downstream stage. |
| 2.14 | Global archive prioritization beat uniform archive resets on some metrics but did not uniformly beat local continuation. | Reset privilege, source selection, and action selection need separate controls. |
| 2.15/2.15b | Wedge-biased play increased fixture-assisted events but not overall control. Stale ranking and missing preparation chains were both implicated; convex-hull tools blocked insertion. | Refresh predictor/executor pairs; verify physical geometry and complete route execution. |
| 3.1–3.2 | Physical grasp retention became an additional problem; grasp/working-end conventions affected contact behavior. | Keep rigid attachment for this causal study, while retaining the selected grasp transform. |
| 3.3 | An arc generator rotated the TCP rather than the material tool contact point, causing large contact-path error. Cleaning data alone did not improve the model. | Test contact-point kinematics and execute/replay contracts before retraining. |
| 3.4 | Short predicted progress was a weak basis for final task/configuration selection; longer inaccurate imagination did not fix it. | Predict complete physical outcomes and evaluate sequence-level usefulness; do not assume more horizon helps. |
| 3.5 | A contact-feedback skill wasted time navigating. Bounded navigation recovered the loss. Restored kinematic filtering plus orientation-first staging improved the historical core. | Preserve effective proposals, budgets, staging and settling when replacing the learned component. |
| 3.6 | Strict feasibility and edge-risk mechanisms reduced losses, often converting them to timeouts. Uniform/graph WM swaps did not reliably change success. | Safety and progress must be reported separately. Avoid assuming data-arm improvements imply policy gains. |
| 3.7 | Macro models were near no-motion; contact feedback alone reduced task success. Later audits implicated optimization and executor/command representation. | A high-level model needs a predictable, fully specified action/executor and a tiny-fit test. |
| 3.8 | Dual-graph data improved contact coverage; macro prediction improved but hierarchy did not reliably beat the strong flat anchor. The hybrid recovered much of the gap. | Retain the strong local controller in fair ablations; hierarchy is an unproven hypothesis, not a mandatory success story. |
| 3.9 | A capability-informed grasp change helped development more than some model changes. | Embodiment changes alter reachability; keep grasp fixed while studying learning. |
| 3.10 | Corrected decomposition changed collision and mass properties. Counterfactual ranking/hierarchy experiments still identified candidate limits in the studied setting. | Old hull-physics data are not automatically compatible with corrected-geometry dynamics. |
| 3.11 | Expanded primitives and several play strategies produced similar final success; merely planning second-tip/edge routes did not establish their effective use. | Instrument proposed/admitted/executed/successful routes, including every preparation stage. |
| 3.11b | Larger data improved offline error with diminishing returns; most nontrivial data sizes had similar closed-loop success. | Measure decision error and execution, not dataset size as a proxy for progress. |
| 3.12 | The tested DiT WM had worse mean-state/ranking accuracy and slower inference than the ensemble; diverse samples sometimes covered true outcomes better. | Distribution coverage and selecting a reliable action are different questions; best-of-K prediction is not deployable selection. |
| 4.1 | Mode-first/local-token variants did not beat the ensemble. True future modes scarcely helped the continuous decoder; nominal/realized command and replay sensitivity mattered. | Oracle-mode and replay diagnostics can reject a classifier-focused explanation. |
| 4.2 | The volume/diversity experiment was paused before completed cells. | There is no completed Phase 4.2 scaling conclusion to cite. |
| 5.0 | x0 diffusion training fit a small box dataset much better than epsilon prediction. Improvements were system-dependent; hollow-container performance and closed-loop ranking remained weak. | Distinguish optimization failure from architecture limits. Use tiny-fit and held-out root tests for each new learner. |
| 5.1 | Coverage improved; explicit connectivity was not reliably better than coverage-only. Closely spaced matched siblings consumed many repeated interactions. | Use the archive for useful root diversity and deduplication; reserve local repeats for measured boundaries. |
| 5.2 | Staged routes increased rare events, but some apparent flips were gravity topples after constructed resets. Better data did not consistently improve MPC. | Separate attempted/realized, tool-induced/spontaneous, stable/transient, and lying-to-lying events. |
| 5.3 | Lying-source and moment-arm-aware collection improved useful transition yield. The best offline predictor did not give the best closed-loop controller; some priors came from this box's measured yield table. | Do not confuse specialized acquisition knowledge with cross-category generality; evaluate on-policy ranking. |
| 5.4 | The full pool improved every selector. Full54 remained far below simulator ranking; precision misses and physical loss were major failures. Mixture decoding helped flip/loss prediction; direct regression barely benefited from more on-policy data. | Combine successful/recovery supervision with multimodal macro dynamics and precision training; test direct policy distillation independently. |

Primary source paths are listed in Section 5; detailed numbers should be taken from each phase's final tables and their corrections.

## 3. What is established, rejected within scope, and unresolved

### Supported engineering choices

- Feasibility checks and correct tool-contact kinematics protect useful proposals.
- Appropriate goal-directed yaw/translation candidates and orientation-first planning can improve joint pose reaching.
- Goal hold/settle verification changes outcomes and must be part of execution and labeling.
- State-aware exploration can improve rare-event yield; source states matter as much as action parameters.
- Full54's executor-conditioned settled-end predictor plus on-policy data improved full-pool success over Base54, although it did not approach the teacher.
- A multimodal decoder improved some flip and loss predictions; its control value still depends on precise motion prediction and calibration.

### Rejected as sufficient solutions in the tested implementations

- Increasing ordinary play volume alone.
- Improving a global coverage or face-change count alone.
- Increasing prediction horizon without establishing reliable transitions and usable preparation actions.
- Replacing an ensemble with diffusion without resolving inputs, optimization, and online contracts.
- Treating tool-contact loss as object loss.
- Expecting a force/contact guard to improve success merely because it reduces accidents.
- Expecting DAgger-style dynamics aggregation to help a decoder that continues to predict nearly no flips.
- Selecting a controller from one favorable development seed and treating it as robust.

These observations reject particular recipes or sufficiency claims; they do not prove that play, graphs, hierarchy, diffusion, or aggregation are fundamentally ineffective.

### Important questions still open

- Can a state-based goal-conditioned Diffusion Policy learn complete teacher behavior, including recovery, at useful sample and compute cost?
- Does a teacher supplying successful preparation, second-tip, recovery, and precision trajectories improve on the already-tested collection of branches from a weak learned controller?
- Can a single model combine executor-conditioned settled-end prediction with multimodal outcomes and a well-trained local precision component?
- Can ranking supervision derived from physical futures improve control across disjoint goals without becoming a narrow task scorer?
- Can a teacher with demonstrably better route search and refinement be approached by a purely learned runtime controller?

## 4. Corrections to the preceding chat recommendations

1. **Full54 is not a mixture stack.** Its frozen model is `F_hybrid_term_A1`. The mixture model and its risk benefits belong to separate experiments. This distinction determines the useful new combination.
2. **All-candidate data and dynamics DAgger are not new here.** They were implemented in 5.4. The new hypothesis concerns better source trajectories, successful recoveries, precision data, and a representation capable of using them.
3. **The latest main failure is not only face change.** The complete confirmation highlights final precision and physical loss. The exact waterfall counts cited in the report come from fixed-pool comparisons; new full-pool attribution must be computed explicitly.
4. **Ten-degree mean prediction error is neither necessary nor sufficient for high MPC success.** Selection depends on action-cost gaps, pose tolerances, tails, loss prediction, causal inputs, and visited states. A low mean can hide decisive failures.
5. **A set such as free/tool-contact/table-support/stick/pivot/loss is not a valid single categorical mode variable.** Contact relations can coexist; motion regimes and terminal events belong on separate axes.
6. **No fixed recall/AUROC threshold guarantees a success rate.** Evaluate precision–recall, calibration, actual decisions, and closed-loop confidence intervals. Earlier numeric bars were engineering suggestions.
7. **A weak teacher should not block student research.** Start both routes from usable data, improve the teacher in bounded parallel jobs, and retain versioned results. Near-100% success may remain limited by physical reachability and search.
8. **Failures have different label roles.** They are valuable physical supervision for a WM. Deliberately bad actions are not positive policy targets; successful recovery suffixes are.
9. **The teacher's measured success is not a universal upper bound.** Finite candidate sets and search limits matter. Comparisons require matched pools for WM ranking, and matched environment/action-budget disclosure for direct policies.
10. **A goal-free forward interface can still be trained with goal-biased losses.** Preserve physical supervision, diversify goals for ranking, and test unseen goal draws before calling the learned dynamics task-agnostic.

## 5. Evidence index

Use these reports and their linked raw manifests when implementing or updating this synthesis:

- Phase 2.1–2.6: `docs/cross_effector_wm_2_{1,2,3,4,5,6}/RESULTS.md`; read the correction at the top of Phase 2.5.
- Phase 2.7: [AUTO_SUMMARY](../cross_effector_wm_2_7/AUTO_SUMMARY.md).
- Phase 2.8: [pipeline/results](../cross_effector_wm_2_8/PHASE_2_8_RESULTS_AND_PIPELINE.md), [cross-object final report](../cross_object_2_8b/RESULTS.md).
- Phase 2.9: [results](../cross_effector_wm_2_9/PHASE_2_9_RESULTS.md); 2.10: [results](../cross_effector_wm_2_10/PHASE_2_10_RESULTS.md); 2.11: [results](../cross_effector_wm_2_11/PHASE_2_10B_RESULTS.md).
- Phase 2.12: [diagnosis](../cross_effector_wm_2_12/RESULTS_212.md); 2.13: [graph exploration](../cross_effector_wm_2_13/RESULTS_213.md); 2.14: [archive resets](../cross_effector_wm_2_14/RESULTS_214.md).
- Phase 2.15: [results](../cross_effector_wm_2_15/RESULTS_215.md), [ranking/geometry diagnosis](../cross_effector_wm_2_15b/RESULTS_215B.md).
- Phase 3.1: [report](../cross_effector_wm_3_1/REPORT_31.md); 3.2: [report](../cross_effector_wm_3_2/REPORT_32.md); 3.3: [arc correction](../cross_effector_wm_3_3/REPORT_33.md), [clean-data comparison](../cross_effector_wm_3_3/REPORT_33_R2.md).
- Phase 3.4: [report](../cross_effector_wm_3_4/REPORT_34.md); 3.5: [report](../cross_effector_wm_3_5/REPORT_35.md); 3.6: [report](../cross_effector_wm_3_6/REPORT_36.md).
- Phase 3.7: [report](../cross_effector_wm_3_7/REPORT_37.md); 3.8: [report](../cross_effector_wm_3_8/REPORT_38.md); 3.9: [report](../cross_effector_wm_3_9/REPORT_39.md).
- Phase 3.10: [results](../cross_effector_wm_3_10/RESULTS_310.md); 3.11: [report](../cross_effector_wm_3_11/REPORT_311.md); 3.11b: [data scaling](../cross_effector_wm_3_11b/REPORT_311b.md); 3.12: [DiT study](../cross_effector_wm_3_12/REPORT_312.md).
- Phase 4.1: [report](../cross_effector_wm_4_1/REPORT_41.md); 4.2: [unfinished scaling study](../cross_effector_wm_4_2/RESULTS_42.md).
- Phase 5: [fixed-system DiT study](../cross_effector_wm_5/REPORT_5.md); 5.1: [coverage/connectivity](../cross_effector_wm_5_1/REPORT_51.md); 5.2: [staged collection](../cross_effector_wm_5_2/REPORT_52.md); 5.3: [useful transition yield](../cross_effector_wm_5_3/REPORT_53.md).
- Phase 5.4: [final report](../cross_effector_wm_5_4/REPORT_54.md), [final tables and corrections](../cross_effector_wm_5_4/RESULTS_54.md), [implementation handoff](../cross_effector_wm_5_4/HANDOFF_54.md).

The corresponding [Phase 5.5 execution plan](PLAN_55.md) turns these lessons into two independent, measurable overnight routes.
