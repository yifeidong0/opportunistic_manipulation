# Claude Execution Brief — Phase 2.13 (12 hours, OOM-safe)

**Project:** Borrowed Dexterity / cross-tool × cross-object × cross-fixture world model  
**Date:** 2026-11-05  
**Parent method:** `PHASE_2_13_CONTACT_GRAPH_METHOD.md` (READ THIS ENTIRE FILE FIRST)  
**Mission:** Build, test and convincingly visualize *Transferable Contact-Transition Graphs*: graph-frontier play, contact-graph transfer, conditioned WM and graph-informed MPC. Find out whether the method improves **reachable state/mode coverage and sample efficiency**, rather than optimize only a cosmetic demo. **12-hour absolute wall-clock limit including QA and report.**

## What success looks like

The phase must end with **one clear result and a usable video-rich offline artifact** explaining what succeeded, what failed, and why. Produce (a) a real, accumulating directed contact graph over tool/target/fixture states; (b) a matched test that **distinguishes bridge-state discovery from static contact ranking**; (c) paired fair comparisons against Phase 2.12 uniform/atlas and Phase 2.10b/2.10 MPC; (d) graph-to-graph visual differences; (e) graph-MPC candidate rollouts and raw simulator-grounded videos; (f) reproducible logs with memory/clock budgets. Negative results with the right evidence count as scientifically successful.

**Do not claim that 80% ID/OOD goal success is achieved unless the exact frozen held-out test supports it.** Retain 80% as an aspirational target from earlier phases. If full 8×8×8/4×4×4 coverage is impossible within 12h, test a **balanced, named subset**, show exact denominators and explain the undercoverage. Never fill a missing graph edge, video, comparison or table cell with hypothetical results.

## Hard prior findings to respect

Read actual local records before editing. In `RESULTS_212.md` Phase 2.12 found that state-blind contact transfer failed to improve rare events over uniform. Only 12/24 sampled frozen states allowed any tip in a 150-contact pool; **122/133 atlas tip-targeted actions** happened in states where no sampled branch tipped. Tool transfer per contact can work, but ~43% of candidate contacts had no tool-specific approach; online recalibration erased the frozen-source signal. The baseline 2.10b controller under its official protocol was **62.6% ID and 58.5% OOD** (overall target missed; repose hard). Never alter these historical results; compare only on a newly matched frozen protocol and label old numbers contextual.

The new hypothesis is that **reaching the right state first** (e.g., slide to a wall, brace, push off-center, tip onto a new face) is more important than choosing the best direct contact from the wrong state. Test it with strict causal ablations, not only with screenshots.

## 0. First 45–50 minutes: inspect, freeze design, benchmark resources

1. Read repository `CLAUDE.md` and key prior docs: `PHASE_2_10B_METHOD.md`, `PHASE_2_10B_RESULTS.md`, `PHASE_2_10B_FAILURES.md`, `RESULTS_212.md`, Phase 2.12 frozen design and videos/replay scripts. Locate actual files before assuming paths. Likely entry points from prior logs: `src/opportunistic_play/diag212/lab.py`, `scripts/v212/`; confirm before use.
2. Inspect environment: ManiSkill version, CPU/GPU availability, process count, memory cgroup limit, GPU VRAM, disk free, simulator replay interface, existing WM checkpoint and MPC action definitions. Verify exact 7-D action semantics and existing force/mode labels; **preserve existing action space**, robot/fixture physics and episode horizon for comparisons.
3. Write **pre-registration file** `docs/cross_effector_wm_2_13/DESIGN_213.json` *before running primary results*: hypothesis/arms, selection rules, 3×3×3 toy asset IDs, 8/8/8 ID and 4/4/4 OOD IDs or honest provisional markers, paired seeds, evaluation horizons, candidate and tick budgets, graph bins, force limits, graph-MPC scoring, early-stop gates, video selection seeds, memory guard policy. Make every planned test deterministic.
4. Run tiny microbenchmarks (100–300 charged sim ticks each) to estimate `ticks/sec`, avg/max RSS, process lifetime, IO rate, encoder memory and video render memory. Calculate available charged ticks from wall-clock, **including the non-play workload**. Set a tick budget per paired arm *once* and save it in `DESIGN_213.json`; do not advantage G1 by letting it consume extra rollouts/counterfactual branches.
5. Identify 3 tool meshes (`A,B,C`), 3 target meshes (`1,2,3`) and 3 fixture types/poses (`i,ii,iii`) with **known existing assets** and legitimate nontrivial geometry variation; no fabricated IDs. Prefer `i=straight wall`, `ii=low step`, `iii=rotated/thicker wall or different-height step`, if supported. Use the same target/tool contact geometry as previous stages when possible. Avoid unsupportable object classes just to fill counts.
6. Establish `t0` wall-clock now; log expected phase cutoff timestamps; reserve **the final 90 minutes for rendering, QA and report**. Never use the entire 12 hours training and then claim the page is coming later.

