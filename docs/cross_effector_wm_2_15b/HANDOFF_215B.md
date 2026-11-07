# Phase 2.15b handoff

Updated 2026-11-07 15:27 CET. **Status: RUNNING — face-with-fixture evaluations ours215c_pom215 (7 units, bdex-q215b_pom215c), ours215c_wedgeforce (5 units, bdex-q215_mpc_wforce3), r1_wedge (4 units, bdex-q215_mpc_r1wedge5); wmonly stopped at 22 (DECISIONS pending); A2 audit DONE (DECISIONS 6); scoop family closed (DECISIONS 4–5); parent main evaluation 1,078/1,080 (last unit running).** Plan `PLAN_215B.md`; decisions `DECISIONS_215B.md` (1–6); results `RESULTS_215B.md`. Parent: `../cross_effector_wm_2_15/HANDOFF_215.md`. Planned wrap-up ≈ 22:00 CET.

Artifact (2.15b): https://claude.ai/artifact/PiftGSXPWAVSL3j3LULBS2 (v1 partial, 13:00). A1 secondary `ours215c_wmonly` launched 13:00 on 2 units (queue bdex-q215b_wmonly).

## Resume commands (every stage rebuilds from files on disk)
- A1 variants: `python3 scripts/v215/jobs215.py mpc --ctrl ours215c_pom215 --subset face_fixture` then `scripts/guard/launch.sh q215b_pom215 1G -- python scripts/guard/queue.py jobs/p215_mpc_ours215c_pom215.txt --parallel 3 --global-prefix p215m_ours215c_pom215 --min-free-gb 8` (same for `ours215c_wmonly`, not yet launched).
- A2 audit: `rm -f jobs/p215b_audit.txt.done; scripts/guard/launch.sh q215b_audit 1G -- python scripts/guard/queue.py jobs/p215b_audit.txt --parallel 2 --global-prefix p215b_audit --min-free-gb 8` (state view: `results/phase_2_15b/audit_states/`, built by the inline script recorded in RUN_LOG 12:40).
- Outcome model: `scripts/guard/launch.sh p215_pom 12G --env opman_gpu -- bash results/phase_2_15/logs/pom215.sh` (data view `python3 scripts/v215b/pomdata215.py`).
- Scoop smoke: `rm -f jobs/p215b_smoke3.txt.done; scripts/guard/launch.sh q215b_smoke3 1G -- python scripts/guard/queue.py jobs/p215b_smoke3.txt --parallel 3 --global-prefix p215bs3 --min-free-gb 8`; descriptors `PYTHONPATH=src python scripts/v215b/tooldesc215b.py` (opman env).
- Mosaic: `python3 scripts/v215b/mosaic215b.py --ctrl ours215c --name ours215c` then the queue of `jobs/p215b_mosaic_ours215c.txt` (prefix p215bm) and `bash results/phase_2_15b/videos/mosaic_ours215c_concat.sh`.
- Statistics: `python3 scripts/v215/bench215.py` (writes results/phase_2_15/bench.json with the 2.15b pairs); page: `python3 scripts/v215b/page215b.py "<status>" && python3 scripts/v215b/qa215b.py`.

## Not done yet
A1 secondary (wmonly) launch when CPU frees; A2 result; mosaics for ours215c (after the parent's main evaluation) and for the best 2.15b controller; verdict; artifact for 2.15b; interesting_results/215b; memory note.
