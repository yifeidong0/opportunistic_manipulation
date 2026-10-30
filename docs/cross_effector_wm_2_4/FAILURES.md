# Phase 2.4 failures


## Oracle cells used 8 candidates (found 00:54)
`evaluation.py` merged `{"candidates": 8}` after the planner json for `skill_oracle`, so every oracle cell since Phase 2.1 (2.2 "oracle12", 2.3 oracle, 2.4 B24/C48/oracle+refine) scored only 8 proposals per decision. The reported "ranking headroom" of those cells is therefore a lower bound; the corrected ladder is R0b (`eval30/oracleB24true_a300`, `eval/oracleF96_flip_a300`).
