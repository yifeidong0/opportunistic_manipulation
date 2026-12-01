"""Phase 6.2 DAgger round-1 shards (DECISIONS_62 E47 / E48): per training combination, the outcome-model rows of the DAgger decision records
(run DAG62_R1: the matched OMO-WM drives MPC on training combinations, --rank-all --record, so every candidate of every visited decision carries
its simulated outcome) in exactly the format of results/phase_6_1/shards/<cell>.pt -- shard61.build_cell with the record root swapped to the
DAgger run (its pc55b.build reads <cell>/<task>/W61/root_*.json + root_*_dec.npz; only status DONE roots with a record). Incremental: a cell is
rebuilt only when its set of finished roots changes, so it can run during collection and again at the cutoff.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v62/dagshard62.py [--src results/phase_6_1/checks/DAG62_R1/dagger_r1] -> results/phase_6_2/dagger/shards/<cell>.pt"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v61")
import shard61 as S61

SH = Path("results/phase_6_2/dagger/shards")


def signature(src, cell):
    """sorted finished (status DONE, recorded) roots of the cell; a running root is not part of the signature yet."""
    ok = []
    for f in sorted(glob.glob(str(src / cell / "*" / "*" / "root_*.json"))):
        if not Path(f).stem.split("_")[-1].isdigit():
            continue
        try:
            r = json.loads(Path(f).read_text())
        except Exception:
            continue
        if r.get("status") == "DONE" and r.get("record"):
            ok.append(Path(f).parent.parent.name + "/" + Path(f).name)
    return hashlib.sha256("|".join(ok).encode()).hexdigest()[:16], len(ok)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", default="results/phase_6_1/checks/DAG62_R1/dagger_r1"); a = ap.parse_args()
    src = Path(a.src); S61.REC = src                                                                  # build_cell reads PC.build([REC / cell])
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; SH.mkdir(parents=True, exist_ok=True); t0 = time.time(); nb = tot = 0
    for c in sorted(p.name for p in src.glob("*") if p.is_dir()):
        sig, nroot = signature(src, c); f = SH / f"{c}.pt"; mf = SH / f"{c}.sig"
        if nroot == 0 or (f.exists() and mf.exists() and mf.read_text() == sig):
            continue
        try:
            S = S61.build_cell(c, C[c]); S["sig"] = sig; S["source_run"] = str(src)
        except Exception as e:
            print("FAILED", c, repr(e)[:200], flush=True); continue
        tmp = SH / f"{c}.pt.tmp"; torch.save(S, tmp); os.replace(tmp, f); mf.write_text(sig); nb += 1; tot += S["n"]
    n_all = sum(torch.load(f, weights_only=False)["n"] for f in SH.glob("*.pt"))
    print("DAGSHARD62_DONE rebuilt", nb, "cells,", tot, "samples; total", n_all, "rows in", len(list(SH.glob("*.pt"))), "cells,", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
