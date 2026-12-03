"""Phase 6.2 Table III data (E3.2 / E3.3; DECISIONS_62 E46, E55): equal-simulation-budget subsets of coverage-driven play and of our
counterfactual play, per training combination, and outcome-model shards of exactly those transitions.

Budget unit and accounting as scripts/v62/budget62.py (simulated control steps = ticks + settle_ticks of every recorded skill rollout).
Per combination c and level L in {100, 200, 300} (units of ours' transitions, BUDGET62_ours500.json: BUD[c] steps = 500 of ours' transitions):
  cap(c, L)   = L / 500 x BUD[c] steps; coverage stopped early (E55) so a combination may hold less than cap(c, 300): then all of it is used
  coverage    = coverage transitions of BOTH machines (results/phase_6_2/cov/data = laptop, results/phase_6_2/cov_ws/data = workstation copy) in
                collection-time order (mtime of the root record, then root, decision, branch, task), the longest prefix with steps <= cap
  ours        = v3 counterfactual-play transitions (results/phase_6_1/data, budget62 order: root, decision, branch, task), the longest prefix
                with steps <= the coverage subset's steps (same simulation budget per combination)
Shards: both schemes are built with scripts/v62/shard62.py --min-ok 1 (every recorded transition kept) from a symlinked copy holding only the
roots each scheme uses at L300, then filtered to the exact transition keys (task, root, d, j) of every level.
  python scripts/v62/tab3_62.py subsets --part k --parts n     -> results/phase_6_2/tab3/subsets/<cell>.json   (resumable per cell)
  python scripts/v62/tab3_62.py links                          -> results/phase_6_2/tab3/src/{cov,ours}/data/rec/... (symlinks)
  python scripts/v62/tab3_62.py shards --scheme cov|ours --part k --parts n   -> results/phase_6_2/tab3/full/<scheme>/<cell>.pt (shard62)
  python scripts/v62/tab3_62.py filter                         -> results/phase_6_2/tab3/shards/<scheme>_L<level>/<cell>.pt + summary.json
Goal-free play (E71; L100 only, own files): gf-ready (exit 0 when all budgets are on disk) -> gf-subsets [--part k --parts n] -> gf-links ->
  shards --scheme gf -> gf-filter (tab3/subsets_gf, src/gf, full/gf, shards/gf_L100, summary_gf.json); TAB3_OUT=<dir> for smoke tests."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v62")
import budget62 as BG

COV = [Path("results/phase_6_2/cov/data"), Path("results/phase_6_2/cov_ws/data")]; OURS = Path("results/phase_6_1/data")
OUT = Path(os.environ.get("TAB3_OUT", "results/phase_6_2/tab3")); LEVELS = (100, 200, 300)
BJ = json.loads(Path("docs/cross_effector_wm_6_2/BUDGET62_ours500.json").read_text()); BUD = BJ["budget"]; BUD_N = int(BJ.get("info", {}).get("n", 500))
CELLS = sorted(json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"])


def atomic_json(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True); t = Path(str(p) + ".tmp"); t.write_text(json.dumps(obj)); os.replace(t, p)


def entries(dirs, cell, version=None, by_time=False):
    """[(order key, task, root, d, j, steps, data dir index)] of every recorded transition of a cell over the given data directories."""
    out = []
    for k, d in enumerate(dirs):
        if not (d / "br" / cell).exists():
            continue
        mt = {}
        for r, dd, j, task, s in BG.cell_entries(d, cell, version):
            if by_time:
                if (task, r) not in mt:
                    f = d / "rec" / cell / task / "T61" / f"root_{int(r):03d}.json"; mt[(task, r)] = f.stat().st_mtime if f.exists() else 0.0
                key = (mt[(task, r)], r, dd, j, task)
            else:
                key = (r, dd, j, task)
            out.append((key, task, int(r), int(dd), int(j), int(s), k))
    return sorted(out)


def prefix(E, cap):
    acc = 0; keep = []
    for e in E:
        if acc + e[5] > cap:
            break
        acc += e[5]; keep.append(e)
    return keep, acc


def subsets(a):
    cells = CELLS[a.part::a.parts]; t0 = time.time(); nd = 0
    for c in cells:
        f = OUT / "subsets" / f"{c}.json"
        if f.exists():
            continue
        Ec = entries(COV, c, by_time=True); Eo = entries([OURS], c, version="v3"); res = dict(cell=c, budget=BUD[c], cov_total_steps=sum(e[5] for e in Ec), levels={})
        for L in LEVELS:
            kc, sc = prefix(Ec, L / BUD_N * BUD[c]); ko, so = prefix(Eo, sc)
            res["levels"][str(L)] = dict(cov_n=len(kc), cov_steps=sc, ours_n=len(ko), ours_steps=so, short=bool(so < 0.9 * sc),
                                         cov=[[e[1], e[2], e[3], e[4], e[6]] for e in kc], ours=[[e[1], e[2], e[3], e[4], e[6]] for e in ko])
        atomic_json(f, res); nd += 1
        if nd % 20 == 0:
            print(time.strftime("%H:%M:%S"), "subsets", nd, "/", len(cells), round(time.time() - t0), "s", flush=True)
    print("TAB3_SUBSETS_DONE part", a.part, nd, "cells", round(time.time() - t0), "s", flush=True)


def links(a):
    n = {"cov": 0, "ours": 0}
    for c in CELLS:
        S = json.loads((OUT / "subsets" / f"{c}.json").read_text())["levels"]["300"]
        for scheme, dirs in (("cov", COV), ("ours", [OURS])):
            for task, r, d, j, k in {(e[0], e[1], 0, 0, e[4]) for e in S[scheme]}:
                src = dirs[k] / "rec" / c / task / "T61"; dst = OUT / "src" / scheme / "data" / "rec" / c / task / "T61"; dst.mkdir(parents=True, exist_ok=True)
                for p in src.glob(f"root_{int(r):03d}*"):
                    q = dst / p.name
                    if not q.exists():
                        q.symlink_to(p.resolve()); n[scheme] += 1
                m = src / "manifest.json"
                if m.exists() and not (dst / "manifest.json").exists():
                    (dst / "manifest.json").symlink_to(m.resolve())
    print("TAB3_LINKS_DONE", n, flush=True)


def shards(a):
    cells = CELLS[a.part::a.parts]; root = OUT / "src" / a.scheme
    cmd = [sys.executable, "scripts/v62/shard62.py", "--root", str(root), "--out", str(OUT / "full" / a.scheme), "--min-ok", "1", "--cells", ",".join(cells)]
    print(" ".join(cmd[:8]), "...", len(cells), "cells", flush=True); sys.exit(subprocess.run(cmd).returncode)


def filt(a):
    import numpy as np
    import torch
    summ = {}
    for scheme in ("cov", "ours"):
        for L in LEVELS:
            tot = dict(cells=0, samples=0, keys=0, steps=0)
            for c in CELLS:
                S = json.loads((OUT / "subsets" / f"{c}.json").read_text())["levels"][str(L)]; keys = {(e[0], int(e[1]), int(e[2]), int(e[3])) for e in S[scheme]}
                tot["keys"] += len(keys); tot["steps"] += S[f"{scheme}_steps"]; fs = OUT / "full" / scheme / f"{c}.pt"
                if not keys or not fs.exists():
                    continue
                D = torch.load(fs, weights_only=False); idx = [i for i, y in enumerate(D["Y"]) if (y["task"], int(y["root"]), int(y["d"]), int(y["j"])) in keys]
                if not idx:
                    continue
                o = dict(cell=D["cell"], system=D["system"], grasp=D["grasp"], X=D["X"][idx], Y=[D["Y"][i] for i in idx], fix=D["fix"][idx], phys=D["phys"][idx],
                         source=D["source"][idx], n=len(idx), sig=f"tab3_{scheme}_L{L}")
                p = OUT / "shards" / f"{scheme}_L{L}" / f"{c}.pt"; p.parent.mkdir(parents=True, exist_ok=True); t = Path(str(p) + ".tmp"); torch.save(o, t); os.replace(t, p)
                tot["cells"] += 1; tot["samples"] += len(idx)
            summ[f"{scheme}_L{L}"] = tot; print(scheme, L, tot, flush=True)
    atomic_json(OUT / "summary.json", dict(time=time.strftime("%Y-%m-%d %H:%M"), levels=list(LEVELS), summary=summ)); print("TAB3_FILTER_DONE", flush=True)


# ---- goal-free play (E71, user 12-03): third scheme at L100 only; its own files, the cov / ours subsets above are never rewritten ----
GF = [Path("results/phase_6_2/gf/data"), Path("results/phase_6_2/gf_lap/data")]; GFL = 100       # workstation share, laptop share (rsynced copy)


def gf_subsets(a):
    """results/phase_6_2/tab3/subsets_gf/<cell>.json: collection-time order, longest prefix with steps <= cap(c, 100) (the cov_L100 rule)."""
    nd = 0
    for c in CELLS[a.part::a.parts]:
        f = OUT / "subsets_gf" / f"{c}.json"
        if f.exists():
            continue
        E = entries(GF, c, by_time=True); k, st = prefix(E, GFL / BUD_N * BUD[c])
        atomic_json(f, dict(cell=c, budget=BUD[c], gf_total_steps=sum(e[5] for e in E), levels={str(GFL): dict(gf_n=len(k), gf_steps=st, gf=[[e[1], e[2], e[3], e[4], e[6]] for e in k])})); nd += 1
    print("TAB3_GF_SUBSETS_DONE part", a.part, nd, "cells", flush=True)


def gf_links(a):
    n = 0
    for c in CELLS:
        f = OUT / "subsets_gf" / f"{c}.json"
        if not f.exists():
            continue
        for task, r, k in {(e[0], e[1], e[4]) for e in json.loads(f.read_text())["levels"][str(GFL)]["gf"]}:
            src = GF[k] / "rec" / c / task / "T61"; dst = OUT / "src" / "gf" / "data" / "rec" / c / task / "T61"; dst.mkdir(parents=True, exist_ok=True)
            for p in list(src.glob(f"root_{int(r):03d}*")) + [src / "manifest.json"]:
                q = dst / p.name
                if p.exists() and not q.exists():
                    q.symlink_to(p.resolve()); n += 1
    print("TAB3_GF_LINKS_DONE", n, flush=True)


def gf_filter(a):
    import torch
    tot = dict(cells=0, samples=0, keys=0, steps=0, subset_files=0)
    for c in CELLS:
        f = OUT / "subsets_gf" / f"{c}.json"
        if not f.exists():
            continue
        S = json.loads(f.read_text())["levels"][str(GFL)]; keys = {(e[0], int(e[1]), int(e[2]), int(e[3])) for e in S["gf"]}
        tot["subset_files"] += 1; tot["keys"] += len(keys); tot["steps"] += S["gf_steps"]; fs = OUT / "full" / "gf" / f"{c}.pt"
        if not keys or not fs.exists():
            continue
        D = torch.load(fs, weights_only=False); idx = [i for i, y in enumerate(D["Y"]) if (y["task"], int(y["root"]), int(y["d"]), int(y["j"])) in keys]
        if not idx:
            continue
        o = dict(cell=D["cell"], system=D["system"], grasp=D["grasp"], X=D["X"][idx], Y=[D["Y"][i] for i in idx], fix=D["fix"][idx], phys=D["phys"][idx], source=D["source"][idx], n=len(idx), sig=f"tab3_gf_L{GFL}")
        p = OUT / "shards" / f"gf_L{GFL}" / f"{c}.pt"; p.parent.mkdir(parents=True, exist_ok=True); t = Path(str(p) + ".tmp"); torch.save(o, t); os.replace(t, p)
        tot["cells"] += 1; tot["samples"] += len(idx)
    atomic_json(OUT / "summary_gf.json", dict(time=time.strftime("%Y-%m-%d %H:%M"), summary={f"gf_L{GFL}": tot})); print("gf", GFL, tot, "TAB3_GF_FILTER_DONE", flush=True)


def gf_ready(a):
    """Exit 0 when every combination holds its L100 budget on disk (both shares) or is listed in an inactive.json; prints the shortfall."""
    short = []; ina = set()
    for d in GF:
        p = d.parent / "inactive.json"; ina |= set(json.loads(p.read_text())) if p.exists() else set()
    for c in CELLS:
        st = sum(s for d in GF for *_, s in BG.cell_entries(d, c))
        if st < GFL / BUD_N * BUD[c] and c not in ina:
            short.append(c)
    print("gf-ready: cells below the L100 budget", len(short), "of", len(CELLS), short[:5], flush=True); sys.exit(1 if short else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["subsets", "links", "shards", "filter", "gf-subsets", "gf-links", "gf-filter", "gf-ready"]); ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--parts", type=int, default=1); ap.add_argument("--scheme", choices=["cov", "ours", "gf"], default="cov"); a = ap.parse_args()
    {"subsets": subsets, "links": links, "shards": shards, "filter": filt, "gf-subsets": gf_subsets, "gf-links": gf_links, "gf-filter": gf_filter, "gf-ready": gf_ready}[a.mode](a)
