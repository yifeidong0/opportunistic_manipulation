"""Phase 5.8 leakage check (EXECUTION_58 Gate A: no candidate from a test root appears in training): per data file, train / validation roots are
disjoint; no data root lies in a frozen evaluation suite (splits58.json); scene-seed checks of the suites are in splits58.json (manifest56.conf).
  python scripts/v58/leak58.py -> results/phase_5_8/analysis/leak58.json"""
import glob, json, os
from pathlib import Path

import numpy as np
import torch

S = json.loads(Path("results/phase_5_8/manifests/splits58.json").read_text()); suites = {}
for k in ("smoke58", "gbcl58", "conf58"):
    lo, hi = map(int, S[k]["roots"].split("-")); suites[k] = set(range(lo, hi + 1))
out = {}
for f in ["results/phase_5_8/data/ga58.pt"] + sorted(glob.glob("results/phase_5_8/data/gb58_*.pt")):
    D = torch.load(f, weights_only=False); r = np.asarray(D["root"]).astype(int); tr = set(r[D["split"] == "train"].tolist()); va = set(r[D["split"] == "val"].tolist())
    out[Path(f).name] = dict(n_roots=len(set(r.tolist())), root_range=[int(r.min()), int(r.max())], train_val_overlap=sorted(tr & va), in_eval_suites={k: sorted(set(r.tolist()) & v) for k, v in suites.items()},
                             suite_seed_checks={k: dict(clashes_with_recorded_seeds=S[k]["clashes_with_recorded_seeds"], unique=S[k]["unique"]) for k in suites})
ok = all(not v["train_val_overlap"] and not any(v["in_eval_suites"].values()) for v in out.values()); out["PASS"] = ok
p = Path("results/phase_5_8/analysis/leak58.json"); p.with_suffix(".tmp").write_text(json.dumps(out, indent=1)); os.replace(p.with_suffix(".tmp"), p)
print(json.dumps({k: (v if k == "PASS" else dict(n_roots=v["n_roots"], range=v["root_range"], overlap=len(v["train_val_overlap"]), in_suites={a: len(b) for a, b in v["in_eval_suites"].items()})) for k, v in out.items()}, indent=0))