### Acceptance gate 0

A single command must reproduce a real start-state → contact-candidate → IK/replay → settled-object-mode trace without leaking a saved state across branches. Verify reset correctness with a test. Record memory, tick cost and exact force/pose units. If this fails, repair before scaling. Never silently replace simulator results with interpolated poses.

## 1. Software architecture — minimal modification to prior code

Create isolated Phase 2.13 additions; do **not** rewrite legacy Phase 2.12 diagnostics or existing WM internals unless required. Suggested paths (adapt to repo conventions):

```text
src/opportunistic_play/graph213/
  schema.py               # typed context/node/edge/proposal/outcome records
  binning.py              # gravity/symmetry-aware pose/support bins
  event_modes.py          # contact traces and settled support transitions
  graph_store.py          # append-only edge ledger, bounded graph snapshots
  curriculum.py           # geometry distance, difficulty, frozen ordering
  frontier_policy.py      # uniform floor + bridge-state graph frontier
  transfer.py             # source retrieval, alignment, contact mapping, gating
  graph_proposals.py      # short multi-edge graph path proposals for MPC
  telemetry.py            # charged ticks, RSS/VRAM, deadline, recovery
scripts/v213/
  preflight.py; demo27.py; paired_play.py; compare_graphs.py
  train_wm.py; run_mpc.py; build_videos.py; build_page.py; qa.py
results/phase_2_13/       # append-only raw data (never git-add huge videos by accident)
docs/cross_effector_wm_2_13/
  DESIGN_213.json, METHOD_213.md, PLAN_213.md,
  RESULTS_213.md, DECISIONS_213.md, FAILURES_213.md,
  RUN_LOG_213.md, HANDOFF_213.md
interesting_results/213/   # shareable final MP4/web assets
```

- Stable IDs: `context_id = toolID--objectID--fixtureID--poseSeed`; `node_id` deterministic from bin and contact state; `edge_id` unique per executed attempt, with provenance `parent_context/edge` for mapped edges.
- Directed **multigraph**, not a one-action-per-state dictionary. Keep **proposal ledger** separate from verified executed edges. Store multiple successor modes with counts and uncertainty rather than overwriting first outcomes.
- Replay manifest includes initial full sim state, actions, seed, per-frame object/TCP state, contacts, force, `context_id`, `edge_id`, support face, and source-map lineage. Save compressed chunks on disk; use lazy loading for graphs and videos. Use SQLite with indices or line-delimited JSON + periodic compact Parquet/NPZ; **never keep the 512-context cartesian product or all frames in RAM**.
- Unit tests at minimum: symmetry-aware node bins, distinct roll/pitch vs yaw labeling, time-ordered multi-label contacts, scene-reset leakage, transferred-edge traceability, impossibility/rejection handling, equal charged tick accounting, stable graph snapshots, renderer synchronization, resume from checkpoint.

