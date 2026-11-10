# Phase 3.5 run log

Start of execution session: **2026-11-10 12:12 CET**. Budget 15 h. Absolute deadline: **2026-11-11 03:12 CET**.
Branch `nov_5_contact_graph_2_13`, start commit 18bfd22.

Machine at start: 20 cores, 31 GB RAM, RTX 3080 Laptop 8 GB, disk 36 GB free (96 % used — tight), bdex.slice idle.

| Time (CET) | Entry |
|---|---|
| 12:12 | Session start. Deadline 03:12. Reading assignment and auditing sources. |
| 12:40 | Audits done (graph213/G0c, W32 training pipeline, a1/eval33 map). Decision: rigid attachment = drive lock at reset on the physical-tool env (`env35.py`), not the Phase 2 URDF mount, so the Phase 3.3 planner, W32 and the eval33 record format stay usable. |
| 13:10 | Mount check: 0 gripper–tool contacts, 0.00 mm drift at rest; impact test (tool driven into the table, 85–265 N) rotates slender tools (fork 3.7°, screwdriver 2.4°, hammer 1.0°); sustained 25 N lateral tip load: 0.03° for all stiffness/solver variants (`test_drift35.py`). Kept 2e6/2e4, 15/1 iterations; drift > 2 mm / 2° flagged per episode. |
| 13:35 | CATALOG_35 frozen: 47/54 tools feasible, 170 grasps (sha dd0edceb). No feasible grasp: master chef can, pitcher, mini soccer ball, dice, colored wood blocks, 072-a airplane (gripper width / palm rules), rubik's cube (no effector entry). Mug → wrench in the smoke six (3 families only). |
| 13:45 | Manifests frozen: core 1,039 (41 thin-upright exclusions of 1,080), selection 1,039, smoke 288 cells (288 tasks, 74 face), confirm 105 face tasks. SPLITS_35 written. |
| 13:50 | eval35 smoke-tested (core face trial 19 s / 294 ticks; smoke face trial success in 77 ticks). Queues launched: q35_core_a1f (260 jobs × 4 trials, parallel 8) and q35_smoke_a1f (72 jobs, global cap 14 units, prefix p35_). Resume: relaunch the same two commands (done records are skipped). |
