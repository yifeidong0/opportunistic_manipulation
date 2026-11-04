"""Phase 2.10b trial manifests (random stable goals, 0/1 fixture, 30 deg / 3 cm), deterministic from SPLITS_210B.json and a cell-name seed.
  python scripts/v210b/make_manifest210b.py dev       -> docs/cross_effector_wm_2_11/MANIFEST_210B_dev.json
  python scripts/v210b/make_manifest210b.py official  -> MANIFEST_210B_official.json (2 object x 2 tool statuses x none/ID/OOD fixture x 3 families, 30 per cell)
  python scripts/v210b/make_manifest210b.py bpanel    -> MANIFEST_210B_bpanel.json  (H1 downstream panel: each adaptation effector B on training objects)
Development panel: in-domain = training targets x the 10 Phase 2.10 training tools x (no fixture | training single recipes); development OOD = the 3
development objects x the 3 added tools with old play data (tennis ball, flat screwdriver, cup; unseen by the Phase 2.10 world model c5w) x (no fixture |
development-OOD single recipes). Reorientation and repose get 14 trials per cell, reposition 8 (the hard families first). Goal rules: bench210b/goals210b.py."""
import hashlib, json, sys
from itertools import product
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210b.goals210b import CLEAR, STABLE, TOL, sample_trial, stable_table
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = Path("docs/cross_effector_wm_2_11"); SP = json.loads((D / "SPLITS_210B.json").read_text()); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
FAM = ("reorientation", "reposition", "repose"); SHORT = dict(reorientation="rot", reposition="pos", repose="pose"); _obj = {}


def obj(asset):
    if asset not in _obj:
        o = ObjectModel.from_spec(object_spec(TB, asset)); _obj[asset] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float), float(o.size), stable_table(TB["objects"][asset]))
    return _obj[asset]


def cell(name, assets, tools, family, pool, n):
    rng = np.random.default_rng(int(hashlib.sha256((name + ":210b").encode()).hexdigest(), 16) % 2 ** 32); A = list(assets); T = list(tools); rng.shuffle(A); rng.shuffle(T); out = []
    for i in range(n):
        a = A[i % len(A)]; V, com_b, size, table = obj(a)
        out.append(sample_trial(f"{name}_{i:02d}", i, a, T[(i * 7 + i // len(A)) % len(T)], family, V, com_b, size, table, pool, rng))
    return out


def main():
    what = sys.argv[1]; F = SP["fixtures"]; cells = {}; tr = SP["targets"]; tl = SP["tools"]
    if what == "official":
        for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
            name = f"o_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else F[fs]
            cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, trials=cell(name, tr[ts], tl[ls], fam, pool, 30))
    elif what in ("dev", "dev2"):
        old = [t for t in tl["train"] if t not in tl["added_train"]]; new3 = [t for t in tl["added_train"] if t not in tl["b_effectors"]]
        for (st, objs, tools, fpool), fs, fam in product((("id", tr["train"], old, F["train"]), ("ood", tr["dev"], new3, F["dev_ood"])), ("none", "fix"), FAM):
            name = f"{'d' if what == 'dev' else 'e'}_{st}_{fs}_{SHORT[fam]}"; n_ = (8 if fam == "reposition" else 14) if what == "dev" else (9 if fam == "reposition" else 18)   # dev2 (post-freeze improvement panel): new draws, more hard trials
            cells[name] = dict(family=fam, fixtures=fs, status=st, trials=cell(name, objs, tools, fam, None if fs == "none" else fpool, n_))
    elif what == "bpanel":
        for b, fs, fam in product(tl["b_effectors"], ("none", "fix"), FAM):
            name = f"b_{b.split(':')[1].split('_')[1]}_{fs}_{SHORT[fam]}"; cells[name] = dict(family=fam, fixtures=fs, tool_b=b, trials=cell(name, tr["train"], [b], fam, None if fs == "none" else F["train"], 8))
    else:
        raise SystemExit(what)
    rej = {}
    for c in cells.values():
        for t in c["trials"]:
            for k, v in t["rejected"].items():
                rej[k] = rej.get(k, 0) + v
    body = dict(kind=what, version="2.10b", frozen="2026-11-04", splits_sha=SP["sha256"], rules=dict(stable=STABLE, clear=CLEAR, tol=TOL, min_rot_deg=60, min_disp_m=0.06), cells=cells,
                n=sum(len(c["trials"]) for c in cells.values()), rejected=rej)
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
    out = D / f"MANIFEST_210B_{what}.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    print(what, len(cells), "cells", body["n"], "trials; rejected draws", rej, body["sha256"][:12])


if __name__ == "__main__":
    main()