## 2. The actual decision policy — build bridges, not only direct contacts

For every current node, have **five candidate types**: (1) uniform feasible contact action, (2) nearest verified unexplored frontier action, (3) deliberate approach to a useful fixture, (4) bridge to a state with higher estimated chance of roll/pitch reorientation, (5) adapted transfer edge/path. Use the existing short primitive/IK interface and **compose 2–4 actions** as needed; do not invent an unrealistically powerful new controller available only to G1. Before execution, cheap reject unreachable/unsafe candidates based on geometry and IK; still count any executed counterfactual simulator ticks.

A workable **initial** mixture in graph-guided arms: 35% uniform feasible, 35% frontier coverage, 20% bridge-to-tip/fixture and 10% high-confidence mapped edges, adjusted only on development seeds. If initial bridge candidates are nearly all impossible, increase geometric gating, not oracle access. Preserve a uniform floor (>=30%). State-frontier score includes new occupied **support/orientation/fixture-relative state bins**, newly realized mode sequences, graph distance to promising *empirically reachable* states, the probability of a tool-induced settled face change, force/risk, and charged tick cost. Score all candidates before their outcomes are observed. Do not use any privileged future-state oracle as an input to the policy.

**Bridge example, conditional not hard-coded:** flat box far from wall → sliding near wall → contact/brace with fixture → off-center push changing support face. The wall can obstruct; count and visualize such failures. For a new tool, map the **required contact role and wrench** to its available geometry; do not simply reuse source TCP poses. Reject unrealizable contacts, show why, and search a new branch. A graph may contain transient edge-on configurations; do not demand all nodes be settled, but judge final face changes after settling.

**Important mode definition:** split tool↔object, object↔table and object↔fixture contact events, stick/slide/separate; record both `tip_onset` and `settled_face_change`. Preserve tool-induced vs passive tipping. Horizontal roll/pitch change must not be conflated with yaw. Aggregate into state-bin transition graph + an action-level trace library.

## 3. Schedule with hard gates (all times relative to start)

| Clock | Work and output | Stop/gate |
|---|---|---|
| **00:00–00:50** | Repo audit, exact assets, memory preflight, preregistration and smoke replay | Stop feature work until state restoration + charged ticks pass |
| **00:50–02:30** | Implement minimal graph schema, mode trace, frontier+transfer, anchor `A–1–i`, 3×3×3 smoke curriculum, record video-capable logs | By 02:30 require at least one real multi-edge path and a replayable graph edge. If not, run reduced graph only |
| **02:30–05:30** | Matched graph-play tests (U, G0, G1; S and shuffle as capacity allows), then sparse balanced 8/8/8 ID play and frozen-source transfer diagnostic | Freeze graph data and comparisons; if no rare-mode/state-coverage gain, prioritize mechanism not large WM training |
| **05:30–07:00** | Same-architecture **conditioned WM** fine-tune/evaluation on matched graph vs uniform data; 10/30/60-tick ID/OOD and mode-balanced panels | No model rewrite; if training needs >90 minutes, use frozen WM and label missing comparison |
| **07:00–09:15** | **Graph-MPC** path-proposal adapter vs same-WM baseline MPC; matched development and frozen held-out ID/OOD tasks, support-face/repose focus | By 09:15 freeze controllers, data splits, evaluation results |
| **09:15–10:30** | Missing causality tests (frozen source vs shuffle, G0 vs G1, graph proposal vs graph-shuffled), confidence/bootstrap, interesting failures and 27-context showcase logging | Cut low-value runs at 10:30 and make raw records immutable |
| **10:30–12:00** | Render hero + 20-edge movie + graph DNA + comparisons, offline artifact, QA, final concise reports and handoff; final kill-safe checkpoint | At 11:45 enforce **render stop**, finish index/validation and final report. Everything done before 12:00 |

