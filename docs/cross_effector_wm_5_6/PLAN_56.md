# Phase 5.6 execution plan

Created: 2026-11-26, Europe/Stockholm. Status: planned; this document does not indicate that jobs have started.

## Execution mandate

Improve the Phase 5.5b `C_all` learned-model controller on face-changing reorientation, repositioning, and joint position–orientation goals (repose). Conduct bounded randomized exploration of controller settings, targeted collection, and controlled retraining. Explain why privileged simulation-based planning also fails, and transfer the useful changes to learned planning.

**Continue useful, checkpointed research at least until 2026-11-27 09:00 CET (08:00 UTC).** This is the earliest normal completion time, not a guarantee of a particular success rate. Record the actual start time and remaining time. If the agent starts late, prioritize the required comparisons below; do not claim a full overnight run. At 09:00 publish the morning report locally and checkpoint ongoing work. Finish an already-started bounded confirmation run if practical; do not begin another open-ended search. User stop requests and resource protection override the minimum duration. If resources require a pause, record it and resume safely rather than terminating other applications.

Use the repository's `CLAUDE.md` communication standard and `skills/embodied-ai-paper-writer/SKILL.md`. Interpret the user's “CO” as `C_all`, the current all-data baseline. Routine implementation and experimental choices are delegated to the executing agent. Do not request repeated confirmation. Do not commit, publish externally, delete old results, or modify unrelated work.

## 1. Questions and scope

1. Does failure come from inaccurate candidate predictions, the scoring function, inadequate action proposals, or insufficient planning/execution budget?
2. Can targeted on-policy and matched-action data improve the decisions that matter for flipping and post-flip placement?
3. Which improvements survive equal-budget comparisons against `C_all`, and which require additional computation or interaction time?

Keep the current screwdriver, long box, frozen grasp, single narrow fixture and its pose, tabletop, collision decomposition, sensing, and physical coefficients fixed. Extract their exact identities and values from the existing run manifests. Preserve task goals, success tolerances, settling requirements, and loss rules. This phase studies the current single-configuration benchmark; it does not establish cross-category generalization. Use geometry/state-based code so later expansion remains possible.

Primary engineering objective: improve all three task results without increasing physical object losses. Report trade-offs if no variant improves all tasks. Reaching 100% with a privileged planner is an aspiration to investigate, not an assumed reachable target.

## 2. Verified starting evidence

Read `docs/cross_effector_wm_5_5b/{REPORT_55b,RESULTS_55b,METHOD_55b,HANDOFF_55b}.md` and the raw manifests before execution. Resolve disagreements using logs, configurations, and trial records. Some document headers contain stale progress text.

| Method | Dev55 reorient | Reposition | Repose | Total | Physical losses |
|---|---:|---:|---:|---:|---:|
| C_all | 17/24 | 17/24 | 3/24 | 37/72 | 7 |
| PC_face_flip | 12/24 | 20/24 | 4/24 | 36/72 | 6 |
| B-combined | 14/24 | 15/24 | 5/24 | 34/72 | 10 |
| B-final | 15/24 | 16/24 | 6/24 | 37/72 | 11 |
| Oracle mode, PC_face poses | 16/24 | 22/24 | 5/24 | 43/72 | 3 |

`C_all` uses all 90,206 candidate transitions: 10,671 face changes, 25,105 refinements, and 54,430 other outcomes. Lost outcomes are recorded with their flags; audit their overlap with these categories before creating sampling strata. These are **candidate transitions, not 90,206 independent episodes or roots**.

The model is an ensemble of three MLPs with planning-consistent inputs and a landing-face-conditioned settled-outcome head. It predicts a primitive's settled terminal state, not a demonstrated multi-primitive rollout. **The original C_all training recipe still oversamples face changes to 25% of batches**, despite keeping the entire dataset. Its held-out face-change AP is 0.39, refinement rotation error is 4.6° median, other-motion error is 7.5°, and same-root top-1 recall is 61%. Its placement-panel result is 21/48; this panel shares a start-state sampler with some training data and is not pristine generalization evidence.

