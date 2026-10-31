# Auto summary: simulator-dynamics MPC baseline (same tools, same proposals and cost terms)

| split | selector | success | flip90 | mean planner time per control step (CPU) |
|---|---|---|---|---|
| test (10 tools) | hybrid (ours) | 125/150 (83 %) | 34/50 | 63 ms |
| test (10 tools) | library-only | 101/150 (67 %) | 24/50 | 42 ms |
| test (10 tools) | sim-MPC | 130/150 (87 %) | 38/50 | 340 ms |
| train (10 tools) | hybrid (ours) | 119/150 (79 %) | 31/50 | 60 ms |
| train (10 tools) | library-only | 96/150 (64 %) | 25/50 | 42 ms |
| train (10 tools) | sim-MPC | 123/150 (82 %) | 34/50 | 259 ms |