This is a **maximum** budget, not a direction to fill every minute. Early finish is valid; unsupported long jobs must be stopped. Prefer completing paired mechanisms and videos to half-running a 512-cell sweep.

### Gating/fallback hierarchy

**Must-have**: U vs G0 vs G1 paired 3×3×3 subset; graph schema and mode/coverage curves; 27-context visual sequence with real reset markers; 20-edge replay tour (if >=20 edges); transfer source/dest graph comparison; honest `RESULTS_213.md`; no fatal OOM.

**Next priority**: frozen-source vs shuffled source; graph-MPC vs baseline with same WM/rollout budget; ID/OOD WM prediction with rare-tip data; all 8/8/8 and 4/4/4 *factor IDs* represented in balanced panels.

**Optional**: comprehensive pairwise/triple OOD, graph Gromov-Wasserstein, a trained graph neural network encoder, extensive candidate optimization. Do not let optional features prevent the essential artifact.

## 4. Evaluation — definitions and controls you MUST obey

### E1 — Can a graph reach tipping-capable states?

Choose matched start states where **direct tip is rare but a multi-stage route might be possible**. In fixed, separate post-hoc oracle probes at selected states, sample e.g. 100–150 IK-filtered contacts *only to estimate support* (`oracle_available_tip`); never use this oracle at test-time action selection. Compare uniform U, static atlas S and graph G0/G1 with equal simulator ticks. Log:

- `P(tip candidate exists | currently reached state)` from held-out oracle diagnostics;
- fraction of play time spent in oracle-tippable states (with CI across seeds);
- first entry into a tippable state, first tool-induced *settled* face change, frequency of bridge → tip transitions;
- visited support-face/orientation bins vs tick count, wall/step usefulness and if the fixture blocks the target.

Crucial: if all 3 strategies fail and oracle shows no 2–4-step reachable tip, **state the hypothesis could not be exercised** and diagnose action-space reachability, not policy quality.

### E2 — Does graph transfer accelerate first interactions with a new context?

Paired fresh targets: `A–1–i → B–1–i → C–1–i` (tool), `A–1–i → A–2–i → A–3–i` (object), `A–1–i → A–1–ii → A–1–iii` (fixture), and a few cross-factor `B–2–ii`, `C–3–iii`. For each destination compare **G0 fresh graph**, **G1 mapped frozen graph**, **G1-shuffle** with equal destination *charged ticks*. The source anchor's cost is included in **amortized cost**; additionally report **marginal new-context cost excluding source**, with labels. Do not claim transfer efficiency merely because you ignore expensive anchor exploration.

Metrics: verified matching-edge realization, node/transition overlap after geometric alignment, bridge-state and tip coverage AUC, first rare event, `N` ticks to X% of target reachable-reference coverage, transfer failure funnel, source similarity vs success. Maintain fixed separate frozen-source and online-calibrated branches; update source only between independent source snapshots, not mid-control condition in a way that corrupts shuffled comparisons.

### E3 — Small 3×3×3 graph curriculum and long film

Process all **27 contexts** in declared curriculum order. Use A-1-i as the largest initial graph budget; subsequent mini-contexts receive adaptive *recorded* budgets. Use **independent reset states per context**; graphs persist as experience memory and are displayed growing as the film progresses. Save `library_snapshot_{k:02d}`, source graph for context k, `mapped/added/rejected` edge counts, graph-vs-state coverage, selected real rollout clips and scene IDs.

The long movie is a **montage of 27 actual simulator experiences**; label each scene transition. Do not claim a single physical rollout transitions from a different tool or object without a reset. A 27-tile filmstrip and cumulative statistics must link to the corresponding video timestamps.

### E4 — 8/8/8 ID and 4/4/4 OOD generalization

Select **distinct valid real mesh/category identifiers**. Training set = 8 tools × 8 targets × 8 fixture families. OOD = 4 unseen tools × 4 unseen targets × 4 unseen fixture families. If family-level independence conflicts with assets, declare it explicitly (e.g., held-out parameter range rather than held-out topology). Keep objects tool-holdable or manipulable under current hardware constraints. No use of OOD outcome labels for source graph retrieval tuning.

