**Conclusion: on the box family the boundary is set mainly by geometry. Grasping has a sharp size boundary (the jaw opening); the spatula covers every cell at ≥ 2/3 over three seeds; a fixed stop works only near the box size it was made for. Friction mattered less than seed 0 suggested.** The ball and plate families show the other side of the boundary:
- the ball fails at every step height, because the arm knocks it during its approach (accessibility);
- the plate fails at every thickness, because the strategy needs an intermediate rest that is barely stable.

**Box tip, size × friction (pooled over 3 seeds, n = 36 per cell; per-seed counts on hover).** The benchmark box is ×1.00 at pair friction 0.50.
- **The gripper alone (grasp + push)** has the sharpest boundary: it works exactly when a box side fits the 8.9 cm jaw. ×0.6 and ×0.8 give 32–36/36 at both frictions (it grasps and turns the box); ×1.0 and ×1.25 give **0/36**. This is the one place where the simple gripper does what the hand does, with the same contact roles: a grasp.
- **The spatula is the most general resource:** 24–35/36 in every one of the eight cells, the only student that never drops below two thirds.
- **Push + stop (a fixed 12 mm stop)** is reliable only near the size it was made for: 36/36 on the benchmark box, 20/36 there at low friction, 12/36 on the ×1.25 box. On the small boxes it gets 0–14/36, where the 12 mm stop is a large share of the box's 5–7 cm height. Seed 0 alone had suggested 12/12 on the ×1.25 box at low friction; the other two seeds gave 0.
- **Plain pushing** never tips the benchmark or the large box (0–5/36). It tips the two smallest boxes only at low friction (25/36 and 13/36), where they slide and topple rather than pivot.

So no fixed resource is best everywhere. Grasping wins where it applies, and the spatula is second-best almost everywhere. A fixture tuned for one object size transfers poorly to other sizes, while the placement sweep shows it tolerates a 2 cm placement error at its own size.

**Ball up two steps, step height.** At **2 cm** steps (the benchmark is 5 cm), plain push, push + rails and rod + rails reach 0/12, 0/12 and 1/12. A 2 cm step needs only about 3 N of horizontal push at the ball's centre, so height is not the limit. The traces show why: in every ball run, the ball is displaced during the free-space *approach*, before the planned contact (up to 70 cm sideways; 2–4 cm with the rails). The 28 cm ball starts with its back 12 cm from the robot base, so the arm must reach between the base and the ball.

Two further findings:
- A second candidate cause was tested and ruled out: the climb reference rolls the ball by more than 100°, so a push point anchored in the object frame turns with it. Planning and executing the robot contact in a non-rolling frame (`plan.py --sphere-frame`) gave an LP-feasible climb but still **0/12**, all stalls after the same approach displacement.
- The ball is therefore an **accessibility** failure of this scene and executor (no collision-aware approach), not a contact-role failure. The MANO teacher itself reaches only 3/12 here.

**Plate flip, thickness.** **No thickness up to 50 mm makes the plate flippable** for any student: the best cell is push + stop at 16 mm with 1/12 (goal reached 3/12, the rest above 80 N). The spatula and the stop have no LP-feasible contact at 8 mm.

The plans are two 90° tips over the plate's long edge. In between, the plate rests on an edge 0.8–5 cm wide while it stands 15 cm tall.

*Author inference:* this intermediate is a resting state in the planner's static check but barely stable in physics, so the second tip starts from a toppling plate. The plate is where H2's precondition (a passively stable intermediate) fails. The teacher instead pivots the plate 180° in one continuous motion over the platform edge, supporting it with the palm (support and drive at once). This is the clearest candidate for a task class that needs simultaneous control. A wall to lean the plate against, which would make the intermediate stable, was proposed only by the language models (gap 15–20 mm) and did not work at that placement. The placement sweep (experiment 2) should test it properly.
