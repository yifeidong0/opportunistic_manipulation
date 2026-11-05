# Phase 2.12 Research Plan
## Why Does Uniform Play Outperform Contact-Guided Transfer for Cross-Effector World-Model Learning?

**Study type:** diagnostic, hypothesis-driven simulation study  
**Project:** Borrowed Dexterity / Cross-Effector × Cross-Object × Cross-Fixture World Model  
**Execution limit:** up to 12 hours; use adaptive staged stopping  
**Primary scientific output:** evidence of *where* cross-tool contact transfer succeeds or fails  
**Primary communication output:** standalone, video-rich artifact with matched rollouts and clear quantitative interpretation

## 1. Motivation and prior evidence

Phase 2.10b introduced H1: source-tool contact-effect experience, represented as a geometry-aware atlas over canonical contact features and mode transitions, should make exploration of novel held tools more sample-efficient. A new target tool (e.g., banana or sponge) receives transferred contact proposals prioritized according to source-tool mode likelihood, adjusted by the new tool's observed realization rates and rarity. New play is then used to adapt a shared dynamics world model (WM) and subsequently evaluated by MPC.

The expected advantage was **faster acquisition of useful new-tool interaction data and improved downstream dynamics/closed-loop control**. In reported 40k-tick comparisons, however:

| Arm | Description | Combined free-running WM error @30 ticks ↓ | Downstream MPC success |
|---|---|---:|---:|
| A40 | Uniform play | **1.238** | 60/96 = 62.5% |
| D40 | Existing cross-tool effect library | 1.293 | **62/96 = 64.6%** |
| E40 | Geometry-aware atlas transfer | 1.299 | 60/96 = 62.5% |
| F40 | Shuffled-atlas negative control | 1.327 | 41/69 = 59.4% |

These observations do **not** establish that uniform is best on every criterion: it has the lowest reported WM error, whereas D has the highest reported complete-panel downstream success, and F's MPC sample count is smaller. They do show a lack of evidence that E improves sample efficiency. Further, Phase 2.10b's H1 validation panel reported `tipped @30 = None`: rare tipping performance was not adequately resolved. H1 should thus be **diagnosed at the level of proposed contacts, executed events, and training data before another large end-to-end run**.

## 2. Research questions

**RQ1 — Transferability:** Do source-tool geometry-conditioned contact-mode predictions rank useful contacts for a held-out tool above matched random and shuffled priors?

**RQ2 — Instantiation:** When transferable contacts exist, does mapping them to a new tool preserve geometric feasibility, physical contact, wrench direction and realized mode?

**RQ3 — Exploration:** Does atlas guidance alter the *executed* distribution of interactions and discover rare, task-relevant modes faster than uniform play under equal charged simulator ticks?

**RQ4 — Flipping:** Can contact strategies for support-face changes transfer to new tools, or are current primitives and reachable contacts insufficient even for a simulator-only oracle?

**RQ5 — Learning/Planning:** If atlas play produces more informative events, do equal-budget model updates improve rare-mode dynamics prediction, and can the existing planner exploit that improvement?

## 3. Competing hypotheses and falsifying observations

| Hypothesis | Mechanism | Diagnostic evidence for / against |
|---|---|---|
| H-R: Representation mismatch | Canonical 12-D contact features omit effector geometry, wrench or physical parameters essential for B | Source contacts rank correctly but B outcomes mismatch conditional on feasible contact; improvement from B-conditioned features |
| H-I: Instantiation/feasibility loss | Transferred intended contact does not survive tool-specific waypoint, IK or collision constraints | Large proposal→feasible→contact drop-off; oracle success within feasible pool indicates ranking/instantiation issue |
| H-P: Policy selection bias | Atlas over-samples narrow familiar modes and reduces useful coverage | Lower geometry/mode diversity, high repeat concentration and reflex/no-contact under equal ticks |
| H-A: Action-space support gap | Current primitives cannot induce required tip/pivot events | Oracle-best candidate from original pool fails across prevalidated face-change opportunities |
| H-L: Model/data mismatch | Additional rare events are not learned by current WM loss, replay or architecture | E yields better coverage but same/worse mode-stratified WM predictions under matched training |
| H-M: Planner interface bottleneck | Improved relevant WM predictions do not improve MPC decisions | Better held-out event prediction but no candidate-ranking improvement or downstream success |

