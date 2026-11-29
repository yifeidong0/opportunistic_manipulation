# Phase 6.1 collection and control v3: surface-sampled tool contacts, inclined upper-rim contacts, proposal-time feasibility

Written 2026-11-29 11:20 on the workstation (yif-aloe), DECISIONS_61 DW4 (user request 2026-11-29 10:40). Status: implemented; workstation
collection switched at 11:15 (orchestrator restart; roots issued after it are v3); the laptop switches after merging this branch (its teacher must pass
`--contact3`, i.e. pull scripts/v61/collect61.py). Records carry `phase61.variant.collection_version = "v3"` and
`phase61.contact3 = {on, feasibility: {proposed, infeasible, redrawn}}`.

## 1. Problem (measured, WORKSTATION_61.md "Diagnostics of the simulator ceiling")

The candidate generator rejected most proposals for bulky tools and low objects as `no_tool_pose` (apple 81 %, softball 81 %, sponge 74 %,
mug 74 %, tomato soup can 73 %; Lego 88 %, foam brick 81 %; apple x Lego 98 %). Causes in the code:
1. A held tool exposed only 3 contact points (physical_tool.py): `tip` (far end of the handle axis) and `side+/-` (lateral extremes of the
   working region), designed for elongated tools. For a round tool the side points sit at its widest section (height about its radius), and
   the lower part of the tool, which can reach a low object without touching the table, was not a contact option.
2. The tool is rotated so that the chosen contact point's normal faces the push direction, with the gripper at most about 45 deg from vertical
   and the whole tool above the table (prims38.prepare).
3. Object contacts and approach directions were nearly horizontal (slide: side faces; tpivot: at most about 30 deg downwards).
The simulator ceiling's failures were dominated by states without any executable candidate; a 48-decision budget rescued 0 / 30.

## 2. Change (geometric only; no object, tool or fixture names)

| Part | v2 | v3 (`--contact3`) |
|---|---|---|
| Tool contact points | tip, side+, side- | the same 3 + 12 points of the tool surface: farthest-point sampling started at the lowest tool point in the TCP frame, only points >= 1.5 cm from the gripper fingers; normals from the tool hull |
| Object contact points | surface samples, approach about along the inward normal | unchanged, plus with probability 0.3 (slide, poke, tpivot) a contact on the upper rim (height >= 60 % of the object, normal not pointing down) approached from above at 30-60 deg below horizontal |
| Feasibility | checked after proposal; infeasible candidates stay in the pool (recorded, never simulated) | checked at proposal time with the same preparation test; an infeasible candidate is redrawn from the same family up to 3 times (route / stage / source kept; t1 refinement candidates kept unchanged) |

Switch: scripts/v61/mpc61.py `--contact3` (`install_contact3`: physical_tool.PhysicalToolGeometry.SURFACE_FACES = 12, prims38.INCLINED = 0.3,
feasibility wrapper around mpc57sd.make_pool). Without the switch the code path and the random streams are identical to v2. Used by the
collection teacher (collect61 TEACH) and, for v3 control rollouts, by `wscheck61.py --contact3`.

## 3. A/B check before the switch (2026-11-29 10:50-11:10; same cells, roots 59990-59991, teacher settings, 3 decisions; scratchpad script)

| Tool x object (cell) | Executable candidates v2 -> v3 | Recorded transitions v2 -> v3 | Tool-object contact in v3 | Face changes v3 |
|---|---|---|---|---|
| apple x Lego (013g0_T03) | 5 / 314 (2 %) -> 91 / 144 (63 %) | 5 -> 91 | 74 / 91 | 14 |
| softball x foam brick (054g0_T02) | 4 / 300 (1 %) -> 144 / 254 (57 %) | 4 -> 144 | 144 / 144 | 23 |
| tomato soup can x Thomas train (005g0_T05) | 0 / 282 (0 %) -> 129 / 262 (49 %) | 0 -> 129 | 101 / 129 (3 lost) | 0 |
| sponge x foam brick (026g0_T02) | 158 / 206 (77 %) -> 102 / 142 (72 %) | 158 -> 102 | 84 / 102 (v2 105 / 158) | 0 |
| banana x wood block (011g0_T01) | 198 / 206 (96 %) -> 261 / 264 (99 %) | 198 -> 261 | 261 / 261 (v2 198 / 198) | 93 (v2 57) |
| Phillips screwdriver (043g0_T06) | 193 / 207 (93 %) -> 144 / 153 (94 %) | 193 -> 144 | 93 / 144 (v2 104 / 193) | 9 (v2 13) |

The surface-sampled tool points are used by most executed v3 candidates (apple 77 / 91, softball 140 / 144; banana 180 / 261), so v3 also
changes which tool part touches the object in pairs that worked before: a deliberate distribution shift, labelled by collection_version.
Two roots per cell only: an indicator, not a measured rate; the collection data card tracks the rates after the switch.

## 4. Consequences

- The 30 cells switched off by the low-yield rule (all among the worst pairs) are re-enabled at the switch (inactive.json backed up as
  inactive_v2.json); layered collection serves them first until they reach the current layer.
- Models trained before the switch keep their candidate generator at test time unless a v3 rollout is requested (`--contact3`), so old and new
  generators can be compared on the same models.
