Conclusion: four of the six issues raised on v3 are fixed; the bowl now has a non-prehensile strategy that tilts it against a wall on 11 of 13 starts re-tested in fresh simulators; the cylinder still has none — every pushing, fixture and tool student (including YCB pan, plate and spatula) fails to lift it.

| issue raised on v3 | what changed | status |
|---|---|---|
| Ball video: fingertip dots mostly wrong (MediaPipe), then (v4) the thumb never marked and fingers behind the ball marked | Automatic contact detection is dropped for this video. Contacts are annotated by eye per finger on every 8th frame (45 keyframes, 2× radius crops), stored in `configs/gct/ball_contacts_annotated.json` (editable); between keyframes the nearer keyframe's status is used. A finger at the rim that may be behind the ball is marked *uncertain* (hollow) and not counted as a contact. The rim heuristic of v4 had merged the thumb with the base of the thumb into one long rim run (classed as palm) and marked fingers lying behind the ball. Teacher clip, ball results, grid and reel are re-rendered. | fixed (annotation, not measurement) |
| Walls do not provide the contact; tools never touch the object | Demo grids, the reel and the video list show a plan only if it passes the strict test on at least 3 of 12 held-out starts (1–2/12 is within simulator noise) **and**, for a wall / corner / stop student, the fixture carries measured force in the rollout. Captions claim fixture use only from measured force; fixture forces are drawn only when present. Plans that skip the motion are no longer shown (mean-error-only passes are excluded). | fixed (curation); see the bowl row for a real wall strategy |
| Bowl hidden by the robot | Three render cameras; per frame the one that sees most of the object becomes the main view, the others are insets. | fixed |
| Bowl: expected a non-prehensile push that tilts the bowl with its other end against the wall | 5 planner variants, 21 finished runs (below). Found: closed-jaw pushes — drag the bowl to the wall, then press the near rim so the far rim rests on the wall while it tips — **10/12 strict** on held-out starts, **11/13** re-tested in fresh simulators, wall force on 16–73 % of frames. | **fixed** (one student; tools and corners still fail) |
| Cylinder: prefer non-prehensile lifting with a wall corner or tools | 24 non-prehensile runs: walls, corner, stop, mounted spatula / hook / rod, and YCB pan, plate and spatula with a new slide-under (scoop) approach. **0/12 in every run**; the best lift is 1.5 cm (teacher 18 cm). | **not fixed** — negative result |
| Demo quality in general | A new demo clip is re-simulated and must pass the strict test in the render simulator itself (see reproducibility below); otherwise it is not shown. | new rule (new clips) |

#### Bowl: what made the wall strategy work

The previous planner never tried the right contact. A physics probe (one nominal rollout per surface patch, a single push held for the whole motion) found it: pressing the bowl's rim lip on the wall side tips the bowl to 47–56° at the teacher's peak (teacher 53°), the rim resting on the wall. The contact screen had rejected that patch at most keyframes, because at the peak the gripper overlaps the wall in its geometry check. Three further changes were needed before a plan survived the held-out test:

| variant | change | bowl result (12 held-out starts) |
|---|---|---|
| v6 | largest error in the cost, larger search (8 students) | 0/12 strict in all 8; the bowl is dragged, never tilted (largest error 26–85°) |
| v7 | + physics probe: the 3 best probed contacts join the search | spatula with wall 2/12 strict — **0/13 when re-simulated in fresh simulators**; push with wall: a probed contact that never tilts (12/12 mean-error, 0 strict) |
| v8 | + cost hinge at the strict limits (a plan that skips the tilt is expensive) | push with wall tilts the bowl but all 12 starts end in an unsafe force (the bowl clamped between jaw and wall, 150 N); push in a corner tilts (19–27° largest error) but never drags the bowl (final 5–6 cm off) |
| v10 | + probe hybrids: the drag of the best screened sequence, then a probed contact for the tilt | **push with wall 10/12 strict, 12/12 mean-error; fresh-simulator re-test 11/13 strict**; corner 0/12 (the hybrid was not chosen) |

A force-limited push (fade the press depth, look-ahead and reference clock between 20 and 40 N) did not remove the clamping force in v8: the force chatters between 25 and 160 N from one control step to the next. It is not used.

@video[results/gct/media/bowl_tilt__push_wall__VM_s0_v10.mp4](Bowl drag and rim tilt, closed-jaw pushes with a wall (v10). Two contacts: the jaw drags the bowl to the wall, then presses the near rim lip; the far rim rests on the wall (green arrow = measured wall force) while the bowl tips toward the teacher's 53°. Held-out start re-simulated in the render simulator and strict there; 10/12 strict in the held-out test, 11/13 in fresh simulators.)

#### Cylinder: non-prehensile attempts, all negative

| students | setting | result |
|---|---|---|
| pushes with wall, corner, stop; mounted hook, rod, spatula (v2–v5, 18 runs) | walls fitted to the swept path; reference pressed onto walls, lowered onto the table, or pivoting in place | 0/12 in all; fragmented contact sequences, then the tipped cylinder rolls away |
| YCB pan (027 skillet, lid-free proxy), plate (029), spatula (033), each with a wall and in a corner (v9, 6 runs) | tall walls at the start footprint; slide-under approach: the tool comes in edge-first along the table, pitched 12°, toward the wall | 0/12 in all six; largest lift 0–1.5 cm (teacher 18 cm). The blade meets the upright cylinder's side above the table and pushes or tips it instead of wedging under its flat base |

![YCB scans used as tools (rigid mount on the gripper, convex collision parts, 13–14 working faces from the mesh). The pan is a lid-free proxy of the 027 skillet (the scan was captured with its lid on); large tools start 22 cm higher so they clear the scene.](results/gct/fig/ycb_tools.png)

Why it fails, as far as the data show: the teacher lifts the cylinder 18 cm and swings it to 77°; without a grasp the cylinder must be carried on a support. Scooping an upright, flat-bottomed cylinder needs a gap under its base first (tip it against the wall, then slide under), i.e. a two-contact sequence with a specific order that neither the screen nor the single-contact probe proposes. Next attempt (queued): probe hybrids with the in-place reference; not expected to lift either.

#### Reproducibility of borderline plans

The held-out test runs in a worker pool that reuses one simulator instance for many episodes. Contact-rich rollouts near the success threshold are not bit-reproducible across instances: the v7 spatula plan passed 2/12 strict in the pool and 0/13 in fresh simulators, while the v10 push plan passed 10/12 in the pool and 11/13 fresh. Strict counts of 1–2/12 are within this noise. New demo clips are re-simulated and shown only if strict in the render simulator (the bowl clip above); older clips show the nominal start, and their success numbers are the pool's held-out test.