These hypotheses are **not mutually exclusive**. The phase must avoid attributing observed behavior to only one cause if multiple stages are defective.

## 4. Experimental units, splits and instrumentation

### 4.1 Diagnostic factorial design

- **Held-out effectors:** banana and sponge, matching Phase 2.10b H1 tool B panel.
- **Targets:** 2 core objects (flat wide box and edge-pivot-friendly elongated object); one optional easy-sliding object. Use actual IDs and meshes from repository, not fabricated substitutes.
- **Fixtures:** none vs one fixture at a valid pose. Distinguish helpful physical support from obstruction.
- **Relevant modes:** no contact, slide, yaw, tip onset, settled support-face change, fixture brace/pivot, wrong-axis rotation, reflex/safety stop.
- **Saved states:** approximately 24–32 for transfer ranking, and a deliberate subset of 10–20 potential face-change opportunities. Select stratification and state identities *before* outcome inspection.
- **Exploration policies:** A uniform, D old library, E geometry-aware atlas, F shuffled-label negative control. Additional B/C/G/H exploratory only if time permits.

The atomic unit for counterfactual comparison is **(saved physical state, held tool, target mode, candidate/action primitive, simulation conditions)**. The atomic unit for a play curve is **(initial state, held tool, policy, random seed, charged simulator budget)**. Explicitly record changes in proposal pools; ranking comparisons require a *common candidate pool* whenever possible.

### 4.2 Logging schema per proposal and realized event

Store: `state_id`, `seed`, `object_id`, `tool_id`, `fixture_id`, policy/atlas/checkpoint hash, proposal source, proposed mode, contact point and normal in object/world frames, source-tool and target-tool mapping, estimated lever arm/wrench proxy, atlas score and rank, each feasibility filter result, executed primitive and waypoints, actual contact/no-contact, trajectory pose/twist, peak/median force, reflex events, achieved mode, tip onset, final settled support face, tick cost and simulator-record path.

A key derived diagnostic is the **transfer funnel**:

`proposed → feasible → selected → executed → contacted → intended mode realized → stable effect`.

Report both conditional percentages (e.g. realized mode among actual contacts) and end-to-end percentages (successful modes per original sampled proposal). A strategy may be excellent at predicting contacts yet ineffective because those contacts are not executable.

## 5. Experiment E1 — Paired Contact Transfer Validity

**Question:** Can the source atlas rank contacts that actually work for a novel held tool?

**Procedure:** For each saved state, generate approximately 150 candidates from the existing contact proposal generator. Record source-tool successful contacts and their geometry-preserving mapping to tool B. Using the *same saved B state*, evaluate top-1/top-2 atlas candidates, random candidates, shuffled-atlas candidates and a simulator-labelled best-in-pool oracle. Run a small set of fixed short primitive actions (~500–1,000 total branches initially); add tests only to fill preregistered underrepresented categories. When a feasible source→B direct match cannot be defined, explicitly mark it unmatched rather than treating it as a failure of dynamics transfer.

**Measures:**

- Per-target-mode average precision and AUC when meaningful; emphasize AP under rarity.
- `Precision@1`, `Precision@2`, `Success@K` and ranking lift vs random over the *same feasible candidate set*.
- Probability of candidate feasibility, actual contact, intended mode given contact, and intended mode from all proposals.
- Source→B confusion matrix for realized mode and effective wrench / face outcome.
- Oracle event existence rate among original proposals (action-support bound).
- Paired bootstrap intervals clustered by saved state, with per-tool/fixture strata and exact denominators.

**Visual evidence:** four-up source/mapped B/random B/oracle B comparisons; predicted contact score on the object mesh; source/target contact location and normal arrows; IK/filter outcome; force/time traces and mode outcome. Include counterexamples where Atlas scores are confident but wrong.

