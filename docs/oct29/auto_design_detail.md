| task | design | proposer | effector | fixtures | screen score | held-out | rationale (proposer's) |
|---|---|---|---|---|---|---|---|
| box tip 90° | llm_named_q25_1 | llm_named_q25 | E3 (spatula) | none | 2.90 | 12/12 | The spatula can slide under the box to provide guidance and pivot it. |
| box tip 90° | random_2 | random | E3 (spatula) | none | 2.90 | 12/12 | uniform random draw |
| box tip 90° | roles_0 | roles | E1 (parallel gripper (grasp or push)) | stop h 13 mm, gap 2 mm, side far | 2.95 | 12/12 | pivot on table: a stop holds the pivot edge; effector E1 (role score 24.6) |
| box tip 90° | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 7/12 | E2 pushes the box's far edge to rotate around the stop fixture pivot (contact role: pivot) as in human demo |
| box tip 90° | llm_geom_q25_0 | llm_geom_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | The end-effector pushes the box, the stop fixture provides a pivot point for tipping the box. |
| box tip 90° | llm_geom_q25y_0 | llm_geom_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 drives the pivot while the stop acts as the support. |
| box tip 90° | llm_named_q25y_0 | llm_named_q25y | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | E2 pushes the box 90 degrees using the table as a pivot, while the stop prevents lateral movement. |
| box tip 90° | llm_named_q3_0 | llm_named_q3 | E2 (parallel gripper, push only) | none | 0.40 | 0/12 | Use E2's push face to pivot the box around its natural contact point on the table (no fixtures needed as human demo shows table acts as pivot support) |
| box tip 90° | randomy_0 | randomy | Y8 (skillet (YCB 027)) | stop h 8 mm, gap 70 mm, side right | 2.90 | 0/12 | uniform random draw |
| box flip 180° | llm_geom_q25y_1 | llm_geom_q25y | E3 (spatula) | wall h 40 mm, gap 20 mm, side near | 2.90 | 6/12 |  |
| box flip 180° | llm_named_q3_0 | llm_named_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far; stop h 12 mm, gap 2 mm, side near | 2.90 | 4/12 | E2 provides push force to drive rotation while fixtures act as pivot points for stable inversion |
| box flip 180° | random_1 | random | E5 (rod) | none | 2.90 | 2/12 | uniform random draw |
| box flip 180° | llm_geom_q25_1 | llm_geom_q25 | E3 (spatula) | wall h 40 mm, gap 60 mm, side far | 2.90 | 1/12 | The E3 end-effector slides under the box, lifting it while the wall provides lateral guidance and support for pivoting. |
| box flip 180° | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far; stop h 12 mm, gap 2 mm, side near | 2.90 | 0/12 | E2 provides pushing force while fixtures act as pivot points to minimize sliding and ensure controlled rotation |
| box flip 180° | llm_named_q25_2 | llm_named_q25 | E4 (hook) | stop h 12 mm, gap 2 mm, side far | 0.52 | 0/12 |  |
| box flip 180° | roles_0 | roles | E1 (parallel gripper (grasp or push)) | stop h 13 mm, gap 2 mm, side far; stop h 13 mm, gap 2 mm, side far | 0.40 | 0/12 | pivot on table: a stop holds the pivot edge; pivot on table: a stop holds the pivot edge; effector E1 (role score 24.4) |
| box turn (in air) | roles_0 | roles | E3 (spatula) | stop h 8 mm, gap 2 mm, side far; stop h 8 mm, gap 2 mm, side near | 2.95 | 12/12 | turn in the air: tip it over a stop instead; turn in the air: tip it over a stop instead (other side); effector E3 (role score 5.9) |
| box turn (in air) | llm_named_q25_0 | llm_named_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 11/12 | The parallel gripper pushes the box while the stop fixture provides a pivot point. |
| box turn (in air) | llm_geom_q3_0 | llm_geom_q3 | E3 (spatula) | stop h 12 mm, gap 2 mm, side far | 2.95 | 10/12 | E3 acts as a pivot point for rotation while the fixture provides a stable pivot axis against the table during lift |
| box turn (in air) | llm_geom_q25_0 | llm_geom_q25 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 2.95 | 4/12 | The end-effector pushes the box, while the stop fixture allows pivoting. |
| box turn (in air) | llm_named_q3_1 | llm_named_q3 | E2 (parallel gripper, push only) | rail_pair h 25 mm, gap 2 mm, side far | 0.40 | 0/12 | rail_pair guides rotation while minimizing contact with table during air rotation phase |
| box turn (in air) | random_0 | random | E1 (parallel gripper (grasp or push)) | stop h 33 mm, gap 66 mm, side near; rail_pair h 93 mm, gap 2 mm, side near | 0.40 | 0/12 | uniform random draw |
| ball up stairs | llm_geom_q25_1 | llm_geom_q25 | E5 (rod) | rail_pair h 60 mm, gap 30 mm, side far | 0.40 | 0/12 | The end-effector pushes the ball along the rails to lift it, with the rail_pair providing guidance. |
| ball up stairs | llm_named_q25_2 | llm_named_q25 | E3 (spatula) | rail_pair h 20 mm, gap 30 mm, side far | 0.40 | 0/12 | The spatula slides under the ball and uses the rails to guide the lifting motion. |
| ball up stairs | random_1 | random | E4 (hook) | wall h 88 mm, gap 7 mm, side right; stop h 19 mm, gap 58 mm, side left | 0.40 | 0/12 | uniform random draw |
| tile slot to slot | llm_geom_q25_0 | llm_geom_q25 | E4 (hook) | wall h 40 mm, gap 2 mm, side near; stop h 12 mm, gap 2 mm, side far | 0.55 | 0/12 | E4 pulls the tile from the slot, wall guides it, and stop prevents it from overshooting |
| tile slot to slot | llm_geom_q3_0 | llm_geom_q3 | E2 (parallel gripper, push only) | stop h 12 mm, gap 2 mm, side far | 0.05 | 0/12 | one sentence: which contact role each element takes over |
| tile slot to slot | llm_named_q25_1 | llm_named_q25 | E3 (spatula) | wall h 40 mm, gap 60 mm, side far | 0.55 | 0/12 | The spatula slides under the tile and uses the wall to guide it into the new slot. |
| tile slot to slot | llm_named_q3_2 | llm_named_q3 | E4 (hook) | wall h 80 mm, gap 20 mm, side far | 0.55 | 0/12 | E4 pulls tile from slot; wall acts as pivot point for 14° rotation |
| tile slot to slot | random_0 | random | E5 (rod) | stop h 10 mm, gap 19 mm, side left | 0.55 | 0/12 | uniform random draw |
| tile slot to slot | roles_2 | roles | E3 (spatula) | stop h 8 mm, gap 2 mm, side left | 0.55 | 0/12 | turn in the air: tip it over a stop instead; effector E3 (role score 16.2) |
| bar upright in tube | roles_2 | roles | E1 (parallel gripper (grasp or push)) | stop h 6 mm, gap 2 mm, side near | 2.95 | 11/12 | pivot on table: a stop holds the pivot edge; effector E1 (role score 0.4) |
| plate flip | llm_geom_q3_1 | llm_geom_q3 | E3 (spatula) | rail_pair h 25 mm, gap 3 mm, side far | 0.40 | 0/12 | E3 slides under the plate to guide rotation; rail_pair provides lateral guidance to stabilize the pivot motion |
| plate flip | llm_named_q3_1 | llm_named_q3 | E3 (spatula) | wall h 50 mm, gap 15 mm, side far | 0.40 | 0/12 | E3 slides under the plate to guide rotation; the wall fixture provides a pivot axis for controlled flipping |
| plate flip | random_2 | random | E4 (hook) | rail_pair h 103 mm, gap 52 mm, side right; stop h 33 mm, gap 90 mm, side right | 0.52 | 0/12 | uniform random draw |
| plate flip | roles_0 | roles | E4 (hook) | stop h 6 mm, gap 2 mm, side near | 0.40 | 0/12 | pivot on fixture:platform: a stop holds the pivot edge; effector E4 (role score 134.8) |
