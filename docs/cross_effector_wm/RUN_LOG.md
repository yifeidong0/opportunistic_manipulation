# Run log — Phase 2 (branch `oct_30_cross_effector_wm`)
| Time (CET) | Step | Command / artefact |
|---|---|---|
| 2026-10-29 23:55 | branch created from Phase 1 commit 35b4178; Phase 1 evaluations continue in the background on their imported code | `git checkout -b oct_30_cross_effector_wm` |
| 00:05 | effector library (57 usable of 74 YCB meshes, hull-derived mounts, geometry families) and fixed split (15 train / 3 OOD-familiar / 2 OOD-novel) | `configs/oplay/effector_library.json`, `configs/oplay/effector_split.json` |
| 00:10 | contact-centric conditioning modes (legacy / local / global / both / id) in the ensemble; per-effector archive bookkeeping; transfer-coverage term; knowledge arms | `src/opportunistic_play/models/ensemble_world_model.py`, `contacts/archive.py`, `play/collector.py` |
| 03:18 | sequence of 15 effectors complete (started 00:05; ~13 min per effector incl. incremental model update); arms at positions 3/7/11 complete, 15 finishing; OOD queue started | `results/oplay2/seq`, `results/oplay2/abl`, `results/oplay2/ood` |
| 04:10 | Phase 2 complete: OOD zero-shot cells (5) + in-domain references (2) finished; final aggregation and page v10 | `results/oplay2/ood`, `results/oplay2/idref` |