**Decision:** No oracle tipping coverage implies the original candidate/action family may be insufficient. If oracle can tip but Atlas top-2 cannot, investigate ranking and representation; if Atlas top-2 is predictive but often infeasible or not executed, investigate instantiation and pipeline filters.

## 6. Experiment E2 — Matched Long-Horizon Play Distribution

**Question:** How do A, D, E and F differ in what they actually do, not merely what they propose?

**Procedure:** Run or replay full trajectories from matched scene/tool seeds for A/D/E/F. Suggested primary panel is 2 new tools × 2 scenes × 4 methods × 2 seeds = 32 sessions, with an equal budget of roughly 3k–5k charged simulator ticks/session. Reduce scene count or optional policies if necessary, but retain full-length paired sequences. Log every contact-mode transition and candidate-filter reason. Avoid post-hoc selecting only scenes favorable to one policy.

**Measures:**

- Unique `(mode × geometric contact bin)` discovery per 1k ticks; count unique discovered bins, not raw repeated events.
- First observation of a true tip/pivot event; censored time-to-event analysis for sessions with none.
- Mode histogram, no-contact rate, repeated-action rate, top-bin concentration and contact-region entropy/coverage.
- Tip onset and settled support-face change **separately**.
- Number of force reflexes and workspace/safety failures per 1k ticks.
- Candidate-to-execution provenance funnel by policy (to diagnose loss of Atlas influence).

**Visual evidence:** synchronized 2×2 full-play sequences A/D/E/F, truthful original tick labels when sped up, contact-mode and support-face timelines, cumulative mode-discovery curves with individual seed traces and summary interval, contact-location heatmaps. Pair plots with representative clip IDs. Videos must show long failed sequences as well as successes.

**Interpretive questions:** Does uniform cover more independent geometry bins? Does E repeatedly revisit high-score but physically inert contacts? Are Atlas-selected candidates removed by feasibility checks? Are A and E nearly indistinguishable after execution filtering? Are apparent E rare-mode events only transient tip onsets that do not settle into a support-face change?

## 7. Experiment E3 — Targeted Flipping-Strategy Transfer

**Question:** Can a strategy known to produce tip or pivot with a source tool produce the same *stable support-face transition* with a novel tool?

**Procedure:** Construct 10–20 face-change-oriented state/action opportunities across flat and edge-pivot-friendly targets and no/one fixture, including cases where a source tool visibly tips successfully. Before claiming a policy failure, independently test whether the desired mode is attainable within **current primitive classes and force limits**. Compare source strategy, mapped B strategy, random B and best B candidate from a simulator diagnostic pool. Keep original E primitive family unchanged for the principal H1 test. If alternative edge-lift or wedge actions are explored, label as an explicit *action-space expansion diagnostic*, not an improvement of original H1.

**Measures:** tip-onset count, sustained support-face changes, time-to-first-tip, pose/face change angle, contact condition, repeated lateral pushes, force/reflex rate, successful mode transfer conditional on contact, and oracle feasibility among original action proposals.

**Visual evidence:** paired side-view clips illustrating whether an edge actually lifts; source→B strategy mapping overlays; fixture-as-pivot versus fixture-as-obstacle examples; annotated cases where top-face pushing leads only to slide. Show failures alongside every successful example class.

**Interpretation:** Separate "source motion transfers but B cannot execute the contact," "B contacts but produces a different wrench/mode," "B temporarily tips without stable transition," and "none of the candidate primitives can cause the intended mode."

## 8. Experiment E4 — Small Controlled World-Model Adaptation (conditional)

**Question:** If E enriches rare contact events, are they useful for learning or task decisions?

Run only when E2 shows a meaningful event-distribution difference. Compare fine-tuning from the **same** WM checkpoint and training hyperparameters with equal charged B interaction budgets:

1. A: uniform play data.
2. E: atlas-guided play data.
3. A-balanced: uniform play data with mode-balanced replay/sampling at equal update count.