The earlier fixed-20k face-share sweep did not produce a consistent closed-loop gain. Do not spend the night reproducing that sweep. More fine-refinement candidates alone also did not resolve oracle-mode repose: 5/24 without versus 4/24 with them. The simulator teacher reached 16/24 on repose, but its overall 34/42 result was partial and cannot be compared directly with a 72-trial percentage.

The 43/72 oracle supplies true landing face and loss while retaining learned within-face pose predictions. It is distinct from the existing `--arm sim` complete-endpoint simulator planner and `--arm sim2` two-primitive diagnostic. Neither is globally optimal.

## 3. Code audit before changing parameters

Reuse and inspect these entry points; implement Phase 5.6 changes under new paths:

- `scripts/v55b/mpc55b.py`: planning-consistent predictor adapter.
- `scripts/v55/mpc55x.py`: candidate generation, stage cost, execution limits, simulated ranking, and two-step lookahead.
- `scripts/v55b/mpc55o.py`: partial-oracle diagnostics.
- `scripts/v55b/{pc55b,ctl55b}.py`: model and all-data/control training.
- `scripts/v55b/{mkstarts55b,genteach55b}.py` or the corresponding `.sh` entry point: validate actual file names before reuse.
- `scripts/v55/{dagger55,dagger55b}.sh` and related branch-labeling utilities: on-policy collection patterns.
- `scripts/guard/{launch.sh,queue.py}`: resource-controlled execution.

Known issues that require explicit checks:

1. `--max-decisions` changes the decision limit, but `LIMITS54` also imposes task-dependent tick caps. Raising decisions alone may not extend an episode. Record the actual terminating constraint.
2. `make_pool` uses `POOL` family counts. Do not assume `--k` changes the number of action proposals; verify its call sites. Log proposed, unique, feasible, predicted, and simulated counts separately.
3. `--sel-cost hinge` currently changes simulated selection in the inspected runner. A learned-model hinge experiment needs an explicit implementation over predicted outcome modes; merely passing the flag is insufficient.
4. `PCPred` currently exposes zero `spread` and one aggregated entry in `members`. Existing spread/CVaR switches therefore do not establish useful ensemble uncertainty. Preserve individual member predictions before testing those settings, and distinguish member disagreement from landing-face ambiguity.
5. Existing `sim2` retains only the best three immediate-cost first actions and scores the best endpoint over one or two steps. It can prune preparation actions before discovering their benefit. Audit this before concluding that longer planning is ineffective.
6. A face-head prediction does not provide a complete future robot/contact/history state. Learned multi-step rollout requires a valid state interface; do not fabricate missing state or use future simulator measurements inside the learned arm.

Create a read-only baseline snapshot of relevant source/config hashes and checkpoint paths. The source tree is dirty; a Git commit alone is insufficient provenance. Use isolated Phase 5.6 implementations/configuration instead of altering modules imported by running jobs.

## 4. Splits, baselines, and selection

### Development and confirmation

- Keep Dev55 (roots 200–223 across three tasks) as the historical development benchmark. It is already used for tuning.
- Freeze a 24-episode screen: eight existing roots per task, selected by a deterministic rule covering goal types before inspecting new results. Report the face-change subset separately from yaw-only reorientation.
- Promote at most three learned variants to the complete Dev55 72 and the existing 48-trial placement panel. All promoted methods must receive identical starts and task definitions.
- Before tuning, reserve fresh root IDs for a 72-episode confirmation suite (24 per task), disjoint from training, new on-policy collection, and development. Check the repository's root allocation instead of inventing a colliding range. Freeze goals, seeds, and manifest hashes. Run the frozen baseline and one selected learned variant on this suite once. If subsequently used for redesign, relabel it development and do not claim untouched confirmation.
- Diagnosis on old Dev55 failures is permitted. Their trajectories, snapshots, and sibling branches must not enter training. Collect analogous states on training roots.

