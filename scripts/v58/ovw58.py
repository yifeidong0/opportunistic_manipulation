"""Phase 5.8 overview video spec: one arm's fresh confirmation trials (conf58, roots 672-695), one column per task (reorientation /
repositioning / repose), synchronized rounds (grid5: 1.0x, finished panels frozen, 0.4 s white separators). Fixed selection rule: per task,
the first 2 non-successes (lost first, then root order) are shown last, after the first 6 - (number of non-successes) successes in root order -- at least two thirds successes; a task with no failure shows 6 successes
(curated qualitative evidence, not a success rate; rates are in analysis/conf58_*). Render with scripts/v58/vidcmp58.py grid.
  python3 scripts/v58/ovw58.py L1_MLP results/phase_5_8/videos/spec_ovw_L1_MLP.json"""
import json, os, sys
from pathlib import Path

arm, out = sys.argv[1], Path(sys.argv[2]); B = Path("results/phase_5_8/eval/conf58"); cols = []; CAP = 1500
for t in ("reorient", "reposition", "repose"):
    recs = []
    for f in sorted((B / t / arm).glob("root_*.json")):
        r = json.loads(f.read_text())
        if r.get("status") == "DONE" and r.get("log") and (f.parent / r["log"]).exists():
            recs.append((f, r))
    nf = sorted([x for x in recs if not x[1]["success"]], key=lambda x: (not x[1]["lost"], x[1]["root"]))[:2]; s = [x for x in recs if x[1]["success"]][:6 - len(nf)]; cols.append(s + nf)
n = min(len(c) for c in cols); spec = dict(cols=3, cap=CAP, slots=[], slot_ticks=[], rule=__doc__.split("Fixed selection rule: ")[1].split("Render with")[0].strip())
for k in range(n):
    slot = []; nt = 0
    for c in cols:
        f, r = c[k]; st = "success" if r["success"] else ("lost" if r["lost"] else "failure"); slot.append(dict(rec=str(f), style="slimforce", label=f"fresh root {r['root']} · {r['goal']['kind']} goal · {st}")); nt = max(nt, min(int(r.get("log_ticks", 0)), CAP + 1))
    spec["slots"].append(slot); spec["slot_ticks"].append(nt)
t_ = out.with_suffix(".tmp"); t_.write_text(json.dumps(spec, indent=1)); os.replace(t_, out); print(n, "rounds", spec["slot_ticks"], [[p["label"] for p in s] for s in spec["slots"]])
