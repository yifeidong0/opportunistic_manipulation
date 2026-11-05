# Phase 2.12 run log (timestamped CET)

| Queue / job list | Content | Snapshot | Started | Status |
|---|---|---|---|---|
| `jobs/p212_e1.txt` (q212_e1) | E1: 24 pools, then 48 (state, tool) branch jobs | s1 | 16:01 | running |
| `jobs/p212_e2.txt` (q212_e2) | E2: 32 instrumented play sessions | s2 | 16:03 | running |

- 15:56 Start. 15:58 design frozen. 16:00 pilot funnel. 16:01 E1 queued (10 parallel, 8 GB floor). 16:03 E2 queued (global cap 14).
- 16:07 E1 relaunched (s3) after the state-restore fix; E2 continuing.
- 16:10 Page v1 published (protocol, prior result): https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm
