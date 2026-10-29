**Conclusion: the boundary is set by geometry and friction, and each resource covers a different region. No single student solves every box, while the union of gripper, stop and spatula solves all eight size × friction cells.** The ball family shows that its boundary is not the step height at all: the failure is accessibility (the arm knocks the ball during its approach).

**Box tip, size × friction.** One goal-only run per cell; the benchmark box is ×1.00 at pair friction 0.50.
- **The gripper alone (grasp + push)** works exactly when a box side fits the 8.9 cm jaw: ×0.6 and ×0.8 are 12/12 at both frictions (it grasps and turns the box). ×1.0 and ×1.25 are 0/12. This is the one place where the simple gripper does what the hand does, with the same contact roles: a grasp.
- **Push + stop** covers the large boxes, including low friction: ×1.0 is 9/12 at pair 0.30 and 12/12 at 0.50; ×1.25 is 12/12 and 6/12. The stop holds the pivot edge that friction alone cannot hold. It fails on the small boxes (×0.6: 0/12 and 8/12; ×0.8: 0/12 and 1/12), where the 12 mm stop is a large share of the box's 5–7 cm height.
- **Spatula** covers most cells (6–12/12) but drops to **0/12** on the benchmark box at low friction, the cell where the stop still reaches 9/12.
- **Plain pushing** never tips the benchmark box (0/12). It manages the two smallest boxes only at low friction (8/12, 5/12), where they slide and topple rather than pivot. This is a single-run observation, not explained.

**Ball up two steps, step height.** At **2 cm** steps (the benchmark is 5 cm), plain push, push + rails and rod + rails reach 0/12, 0/12 and 1/12. A 2 cm step needs only about 3 N of horizontal push at the ball's centre, so height is not the limit. The traces show why: in every ball run, the ball is displaced during the free-space *approach*, before the planned contact (up to 70 cm sideways; 2–4 cm with the rails). The 28 cm ball starts with its back 12 cm from the robot base, so the arm must reach between the base and the ball.

Two further findings:
- A second candidate cause was tested and ruled out: the climb reference rolls the ball by more than 100°, so a push point anchored in the object frame turns with it. Planning and executing the robot contact in a non-rolling frame (`plan.py --sphere-frame`) gave an LP-feasible climb but still **0/12**, all stalls after the same approach displacement.
- The ball is therefore an **accessibility** failure of this scene and executor (no collision-aware approach), not a contact-role failure. The MANO teacher itself reaches only 3/12 here.
