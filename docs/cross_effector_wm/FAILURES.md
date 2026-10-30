# Failures and credibility threats — Phase 2
(kept, not buried; filled as they occur)

| # | Symptom (measured) | Cause | Status |
|---|---|---|---|
| P2-F1 | first page version showed 72 % orientation coverage for the third effector | the sequence run's archive was initialised from the shared archive, so coverage counters included other effectors' bins | per-effector ("own") coverage computed from `pose_by_eff` / `cov_by_eff`; page and tables corrected within the hour |
| P2-F2 | the empty ablation queue exited at once, so released arms never started | `queue.py` exits on an empty job file | chain re-launches the queue when the first job is released |
| P2-F3 | knowledge-guided arms produce fewer flips and far fewer step contacts than independent play (all four positions) | the transfer term rewards outcomes already seen (table-top flips), pulling candidates away from the fixture; borrowed targets persist as intentions the new geometry cannot realise | reported as the main negative result; a geometry-feasibility filter and a fixture-aware transfer term are the obvious next steps, not run |