Mandatory baseline: unchanged `C_all` with the historical full pool, cost, and 24-decision protocol, including its original tick limits. Reproduce a few traces first; do not rerun every old result if source/config identity and determinism are verified. Retrain a second C_all seed for a noise estimate when resources permit; evaluate the final recipe with a second seed as a priority before broadening the search.

Use paired comparisons and report counts, paired discordant outcomes, root-bootstrap intervals (cluster the three tasks sharing a root), and exploratory versus confirmatory status. Many randomized trials on Dev55 create selection bias; a screening p-value is not confirmation. Keep all failed and negative configurations in the ledger.

## 5. Separate the four meanings of “more horizon”

| Parameter | Meaning | Proposed screen |
|---|---|---|
| Episode decision budget D | Number of executed primitives before timeout | 24, 36, 48 |
| Episode tick budget T | Executed simulation/control time, including the existing charged components | Original, 1.5×, 2× |
| Planning depth H | Number of future primitives evaluated before choosing the next action | 1, 2; H=3 only after H=2 works |
| Primitive duration | Duration of one physical interaction and its navigation/recovery limits | Keep fixed initially; a separate duration ablation if diagnosed |

Increasing D or T is not evidence of longer model prediction. Extend task budgets explicitly, retaining bounded navigation and recovery. Reposition usually needs less budget than face-changing repose. A proposed adaptive rule may grant one bounded extension when observed progress and remaining stages justify it; it must depend only on current/past measurements, never simulated future success.

Report both the historical-budget score and the extended-budget score. Log first sustained success at each decision/tick, later violations, and terminal success under the unchanged evaluator. Keep physical execution time separate from planner CPU time and counterfactual simulation time.

## 6. Privileged failure attribution

Run the following ladder first on the 24-episode screen, then confirm useful differences on all Dev55 roots. Use identical saved states and candidate sets for predictor comparisons.

| ID | Outcome source and intervention | Question |
|---|---|---|
| O0 | C_all learned outcomes | Current reference |
| O1 | C_all within-face poses with true face/loss | How much remains in mode prediction for this checkpoint? |
| O2 | Full simulated settled poses and loss; original pool/cost/budget | What does removing learned endpoint error recover? |
| O3 | O2 with tolerance-aware hinge cost | Is refinement harmed by the selection objective? |
| O4 | O3 with multi-scale refinement and broader route proposals | Does executable proposal coverage improve? |
| O5 | O4 with extended D and T | Are otherwise recoverable runs truncated? |
| O6 | Best controlled simulator setup with two-step search | Are preparatory actions and second tips undervalued? |

For a causal claim, include the relevant single-change contrast and, where practical, reverse the order of cost and pool changes. Treat the strongest combined oracle as an engineering result; do not attribute all its gain to one component.

For each remaining failure, save the first decision where progress becomes difficult and test a small family-balanced set of branches. Classify evidence as: no feasible contact; no useful candidate in the tested pool; wrong learned ranking; unsuitable cost; lost contact/executor failure; physical object loss; preparation/second-tip missing; yaw/translation interference; oscillation; budget exhaustion; or unexplained.

Measure whether correct goal face was ever reached and held, pose error at that event, and subsequent placement progress. Inspect complete-endpoint oracle failures as well as partial-oracle failures. A failed finite search does not prove physical unreachability. Likewise, failure of a full simulator planner does not isolate action coverage: cost, search depth, reset consistency, and execution can still be responsible.

Use the resulting evidence to choose improvements for the learned controller. The historical 43/72 partial oracle is a reference point, not a universal ceiling. Compare final learned and full-simulator controllers under the same candidate, cost, and budget settings.

## 7. Make refinement pushes effective