**Sparse balanced design**: use Latin-hypercube/covering-array-inspired deterministic tuples to ensure each training factor is seen multiple times; target 32–64 train tuples if throughput allows, **not all 512**. Hold back a few ID recombinations. Evaluate 4/4/4 using a balanced representative cross-product; the full 64 triple-OOD cells only if feasible. Stratify tests: ID seen, ID recombined, OOD tool-only, object-only, fixture-only, two-factor and triple OOD. Record `n` at every level. A failed or omitted cell stays in denominator if it was in the preregistered held-out test; do not silently substitute an easier task.

Fix paired test trials with identical object start, fixture, goal and seed across policies, horizon = existing validated budget (typically 600 ticks in 2.10b; confirm). Include `reorientation`, `reposition`, and `repose` in equal/declared proportions. For all OOD trials, allow **geometry-only zero-shot** as the main score; separately allocate and label test-time adaptation play budgets (0, 500, 2000, 5000 ticks) if affordable. Never let a policy train on the exact goal/seed trial it later claims held-out.

### E5 — WM and planner isolation

Train/fine-tune 2 models with **identical initialization, architecture, optimizer, number of updates and equal actual charged play ticks**: `WM_U` from uniform play and `WM_G` from graph-frontier/transfer play. Hold out full trajectories and factor combinations (not adjacent timesteps). Present free-running position/orientation and `support-face mode-balanced` errors at 10/30/60 ticks; additionally rare-mode calibration/confusion and unseen factor breakdown. **If training not run, do not imply WM improved based on play coverage.**

MPC factorial (prioritized pairs):

| Planner | Frozen WM | Candidate proposals | Purpose |
|---|---|---|---|
| `M0: Baseline primitive MPC` | same fixed WM | existing Phase 2.10b generator | baseline |
| `M1: Graph-MPC` | **exact same WM** | 1–4 verified graph-edge sequences + same uniform fallback | graph proposal contribution |
| `M2: Shuffled graph-MPC` | same fixed WM | matched-count/shuffled graph paths | graph structure control |
| `M3: Graph-MPC + V rerank` | same fixed WM | same M1 pool + value ranker | optional H2 interplay |

Keep scored candidate count, total WM rollout ticks, control frequency, time horizon, force/safety and goal tolerance **fixed**. If multi-edge paths cost more WM evaluation, decrease number of paths, not secretly give M1 more calls. Log `generated → instantiated → IK feasible → WM scored → selected → executed → settled`. Task success is observed in the simulator, never substituted by a WM terminal score. Report paired success (with CI), support-face success, computation ms/decision, and matched demonstration clips.

**Concrete decision gate:** If graph-frontier coverage improves but WM error doesn't, the result is *exploration representation benefit only*; if graph-MPC improves with same WM, it is *planning benefit only*; claim both only when both have matched evidence.

## 5. Required visual artifact — videos, figures and UI

Create a clean stand-alone Phase 2.13 page **separate from 2.12**. `assets/` should contain actual local MP4 files + JSON manifests, not fake links or untracked partial renders. Use stable paths and a manifest with `status=complete/failed/omitted`, source trace ID, durations and video-check checksums. Render using **headless replay from recorded simulator state** where possible; annotate "replay of true sim states"; if showing a WM-generated plan use "predicted, not executed".

### Deliverable priority (render in this order)

