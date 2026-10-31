# Phase 2.4 failures


## Oracle cells used 8 candidates (found 00:54)
`evaluation.py` merged `{"candidates": 8}` after the planner json for `skill_oracle`, so every oracle cell since Phase 2.1 (2.2 "oracle12", 2.3 oracle, 2.4 B24/C48/oracle+refine) scored only 8 proposals per decision. The reported "ranking headroom" of those cells is therefore a lower bound; the corrected ladder is R0b (`eval30/oracleB24true_a300`, `eval/oracleF96_flip_a300`).

## World-model descriptor fallback for effectors unknown to the checkpoint (found 2026-10-31 08:10, Phase 2.5 prep)
`evaluation.py` passed effector index 0 (the bare jaw) to the model whenever the effector id was not in the checkpoint's `effector_ids`. The 20 Phase 2.2–2.4 effectors were always in the list, so in-domain and held-out numbers are unaffected, but the four "new effector" cells of Phase 2.4 (mustard bottle, banana, lemon, knife; 35/60 with the brace prior) ran the model with the jaw's geometry descriptor while the library prior used the right tool. Fixed: `EnsembleWorldModel.ensure_effector` appends the TCP-frame descriptor of an unknown effector (valid for cond_mode local/both).