“Fine tuning push” means small physical pushes that reduce remaining pose error; distinguish it from model fine-tuning.

Start from recorded failure patterns. Add a feature flag for each intervention:

1. **Multi-scale goal-directed pushes:** sample displacement fractions 0.2, 0.4, 0.7, and 1.0 of remaining position error, with physical length limits. Include small lateral corrections. Audit whether tool travel maps to object displacement; they are not equal.
2. **Multiple contact patches:** vary contact height and lateral offset around geometry-derived accessible patches. Prefer maintaining the current support face during refinement, but do not assume an arbitrary high-edge push preserves it. Retain collision and reachability checks.
3. **Coupled translation and yaw:** compare joint cost with a staged yaw/position objective using hysteresis. Penalize unnecessary degradation of a component already within tolerance. Re-check orientation after each push.
4. **Measured closed-loop termination:** terminate contact motion when the measured improvement target is reached or progress stalls; replan after release and settling. Bound force, navigation, recontact attempts, and overshoot recovery.
5. **Stagnation handling:** after repeated ineffective actions, diversify route/contact patch or reduce push scale. Maintain a short quantized state–action cache so unchanged attempts are not repeated blindly.

Evaluate these first using complete simulated outcomes. If oracle success does not improve, do not collect a large dataset for the modified executor. Any execution change requires a new executor version, fresh compatible labels, and a separate baseline comparison; old outcome labels no longer describe the modified action exactly.

Collect refinement transitions on all observed support faces and across position/yaw error ranges, including fixture-adjacent and post-tip states. Record matched undershoot, useful correction, overshoot, unintended yaw, no-motion, and face-loss outcomes. Keep low-motion samples: they are needed to avoid overshoot near the goal.

## 8. Candidate and route exploration

Expose family counts and route branching as configuration, then compare 1×, 2×, and 4× the baseline unique feasible pool. Keep a cap of 64 scored candidates per decision initially. Measure the actual count rather than inferring it from a requested count.

Cover planar push, yaw, table pivot, fixture preparation/pivot, table-edge preparation/flip, second-tip, and recovery where implemented and physically admissible. Preserve family diversity when pre-ranking. Compare the current single chosen route against a small set of feasible table/fixture/edge routes; do not spend the entire pool on perturbations of one family. Explicitly log route preparation and continuation failures.

Build nested candidate sets for matched-state coverage diagnostics. First evaluate larger pools with the same simulator ranker; then evaluate learned ranking on those same pools. More proposals can amplify model exploitation even while oracle coverage improves. Report best simulated candidate cost, chosen-candidate regret, feasibility rate, duplicate rate, and planner latency.

Keep generic geometry/state rules. Do not implement success shortcuts keyed to task/root/object identifiers. A second-tip candidate must be generated from the settled post-first-tip state and verified for tool reachability and contact, not replayed blindly.

## 9. Longer planning, with valid predicted inputs

Use complete-simulator H=2 as the first lookahead diagnostic. Retain a diverse beam across routes/contact families as well as low immediate cost; preparation may temporarily increase goal error. Compare beam widths 3 and 6, and charge every simulated primitive. H=3 is lower priority and runs only on diagnostic roots after H=2 passes basic checks.

For learned H=2, first specify how each predicted successor supplies object pose/velocity, tool/robot state, support descriptors, and history to the next prediction. C_all's settled pose alone is insufficient. A valid implementation can extend the predictor with terminal state variables learned from recorded transitions, or use an explicitly defined canonical reset/preparation protocol that is also applied in real execution and training. Validate the interface on replayed two-primitive chains before closed-loop use.

Do not set fictitious robot/contact histories or query simulator successor states inside an allegedly learned rollout. If a valid learned-chain interface cannot be implemented and verified tonight, report learned H=2 as blocked by that interface and complete the budget, cost, data, and candidate experiments. A hybrid using simulated successors is permissible only as a separately labeled privileged diagnostic.