1. **Hero: 27-context growing graph** — 16:9, left ManiSkill, right verified directed graph, lower time/coverage/mode strip. This video covers A–1–i → C–3–iii and has visible scene-reset cards. Require `node birth` and `edge execution` synced to simulator tick/edge ID. Segment anchor longer than transferred contexts. Show cumulative graph library and *current* context graph separately. Duration target 2–4 min, can shorten if render budget tight.
2. **20-edge microscope** — deterministic random sample of 20 **verified** edges in one graph; source edge lights up, true rollout appears, result contact mode and dest node animate, edge fades, next edge. Show interesting classes through preregistered stratification without pretending uniform sampling. Link selected edge to full log; use subtitles and readable force/contact overlays; if <20 verified edges, show actual count.
3. **Graph DNA** — side-by-side source A1i and destination B1i **aligned graphs** with shared/source-only/target-only/contradictory/infeasible transitions, state-cell coverage maps, mode-transition heatmap, calculated overlap metrics and edge hover-to-video links. Add A1i vs A2i comparison if possible.
4. **State bridge demo** — aligned start and same scene `uniform / state-blind atlas / graph-frontier`, one success and one instructive failure; show real 2–4-step sequence, horizontal-axis tilt trace, support face, contact sequence. Do not cherry-pick without also showing aggregate results and predeclared selection criteria.
5. **Graph-MPC case study** — same fixed test trial under M0 and M1; observed sim at left, graph path and top WM *predicted* candidate plans at right; clearly distinguish world-model inference and actual behavior.
6. **Forensic analysis** — failure funnel, first-contact displacement, invalid approaches, tip viability by state, graph growth curves, transfer success by geometry distance, force-vs-coverage, ID/OOD prediction and success tables with correct denominators.

**Layout quality:** choose readable sizes and an uncluttered hierarchy. Lead with research question and *what changed from 2.12*, then experiment cards and top result. Compact definitions for each arm; consistent colors: neutral uniform, blue state-frontier, green verified transfer, orange failed mapping, purple tip/support change. Avoid giant force-directed spaghetti: use canonical graph coordinates and an aggregate view with expandable 20-edge detail. Show axis/units, support-face legends, tick budgets, negative results, confidence intervals, sample sizes, selection rule and failure rates. Sync playback with slider or labeled discrete steps; provide MP4 controls and poster images. All video links must be locally verified, and `ffprobe` should validate codec, duration and frame count.

**Quality checks:** (i) randomly select 5 edges: video endpoints/labels must match raw `.npz` trajectory and graph IDs; (ii) at least one fixture-contact event and one failed candidate actually visible where available; (iii) force arrows have correct physical units; (iv) no scene clipping/drifting out of camera; (v) animation of new edge occurs **after**, not before, the logged corresponding real transition; (vi) `No Contact` and passive fall clearly distinguished from successful tool-induced tip; (vii) text readable at 1280×720.

## 6. OOM-safe execution — mandatory, not optional

**The run must degrade gracefully under memory pressure. A large overnight job ending in OOM with no artifact is unacceptable.** Actual cgroup/VRAM limits take precedence over guesses; prior phase used a roughly **18 GB slice**, but do not assume it is unchanged. Implement a memory/health preflight and watchdog *before* large runs.

### 6.1 Bound process-level memory

