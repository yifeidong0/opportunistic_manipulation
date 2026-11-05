# Phase 2.12 — H1 Failure Diagnosis: Claude Execution Instructions

**Priority:** Diagnose why contact-guided cross-tool play failed to beat uniform play. **Do not optimize for a positive H1 result.**

**Time budget:** up to 12 hours total, with a usable artifact published early and updated throughout.  
**Primary deliverable:** a **new, video-rich artifact page** (not the Phase 2.10b page), with matched comparisons and compact statistics.  
**Secondary deliverables:** machine-readable records, reproducible scripts, `RESULTS_212.md`, `FAILURES_212.md`, `DECISIONS_212.md`, `RUN_LOG_212.md`, and a handoff.  
**Baseline:** reuse Phase 2.10b frozen play arms/checkpoints/scene seeds where valid; do not silently change the policy or contact definitions.

## 0. Starting evidence (keep separate from new results)

Phase 2.10b, 40k new-tool play ticks:

| Arm | Play method | WM error @30 (lower is better) | Downstream MPC SR |
|---|---|---:|---:|
| A40 | Uniform | **1.238** | 60/96 = 62.5% |
| D40 | Cross-tool effect library | 1.293 | 62/96 = 64.6% |
| E40 | Geometry-aware contact atlas | 1.299 | 60/96 = 62.5% |
| F40 | Shuffled atlas control | 1.327 | 41/69 = 59.4% |

**Do not claim uniform wins every metric:** D40 has numerically higher downstream SR; F40 has an incomplete panel. The accurate question is why uniform produces the best 30-tick WM error here, and why H1 E does not demonstrate improved data efficiency or downstream SR. Existing 2.10b H1 fixed validation had **no tipped @30 samples** (`None`): this is an evaluation coverage gap, not evidence that tipping transfer is impossible.

## 1. Non-negotiable experimental rules

- **Same saved state, same tool B, same target object/fixture, same action duration** for paired counterfactuals. Separate *proposed*, *feasible*, *selected*, *executed*, *realized mode*.
- Use existing banana and sponge as new held tools. Choose 2–3 diagnostic target objects (one flat wide, one edge-pivot-friendly, one optional easy-sliding) and fixture absent/present. Preserve object/tool IDs and exact geometry.
- Prioritize modes: **tip / support-face change**, fixture-assisted pivot/brace, yaw, slide; distinguish tip onset from settled support-face transition.
- **Budget parity:** equal charged simulator ticks across A/D/E/F for actual play. Oracle branch simulations are a diagnostic upper bound; show their cost separately and never label Oracle as an equal-budget learned baseline.
- Report exact `n`, successful/failed trials, seed variation and paired uncertainty intervals. Do not compare 60/96 directly to 41/69 as if matched.
- Distinguish feasibility, event coverage, WM learning and MPC performance. Do not infer causation from videos alone.
- **No cherry-picking:** choose representative video cases by deterministic rules; publish successes, failures and inconvenient counterexamples.

## 2. Execution schedule and priorities

| Window | Work | Hard deliverable |
|---|---|---|
| 0–1 h | Audit old H1 data; freeze diagnostic states, policy versions, metrics and video selections | Initial artifact with previous-results caveats, protocol, examples |
| 1–3.5 h | **E1: contact transfer audit** (highest priority) | Paired source-tool → B contact videos; mode AP, Precision@K, feasibility funnel |
| 3.5–6.5 h | **E2: full play rollout comparison** A/D/E/F | Four-up full play videos, event timelines, diversity plots |
| 6.5–8.5 h | **E3: flipping-focused tests** | Paired tip attempts, tip-onset vs settled-face statistics |
| 8.5–10 h | **E4: learning link** only if E2 gives enough contrasting events | Tiny controlled WM fine-tune, mode-balanced prediction errors |
| 10–12 h | QA, stronger visuals, verdict and handoff | Final published artifact + all logs |

