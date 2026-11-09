"""Phase 3.4 retention model, fitted on ALL dev episodes at the freeze (never on test): P(tool drop during manipulation | W32-predicted relative tool
slip of the controller's first imagined primitive, mm), 1-D logistic. -> docs/cross_effector_wm_3_4/RET_34.json
  python3 scripts/v34/fitret34.py"""
import json, os, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "scripts/v34")
from lib34 import D4, fit_logistic, load_outcomes, load_scores
from analyze34 import ret_table


def main():
    S, _ = load_scores([0]); O = load_outcomes("dev"); X = ret_table(S, O); x = np.array([a for a, _ in X]); y = np.array([b for _, b in X]); m = fit_logistic(x, y)
    from stats34 import auc_within
    auc = auc_within([(-x, 1 - y)])[0]
    body = dict(kind="phase34_retention_model", made=time.strftime("%Y-%m-%d %H:%M CET"), data=f"{len(X)} dev episodes with a manipulation phase (acquisition succeeded), {int(y.sum())} drops", feature="W32-predicted relative tool translation at the end of the imagined first primitive + release tail (mm, rep 0)",
                model=m, auc_drop_vs_slip=round(float(1 - auc), 3), note="used by score variants '+ar' and 'R+a' as p_keep = 1 - sigmoid(b0 + b1 * slip_mm); acquisition reliability is a separate prior (ACQ_PRIOR_34.json)")
    p = D4 / "RET_34.json"; tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1)); os.replace(tmp, p); print(body)


if __name__ == "__main__":
    main()
