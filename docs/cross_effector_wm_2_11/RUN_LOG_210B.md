# Phase 2.10b run log (timestamped CET)

| Queue / job list | Content | Snapshot | Started | Status |
|---|---|---|---|---|
| `jobs/p210b_val.txt` (q210b_val) | controller-free validity, dev + official + bpanel | s0 | 13:58 | dev, bpanel done; official running |
| `jobs/p210b_early.txt` (q210b_early) | ours210 at 800 ticks + K 48/96/192 at 600, dev panel | s1 | 14:16 | running |

- 13:47 Start. CLAUDE.md artifact video rules appended (commit 79d5ddc).
- 14:05 Splits frozen (`SPLITS_210B.json`, sha 787af290). 14:10 manifests dev (144), official (1,080), bpanel (96) generated (`MANIFEST_210B_*.json`).
- 14:12 Smoke test: reposition success stops at tick 27; reorientation with a fixture runs to 600 ticks (72 s); repose succeeds at tick 481.
- 14:16 Early ablations queued (12 parallel, 6 GB floor).