If runtime or resources are constrained, **drop E4 first**, reduce optional methods, and **never sacrifice E1/E2 visuals and valid statistics**. Render few simulators at once; Phase 2.10b had repeated out-of-memory kills from videos and simulations combined. Keep render jobs resumable/atomic and cap parallel renders to a safe measured limit (typically <=3).

## 3. E1 — Paired tool-A → tool-B contact transfer audit

- Choose **24–32 saved states**, stratified by tool B (banana/sponge), target object, no/one fixture, and opportunity for slide/yaw/tip/pivot. Record whether the target mode is demonstrably possible under current primitives and force limits.
- For each state, generate ~150 candidate contacts using the existing H1 setup. Compare **atlas top-2**, **random**, **shuffled-atlas**, and **best-in-pool via simulator-only oracle**. Include D library when compatible.
- Pair recorded source-tool successes with their instantiated B contacts. Save source contact point/normal/lever arm, B mapped point/normal/lever arm, chosen waypoints, IK/sweep checks, contact force, achieved pose/face and actual contact mode.
- Start with **~500–1,000 short simulator branches**; adaptively add only undersampled critical modes. Do not present pooled mode success as meaningful if rare-mode sample counts are insufficient.
- Compute **rank precision@1/@2**, **AP/AUC by mode where labels permit**, feasible fraction, contact-achieved fraction, mode transition confusion, **oracle coverage@150**, and source→B outcome agreement conditional on feasibility.
- Mandatory visual: **source successful / B mapped / B random / B oracle** same-state groups; contact location heatmaps with predicted score and true result; **proposal → feasibility → contact → realized-mode funnel**.

**Gate:** If even simulator oracle over this proposal pool cannot produce tip transitions, label **primitive/candidate support failure** before blaming atlas transfer.

## 4. E2 — Why do play strategies differ over time?

- Compare **A uniform / D library / E atlas / F shuffled**, matched B tools, states, initial seeds, total executed simulator ticks and stopping conditions. Optional B/C/G/H only after main comparison is complete.
- Aim for **2 B tools × 2 representative scenes × 4 arms × 2 seeds** (32 sessions) at a tractable common play budget, e.g. 3k–5k ticks/session. Reduce scenes before truncating individual long sessions.
- **Keep complete play trajectories**; show 4-up synchronized videos and downloadable/inspectable full-length clips, not solely event snippets. Video can use speed-up, but preserve original tick/frame annotations and expose uncut sequence.
- Log every proposal and why it was rejected: sampling provenance, target mode, atlas score/rank, IK/collision/workspace, safety reflex, realized mode, force, support face, contact location, repeat count.
- Analyze **unique mode×contact-geometry bins per 1k charged ticks**, first-tip time (censored if absent), tip onset vs settled transition, mode distribution, unique contact region coverage, top-1% region concentration, no-contact ratio, repeated failed pushes, reflexes/1k ticks.
- Mandatory visual: **same-state A/D/E/F synchronized 2×2**, long timeline of modes and support faces under each clip, discovery curves with per-seed lines, contact-location heatmaps and failure-gallery examples.

**Gate:** If E recommended contacts rarely survive feasibility or are rarely selected/executed, diagnosis = **pipeline drop-off**, not necessarily invalid transfer signal.

## 5. E3 — Can flipping strategies transfer?

- Build **10–20 deliberately diagnosed face-change opportunities**; use a separate pretest to distinguish *physically/primitively possible* from merely stable goal poses. Include at least one flat box with no fixture and matching with-fixture conditions.
- For each: show **source success → mapped B execution**, random B, and simulator oracle best within the **same** candidate family. Where possible include edge-pivot attempts; **do not quietly add new primitives to E's original-policy evaluation**.
- Quantify: tip-onset rate, settled face-change rate, time-to-first-tip (survival/censoring), repeated top-face pushes, peak force and reflex counts, contact-mode transfer agreement and feasibility.
- Show both **successful flipping** and **failure with only lateral pushing**. Separate failure type: contact missing / lateral slide / force stop / wrong pivot axis / transient tip not stabilized / unreachable.