For a valid learned chain, evaluate expected terminal goal cost over sampled landing modes and ensemble members, with time and loss penalties. Execute the first primitive and replan. Do not average incompatible rotations into a single intermediate pose. Compare H=1/H=2 at a fixed number of model evaluations as well as under increased computation; record branching and rollout error growth.

## 10. Targeted data and training ablations

### Keep the complete baseline dataset

Retain all 90,206 C_all candidates as the immutable base. Never delete ordinary motion to manufacture a 50% flip dataset. Save source, root, decision, sibling group, action, executor version, intended planning inputs, realized trajectory, settled endpoint, support face, and loss labels. Keep normalization train-only and splits root-disjoint.

### Collect where decisions fail

Run C_all and the best verified controller on training roots. Select states with stagnation, disagreement, prediction error found by later labeling, large ranking regret, first-tip success followed by placement failure, or repeated preparation/second-tip failure. Use uncertainty only after fixing member exposure; combine it with state novelty and family quotas because disagreement alone can miss confident errors.

From each selected root, branch 6–12 distinct proposals and local perturbations. Initial perturbation scales: contact offsets ±2–5 mm, direction ±5–15°, and duration/amplitude multipliers 0.75/1/1.25, after checking each primitive's parameter semantics and units. Explore complete success and matched failure transitions around table, fixture, and edge pivots. Record force as measured unless the controller truly accepts a force command; do not relabel position commands as force control.

Initial incremental budgets: 2k, then 5k, then at most 10k–20k new candidates if pilot throughput, diversity, and disk permit. Target roughly half of the new **attempts** at pivot/face-change boundaries and half at post-tip/yaw/translation refinement; report realized outcome shares rather than promising 50% successful flips. Count distinct roots and sibling groups as well as candidates.

Deduplicate the state–action–executor key using stable quantization. Allow explicitly labeled repeats only for a sensitivity diagnostic: e.g., 50–100 training states with 4–8 tiny perturbations each to estimate soft landing-face probabilities. These are deliberate uncertainty measurements, not accidental repeated collection. Preserve snapshot precision; the previous five-decimal serialization caused some replay differences.

### Compact ablation matrix

| ID | Intervention | Matched control |
|---|---|---|
| D0 | Frozen C_all | Historical baseline |
| D1 | C_all retrained, second seed | Same data, architecture, updates, sampling |
| D2 | C_all with alternative batch face shares: natural, 10%, 25%, 40% | Same full dataset and update budget; screen offline first |
| D3 | Base plus refinement-targeted increment | Base plus equal-size ordinary teacher increment |
| D4 | Base plus matched pivot-boundary increment | Equal simulation-budget unstructured primitive sampling |
| D5 | Base plus on-policy increment | Equal-budget collection from independent training starts |
| D6 | Most useful data increment plus calibrated face probabilities/soft labels | Same hard-label data and model where possible |

For D2, distinguish dataset share from batch share and retain ordinary/lost samples. Do not run all D3–D6 at full scale by default. Choose the next ablation from diagnosed failures and reserve time for closed-loop confirmation.

Add an optional physical-feature ablation only if mode errors remain dominant: measured support geometry, COM projection relative to support boundary, proposed contact location, pivot-axis relation, fixture gap and overhang. Features must be computable before execution. Treat torque derived from assumed forces as a proxy, not ground truth. Keep model capacity and data matched.

Save training/validation curves and best/last checkpoints. Start with the C_all architecture and recipe; expose a 0.5×/1×/2× update-budget diagnostic if curves indicate undertraining. A larger dataset at fixed updates and at matched epochs answers different questions; identify which is being tested. Never use Dev55 success for per-step checkpoint selection.

## 11. Randomized search protocol

Use a seeded configuration sampler with a persisted ledger. Begin with single-factor controls, then sample combinations of interventions supported by those controls. Do not exhaust a Cartesian product.

