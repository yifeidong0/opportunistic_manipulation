**Conclusion: every number is from simulation, and almost every cell is a single run. The seed check covers only 17 cells; treat any difference of a few starts as noise.**

- **Single runs.** CEM and robust-selection variance alone moved one cell from 12/12 to 7/12 with the same sequence (H2). Seeds 1–2 exist only for the cells in the seed check.
- **Simulation only.** SAPIEN / PhysX CPU, 500 Hz. The MANO teacher is a scripted program optimised in the same simulator, not a recorded human.
- **The teacher comparison (H1) is unequal by construction:**
  - the hand's drives are force-limited, so the students' 80 N rule does not apply to it;
  - the teacher ran on 12 starts, most students on 8 (oct28);
  - neither side re-plans.
- **Ball and plate measure the executor as much as the physics.**
  - The ball is displaced by the arm's free-space approach before the planned contact (traces).
  - The plate plans tip it twice over its long edge, and no student, design or thickness up to 50 mm makes that reliable.
  - Neither is a clean statement about extrinsic dexterity yet (experiment 3).
- **Design comparison:**
  - Equal budget is 3 designs per proposer and task, with only the best-screened design planned in full. A proposer with one bad full run on a task counts as a failure there.
  - The two LLMs are small local models (Qwen3-4B-Thinking-2507 with its thinking cut at 2000 tokens; Qwen2.5-7B-Instruct), 4-bit, one sample per task and variant.
  - Qwen3-8B did not fit the 8 GB GPU next to the simulator.
  - Numbers outside the allowed ranges were clipped and malformed JSON recovered item by item; both are counted in the validity table.
- **Planner change mid-project.** v3 (slide into a fixture edge) was introduced after the first design screens. All design screens and the re-planned hand students use v3. Hand students without fixtures and the ball keep their oct28 runs, which v3 cannot change.
- **H4 noise models** are white per-step noise and a constant bias; real perception noise is correlated.
- **Box boundary.** The μ 1.0 column was cut to fit the 12 h budget. Object mass is fixed across sizes, so geometry and friction are the only variables (a real 16 cm box would be heavier).
