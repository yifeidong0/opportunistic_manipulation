# Phase 2.13 run log (append-only; times CET)

- 21:59:52 t0. Repo audit: branch nov_5_h1_diagnosis_2_12 → new branch nov_5_contact_graph_2_13. Machine: 20 CPUs, 31 GB RAM, bdex.slice MemoryMax 18 G / MemoryHigh 14 G, GPU RTX 3080 8 GB but torch is CPU-only in env opman (no CUDA), disk 67 GB free. ManiSkill 3.0.1, sapien 3.0.3.
- 22:03–22:28 audit of Phase 2.10b/2.12 code and results (RESULTS_212, play210b, lab212, video212); Phase 2.12 throughput 25 charged ticks/s per process under 14 parallel jobs.
- 22:30 DESIGN_213.json frozen (sha 4ee16605…): 3 tools × 3 objects × 3 fixtures, curriculum, budgets 12k/4k, arms U/S/G0/G1/G1s, seeds 1–2.
- 22:40 play213 smoke (G0, A-1-i, 1,500-tick budget): 2,159 ticks in 26.5 s single process (81 ticks/s), RSS 389 MB, 48 edges, 5 nodes, 6-edge continued path.
- 22:46 gate 0 first run FAILED (replayed branch settled 24 mm away): the logged theta lacked the chosen tool face. Fixed by storing the full instantiated theta (face, psi) in each edge.
- 22:50 gate 0 PASS: 4 branches re-executed from the restored decision state end within 0.1–2.7 mm / 0.0–0.6° of the logged settled poses; restored COM within 0.05 mm.
- 22:48–22:58 transfer smokes: object transfer (A-1-i → A-2-i) failed to instantiate all 12 mapped edges (the second object rested on the opposite canonical face, approaches pointed upward) → canonical 180° flip alignment; tool transfer (→ B-1-i) found no same-face source → face-to-face axis-swap alignment. After fixes: A-2-i 12 retrieved → 9 instantiated → 8 IK → 7 executed → 3 same mode; B-1-i 12 → 9 → 4 → 3 → 1.
- 23:02 snapshot results/phase_2_13/snap/s1; 10 play units launched (U, S, G0, G1, G1s × seeds 1, 2), 3 G caps (S 4 G), queue parallel 10.