Track mode-stratified prediction (contact onset, motion direction, support-face transition F1, 10/30-tick normalized pose error), and *action pair ranking* against simulator outcomes. Use held-out objects/states and genuine tip/fixture examples; if event sample count is inadequate, document this. Use multiple optimizer seeds only after the main diagnostic sections are complete. Optionally test a small, paired MPC panel; do not run another official large-scale task matrix.

**Interpretation:** An E> A improvement on rare-mode prediction despite unchanged aggregate loss argues the original evaluation obscured benefits. A-balanced matching E suggests event coverage/reweighting rather than unique cross-tool geometry is the main mechanism. No WM improvement despite greater useful events implicates model training/replay/representation.

## 9. Artifact specification — primary output and scientific record

Build a **new artifact page**, with 20–40 curated **video panels/clips if practical**, but favor readable comparison and coherent evidence over a raw clip count. Publish a useful first page within the opening stage, and update after each completed experiment. Videos should be in the first screenful or immediately below the concise verdict; avoid long walls of unexplained tables.

### Page information architecture

1. **Executive summary:** one-paragraph diagnosis, main uncertainty, 3–5 concrete findings; clearly separate previous Phase 2.10b evidence from new Phase 2.12 results.
2. **Prior H1 baseline:** accurate A/D/E/F table with differing test sample counts and WM-error versus SR distinction.
3. **Tool A → B transfer laboratory:** source/mapped/random/oracle videos; ranked candidate outcomes, score heatmaps and feasibility funnel.
4. **Full play microscope:** synchronized 2×2 A/D/E/F rollouts with mode event timeline, cumulative event discovery and contact-coverage heatmaps.
5. **Flipping transfer:** paired source-to-B successes and failures, tip onset versus settled face conversion table, oracle support limit.
6. **Why uniform seems better:** decomposition into proposal quality, executed contact diversity, rare-mode yield, WM gain, and downstream relevance.
7. **Representative failure archetypes and counterexamples:** indexable clip gallery with exact sample metadata.
8. **Decision & next experiments:** evidence-weighted H1 diagnosis, confidence and concrete change recommendation.

### Video production and QA

- For paired videos use same camera, scale, duration framing and overlays. Never compare different initial states without clear disclosure.
- Overlays: arm, tool/object/fixture, state ID, seed, original tick, attempted target mode, observed mode, current face, predicted contact and actual contact, peak force/reflex flag.
- Use whole-sequence videos for long play plus targeted clips for critical transitions. Label accelerated playback with speed factor; do not imply a condensed clip is the whole trajectory.
- Representative selection protocol: deterministic stratified selection by success/failure type, with at least one inconvenient counterexample per claim; provide browseable index of all clips and record paths.
- Avoid expensive N-simulator video mosaics. Render independent lightweight slots, concatenate with ffmpeg, resume completed slots after a crash, and constrain concurrency based on available RAM (Phase 2.10b had OOM kills).
- Every chart and video must give the denominator, method identity, split and whether it is source, target, replay, oracle, or post-hoc analysis.

### Essential figures

- **Transfer funnel:** proposed→feasible→executed→contact→realized intended mode→stable effect.
- **Ranking diagnostics:** precision@K / AP and source-B mode agreement split by tool/fixture/mode.
- **Exploration:** cumulative unique-mode discovery vs charged ticks (by seed), contact-location heatmaps, repeated failed-action concentration and no-contact/reflex rates.
- **Flipping:** attempted / tip onset / settled face change, per-state paired success table and time to first tip.
- **Learning (if run):** mode-balanced WM prediction and candidate preference/ranking accuracy.

## 10. Statistical and causal discipline

- Pair source-target and policy comparisons by fixed state/tool/fixture; report number of independent state/seed clusters and avoid treating many branches from one state as independent trials.
- Where rare events are sparse, give actual success counts and uncertainty and state **inconclusive** rather than using high apparent percentages.
- Fix sample selection criteria and metric definitions before viewing Phase 2.12 outcomes.
- Confusion matrices must distinguish no-contact from contacted-but-wrong-mode.
- Keep simulator oracle strictly diagnostic: its privileged rollout feedback is not available to deployed policies and its branch budget must be shown separately.
- Changes to proposals or primitives should be evaluated as separate ablations; otherwise they confound the diagnosis of the original H1.
- Interpret matched videos as explanatory examples, not proof of average-effect size. Quantitative evidence must support general claims.

