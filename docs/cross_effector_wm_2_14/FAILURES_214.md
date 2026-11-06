# Phase 2.14 failures and limitations (append-only)

Written 2026-11-06 11:42 CET. Nothing to report yet.

## Five contexts have no MPC trials (12:14)
The goal sampler (Phase 2.10b rules: fixture realised around the start with the goal clear of it) found no valid layout in 8 × 40 attempts for every slot of `T1-O3-ii`, `T3-O4-ii`, `T5-O5-ii`, `T1-P-ii` and `T4-Q-ii`: the low-step recipe with the small or flat objects (pudding box, foam brick, lego brick, protein box, school bus) always overlaps the goal footprint or leaves the fixture region. The manifest therefore has 308 trials in 22 contexts (not 378 in 27). Play (Experiment 1–2) is unaffected (it needs no goal). The missing cells are reported, not replaced.

## Edit error stopped four play units for ~3 minutes (16:37)
Adding the Gn arm, a string replacement appended a trailing comment to the line that defines the arm constants and thereby commented out `TRANSFER_ARMS` and `CONT_ARMS`. Every play process started after 16:33 crashed at start-up with a NameError: the three Gn units and, as they moved to their next context, Gt seed 2 and the three Gts units (their finished contexts are intact; a context in progress restarts from its last completed scene). Fixed at 16:37 (constants restored on their own line, syntax-checked) and all units relaunched by the resume builders. The MPC evaluator does not import the play script and was unaffected. Lesson (second time in two phases): never append a comment to a line edited by substring replacement.

## Queue starvation of the seed-0 MPC primaries (18:28)
Three MPC queues shared the unit prefix used for the parallel limit; the second-seed queue had a higher limit (11) than the primary (8) and the ablation (8) queues, so once it filled 11 slots the other two never started a job: M_G0c (seed 0) stayed at 103 of 308 trials for an hour. The second-seed queue was stopped at 18:28; the primaries and ablations resume on their own; the second seed is relaunched afterwards (its 578 finished trials are kept). No trial was lost or duplicated.
