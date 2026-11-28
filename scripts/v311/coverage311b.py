"""Phase 3.11 coverage search v2 (for the confirmation of a repaired pool on a fresh smoke sample; GATES_311 amendment A3). The search,
criteria, judge and fresh-scene verification are coverage311.search, source-forked at import with asserted replacements (coverage311.py is
not edited while its queue runs) and these changes, identical for every pool:
  * per-node budget: at most NMAX = 18 candidates executed per node, chosen round-robin over proposal groups (family:tag) in a seeded order,
    so that large pools do not exhaust the execution cap at shallow depth;
  * diversity-preserving beam: B = 3 children kept per depth, first the best child of each distinct (resting face, near-edge) key
    (near-edge = footprint within 4 cm of the edge), then by score (goal face, rotation error); a preparation move that brings the object to
    the edge without reducing the error therefore survives one level;
  * the pool 'new2' (phase311/prims311b.pool_v2: + transport to the edge, edge flip v5 with yaw alignment) is available; every candidate
    of every pool executes through exec311.run_prim_full (same executors; full record schema; 800-tick cap for the long edge flip).
Output: results/phase_3_11/coverage/<manifest stem>/<pool>_s2/<cell>.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v311/coverage311b.py --pool new2 --cells ... [--manifest ...]"""
import argparse, inspect, json, sys, textwrap
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.phase311 import prims311 as P, prims311b as P2

from opportunistic_play.phase311 import exec311 as X
P.pool = P2.pool_v2; P.make_prim = X.make_prim
P.run_prim = lambda env, u_env, geom, obj, bx, uu, saved=None, log=True: X.run_prim_full(env, u_env, geom, obj, bx, uu, saved, log=log, max_ticks=800)
NMAX = 18
_src = textwrap.dedent(inspect.getsource(C.search))
REPL = [
    ("""                cands, st = P.pool(pl, mm, agg, rng, kind=pool_kind); nodes.append(dict(nid=nd["nid"], depth=nd["depth"], n_cands=len(cands), stats=st, j=nd["j"]))""",
     """                cands, st = P.pool(pl, mm, agg, rng, kind=pool_kind); n_pool = len(cands); cands = _subsample(cands, rng); nodes.append(dict(nid=nd["nid"], depth=nd["depth"], n_cands=len(cands), n_pool=n_pool, stats=st, j=nd["j"]))"""),
    ("""                    gq = r["graph"]; jj = J(gq["q2"], gq["p2"], (r.get("end") or {}).get("v", [0, 0, 0]), (r.get("end") or {}).get("w", [0, 0, 0])); dur = nd["dur"] + int(r["charged"])""",
     """                    gq = r["graph"]; jj = J(gq["q2"], gq["p2"], (r.get("end") or {}).get("v", [0, 0, 0]), (r.get("end") or {}).get("w", [0, 0, 0])); dur = nd["dur"] + int(r["charged"]); jj["near_edge"] = _near_edge(obj, gq["q2"], gq["p2"])"""),
    ("""                if ch["j"]["face"] not in seen:
                    fr.append(ch); seen.add(ch["j"]["face"])""",
     """                if (ch["j"]["face"], ch["j"].get("near_edge")) not in seen:
                    fr.append(ch); seen.add((ch["j"]["face"], ch["j"].get("near_edge")))"""),
]
for a, b in REPL:
    assert _src.count(a) == 1, f"coverage311b: anchor not found once: {a[:70]!r}"
    _src = _src.replace(a, b)
_src = _src.replace("def search(", "def search2(", 1)


def _subsample(cands, rng):
    if len(cands) <= NMAX:
        return cands
    groups = {}
    for c in cands:
        groups.setdefault(c[0]["family"] + ":" + str(c[0].get("tag")), []).append(c)
    keys = sorted(groups); rng.shuffle(keys); out = []; i = 0
    while len(out) < NMAX and any(groups.values()):
        k = keys[i % len(keys)]
        if groups[k]:
            out.append(groups[k].pop(0))
        i += 1
    return out


def _near_edge(obj, q, p):
    import numpy as np
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.phase310.edge310 import EDGE_Y
    V = obj.world_vertices(wxyz_to_R(q), np.asarray(p, float)); return bool(float(V[:, 1].min()) - EDGE_Y <= 0.04)


ns = dict(C.__dict__, _subsample=_subsample, _near_edge=_near_edge); exec(compile(_src, f"{C.__file__} [coverage311b fork]", "exec"), ns); search2 = ns["search2"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pool", required=True, choices=("old", "new", "new2")); ap.add_argument("--cells", nargs="*", default=[]); ap.add_argument("--cells-file", default=None); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json")
    ap.add_argument("--B", type=int, default=3); ap.add_argument("--D", type=int, default=4); ap.add_argument("--V", type=int, default=3); ap.add_argument("--max-exec", type=int, default=220); ap.add_argument("--out", default="results/phase_3_11/coverage"); a = ap.parse_args()
    man = json.loads(Path(a.manifest).read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}; ids = list(a.cells) + ([l.strip() for l in open(a.cells_file) if l.strip()] if a.cells_file else []); tag = Path(a.manifest).stem.replace("_manifest", "")
    for i in ids:
        f = Path(a.out) / tag / f"{a.pool}_s2" / f"{i}.json"
        if f.exists():
            continue
        r = search2(cells[i], man, a.pool, a.B, a.D, a.V, a.max_exec, f)
        print(f"[cov311b {a.pool}] {i} {cells[i]['kind']} {cells[i]['region']} status={r['status']} claimed={r.get('claimed')} covered={r.get('covered')} exec={r.get('n_exec')} search_ticks={r.get('charged_search')} route={r.get('covered_route')} {r.get('wall_s')}s", flush=True)


if __name__ == "__main__":
    main()
