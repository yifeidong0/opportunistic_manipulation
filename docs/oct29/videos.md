Left: the MANO teacher (time-scaled; for a boundary variant, which has no teacher, the scene). Right: the student, re-simulated in CPU PhysX with measured contact forces (blue: robot or tool on the object, green: table and fixtures) and its contact-role timeline. Failure clips are labelled FAILED.

**Strategies per resource level**

@video[results/crt/media/oct29/bar_insert__jaw_table__goal_s0__k0.mp4](bar upright in tube, resource level R0: jaw (push + grasp), open table — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/bar_insert__d_roles_2__goal_s0__k0.mp4](bar upright in tube, resource level R1: design roles_2 (parallel gripper (grasp or push), stop) — held-out 11/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_flip__push_stops__goal_s0__k0.mp4](box flip 180°, resource level R1: closed-jaw pushes, two 12 mm stops (staged) — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_flip__spatula_table__goal_s0__k0.mp4](box flip 180°, resource level R2: mounted spatula, open table — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_flip__spatula_stop__goal_s0__k0.mp4](box flip 180°, resource level R3: mounted spatula, 12 mm stop — held-out 10/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_tip__d_llm_named_q25_1__goal_s0__k0.mp4](box tip 90°, resource level R2: design llm_named_q25_1 (spatula, no fixture) — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_tip__spatula_stop__goal_s0__k0.mp4](box tip 90°, resource level R3: mounted spatula, 12 mm stop — held-out 8/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_turn_air__push_stop__goal_s0__k0.mp4](box turn (in air), resource level R1: closed-jaw pushes, 12 mm stop beyond the far side — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_turn_air__d_roles_0__goal_s0__k0.mp4](box turn (in air), resource level R3: design roles_0 (spatula, stop, stop) — held-out 12/12, shown: a successful held-out start (0))

@video[results/crt/media/oct29/tile_slot__toolbox_spatula_hook_jaw__goal_s0__k0.mp4](tile slot to slot, resource level R4: toolbox: bare jaw + spatula + hook, tool changes, open table — held-out 10/12, shown: a successful held-out start (0))

**New strategies found by the design proposers**

@video[results/crt/media/oct29/box_tip__d_roles_0__goal_s0__k0.mp4](box tip 90°, design roles_0 by the roles proposer (new strategy): parallel gripper (grasp or push) + stop — held-out 12/12, shown: a successful start (0). Proposer's rationale: pivot on table: a stop holds the pivot edge; effector E1 (role score 24.6))

**Boundary sweeps: last success and first failure**

@video[results/crt/media/oct29/box_tip__s080_m05__jaw_table__goal_s0__k0.mp4](box_tip, box x0.80, object friction 0.5 with jaw (push + grasp), open table — held-out 12/12 (goal reached with any force 12): a box that fits the 8.9 cm jaw is grasped and turned; shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_tip__s100_m05__jaw_table__goal_s0__k0.mp4](box_tip, box x1.00, object friction 0.5 with jaw (push + grasp), open table — held-out 0/12 (goal reached with any force 6): the benchmark box is too wide to grasp: the gripper alone fails; shown: a FAILED held-out start (0))

@video[results/crt/media/oct29/box_tip__s100_m01__push_stop__goal_s0__k0.mp4](box_tip, box x1.00, object friction 0.1 with closed-jaw pushes, 12 mm stop beyond the far side — held-out 9/12 (goal reached with any force 12): low friction (pair 0.30): tipping over the stop (pooled over 3 seeds 20/36); shown: a successful held-out start (0))

@video[results/crt/media/oct29/box_tip__s100_m01__spatula_table__goal_s0__k0.mp4](box_tip, box x1.00, object friction 0.1 with mounted spatula, open table — held-out 0/12 (goal reached with any force 0): low friction (pair 0.30), seed 0: the spatula fails in every start, yet seeds 1-2 reach 12/12 each, so this is a run-level failure, not a friction boundary; shown: a FAILED held-out start (0))

@video[results/crt/media/oct29/ball_stairs__h20__push_table__goal_s0__k0.mp4](ball_stairs, 2.0 cm steps with closed-jaw pushes, open table — held-out 0/12 (goal reached with any force 0): even 2 cm steps: the push jams the rolling ball; shown: a FAILED held-out start (0))

@video[results/crt/media/oct29/ball_stairs__h20__rod_rails__goal_s0__k9.mp4](ball_stairs, 2.0 cm steps with mounted rod, side rails — held-out 1/12 (goal reached with any force 3): 2 cm steps: rod + rails, the one ball success in the sweep; shown: a successful held-out start (9))

**H4: the same plan without object feedback**

@video[results/crt/media/oct29/box_tip__push_stop__goal_s0__k0__bias_1cm.mp4](box tip 90° — closed-jaw pushes, 12 mm stop beyond the far side, the same plan with the seen object position 1 cm off (12/12 vs nominal 12/12); shown: held-out start 0, success)

@video[results/crt/media/oct29/bar_insert__jaw_table__goal_s0__k0__bias_1cm.mp4](bar upright in tube — jaw (push + grasp), open table, the same plan with the seen object position 1 cm off (0/12 vs nominal 12/12); shown: held-out start 0, FAILED)

@video[results/crt/media/oct29/box_tip__spatula_table__goal_s0__k0__obs_5mm.mp4](box tip 90° — mounted spatula, open table, the same plan with pose noise 5 mm / 3° per control step (1/12 vs nominal 12/12); shown: held-out start 0, FAILED)

