"""Per-transition statistics of the collected Phase 6.1 data: face change, fixture contact, object lost off the table, by source / fixture / size."""
import glob, json, collections
from pathlib import Path
import numpy as np
EDGE_Y = -0.22
CELLS = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]
rows = []
for ix in sorted(glob.glob("results/phase_6_1/data/br/*/*/j*/index.json")):
    jd = Path(ix).parent; I = json.loads(Path(ix).read_text()); c = jd.parent.parent.name; task = jd.parent.name
    for r, k in I["roots"].items():
        rf = Path(f"results/phase_6_1/data/rec/{c}/{task}/T61/root_{int(r):03d}.json")
        if not rf.exists() or not (jd / f"sc_{k:05d}.npz").exists():
            continue
        v = json.loads(rf.read_text())["phase61"]["variant"]; recs = json.loads((jd / f"rec_{k:05d}.json").read_text()); z = np.load(jd / f"sc_{k:05d}.npz")
        for e in recs:
            if (e.get("branch") or {}).get("perturb_of"):
                continue
            t = e["traj"]; tok = z[f"{t}/tokens"]; p = z[f"{t}/cube_p"]
            fxc = bool((tok[:, 2, 0] > 0).any()) and v["fixture"]["kind"] != "none"; lost = bool(p[-1, 1] < EDGE_Y or p[-1, 2] < -0.02)
            rows.append(dict(ver=v.get("collection_version", "v1"), size=(v["start"].get("size_class") or "?"), bsrc=(e.get("branch") or {}).get("src"), obj=CELLS[c]["object"], src=v.get("source_eff", v["source"]), fx=v["fixture"]["kind"], rad=v["start"]["footprint_radius_m"], fc=bool(e.get("face_change")), fxc=fxc, lost=lost, fam=e.get("family")))
n = len(rows); print("transitions", n)
def tab(key):
    g = collections.defaultdict(list)
    for x in rows: g[key(x)].append(x)
    for k in sorted(g, key=str):
        L = g[k]; m = len(L); fc = sum(x["fc"] for x in L); print(f"  {str(k):14s} n={m:6d}  face_change {fc:5d} ({100*fc/m:4.1f}%)  fixture_contact {sum(x['fxc'] for x in L):5d}  face_change_with_fixture_contact {sum(x['fc'] and x['fxc'] for x in L):4d}  lost {sum(x['lost'] for x in L):4d} ({100*sum(x['lost'] for x in L)/m:4.1f}%)")
import sys
TALL = {"rail20", "wall40"}
for ver in ("v1", "v2"):
    R_ = [x for x in rows if x["ver"] == ver]; m = len(R_)
    if not m: continue
    big = [x for x in R_ if x["size"] == "large"]; e = [x for x in R_ if x["src"] == "edge"]
    print(f"== {ver}: {m} transitions")
    print(f"  face change {sum(x['fc'] for x in R_)/m:.1%} | face change + fixture contact {sum(x['fc'] and x['fxc'] for x in R_)/m:.1%} | hpivot {sum(x['fam']=='hpivot' for x in R_)/m:.1%} | eflip5 {sum(x['fam']=='eflip5' for x in R_)/m:.1%}")
    print(f"  lost all {sum(x['lost'] for x in R_)/m:.2%} | lost edge source {sum(x['lost'] for x in e)/max(1,len(e)):.2%} (n={len(e)}) | fixture > 1.5 cm {sum(x['fx'] in TALL for x in R_)/m:.1%}")
    if big: print(f"  large objects: n={len(big)}, to_edge {sum(x['bsrc']=='v2_to_edge' for x in big)/len(big):.1%}, eflip5 with face change {sum(x['fam']=='eflip5' and x['fc'] for x in big)/len(big):.1%}")
    print("  v2-added candidates recorded:", {k: sum(x['bsrc'] == k for x in R_) for k in ("v2_hpivot", "v2_seat", "v2_to_edge")})
if "--versions-only" in sys.argv: sys.exit()
print("by source"); tab(lambda x: x["src"])
print("by fixture"); tab(lambda x: x["fx"])
print("by footprint radius"); tab(lambda x: "r<4cm" if x["rad"] < 0.04 else ("4-6cm" if x["rad"] < 0.06 else "r>=6cm"))
print("edge source by radius"); g = [x for x in rows if x["src"] == "edge"]; rows_b = rows; rows = g; tab(lambda x: "r<4cm" if x["rad"] < 0.04 else ("4-6cm" if x["rad"] < 0.06 else "r>=6cm")); rows = rows_b
C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]
print("by object (all sources)"); tab(lambda x: x["obj"][:22])
rows = [x for x in rows_b if x["src"] == "edge"]; print("edge source by object"); tab(lambda x: x["obj"][:22])
