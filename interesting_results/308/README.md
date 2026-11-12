# Phase 3.8 artifact index (updated 2026-11-12 22:40 CET; page not yet built — the phase is running)

Phase 3.8 = closed-loop pivot primitives (v38), diverse validated roots, two linked play graphs (five collector arms), geometry-conditioned L1/L2 and a hierarchical MPC, on the fresh FULL38 benchmark (SMOKE38_DEV one third / LOCKED38 two thirds). Authoritative documents: docs/cross_effector_wm_3_8/ (PLAN, METHOD, RESULTS, FAILURES, RUN_LOG, HANDOFF).

| file / folder | page section | source | notes |
|---|---|---|---|
| graph_grids/E_<ctx>.png (+ .json) | "How play explores: 100 representative configurations per tool–object–fixture pair" (user request 2026-11-12 22:19) | results/phase_3_8/figures/grid/ (scripts/v38/gridfig38.py) | 10 × 10 grid, 512 × 384 px tiles (5,286 × 4,076 px); every tile is a restored recorded simulator state of the coupled-graph collector (arm E); red frame = root or reset-target state; dashed light lines = executed primitive edges between shown states (direct, lighter = two-hop through an unshown state); neighbours in the grid are neighbours in the state descriptor (k-means medoids, PCA + assignment layout); caption per tile: scene#entry, kind, incoming primitive/endpoint, FACE when the support face changed. 16 pilot contexts first; the remaining 4 of the 20 requested pairs follow from the full 32-context round. |

Artifact URL and version: to be filled at publication.
