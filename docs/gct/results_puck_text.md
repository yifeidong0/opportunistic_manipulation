Conclusion (one seed): the teacher's trajectory transfers, and for the jaw it is enough. The jaw grasps the puck and twists the wrist through the whole +380° turn. That passes the strict test on 12/12 held-out starts with V, V + M and V + M + W alike, and on 14/14 when the V plan is re-run in fresh simulators (largest rotation error 13–15°). Given only the goal, the planner leaves the puck where it is (0/12): because the turn closes on itself, the goal is just 21° from the start. No non-prehensile student follows the turn. The best pushes spin the puck +319° on the nominal start but fall about 100° behind the teacher.

- **Teacher.** A phone video, viewed from above, of four fingers turning a puck once counter-clockwise about its axis in 23.6 s. Three, sometimes four, fingers touch the rim (the user's description).
  - Puck (user's numbers): 75 mm diameter, 45 mm thick, 200 g, relatively low friction. The simulated puck uses μ = 0.3; this value is our assumption.
- **Tracking.** The rim ellipse is fitted on every frame, and the turn angle is read from the hole near the rim and unwrapped. The angle was checked by eye at seven instants.
  - The apparent tilt (median 10°, at most 20°) is mostly camera perspective. The reference therefore keeps only the turn about the axis and the ≈ 4 cm drift in the plane.
  - The palm maps to the table, as for the ball.
- **Contacts are not annotated per frame.** From the top view, a fingertip at the rim may or may not touch it. The M signature therefore assumes the hand is always in contact. W is the Newton–Euler estimate of the tracked motion, as for the ball.
- **Why this teacher is the cleanest test of V.** The final pose says almost nothing about the path, so a goal-only planner has no reason to turn the puck.
- **What is transferred is the object's motion, not the hand's strategy.** A parallel jaw cannot gait, so it replaces finger gaiting with one grasp and a 384° wrist rotation.
  - The xArm7's last joint allows ±360°, so in simulation the turn fits; whether it fits on the real robot depends on the starting joint angle.
  - The jaw student with a wall (4/12) also only grasps; it touches the wall on 6 frames, so it is not a wall strategy and is not shown.
- **Non-prehensile pushes start the spin but lose the phase.** The closed-jaw pushes (V) turn the puck +319° on the nominal start, yet the mean largest rotation error is 105°. Tools and fixtures turn it at most +68°.
  - *Inference, not tested:* a continuous tangential rub on the rim may keep pace where segment-wise pushes do not.
- **Caveats:** one planning seed; μ is assumed; the teacher's finger count does not enter the plan.
