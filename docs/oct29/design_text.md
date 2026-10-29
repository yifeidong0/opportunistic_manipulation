**Conclusion: at an equal budget of three screened designs per task, no automatic proposer beats the hand-made students, and the language models do not beat a ten-line rule.**

Tasks solved (≥ 6/12, out of 7):
- rule proposer: **3**;
- local LLMs: 0–2 depending on model and variant;
- random draws: 1;
- the curated hand-made students: 4.

Every proposer fails the same three tasks (ball, tile, plate). The proposers differ only on the box tasks and the bar.

**What the rule proposer gets right and wrong.**
- **Right:** it reads "pivot on the table" from the teacher's physics description and places a stop at that edge (box tip 12/12). It reads "turned in the air" and places stops for sequential tip-overs, giving a strategy no hand-made student had: spatula with stops on both sides, box turn **12/12**, 33/36 over three seeds, vs the hand-made spatula + stop at 6/12 (20/36). It picks the grasping gripper for the bar (11/12), the only design from any proposer that keeps the grasp.
- **Wrong:** for the 180° flip it puts both stops at the same edge (two pivots in the same direction). The hand-made design stages the second stop where the box lands after the first tip, so the rule gets 0/12 vs the hand-made 12/12.

**Language models (local, free: Qwen3-4B-Thinking-2507 and Qwen2.5-7B-Instruct, 4-bit).**
- **Parsing.** Every reply parsed, one only after item-level recovery of malformed JSON.
- **Validity, Qwen2.5.** 76 of 83 designs were valid. The invalid ones put walls inside the robot base zone or wrote a list where a number belongs.
- **Validity, Qwen3-4B.** All 69 designs were valid, but 45 needed numbers repaired: anchors of [0, 0] set to the far side, out-of-range values clipped. Its thinking was cut at 2000 tokens in all 14 prompts. Three replies held only one design, and once it copied the example rationale verbatim.
- **What they choose.** Neither model chose the grasping gripper E1 among its screened designs (0 of 78; 3 of all 145 proposed designs, always in later positions), so neither solved the bar. Both like push-only and long tools with stops and rails.
- **Names vs geometry only.** Names do not help consistently:
  - Qwen2.5 with names solves 2 tasks (push + stop 11/12 on the box turn, spatula 12/12 on the box tip), without names 0;
  - Qwen3 without names solves 2 (stop + push 7/12 on the tip, spatula + stop 10/12 on the turn), with names 0.

  At this sample size (one reply per task and variant) the direction of the name effect depends on the model.

**The screen is a reliable filter.** All 18 fully planned designs whose screen found no sequence validated action by action reached 0/12. The 14 with one averaged 0.61 (8 reached ≥ 6/12). Three screened designs plus one full run cost roughly 25 min of CPU per proposer and task.

**Effector choices differ systematically:**
- the rule proposer spreads over gripper (12 of 21) and spatula;
- the LLMs spread over push-only, spatula, rod and hook;
- random draws favour long tools.

None of this changes which tasks are reachable: the boundary is set by the task and the executor, not by who proposes the design.