- Read cgroup v2 `/sys/fs/cgroup/memory.max` and `memory.current` (fallback v1/physical memory), and read GPU `torch.cuda.mem_get_info()` / `nvidia-smi` only if CUDA exists. Determine an effective budget = minimum of cgroup and observed safe headroom. **Do not rely on RAM total from `free -h` alone** in containers.
- Default action at **65–70% memory capacity used**: flush buffers, release unneeded tensors, reduce simulation worker count/batch/render resolution and check again. At **75–80%**: checkpoint, pause new jobs, close unused process pools/sim environments. At **85%**: **stop gracefully** before OS OOM-killer, exit 0/controlled status with resumable records. These are operating thresholds, not guarantees; adjust downward if other processes share cgroup.
- Keep at most **one memory-heavy job type at a time**: ManiSkill sim/play, GPU training, or high-res video rendering. Start with **one simulator worker**, **one video render** and one GPU training process; increase only after stable measured RSS. Avoid nested multiprocessing, forked CUDA state and simultaneous ManiSkill+PyTorch+FFmpeg heavy workers. Use `spawn` only when required and ensure workers exit/join cleanly.
- Use bounded job queues, small batches, streamed `npz/Parquet/SQLite` writes, `float32` where valid, scene-local state arrays, cached mesh descriptors with explicit LRU eviction; avoid retaining all rollout frames, high-res images or graph embeddings in Python lists. Do not initialize all 512 environments/graphs. Cap graph edge reservoir and source-candidate pool per state.
- GPU: load the existing WM once per isolated process, use `torch.no_grad()` / `inference_mode()` during MPC and replay, mixed precision only after numeric sanity, bounded batch and gradient accumulation, no retained computation graphs, and **no GPU simulation** unless environment and memory smoke checks support it. `torch.cuda.empty_cache()` is not a substitute for eliminating references.
- Render movies **from disk** at 720p first (optionally 1080p after all deliverables), use FFmpeg streaming/pipes or one-frame-at-a-time rendering, never cache entire frames in RAM; video clips individually written to temporary file then atomically renamed. Check available scratch disk and delete superseded previews only after final media verification.
- Telemetry every ~20–30 s: RSS, cgroup.current/max, GPU active/peak, CPU load, job name, last checkpoint, stored bytes and tick counter; write `resource_log.csv`. Raise alert/log if RSS keeps increasing over many identical episodes. Poll root and child processes. Each subprocess has a timeout and communicates completion via small metadata, not giant arrays in `multiprocessing.Queue`.

### 6.2 Make kill-safe resumption genuine

- Every independent context/seed/arm writes its own **atomic checkpoint** every bounded tick interval (e.g. 500–2,000 charged ticks) and on stage exit. Record fully charged ticks, RNG state, graph snapshot, destination-calibration state, training optimizer/model checkpoint if applicable, and manifest of completed replay segments.
- Stage marker `RUNNING/COMPLETE/FAILED_WITH_REASON` and `temp → atomic rename`. Jobs are **idempotent**: re-running skips validated completed cells/clips and resumes incomplete cells without double-counting ticks. Avoid unbounded log append replays.
- If CUDA OOM caught: clear model/optimizer reference where safe, reduce batch size by 2, retry **once** from last checkpoint in a fresh process; otherwise switch to CPU or frozen-WM inference and log degradation. If host OOM-kills the child (SIGKILL), parent must detect, log and continue smaller. Do not catch an exception only to rerun the exact same allocation indefinitely.
- If repeated memory pressure persists, **shrink experiments first**: lower worker count → context count/seeds in *exploratory* panels → graph candidate count → video resolution → optional model retraining; **never change a pre-registered matched comparison's budget asymmetrically**. For an incomplete paired cell, mark both arms incomplete and exclude only according to a predeclared symmetric rule.
- Do not accumulate large stdout, arrays in memory, browser assets as base64 or giant data URIs. Render/export the final artifact from compact summaries and streamed media. Keep a small `health.json` with most recent progress for recovery.

### 6.3 A tiny pseudo-code memory gate

```python
# Illustration only: integrate with repo's actual checkpoint/logger.
limit = read_memory_limit_from_cgroup_or_host()
used = read_current_memory_usage()
ratio = used / max(limit, 1)
if ratio >= 0.85:
    checkpoint_atomically(reason="memory_critical")
    stop_new_work_gracefully()            # do not wait for kernel OOM kill
elif ratio >= 0.75:
    checkpoint_atomically(reason="memory_high")
    reduce_concurrency_and_flush_buffers()
elif ratio >= 0.68:
    flush_buffers_and_release_caches()
```

**Absolute deadline:** For each job check `time.monotonic() - t0`; stop launching substantial work beyond 10h30m and limit the final cleanup/report to <=12h total. Include a *soft deadline* to stop expensive tests before video rendering; user should have usable results even if the last optional job fails. Do not state an ETA instead of producing artifacts.