## 11. Outcome-based decision tree

**Outcome A — no convincing transfer signal:** feasible atlas-ranked B contacts do not outperform random/shuffled; revise contact descriptors, effector-conditioning, or abandon the specific current atlas formulation.

**Outcome B — transfer signal exists, but mapping breaks:** source ranks useful modes and some B contacts work, yet feasible/executable fraction is low; improve tool-aware contact localization, wrench prediction and feasibility-aware ranking.

**Outcome C — mapping works, exploration policy wastes opportunities:** E can enact useful modes but executed long-play distributions are too narrow, repetitive or reflex-heavy; change sampling/novelty balance, mode curriculum and rejection handling.

**Outcome D — exploration improves but WM does not:** improve mode-balanced training, rare-event losses or explicit contact-transition prediction; do not yet claim downstream transfer success.

**Outcome E — WM improves but MPC does not:** improve action ranking and mode-transition planning; evaluate contact-mode-aware proposals and value/reachability guidance.

**Outcome F — evidence insufficient:** expand only the minimum missing stratum/seed needed to resolve the decision.

A final diagnosis may combine several categories. Report *what is observed*, *what remains hypothetical*, and *what data would falsify the preferred account*.

## 12. Time/resource allocation and exit criteria

| Time | Work | Acceptance gate |
|---|---|---|
| 0–1 h | Freeze states, sources, methods; instrument; first artifact | Reproducible design + working page |
| 1–3.5 h | E1 matched contact transfer | Valid candidate-level denominators, source→B paired videos, ranking/feasibility summary |
| 3.5–6.5 h | E2 A/D/E/F full play | Equal-budget trajectories, event logging, coverage curves, 4-up videos |
| 6.5–8.5 h | E3 tipping and fixture analysis | Tip onset vs settled support-face distinction, oracle support analysis, video cases |
| 8.5–10 h | Conditional E4 WM fine-tune | Only if event coverage differs; shared checkpoint and held-out test |
| 10–12 h | Artifact QA + final verdict | Published page and linked evidence, reproducible logs and handoff |

**Computational safety:** respect safe simulation/job concurrency and RAM headroom; render clips independently; checkpoint individual runs atomically; do not let OOM failures erase completed experiments. Preserve frozen Phase 2.10b outputs and place all 2.12 assets in a distinct namespace.

**Success criteria:** A reader should be able to spend 5–10 minutes in the artifact and identify (i) what the atlas proposes, (ii) what survives mapping and actually happens, (iii) whether uniform samples broader/more useful events, (iv) whether tip strategies transfer under present primitives, and (v) precisely which H1 component to change or stop pursuing. **A higher MPC SR is not required.**

## 13. Deliverables and reporting format

- `artifacts/phase_2_12_h1_diagnosis/` or matching repo convention: new webpage with captioned, QA-checked video panels and figures.
- `results/phase_2_12/`: saved-state manifests, candidate-level logs, full play event traces, oracle diagnostics, metric CSV/JSON and exact video selection manifest.
- `RESULTS_212.md`: all primary quantitative results with raw counts, intervals, splits and artifact links.
- `FAILURES_212.md`: mechanism-level failures with videos/record IDs and proposed explanations.
- `DECISIONS_212.md`: decisions supported by evidence; ablations and criteria for next phase.
- `RUN_LOG_212.md`: timestamped runs and resource costs.
- `HANDOFF_212.md`: complete/resumable jobs, last page version, outstanding caveats and next recommended experiment.

**Final research principle:** A negative finding is valuable if it is discriminating. This phase should turn “uniform play does better” into a specific, falsifiable account of why the cross-tool transfer pipeline fails.
