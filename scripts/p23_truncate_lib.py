"""Gate 4: own-effector libraries truncated at N play ticks (records carry the play tick), for downstream success-after-N-ticks cells."""
import json, sys
from pathlib import Path
src, eff, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); N = int(sys.argv[4])
d = json.loads(src.read_text()); own = [r for r in d["records"] if r["eff"] == f"ycb:{eff}" and r.get("tick") is not None and r["tick"] <= N]
out.parent.mkdir(parents=True, exist_ok=True); json.dump(dict(d, records=own), open(out, "w")); print(out, len(own), "own records <=", N)
