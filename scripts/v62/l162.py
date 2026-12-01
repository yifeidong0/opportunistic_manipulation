"""Phase 6.2 per-step models (per-step DiT, PETS-style MLP ensemble) on the per-step subset of the common training set
(docs/cross_effector_wm_6_2/EXECUTION_62.md section 2; DECISIONS_62 E27). scripts/v61/l161.py unchanged except run-time patches:
  * keep set = workstation roots (>= 50000; their per-tick branch stores are on the workstation) with collection version in --versions
    (default v3,v2) and sha256(cell|task|root) % 10000 < --step-subset k (same rule as train62 --step-subset, so the matched OMO-WM sees the
    same roots); every sample of a kept root is used (the milestone label 62000 is only a directory name and is never reached per cell);
  * outputs: results/phase_6_2/l1data/L62000 and results/phase_6_2/models (Phase 6.1 directories untouched).
  python scripts/v62/l162.py data --step-subset K --part k --parts n      (resumable per cell)
  python scripts/v62/l162.py merge --step-subset K
  OPLAY_DEVICE=cuda python scripts/v62/l162.py train --step-subset K --family dit|mlp --tag P62_l1dit_s0 --seed 0 --steps 80000
"""
import glob, json, sys
from pathlib import Path

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v62")
import l161 as L
from train62 import in_step_subset

LABEL = 62000


def pop(flag, default=None, cast=str):
    if flag in sys.argv:
        i = sys.argv.index(flag); v = sys.argv[i + 1]; del sys.argv[i:i + 2]; return cast(v)
    return default


def make_keep(k, versions):
    def keep_of(m):
        keep = {}
        for f in glob.glob(str(L.REC / "*" / "*" / "T61" / "root_*.json")):
            s = f.rsplit("_", 1)[-1][:-5]
            if not s.isdigit():
                continue
            p = Path(f); c, t, r = p.parts[-4], p.parts[-3], int(s)
            if not in_step_subset(c, t, r, k):
                continue
            try:
                R = json.loads(p.read_text())
            except Exception:
                continue
            if R.get("status") != "DONE" or (((R.get("phase61") or {}).get("variant") or {}).get("collection_version") or "v1") not in versions:
                continue
            keep.setdefault(c, set()).add((t, r))
        print("[l162] kept roots", sum(len(v) for v in keep.values()), "in", len(keep), "combinations", flush=True)
        return keep
    return keep_of


if __name__ == "__main__":
    k = pop("--step-subset", None, int); versions = set(pop("--versions", "v3,v2").split(","))
    assert k is not None, "--step-subset K is required (see curate62 plan)"
    L.OUT = Path("results/phase_6_2/l1data"); L.MD = Path("results/phase_6_2/models"); L.keep_of = make_keep(k, versions)
    if "--milestone" not in sys.argv:
        sys.argv += ["--milestone", str(LABEL)]
    import argparse
    # argument parser copied from scripts/v61/l161.py (its __main__ block), dispatching to the patched module
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["data", "merge", "train"]); ap.add_argument("--milestone", type=int, default=1200); ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--family", choices=["mlp", "dit"], default="mlp"); ap.add_argument("--tag", default=None); ap.add_argument("--steps", type=int, default=80000); ap.add_argument("--bs", type=int, default=1024); ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--noise", type=float, default=0.02); ap.add_argument("--plan-start", type=float, default=0.1); ap.add_argument("--val-every", type=int, default=2000)
    a = ap.parse_args(); dict(data=L.data, merge=L.merge, train=L.train)[a.mode](a)
