Generated from `artifacts/opportunistic-play/data/metrics.json` (commit dc38556).

### Play (goal-free) per condition

| stage / condition | ticks | contact ticks | flips | flat orientation bins visited | resting states | configurations | contact bins | fixture contact events | object rotation / 1k ticks | resets | status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| s1 / jaw_no_step | 10000 | 27 % | 93 | 82 % | 24/24 | — | 496 | 0 | 1768° | episode_end 48, unsafe_force 4 | done |
| s1 / jaw_no_step_teacher | 10001 | 27 % | 96 | 78 % | 24/24 | — | 510 | 0 | 1716° | episode_end 49, unsafe_force 4 | done |
| s2 / apple_no_step | 10001 | 31 % | 56 | 72 % | 24/24 | — | 530 | 0 | 2198° | episode_end 47, unsafe_force 4 | done |
| s2 / box_no_step | 10000 | 34 % | 14 | 58 % | 24/24 | — | 553 | 0 | 2602° | episode_end 44, unsafe_force 13 | done |
| s2 / jaw_no_step | 10000 | 27 % | 93 | 82 % | 24/24 | — | 496 | 0 | 1768° | episode_end 48, unsafe_force 4 | done |
| s3 / apple_no_step | 6000 | 28 % | 31 | 45 % | 21/24 | — | 462 | 0 | 2017° | episode_end 29, unsafe_force 3 | done |
| s3 / apple_step | 6001 | 30 % | 31 | 49 % | 24/24 | — | 631 | 204 | 2112° | episode_end 30, unsafe_force 1 | done |
| s3 / box_no_step | 6001 | 34 % | 6 | 42 % | 20/24 | — | 488 | 0 | 2758° | episode_end 27, unsafe_force 6 | done |
| s3 / box_step | 6001 | 35 % | 7 | 44 % | 23/24 | — | 555 | 201 | 2502° | episode_end 26, unsafe_force 7 | done |
| s3 / jaw_no_step | 6001 | 28 % | 54 | 62 % | 24/24 | — | 453 | 0 | 1827° | episode_end 28, unsafe_force 3 | done |
| s3 / jaw_step | 6001 | 28 % | 54 | 63 % | 24/24 | — | 591 | 182 | 1852° | episode_end 28, unsafe_force 4 | done |
| A0 TCP random walk (jaw) | 10000 | 0 % | 0 | 31 % | 22/24 | — | 23 | 0 | 11° | — | done |
| v1 s1 jaw no step (v1 objective) | 10000 | 11 % | 0 | — | —/24 | — | 466 | 0 | 1118° | — | baseline |
| v1 s1 jaw no step teacher (v1 objective) | 10000 | 12 % | 0 | — | —/24 | — | 466 | 0 | 948° | — | baseline |
| v1 s2 apple no step (v1 objective) | 10001 | 12 % | 0 | — | —/24 | — | 484 | 0 | 1163° | — | baseline |
| v1 s2 box no step (v1 objective) | 10000 | 12 % | 0 | — | —/24 | — | 482 | 0 | 1803° | — | baseline |
| v1 s3 apple no step (v1 objective) | 6000 | 12 % | 0 | — | —/24 | — | 401 | 0 | 1212° | — | baseline |
| v1 s3 apple step (v1 objective) | 6000 | 13 % | 0 | — | —/24 | — | 558 | 148 | 1533° | — | baseline |
| v1 s3 box no step (v1 objective) | 6001 | 13 % | 0 | — | —/24 | — | 419 | 0 | 1781° | — | baseline |
| v1 s3 box step (v1 objective) | 6001 | 14 % | 0 | — | —/24 | — | 495 | 87 | 2049° | — | baseline |
| v1 s3 jaw no step (v1 objective) | 6001 | 11 % | 0 | — | —/24 | — | 398 | 0 | 874° | — | baseline |
| v1 s3 jaw step (v1 objective) | 6001 | 11 % | 0 | — | —/24 | — | 468 | 66 | 1115° | — | baseline |

### World models (held-out open-loop error on real trajectories, mean)

| model | train eps / transitions | rot° @1 | rot° @5 | rot° @10 | rot° @15 | persistence @5 / @15 | pos cm @5 |
|---|---|---|---|---|---|---|---|
| s1 / jaw_no_step | 40 / 7600 | 0.6 | 3.3 | 7.7 | 12.9 | 5.1 / 15.4 | 0.26 |
| s1 / jaw_no_step_teacher | 42 / 8124 | 0.5 | 2.4 | 5.2 | 9.1 | 4.5 / 14.2 | 0.21 |
| s2 / sep_apple_no_step | 38 / 7470 | 0.8 | 3.5 | 8.0 | 12.7 | 4.6 / 13.2 | 0.28 |
| s2 / sep_box_no_step | 45 / 8142 | 0.3 | 1.1 | 1.9 | 2.5 | 0.9 / 1.8 | 0.25 |
| s2 / sep_jaw_no_step | 40 / 7600 | 0.6 | 3.3 | 7.7 | 12.9 | 5.1 / 15.4 | 0.26 |
| s2 / shared | 123 / 23212 | 0.5 | 2.6 | 5.5 | 8.8 | 3.7 / 11.2 | 0.28 |
| s2 / shared_id | 123 / 23212 | 0.5 | 2.5 | 5.3 | 8.7 | 3.7 / 11.2 | 0.27 |
| s2 / shared_nocontact | 123 / 23212 | 0.6 | 2.7 | 5.4 | 8.7 | 3.7 / 11.2 | 0.26 |
| s3 / sep_apple_step | 24 / 4601 | 1.2 | 5.9 | 12.7 | 20.7 | 5.2 / 13.3 | 0.45 |
| s3 / sep_box_step | 27 / 4932 | 0.7 | 3.4 | 6.8 | 9.7 | 2.3 / 5.9 | 0.24 |
| s3 / sep_jaw_step | 27 / 5001 | 0.7 | 4.0 | 9.8 | 17.2 | 5.0 / 16.6 | 0.35 |
| s3 / shared6 | 154 / 28563 | 0.7 | 3.2 | 6.7 | 10.7 | 4.3 / 12.1 | 0.26 |

