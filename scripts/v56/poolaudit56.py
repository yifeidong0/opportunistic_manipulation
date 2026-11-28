"""Phase 5.6 audit of the C_all training pool (PLAN_56 §2): overlap of the lost flag with the face / refinement / other categories, by source and
primitive family; counts of distinct roots and decision groups. -> results/phase_5_6/analysis/pool_audit.json"""
import collections, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import grid55b as GR

Pl = torch.load(GR.D / "grid_pool.pt", weights_only=False); G, Y = Pl["G"], Pl["Y"]
cats = [GR.cat_of(y) for y in Y]; srcs = [GR.source_of(G, y) for y in Y]; lost = [bool(y["lost"]) for y in Y]; mode = [int(y["mode"]) for y in Y]
out = dict(n=len(Y), by_cat_lost={f"{c}|lost={l}": n for (c, l), n in sorted(collections.Counter(zip(cats, lost)).items())},
           by_mode_lost={f"mode{m}|lost={l}": n for (m, l), n in sorted(collections.Counter(zip(mode, lost)).items())},
           lost_by_source={s: int(sum(1 for a, b in zip(srcs, lost) if a == s and b)) for s in sorted(set(srcs))},
           lost_by_family={f: n for f, n in collections.Counter(y["family"] for y, l in zip(Y, lost) if l).most_common()},
           groups=len(G.groups), files=len({g["file"] for g in G.groups}))
p = Path("results/phase_5_6/analysis/pool_audit.json"); p.parent.mkdir(parents=True, exist_ok=True); t = Path(str(p) + ".tmp"); t.write_text(json.dumps(out, indent=1)); os.replace(t, p); print(json.dumps(out, indent=1))