Search axes: D/T budget, actual candidate-count multiplier, feasible route count, stage versus tolerance-aware cost, refinement scale set, and validated H=1/H=2. Add uncertainty weights only after the adapter exposes real member disagreement. Keep the learned predictor frozen during controller-only experiments.

Run at most 12–16 initial configurations on the 24-episode screen. Eliminate variants with clearly increased loss, broken accounting, or dominant runtime without benefit. Promotion considers macro-average task success, face-change subset success, repose success, physical loss, and computation. A proposed screen gate is at least two additional successes without more than one extra loss; this is a heuristic for promotion, not statistical evidence. Retain one informative negative control.

Confirm at most three finalists on Dev55. For the best combined method, remove each newly retained major component one at a time when budget permits. Complete the fresh confirmation comparison before launching another exploratory batch. If nothing improves, spend remaining time on failure snapshots, labeling, or second-seed checks; do not repeat near-identical failed sweeps to fill the night.

## 12. Metrics and evidence

**Closed loop:** successes/total and percentages for reorientation, reposition, repose, and all tasks; face-change-goal subset; actual stable face-change rate; correct goal face reached and retained; success conditional on reaching that face; final position error (cm) and geodesic orientation error (degrees); physical losses; termination cause; decisions, charged ticks, simulated seconds, inference time, and wall time. Give errors for all evaluable trials and separately for non-lost failures, with missing/lost denominators stated. Preserve the original success evaluator.

**Prediction:** terminal position/rotation median and p90 by outcome and primitive; flip AP/AUROC with prevalence; landing-face confusion; calibration/Brier and loss precision–recall; same-start top-1 recall and cost regret; predicted versus realized goal progress. Score on the natural set and rare-transition set separately. Best-of-K prediction is diagnostic, not deployed accuracy. Evaluate errors at selected actions as well as across the pool.

**Coverage/search:** unique feasible actions per decision; route/family proportions; fraction with at least one useful simulated candidate; regret given available candidates; number of second-tip/preparation opportunities; repeated state–action attempts; best attainable tested cost versus chosen cost.

**Data:** candidates, roots, groups, unique pairs, attempted versus successful flips, source/family/support-face distribution, loss rate, collection simulator ticks and wall time. Do not equate orientation coverage with decision-boundary coverage.

## 13. Overnight schedule and resource controls

The initial plan assumes roughly nine hours from late 26 November to 09:00 on 27 November. Record estimates after a pilot and revise the schedule hourly.

| Approximate window | Required output |
|---|---|
| First 45 minutes | Baseline checks, actual budget/candidate audit, frozen splits, resume ledger, 2–3 pilot trials per key arm |
| Next 90 minutes | Privileged ladder on screen, failure snapshots, first controller single-factor results |
| Next 2 hours | Bounded randomized controller search and first targeted data increment |
| Next 2 hours | Compact training/data ablations, curves, offline ranking, Dev55 finalists |
| Remaining time to 09:00 | Fresh confirmation, best-method component removals/second seed, videos, report |

Reserve at least the final 90 minutes for confirmation and reporting; reduce optional search if throughput is slower. Continue useful verification through 09:00 even if the first winner appears early. Progress depends on evidence, not the number of configurations completed.

At authoring, the machine reported 31 GiB RAM, about 27 GiB available, and only 67 GiB free disk. Recheck at launch. Phase 5.5b encountered an OOM incident that also killed Chrome, so per-job caps alone are insufficient.

