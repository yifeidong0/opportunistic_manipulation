# Phase 2.8 final report: reorienting unseen objects with a held tool

Written for a robotics researcher who has not followed the internal phases. All numbers are measured in simulation (ManiSkill 3, CPU PhysX, xArm7 with a parallel gripper). Page: https://claude.ai/artifact/QTjhE68M2VAEtU4GG177EQ. Earlier benchmark report: `RESULTS_V2.md`.

## Verdict

**The 80 % bar is not met.** The method reaches 501/720 (69.6 %, 95 % interval 66.1-72.8) on 15 held-out objects and 757/1008 (75.1 %, 72.3-77.7) on 21 training objects. The previous pipeline reaches 133/720 (18.5 %) and 324/1008 (32.1 %) on the same trials. Transfer to unseen objects is good; the shortfall is tipping objects, where prediction and proposals both fall short.

## Question

Can a planner that predicts futures with a learned world model, trained from goal-free play on non-rolling objects with 8 held tools, reorient objects it has never seen at 80 % or better, with no rule naming an object, tool, goal class or fixture? Result: not yet.

## Benchmark

`SPLIT_V3.json`: 21 training, 15 test, 3 development objects, 8 tools. Each cell is one object and tool with 2 starts and 3 goals: yaw 90, yaw 180, reorient (a tip to another stable pose). Success: within 30 deg for 3 ticks within 300 steps, touching table or step, after robot contact.

The set comes from benchmark v2 after nine objects were removed by hand from photos on 2026-11-02: four training (power drill, bathroom furniture set, Perricone Power Treatments, Fruity Friends), two first-test (Seagate drive, Eat to Live book), three second-set (Object, Rescue Crew, Bunny Racer). The two test removals are post-hoc: per-object results were on the page at the time. The 8 first-set test objects are previously evaluated; the 7 second-set objects had never been run and are the cleanest evidence. Lego Friends Mia, a three-piece mesh, stayed in training by choice.

## Method

| Component | Input | Output | Data |
|---|---|---|---|
| World model | Object, tool and fixture points, states, action | Next rigid state, tick by tick | 840,039 play ticks, 168 object and tool pairs |
| Outcome model | Geometry at contact, primitive parameters | Moved or not, rigid motion, force | 18,774 labelled proposals |
| Proposals | Object state and geometry | 24 candidates, filtered by the arm's inverse kinematics | no learning |
| MPC | Candidates | Best by 75 % world model, 25 % outcome model, then replan | no learning |

Settings were frozen from development data (`FROZEN_V3.json`, same as `FROZEN_V2.json`). Both models were retrained on retained objects only; raw play data is untouched (`results/oplay28c/play/a` holds links).

## Locked test results, all 120 cells

| Method | Success | Interval | Held | Yaw 90 | Yaw 180 | Reorient | Lost | Invalid |
|---|---|---|---|---|---|---|---|---|
| Baseline: simulator dynamics + MPC (privileged) | 602/720 (83.6 %) | 80.7-86.1 | 578 | 229/240 | 213/240 | 160/240 | 4 | 22 |
| **Ours: world model + outcome model + MPC** | **501/720 (69.6 %)** | 66.1-72.8 | 483 | 213/240 | 175/240 | 113/240 | 9 | 22 |
| Ablation: world model only | 476/720 (66.1 %) | 62.6-69.5 | 454 | 206/240 | 160/240 | 110/240 | 14 | 22 |
| Ablation: outcome model only | 454/720 (63.1 %) | 59.5-66.5 | 430 | 197/240 | 146/240 | 111/240 | 12 | 19 |
| Baseline: random proposal choice | 237/720 (32.9 %) | 29.6-36.4 | 228 | 114/240 | 39/240 | 84/240 | 6 | 20 |
| Baseline: Phase 2.7 hybrid with effect library | 133/720 (18.5 %) | 15.8-21.5 | 123 | 62/240 | 15/240 | 56/240 | 15 | 31 |

Paired trials with both starts valid, two-sided sign test on discordant trials:

| Ours against | Trials | Ours | Other | Only ours | Only other | p |
|---|---|---|---|---|---|---|
| World model only | 712 | 496 | 470 | 56 | 30 | 0.007 |
| Outcome model only | 691 | 480 | 434 | 90 | 44 | < 0.001 |
| Random | 684 | 476 | 226 | 269 | 19 | < 0.001 |
| Simulator | 689 | 480 | 575 | 19 | 114 | < 0.001 |
| Phase 2.7 | 671 | 473 | 121 | 360 | 8 | < 0.001 |

Trials within a cell are not independent, so read these p-values as indicative.

