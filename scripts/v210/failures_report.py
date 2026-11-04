"""Failure tables of the official matrix for PHASE_2_10_FAILURES.md: classes (failures210.classify) by controller, task family, object split, tool split,
fixture stratum and rotation kind; written to docs/cross_effector_wm_2_10/FAILURES_210.json and printed as Markdown.
  python scripts/v210/failures_report.py > /tmp/x.md"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "scripts/v210")
from failures210 import classify  # noqa: E402
from summary import load  # noqa: E402

M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); CELL = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}
CLS = ["success", "flip never tipped", "tipped to the wrong pose", "turn knocked over", "position not reached", "close but not held", "no progress", "object lost", "safety stop", "no contact", "other", "invalid start"]
out = {}
for c in ("ours", "base29"):
    R = load("results/oplay210/eval", c, "official"); G = defaultdict(Counter)
    for i, r in R.items():
        k = classify(r); cl = CELL[i]; G["all"][k] += 1; G[f"family={r['family']}"][k] += 1; G[f"target={cl['target']}"][k] += 1; G[f"tool={cl['tool']}"][k] += 1; G[f"fixtures={cl['fixtures']}"][k] += 1
        if r.get("rot_kind"):
            G[f"{r['family']}|{r['rot_kind']}"][k] += 1
        G[f"{r['family']}|fixtures={cl['fixtures']}"][k] += 1
    out[c] = {g: dict(v) for g, v in G.items()}
Path("docs/cross_effector_wm_2_10/FAILURES_210.json").write_text(json.dumps(out, indent=1))
for c in out:
    print(f"\n#### {c}\n\n| Group | " + " | ".join(CLS) + " |\n|---|" + "---|" * len(CLS))
    for g in sorted(out[c], key=lambda x: (x != "all", x)):
        print(f"| {g} | " + " | ".join(str(out[c][g].get(k, 0)) for k in CLS) + " |")
