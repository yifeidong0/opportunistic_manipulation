# Phase 2.8 run log
| time | event |
|---|---|
| 19:50 | Start. Branch `oct_31_general_objects_2_8`. Audit found the 2.5 library leak and other errors in earlier docs (`CORRECTIONS_TO_EARLIER_PHASES.md`). |
| 19:55 | 2.7 breakdown: yaw fails on boxes too (pudding yaw180 0/20), not only flips; 2.7 play had 12.8 % contact ticks, 42 % stalled intents, flip counter inflated by the facet classifier. D0 diagnostic started (sim dynamics + old proposals on 6 old objects). |
| 20:05 | Frozen: 78 meshes -> 29 eligible -> 22 after near-duplicates -> 20 chosen by farthest-point on shape statistics; 15/5 split; physics settle screen in the real scene for every pose; goal table with yaw90, yaw180, reorient (adjacent stable pose, tilt 45-135 deg, COM rise <= 50 mm). Plain SO(3) metric, no symmetry discount. |
| 20:15 | Play fixes: settle before logging, start clear of fixture, object-top navigation height, generic leaning start, travel cost, speeds 0.25-0.6. Throughput ~80 ticks/s per process. Warm-up w1 launched (120 pairs x 3000 ticks, parallel 6). |