By test history: never run before, 229/336 (68 %, 63.0-72.9); evaluated earlier, 272/384 (71 %, 66.1-75.2). Phase 2.7: 56/336 and 77/384. Training objects: ours 757/1008 with yaw 90 286/336, yaw 180 265/336, reorient 206/336; Phase 2.7 324/1008. Per-object and per-tool tables: `FINAL_TABLES.json`.

Result on the earlier list, kept for the record: 327/480 (68.1 %) on 10 test objects, 858/1200 (71.5 %) on 25 training objects (`FINAL_TABLES_V2.json`). The object sets differ, so the change is not a method gain.

## Development suite on training objects

Ablations and two baselines ran fully on test objects only. On training objects they ran on this suite of reserve starts: simulator 109/124, ours 97/125, world model 90/126, outcome model 87/126, random 47/126. Development objects, in the same order: 28, 20, 20, 19, 14 of 36. Simulator and random are earlier runs restricted to retained objects, since they do not use the learned models. Ours against simulator on shared trials: 26 failures only the simulator solves, 17 neither solves.

## World model quality

Free-running error 15 ticks ahead on moving windows.

| Model and objects | Rotation deg | No motion | Position cm | No motion |
|---|---|---|---|---|
| Retrained, training windows | 19.8 | 29.3 | 1.59 | 3.94 |
| Retrained, 3 development objects | 27.1 | 34.4 | 1.49 | 2.85 |
| Before removal, 3 development objects | 27.1 | 34.4 | 1.50 | 2.85 |

Decision regret on 400 labelled states of retained objects: retrained 15.8 deg, before removal 15.2 deg, random 28.0 deg. Removing four objects neither helped nor materially hurt prediction.

## Generality probes

Same models and settings, 6 objects, 2 tools. Standard step 43/68, 8 mm 44/68, 30 mm 43/68, moved 46/67, rotated 47/68, no fixture 48/71, two fixtures 38/66, object behind step 40/70, position goal 15/24, tool outside the eight 21/36. Each scene has few trials, so small differences are noise.

## Failures

- **Reorient:** 127 of 240 test failures, against 80 for simulator ranking. In earlier development runs 26 of 28 failures never started the tip. About 10 % of tilt states had a one-primitive solution against 47 % for yaw (earlier labelled data).
- **Yaw 180:** 65 of 240 fail, against 27 for simulator ranking. In earlier training-object runs 47 of 61 ended knocked over.
- **Hard objects:** Crayola box 25/48, Bunny rattle 26/48, Epson box 26/48.

Tried without closed-loop gain on the earlier list: contact-local inputs, contact-mode heads, 30-tick training, soft motion gate, practice and on-policy data, longer training, stretched objects, finer geometry (83 vs 81 of 143 reorient, 76 vs 74 of 105 yaw 180), risk modes, slow contact, scoring after settling, follow-through, ensemble sampling, learned combiner, more rising pushes.

## Limits

Simulation only. Collision is the convex hull. Mass is 300 kg/m3 of hull volume. Friction 0.6 is an estimate. Rolling bodies are excluded, not modelled. Video forces are normal forces at the last physics substep of a tick, without friction; peaks near 400 N are stiff-contact spikes, not hardware-safe values. No new related-work comparison was made for this report; the novelty claim is unverified against recent literature.

## Reproduction and provenance

Locked runs: worktree `../om_locked_v2`, source commit f3ed1ac plus a logging-only `contact_log` in `eval28.py`. Records: `results/oplay28c/final`. Thirty-nine first-pass cells of ours without force logs are archived in `final/ours_firstpass`, not counted; the two compared matched outcome for outcome. Phase 2.7 cells of the 8 earlier test objects are reused from the earlier run on the same trials. Probes, except no fixture, ran from main at about 0bd037e because the frozen source lacked multi-fixture scoring; the first attempt crashed and was rerun. Page videos: `results/oplay28c/mosaic`, `qualitative_manifest.json`, check `scripts/v2/check_mosaic.py` passed on the clean version. Resume at any time: `bash scripts/v2/resume_v3.sh`.

## Next experiments

1. **Reorient as a sequence.** Learn which states can still reach the goal, from hindsight relabelling of play. Go if reorient exceeds 60 % on 200 paired trials.
2. **Tilt-rich data.** Go if recall of large tilts doubles without losing precision.
3. **Sensitivity and hardware.** Test mass and friction, then move yaw behaviour to a real robot.

## Delivery checklist

1. Two-minute read: Verdict, page top. 2. Novelty: limits stated, related work not refreshed. 3. Records: `FINAL_TABLES.json`, denominators above. 4. Failures: above. 5. Tests: `tests/test_v2.py`, kill test of resume; determinism checked on two cells. 6. Videos: same locked episodes, one force-video frame inspected, not the whole video. 7. Next: above. 8. Handoff: `HANDOFF.md`.
