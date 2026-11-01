# CLAUDE.md — borrowed-dexterity branch (sequential object-as-effector manipulation)

<!-- This is an orphan branch (no shared history with `ccom-dev`). Research plan: `docs/RESEARCH_PLAN_SEQUENTIAL_EFFECTORS.md`.
Decisions with evidence: `docs/decisions.md`. Results (numbers, paths, analysis, next steps): `docs/RESULTS.md`. -->

## Environment
- conda env `opman` (Python 3.11), ManiSkill 3.0.1 / SAPIEN 3.0.3, PhysX CPU. Run with `PYTHONPATH=src` (clear any other PYTHONPATH).
- Robot: xArm7 + UFACTORY xArm Gripper (G1), agent `xarm7_xarm_gripper` (`src/bdex/robots/`, assets in `assets/robots/xarm7_xarm_gripper/`, ported from ccom-dev).

## Layout
- `src/bdex/geometry.py` box geometry; `assets/tools.py` procedural tools + grasps; `envs/` scene + tasks;
  `affordances/candidates.py` joint tool/patch/grasp/contact/corridor generation and geometric screen;
  `execution/` IK executor, tool changer, stage rollout.
- `scripts/` experiments; `results/` outputs (git-ignored except small summaries).

## Running jobs (machine safety — mandatory)
The workstation has 31 GB RAM and 2 GB swap. Unguarded parallel jobs and a CUDA JIT compile (gsplat: ~20 parallel `cicc`
at ~3 GB each) triggered the kernel OOM killer, which killed VS Code / Chrome first (oom_score_adj 300) and crashed the
desktop session three times on 2026-10-17/18 (`journalctl -b -1 -k | grep oom`).
- Never start long or parallel jobs with `&`, `nohup` or `setsid` directly. Use `scripts/guard/launch.sh <name> <mem> -- cmd`
  (systemd user unit in `bdex.slice`: per-job MemoryMax, OOMScoreAdjust=1000, survives session restarts) or a job file
  run by `scripts/guard/queue.py` (≤ N parallel, starts only while MemAvailable > 8 GB).
- `bdex.slice` (~/.config/systemd/user/bdex.slice): MemoryHigh 14G, MemoryMax 18G for all jobs together.
- CUDA extension builds (gsplat, torch extensions) only through the guard, alone, with MAX_JOBS=2 (set by launch.sh).
- Inspect: `systemctl --user list-units 'bdex-*'`, logs in `results/logs/<name>.log`; stop: `systemctl --user stop 'bdex-*'`.

## Hard rules
- Quaternions wxyz; `T_XY` = pose of Y in X.
- B is only ever moved by contact. No teleports of B, no joints, no progress-conditioned state changes.
- Selection code never reads tool names/families (`Tool.family`, `display_name` are for reports and the semantic baseline only).
- Success comes from measured B state (`envs/tasks.py: eval_*`), never from the chosen tool.


# Research Goal
Dexterous robotic manipulation is often pursued through increasingly articulated hands capable of coordinating multiple active contacts. Yet the physical effects required by many manipulation tasks—support, rotation, stabilization, and constrained motion—need not be generated exclusively by independently actuated fingers. A simple gripper may obtain complementary capabilities by exploiting contact with surrounding surfaces or by grasping objects that temporarily serve as alternative end-effectors. This motivates a central question: can successful dexterous manipulation demonstrations be translated into physically different contact strategies that a simpler robot can execute?

# Research Report and Webpage Standards

When writing a research review, literature survey, experiment analysis, or research roadmap:

## Audience and objective

Write for a robotics PhD student deciding what to implement, what to stop, and what can become a publishable contribution.

Optimize for scientific clarity and decision usefulness, not visual impressiveness.

## Required information architecture

1. **Executive verdict** — Is the research direction promising? What is the biggest novelty threat? What is the main implementation risk?
2. **Research question** — One falsifiable hypothesis, clearly distinguished from the broader vision.
3. **Current evidence** — What has been demonstrated, what failed, and what remains uncertain.
4. **Related work** — A comparison matrix of papers, methods, overlap, limitations, and links.
5. **Alternative methods** — Compare 3–5 credible approaches, including implementation cost and expected value.
6. **Recommended direction** — Rank alternatives and select a primary research strategy.
7. **Decisive experiments** — Specify baselines, controls, metrics, expected outcomes, and go/no-go criteria.
8. **Action plan** — Prioritized tasks, with explicit instructions on what not to build yet.

