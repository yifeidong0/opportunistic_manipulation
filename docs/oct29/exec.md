<!--raw-->
<div class="exec">
<!--/raw-->

**Executive verdict (two-minute read).**
- **Is the direction promising? Yes, as a boundary study, not as a transfer method.**
  - On box-like reorientation (tip 90°, flip 180°, turn), a parallel gripper alone fails (0/12). The same gripper reaches 12/12 once a hand's contact role moves to a passive stop or a tool.
  - The 0/12 → 12/12 contrast repeats over 3 seeds (gripper alone 0/36; push + stop 36/36 on tip and turn; staged stops 35/36 on flip).
  - A size × friction sweep (3 seeds per cell) shows a sharp grasp boundary at the jaw opening (36/36 → 0/36). The spatula covers every cell at ≥ 2/3; a stop tuned to one box size transfers poorly to other sizes. Two seed-0 contrasts did not repeat.
  - Two tasks stay out of reach at every resource level tried: the ball (an accessibility failure of the arm's approach) and the plate (no stable intermediate). The tile fails for every single effector and is reached only with a tool change.
- **Biggest novelty threat.** Shared grasping (Hou, Jia & Mason 2020) already states role substitution in planar form, and HiDex (Cheng et al. 2024) plans environment and robot contacts jointly. A language model proposing tools or designs that simulation checks is also published (VLMgineer 2026). What remains new is the *measured boundary*: which resources reach which task classes, and why the rest fail.
- **Main implementation risk.** Almost every cell is a single run, and seeds move cells by several starts (seed check). The executor's feedback turns pose noise into failures. The ball and plate results measure the executor as much as extrinsic dexterity.

**What this stage found:**
- **H1 – substitution keeps feasibility but costs robustness.** On the box tasks the MANO hand keeps 12/12 under every perturbation (robustness 1.00); the students that substitute its grasp keep 0.73–0.82, losing most at friction ×0.6. On the bar, where the student keeps the grasp, it keeps 0.95.
- **H2 – sequences replace in-air turns.** One tip over a stop replaces the hand's in-air turn (12/12 with a single action); the tile needs a two-tool sequence.
- **H3 – validated transitions predict success.** Runs with a sequence validated action by action average 0.65; LP-feasible ones without average 0.10.
- **H4 – fixtures absorb systematic error, not noise.** A 1 cm pose bias leaves fixture plans at 0.92 vs 0.68. Random pose noise hurts both, and plans run better blind than with noisy feedback.
- **Who designs the student.** At three screened designs per task, a ten-line rule from the teacher's contact roles solves 3 tasks, local LLMs (Qwen3-4B-Thinking, Qwen2.5-7B) 0–2, random draws 1. No proposer beats the hand-made students; tool names help one LLM and hurt the other. Adding nine scanned YCB tools to the library produced no better student: the LLMs rarely chose them, and only one YCB design passed physics validation (0/12 in full).

**Placement robustness (first pass of the next experiment, run at the end of this stage):** a stop works over a 2 cm band of gaps (1–20 mm) if it is low (≤ 12 mm, about 15 % of the box height). Taller stops have no plan.

**Next three experiments:** 5-seed boundary maps; the placement sweep's second pass (seeds, low friction, flip, plate with walls on both sides); a collision-aware approach to separate executor limits from physical boundaries on the ball and plate (Decisive experiments).

<!--raw-->
</div>
<!--/raw-->
