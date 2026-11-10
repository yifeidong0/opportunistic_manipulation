"""Phase 3.4 freeze rule (declared in PLAN_34 / RUN_LOG before test): among the declared outer-score variants, the one with the highest pair-weighted
within-task AUC on the COMPLETE dev crossed matrix (rep 0); ties broken by the mean within-task AUC, then top-1 success. Prints the variant."""
import json, sys
from pathlib import Path

DECLARED = ["J0", "J1", "Jmin", "J2", "J2m", "J0+a", "J1+a", "Jmin+a", "J2+a", "J2m+a", "J1+ar", "J2+ar", "R+a"]
S = json.load(open("results/phase_3_4/summary_34.json")); R = S["dev_rank"]; rows = [(v, R[f"{v}_r1"]) for v in DECLARED if f"{v}_r1" in R]
best = max(rows, key=lambda x: (x[1]["auc_w"], x[1]["auc"], x[1]["top1"]))
for v, r in sorted(rows, key=lambda x: -x[1]["auc_w"]):
    print(f"{v:8s} auc_w {r['auc_w']:.3f} auc {r['auc']:.3f} ({r['n']} informative) top1 {r['top1']:.3f} of {r['n_top']}", file=sys.stderr)
print(best[0])