## Evidence discipline

- Separate established literature, measured project results, and author inference.
- Never treat a planning success as equivalent to robust held-out execution.
- Do not claim statistical significance without evidence.
- Every cited paper must have a verifiable title, year, and source URL.
- Preserve negative results; do not bury them.
- State when a claim is uncertain or a comparison is unfair.

## Writing style

- Start every major section with its conclusion.
- Explain specialized terms on first use.
- Use short paragraphs and descriptive headings.
- Prefer comparison tables for alternatives and baselines.
- Avoid repeated background explanations.
- Avoid generic motivational language.
- Highlight important disagreements and unresolved questions.

## Webpage requirements

Generate the Markdown report first. Treat it as the authoritative source.

Then generate a responsive HTML webpage from that report:

- Use a left-hand table of contents on desktop.
- Provide an executive summary visible without scrolling through the literature.
- Use comparison tables with readable column widths.
- Make paper details expandable while keeping key conclusions visible.
- Display citations as clickable links.
- Use restrained academic styling, readable typography, and accessible contrast.
- Do not use decorative animations, oversized hero sections, or excessive cards.
- Ensure the webpage and Markdown make the same scientific claims.

## Final quality check

Before delivery, answer:

1. Can a reader understand the research decision in two minutes?
2. Can a reviewer identify the novelty relative to the closest papers?
3. Can a student identify the next three experiments?
4. Are all important failures and caveats visible?
5. Does every recommendation have a reason and a measurable success criterion?

Revise the report if any answer is no.
## Autonomous experiment runs (added 2026-10-29, opportunistic_play stage)
- Every finished experiment cell, and at least every 30 minutes, re-aggregate the logs (`python -m opportunistic_play.reporting.build_site`)
  and republish the artifact page; cells that have not finished must show "not run" / "partial", never estimated numbers.
- Model training saves checkpoints (`ensemble.pt` + `train_state.json` every 500 steps) and resumes from them; a timeout or interruption
  must never lose finished results.
- Respect the memory-capped slice: limit parallel jobs (≤ 4 planner evaluations, ≤ 6 play collections) and per-process memory; never hold
  several PhysX scenes or large point clouds in one process; videos are written per episode, never accumulated in RAM.
- Deterministic train / validation / test splits by episode id and start seed (hash split in `models/dataset.py`); evaluation starts and
  goals are a fixed set never used in play. No object, trajectory segment or start state may appear in two splits.
- Never delete, overwrite or retrain validated results of an earlier stage; superseded runs are moved to a labelled folder
  (e.g. `results/oplay/v1_contactbins/`) and kept as baselines.
- Research milestones are isolated by branch: before starting a new phase, commit all results, docs and methods of the previous phase,
  then `git checkout -b <month>_<day>_<topic>` (e.g. `oct_30_cross_effector_wm`) and continue there. Running jobs of the previous phase
  keep working from their already-imported code; new code must stay backward compatible with their checkpoints and logs until they finish.

## Every stage: goal bar, self-improvement, general pipeline (added 2026-11-01, standing rule)
- Each stage states a measurable goal bar before it starts (for example success on training objects and on unseen objects, with the
  evaluation set). Keep working until the bar is met or the stage deadline passes; then report honestly which bar was missed and by how much.
- Self-improve: after each evaluation, read the failures, form a cause, change the method, re-measure on dev data, keep what wins, record
  what lost. Repeat without waiting to be asked.
- General pipeline only: every change must work in principle for other objects, tasks, tools and environment fixtures. No object, tool, task
  or fixture names or special cases in selection or planning code. A fix earns its place by a physical or statistical reason that holds beyond
  the current benchmark, not by raising one cell.
- Unseen-object bars count only on objects that never influenced the method. Once an unseen set has been evaluated, a changed method needs a
  new unseen set for a new claim; the old set's number stays on record as it was.