## 6. E4 — Optional lightweight WM causal link

Only if E2 demonstrates different contact event coverage. Fine-tune identical Phase 2.10 checkpoint, equal SGD updates/base replay fraction/batch size and matched charged 5k B-tool ticks: A-uniform vs E-atlas vs A mode-balanced resampling. Evaluate on **the same held-out, mode-stratified** one-step, 10- and 30-tick cases, including enough true tip and fixture events, with contact-onset accuracy and candidate-pair action ranking. If no rare-event test cases exist, explicitly say so; do not fabricate a tipping score.

## 7. The artifact is the product

Create a **new standalone page**. Put videos **near the top** and publish incrementally. **Target 20–40 thoughtfully selected video panels/clips** if rendering is affordable; prioritize diversity, legibility and paired controls over arbitrary quantity. Include:

1. **Executive verdict:** 3–5 evidence-backed statements, current confidence, and what remains unknown.
2. **Old H1 result caveat:** uniform's WM-error lead, D's SR lead, incomplete F panel.
3. **Transfer A→B:** paired source/mapped/random/oracle clips; per-contact score/result overlays; feasibility funnel and confusion matrix.
4. **Full play behavior:** four-up A/D/E/F long videos, actual playback speed/ticks, mode timelines and contact heatmaps.
5. **Flip/pivot transfer:** success/failure pairs, tip-onset versus stable face-change table.
6. **Why uniform's WM error wins:** coverage/repetition/no-contact/reflex metrics and, if run, learning ablation.
7. **Case gallery:** representative successes, mismatches, infeasible mapped contacts, uniform's unexpected discovery, and counterexamples to any proposed explanation.
8. **Decision:** recommend continue/change/drop current H1 with clear evidence and next experiment.

**Video overlay minimum:** method, tool, object, fixture, seed, original tick, selected action, predicted mode, actual mode, face ID, peak force/reflex; identify *no contact* clearly. Use a synchronized camera/framing for paired clips. Save original and accelerated versions where practical. Every figure/table links back to exact records. Label all illustrative or exploratory data.

## 8. Evidence-based verdict rubric

- **A — No transfer signal:** E contact ranking fails against random on paired executable candidates, with adequate rare-event coverage.
- **B — Transfer signal, poor instantiation:** good ranking on source contacts, but B mapping/IK/sweep/contact success is weak.
- **C — Useful execution, poor exploration:** E can produce useful events but actual play repeatedly samples narrow/unhelpful regions or prioritizes the wrong modes.
- **D — Better exploration, no model gain:** E increases meaningful rare modes, but matched-data WM is not better.
- **E — Better model, no MPC gain:** only if independently measured; classify as downstream planner bottleneck.
- **F — Inconclusive:** if sample counts/candidate support/seed uncertainty preclude discrimination; **do not force A–E**.

Note: multiple causes may coexist. The conclusion must distinguish *direct observations* from *mechanistic hypotheses*.

## 9. Completion checklist

- [ ] Freeze test states and policy versions before inspecting outcomes.
- [ ] E1 matched source/B/random/oracle clips and transfer statistics.
- [ ] E2 full A/D/E/F trajectories + complete event logs + discovery curves.
- [ ] E3 flip-specific before/after face evidence + oracle coverage.
- [ ] E4 only if informative, with fair same-checkpoint training.
- [ ] Artifact QA: all videos load, correct labels, coherent playback, no missing/duplicated panels, correct denominators.
- [ ] Publish final page and write concise evidence/limits/next-decision handoff.

**Final instruction:** Success is **a clear causal diagnosis supported by video and measurements**, not a higher task SR. Do not spend the budget on another 1,000-trial task benchmark.