### Closed-loop evaluation (real simulator, 30 trials per cell unless noted)

| cell | SR@30° k/n [Wilson 95 %] | SR@15° | yaw-90 | yaw-180 | flip-90 | median start → final → best (°) | median time to success | safety stops |
|---|---|---|---|---|---|---|---|---|
| s1 / jaw_no_step_cem | 1/30 = 3 % [1 %, 17 %] | 0/30 | 1/10 | 0/10 | 0/10 | 90 → 106 → 90 | 3.8 s | 6 |
| s1 / jaw_no_step_cem_h30 | 0/30 = 0 % [-0 %, 11 %] | 0/30 | 0/10 | 0/10 | 0/10 | 90 → 91 → 90 | — | 4 |
| s1 / jaw_no_step_cem_teacher | 0/30 = 0 % [-0 %, 11 %] | 0/30 | 0/10 | 0/10 | 0/10 | 90 → 96 → 89 | — | 2 |
| s1 / jaw_no_step_oracle | 13/15 = 87 % [62 %, 96 %] | 12/15 | 5/5 | 4/5 | 4/5 | 90 → 5 → 1 | 3.4 s | 1 |
| s1 / jaw_no_step_persistence | 0/30 = 0 % [-0 %, 11 %] | 0/30 | 0/10 | 0/10 | 0/10 | 90 → 90 → 90 | — | 1 |
| s1 / jaw_no_step_plaympc | 0/15 = 0 % [-0 %, 20 %] | 0/15 | 0/5 | 0/5 | 0/5 | 90 → 97 → 90 | — | 0 |
| s1 / jaw_no_step_random | 0/30 = 0 % [-0 %, 11 %] | 0/30 | 0/10 | 0/10 | 0/10 | 90 → 90 → 90 | — | 0 |
| s1 / jaw_no_step_static | 0/30 = 0 % [-0 %, 11 %] | 0/30 | 0/10 | 0/10 | 0/10 | 90 → 90 → 90 | — | 0 |
| s2 / apple_no_step_plaympc | 2/15 = 13 % [4 %, 38 %] | 1/15 | 0/5 | 1/5 | 1/5 | 90 → 102 → 90 | 7.2 s | 0 |
| s2 / apple_no_step_sep | 1/15 = 7 % [1 %, 30 %] | 0/15 | 1/5 | 0/5 | 0/5 | 90 → 125 → 86 | 14.7 s | 1 |
| s2 / apple_no_step_shared | 2/15 = 13 % [4 %, 38 %] | 2/15 | 2/5 | 0/5 | 0/5 | 90 → 101 → 84 | 4.0 s | 1 |
| s2 / apple_no_step_shared_nocontact | 1/15 = 7 % [1 %, 30 %] | 0/15 | 1/5 | 0/5 | 0/5 | 90 → 117 → 86 | 11.0 s | 3 |
| s2 / box_no_step_sep | 0/15 = 0 % [-0 %, 20 %] | 0/15 | 0/5 | 0/5 | 0/5 | 90 → 101 → 90 | — | 1 |
| s2 / box_no_step_shared | 2/30 = 7 % [2 %, 21 %] | 1/30 | 2/10 | 0/10 | 0/10 | 90 → 95 → 88 | 8.8 s | 4 |
| s3 / apple_no_step_shared6 | 2/15 = 13 % [4 %, 38 %] | 1/15 | 2/5 | 0/5 | 0/5 | 90 → 100 → 85 | 9.3 s | 3 |
| s3 / apple_step_shared6 | 1/15 = 7 % [1 %, 30 %] | 1/15 | 0/5 | 1/5 | 0/5 | 90 → 91 → 63 | 7.8 s | 4 |
| s3 / jaw_no_step_shared6 | 1/15 = 7 % [1 %, 30 %] | 0/15 | 0/5 | 0/5 | 1/5 | 90 → 94 → 74 | 8.0 s | 4 |
| s3 / jaw_step_random | 0/15 = 0 % [-0 %, 20 %] | 0/15 | 0/5 | 0/5 | 0/5 | 90 → 90 → 90 | — | 0 |
| s3 / jaw_step_shared6 | 1/15 = 7 % [1 %, 30 %] | 1/15 | 1/5 | 0/5 | 0/5 | 90 → 95 → 83 | 6.2 s | 0 |

### Transfer jaw → apple (no step)

| arm | apple ticks n | total ticks (jaw 10 000 + n) | apple SR@30° k/n [95 %] | WM rot° @5 (held-out apple) | status |
|---|---|---|---|---|---|
| wm_only | 0 | 10000 | 3/30 = 10 % [3 %, 26 %] | — | done (zero-shot, OOD) |
| wm_only | 1000 | 11000 | not run | | not_run |
| archive_only | 2500 | 2500 | 1/15 = 7 % [1 %, 30 %] | 3.7 | done |
| both | 2500 | 12500 | 1/15 = 7 % [1 %, 30 %] | 3.7 | done |
| scratch | 2500 | 2500 | 1/15 = 7 % [1 %, 30 %] | 2.8 | done |
| wm_only | 2500 | 12500 | 2/15 = 13 % [4 %, 38 %] | 2.5 | done |
