# Phase 3.5 run log

Start of execution session: **2026-11-10 12:12 CET**. Budget 15 h. Absolute deadline: **2026-11-11 03:12 CET**.
Branch `nov_5_contact_graph_2_13`, start commit 18bfd22.

Machine at start: 20 cores, 31 GB RAM, RTX 3080 Laptop 8 GB, disk 36 GB free (96 % used — tight), bdex.slice idle.

| Time (CET) | Entry |
|---|---|
| 12:12 | Session start. Deadline 03:12. Reading assignment and auditing sources. |
| 12:22 | Audits done (graph213/G0c, W32 training pipeline, a1/eval33 map). Decision: rigid attachment = drive lock at reset on the physical-tool env (`env35.py`), not the Phase 2 URDF mount, so the Phase 3.3 planner, W32 and the eval33 record format stay usable. |
| 12:27 | Mount check: 0 gripper–tool contacts, 0.00 mm drift at rest; impact test (tool driven into the table, 85–265 N) rotates slender tools (fork 3.7°, screwdriver 2.4°, hammer 1.0°); sustained 25 N lateral tip load: 0.03° for all stiffness/solver variants (`test_drift35.py`). Kept 2e6/2e4, 15/1 iterations; drift > 2 mm / 2° flagged per episode. |
| 12:31 | CATALOG_35 frozen: 47/54 tools feasible, 170 grasps (sha dd0edceb). No feasible grasp: master chef can, pitcher, mini soccer ball, dice, colored wood blocks, 072-a airplane (gripper width / palm rules), rubik's cube (no effector entry). Mug → wrench in the smoke six (3 families only). |
| 12:34 | Manifests frozen: core 1,039 (41 thin-upright exclusions of 1,080), selection 1,039, smoke 288 cells (288 tasks, 74 face), confirm 105 face tasks. SPLITS_35 written. |
| 12:38 | eval35 smoke-tested (core face trial 19 s / 294 ticks; smoke face trial success in 77 ticks). Queues launched: q35_core_a1f (260 jobs × 4 trials, parallel 8) and q35_smoke_a1f (72 jobs, global cap 14 units, prefix p35_). Resume: relaunch the same two commands (done records are skipped). |
| 12:45 | Timestamp correction: the five entries above were first written with a misread clock (+1 h 15 min); times now taken from `date`. Smoke a1f 278/288 done, core a1f 16/1039 (the smoke queue held the 14 slots first). tip35 skill written; first test running. |
| 13:22 | tip35 contact-closed tipping skill () built and debugged with rendered frames: (1) touch signal from the accumulated tool–object force; (2) the tool is held tip-down-forward (orientation candidates β ∈ {35,55,75,20}° × roll {0,±45,90}°, first candidate whose pre-pose solves the IK and clears the object/table); (3) the tool contact point is servoed from the measured TCP orientation; (4) navigation rises above the object before turning (the tool used to sweep the object over) and switches orientation candidate when the delta-pose controller's IK holds still; (5) fixture pivot = object bottom edge under the fixture contact. On 16 smoke face tasks (one per tool–object): t35d 6/16 vs a1f 8/16 successes; complete support→rotate→release→settle sequences 4/16, settled face changes 3/16; failure reasons rotate_timeout 4, contact lost 3, navigation stalled 2, unreachable 1. Smoke t35d queue (288 cells) and seed-repeat gate runs launched. |
| 13:22 | play35 collector (arms U / G / GB, rigid mount, K=8 branches per decision, G0c continuation, GB = 3 uniform + 3 tip35 teacher + 2 a1f on-policy branches) smoke-tested: 1 wall scene, 3 decisions, 24 branches, 3,212 charged ticks in 121 s (≈ 27 ticks/s). |
