"""Phase 6.2 simulation-budget accounting and equal-budget subsets (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.3; paper Table III).

Budget unit = simulated control steps of every DISTINCT skill rollout that produced a recorded transition: ticks + settle_ticks of each
branch-store entry. Our counterfactual play simulates every feasible candidate once (all are recorded); coverage-driven play simulates only
the executed skill (cov62 reuses that simulation for the execution). The second simulation of the teacher's executed skill is an
implementation artifact of mpc57sd (the result is identical in expectation) and is not charged, so both schemes are charged the same way.
Kinematic checks and pool generation are not simulation and are reported separately as wall-clock only.

  python scripts/v62/budget62.py stats --data results/phase_6_2/cov/data [--version v3]
  python scripts/v62/budget62.py match --cov results/phase_6_2/cov/data --ours results/phase_6_1/data --layer 500 --tag L500
      -> results/phase_6_2/subsets/{cov,ours}_<tag>.json  ({"info":..., "cells": {cell: {"roots": [[task, root], ...], "n": k}}}, the format of
         scripts/v61/train61.py --subset: the first k samples of the listed roots per cell in (root, decision, candidate, task) order)
"""
import argparse, glob, json, os
from pathlib import Path

OUT = Path("results/phase_6_2/subsets")


def root_version(rec_dir, cell, task, r):
    f = Path(rec_dir) / cell / task / next(iter([p.name for p in (Path(rec_dir) / cell / task).glob("T*") if p.is_dir()]), "T61") / f"root_{int(r):03d}.json"
    try:
        return json.loads(f.read_text()).get("phase61", {}).get("variant", {}).get("collection_version") or "v1"
    except Exception:
        return None


def cell_entries(data, cell, version=None):
    """[(root, d, j, task, steps)] of every recorded transition of a cell, sorted as train61 orders samples."""
    out = []; vcache = {}
    for ix in sorted(glob.glob(str(Path(data) / "br" / cell / "*" / "j*" / "index.json"))):
        jd = Path(ix).parent; task = jd.parent.name
        try:
            I = json.loads(Path(ix).read_text())
        except Exception:
            continue
        for r, k in I["roots"].items():
            if version:
                key = (task, int(r))
                if key not in vcache:
                    vcache[key] = root_version(Path(data) / "rec", cell, task, r)
                if vcache[key] != version:
                    continue
            try:
                E = json.loads((jd / f"rec_{int(k):05d}.json").read_text())
            except Exception:
                continue
            for e in E:
                tid = str(e.get("transition_id", "")); d = int(tid.split("d")[1].split("b")[0]) if "d" in tid else int(e.get("decision", 0)); j = int(tid.split("b")[1]) if "b" in tid else 0
                out.append((int(r), d, j, task, int(e.get("ticks") or 0) + int(e.get("settle_ticks") or 0)))
    return sorted(out, key=lambda t: (t[0], t[1], t[2], t[3]))


def cells_of(data):
    return sorted(p.name for p in (Path(data) / "br").glob("*") if p.is_dir())


def stats(a):
    tot_n = tot_s = 0; per = {}
    for c in cells_of(a.data):
        E = cell_entries(a.data, c, a.version); n = len(E); s = sum(e[4] for e in E); per[c] = dict(n=n, steps=s); tot_n += n; tot_s += s
    print(json.dumps(dict(cells=len(per), transitions=tot_n, sim_steps=tot_s, steps_per_transition=round(tot_s / max(1, tot_n), 1))))
    if a.out:
        Path(a.out).write_text(json.dumps(per, indent=0))


def match(a):
    """Coverage subset = the first --layer transitions per cell; ours = the longest prefix (same order) with at most the same simulated steps."""
    cov, ours = {}, {}; info = dict(layer=a.layer, version=a.version, cells=0, cov_n=0, cov_steps=0, ours_n=0, ours_steps=0, short_cells=[])
    for c in cells_of(a.cov):
        Ec = cell_entries(a.cov, c)[:a.layer]
        if not Ec:
            continue
        B = sum(e[4] for e in Ec); Eo = cell_entries(a.ours, c, a.version); acc = n = 0
        for e in Eo:
            if acc + e[4] > B:
                break
            acc += e[4]; n += 1
        if n == 0:
            continue
        if acc < 0.9 * B:
            info["short_cells"].append(c)                                                               # ours has less data than the budget allows
        cov[c] = dict(n=len(Ec), roots=sorted({(e[3], e[0]) for e in Ec})); ours[c] = dict(n=n, roots=sorted({(e[3], e[0]) for e in Eo[:n]}))
        info["cells"] += 1; info["cov_n"] += len(Ec); info["cov_steps"] += B; info["ours_n"] += n; info["ours_steps"] += acc
    OUT.mkdir(parents=True, exist_ok=True)
    for name, cells in (("cov", cov), ("ours", ours)):
        f = OUT / f"{name}_{a.tag}.json"; t = Path(str(f) + ".tmp"); t.write_text(json.dumps(dict(info=info, cells=cells))); os.replace(t, f)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in info.items()}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["stats", "match"]); ap.add_argument("--data"); ap.add_argument("--cov"); ap.add_argument("--ours")
    ap.add_argument("--version", default=None); ap.add_argument("--layer", type=int, default=500); ap.add_argument("--tag", default="L500"); ap.add_argument("--out", default=None); a = ap.parse_args()
    stats(a) if a.mode == "stats" else match(a)