## 7. Results you must report (with exact denominators)

Create `RESULTS_213.md` with:

1. One-paragraph **verdict** of H1/H2/H3/H4/H5 (supported / not supported / inconclusive) and comparison to Phase 2.12 *without treating historic unmatched trials as matched evidence*.
2. Tables: `A/U/S/G0/G1/G1-shuffle` with charged ticks, states visited, verified mode edges, fixture-assisted *tool-induced* settled tips, graph coverage AUC, first-tip latency, transfer calibration and total amortized cost; state/category coverage map; graph matched/missing counts, aligned similarity and uncertainty; WM ID/OOD + mode-balanced errors; paired MPC ID/OOD successes and repose/support-change breakdown. Put `n`, seed and 95% CI on comparisons when inferential data exist.
3. Causal failure analysis, especially cases where geometry-only graph retrieval is confident but physical contact mapping fails; as well as graph-guided play failing to reach bridge states.
4. Video manifest (real files, statuses, checksums, exact source logs), downloadable browser artifact and page screenshot(s) if feasible.
5. Exact execution facts: start/end clock, charged simulator ticks per arm, CPU/GPU/RSS/VRAM peaks, retries/OOM events, jobs not completed, checkpoint and repo state, whether 8/8/8 and 4/4/4 levels truly covered.
6. Recommendations for Phase 2.14 with **three evidence-linked experiments**. Avoid recommending a generic bigger WM if the dominant failure is unreachable contact geometry/bridging.

Create `DECISIONS_213.md` with timestamped rationale and fixed protocol changes; `FAILURES_213.md` including negative findings; `HANDOFF_213.md` with one-command reproducibility and source checkpoints. Update general `CLAUDE.md` only for enduring repository practices, not phase-specific headline findings. Never overwrite older result folders or historical method files.

## 8. Final execution checklist

- [ ] All tool/object/fixture IDs and splits actually exist and are frozen before held-out scoring.
- [ ] A-1-i graph has real reached vertices, multi-mode executed edges, verified force/contact traces; bridge-state paths are actually executed.
- [ ] U vs G0 vs G1 paired; frozen source vs shuffled source remains unconfounded by online recalibration.
- [ ] A-1-i → C-3-iii 27-context montage correctly labels physical resets and graph library inheritance.
- [ ] 20-edge pop/play/fade microscope, or an explicit truthful smaller edge count; all clips replay valid raw state traces.
- [ ] Graph similarities show *physical transfer success*, not only embedding proximity; include missing and contradicted edges.
- [ ] Same-WM graph-MPC vs primitive MPC has identical budget and paired starts, or explicitly labeled incomplete.
- [ ] 8/8/8 training-category and 4/4/4 held-out-category scope accurately reported, with missing cells visible.
- [ ] Training/prediction splits are leakage-safe; tip panel contains real tips or is flagged absent.
- [ ] Charged simulator ticks, wall-time, RSS/VRAM logs, incomplete work and OOM retries captured.
- [ ] Artifact offline links resolve; final MP4 playable; metadata accurate; no fake statistics or mislabeled WM predictions.
- [ ] Final `RESULTS_213.md`/`HANDOFF_213.md` completed before wall-clock limit.

## Final response expected from Claude

Give (1) link/path to the Phase 2.13 offline artifact (and reachable hosted artifact if actually published); (2) exact IDs/paths of method/results/decisions/failures/handoff; (3) 5–8 concise numbers: paired coverage gain, first tipped event, transfer efficiency, graph similarity, WM rare-mode error, graph-MPC ID/OOD delta, memory peak; (4) three concrete visual highlights; and (5) no more than three highest-leverage follow-up experiments. If results are inconclusive, say why with counts and diagnostic evidence.

**Core rule:** Prioritize **physics-grounded evidence about state reachability and contact-path transfer** over more candidate branches, decorative graph animations, or an unverified positive story.
