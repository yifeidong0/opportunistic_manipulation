"""Phase 6.1 outcome-model dataset shards (incremental): per cell, pc55b.build over the cell's records (planning-time 705-d features X exactly
as the controller builds them; terminal labels Y) + per-sample metadata from the root's Phase 6.1 variant (fixture kind, physics, source,
splits). A shard is rebuilt only when the set of finished roots of its cell changed (signature = sorted root files with status DONE).
Per-tick data stay in the branch stores (results/phase_6_1/data/br/<cell>/<task>/j*); a shard row keeps (task, root, d, j) to join them.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v61/shard61.py [--cells a,b] -> results/phase_6_1/shards/<cell>.pt"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
REC = Path("results/phase_6_1/data/rec"); SH = Path("results/phase_6_1/shards"); KEEP = ("root", "task", "d", "j", "mode", "face", "lost", "res6", "rel6", "dcom", "family")


def signature(cell):
    fs = sorted(glob.glob(str(REC / cell / "*" / "T61" / "root_*.json")))
    ok = [f for f in fs if not f.endswith("_goal.json")]; return hashlib.sha256("|".join(Path(f).parent.parent.name + "/" + Path(f).name for f in ok).encode()).hexdigest()[:16], len(ok)


def build_cell(cell, cd):
    import pc55b as PC
    G, X, Y = PC.build([str(REC / cell)], "any")
    var = {}
    for g in G.groups:
        f = g["file"]
        if f not in var:
            r = json.loads(Path(f).read_text()); v = (r.get("phase61") or {}).get("variant") or {}; var[f] = dict(fix=v.get("fixture", {}).get("kind", "none"), phys=v.get("physics", {}), source=v.get("source"), status=r.get("status"))
    rows = [var[G.groups[y["g"]]["file"]] for y in Y]
    phys = np.array([[r["phys"].get(k, np.nan) for k in ("density", "obj_mu", "table_mu", "tool_mu", "fixture_mu")] for r in rows], np.float32)
    return dict(cell=cell, system=cd["system"], grasp=cd["grasp"], X=X.astype(np.float16), Y=[{k: y[k] for k in KEEP} | dict(RF=y["RF"].astype(np.float32), R0=y["R0"].astype(np.float32), com0=y["com0"].astype(np.float32), Re=y["Re"].astype(np.float32), ce=y["ce"].astype(np.float32)) for y in Y],
                fix=np.array([r["fix"] for r in rows]), phys=phys, source=np.array([str(r["source"]) for r in rows]), n=len(Y))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cells", default=None); a = ap.parse_args()
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; cells = a.cells.split(",") if a.cells else sorted(C); SH.mkdir(parents=True, exist_ok=True); t0 = time.time(); nb = 0; tot = 0
    for c in cells:
        sig, nroot = signature(c); f = SH / f"{c}.pt"; mf = SH / f"{c}.sig"
        if nroot == 0:
            continue
        if f.exists() and mf.exists() and mf.read_text() == sig:
            continue
        try:
            S = build_cell(c, C[c]); S["sig"] = sig
        except Exception as e:
            print("FAILED", c, repr(e)[:200], flush=True); continue
        tmp = SH / f"{c}.pt.tmp"; torch.save(S, tmp); os.replace(tmp, f); mf.write_text(sig); nb += 1; tot += S["n"]
        print(time.strftime("%H:%M:%S"), "shard", c, nroot, "roots", S["n"], "samples", flush=True)
    print("SHARD61_DONE rebuilt", nb, "cells,", tot, "samples,", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