- Inspect active jobs and the aggregate guarded slice. Start with at most two simulator workers and one training job, and stagger them if their combined measured peak exceeds the limit. Prefer sequential collection/training until memory is characterized.
- Keep at least 8 GiB host RAM headroom and 2 GiB VRAM headroom where applicable. Default aggregate research RSS cap: 16 GiB, lowered when other applications need memory. Verify the actual slice limits; do not assume `launch.sh` guarantees desktop protection.
- Keep at least 25 GiB free disk and initially cap new Phase 5.6 storage at 20 GiB. Record compact transition arrays and compressed videos; avoid duplicating all old data. Pause new collection/rendering if limits are reached. Do not delete previous phase artifacts.
- Use `scripts/guard/launch.sh` for jobs and a bounded queue. Monitor memory, GPU temperature/VRAM, disk, stalled workers, invalid physics, and NaNs. Never terminate Chrome or unrelated applications.
- Save per-trial outputs atomically and checkpoint model/optimizer/RNG state. A resume driver must rebuild pending work from validated outputs, not trust a stale queue. Test interrupt/resume on a disposable Phase 5.6 smoke job.

## 14. Files and handoff

All new work belongs under:

```text
docs/cross_effector_wm_5_6/
  PLAN_56.md                 # this execution specification
  METHOD_56.md               # exact current inputs, predictions, scoring and executor
  RESULTS_56.md              # latest measured tables, complete and partial identified
  DECISIONS_56.md            # hypothesis, intervention, evidence, keep/drop decision
  HANDOFF_56.md              # active jobs, one-command resume, next experiment
scripts/v56/                # isolated adapters, queue, collection and reporting
results/phase_5_6/
  manifests/ data/ models/ eval/ analysis/ figures/ videos/
interesting_results/56/     # selected final visual evidence and a manifest
```

The executor must implement and validate `scripts/v56/resume56.sh` before large jobs, then put its exact tested invocation in HANDOFF_56.md. This script is a required deliverable, not an already available command. The existing control queue places C_all under `results/phase_5_5b/models/ctl/C_all`; verify its checkpoint and manifest before loading, and record their hashes.

Update method, results, and handoff at least hourly. Each run records config, source hashes, data/split hashes, checkpoint, seed, resources, executed command, timing, completion state, and termination cause. Protect finalized baseline artifacts and unrelated changes.

Required visual evidence:

1. Same-start comparisons: C_all, improved learned controller, full-endpoint simulator planner. Include successes, unchanged cases, and failures selected by a declared deterministic rule.
2. Flipping then refinement: show goal/current pose error, support face, candidate family, route, decision/tick counters, and why execution stops.
3. Matched-action collection: same root with perturbations yielding pivot, slide, failed contact, and loss; display intended action and measured outcome.
4. Prediction versus simulation: selected candidates and difficult alternatives, including face probabilities and actual settled pose. Label predicted poses as overlays rather than physical trajectories.
5. Curves: training/validation losses, task success against decision/tick budget, pool size versus oracle coverage and learned regret, targeted-data size versus prediction and control metrics.

Keep a complete compact trajectory manifest for new collection and render a chronological accelerated overview within the disk budget. Record any frame subsampling or omitted corrupted trajectories. Do not spend most of the night rendering.

## 15. Morning completion criteria

By 09:00, the report must state:

- Whether C_all improved, with matched counts for all three tasks and the face-change subset.
- Whether the gain survives the original budget, or comes primarily from added execution/planning compute.
- Which privileged controller was tested, which remaining failures are explained, and which explanations remain hypotheses.
- Whether additional proposals, better cost, longer execution, or longer lookahead helped independently.
- Whether targeted data improved selected-action prediction and candidate ranking as well as average error.
- Which precise model/controller recipe should be retained, its checkpoint/config paths, remaining jobs, and the next discriminating experiment.

An initial engineering target is at least six additional Dev55 successes over C_all (43/72 versus 37/72), with no increase in losses and no large per-task regression; the target is neither a significance threshold nor a reason to stop after tuning. Reaching a historical partial-oracle score does not establish parity with full simulator planning. Judge the final learned–simulator gap under matched settings.

If no variant improves reliably, deliver the negative result with the failure attribution, collected data, and reproducible configurations. Do not describe completion of an overnight run as a performance breakthrough.
