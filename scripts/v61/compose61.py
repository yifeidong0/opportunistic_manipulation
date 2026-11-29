"""Composition of all collected Phase 6.1 transitions (workstation data): per collection version (root's phase61.variant.collection_version;
absent = v1), per primitive family and per measured outcome class, and per-cell balance.
Outcome classes from the record's measured end state (no names):
  flip          support-face change (face_change)
  tilt_return   settled rotation >= 20 deg without face change and peak tilt >= 20 deg (pivot that falls back, rocking; rolling is not separated)
  yaw_large     settled rotation >= 20 deg, peak tilt < 20 deg (in-plane rotation)
  refine        settled rotation 5-20 deg
  push          rotation < 5 deg and COM displacement >= 2 cm
  small         rotation < 5 deg and displacement 0.5-2 cm
  none          rotation < 5 deg and displacement < 0.5 cm (includes no tool contact)
  python scripts/v61/compose61.py -> results/phase_6_1/compose61.json"""
import glob, json, collections
from pathlib import Path
import numpy as np
D = Path("results/phase_6_1/data"); ver_of = {}
for f in glob.glob(str(D / "rec" / "*" / "*" / "T61" / "root_*.json")):
    if f.endswith("_goal.json"):
        continue
    p = Path(f); R = json.loads(p.read_text()); ver_of[(p.parts[-4], p.parts[-3], int(R["root"]))] = ((R.get("phase61") or {}).get("variant") or {}).get("collection_version", "v1")


def cls(e):
    ef = e.get("effect") or {}; ang = float(ef.get("ang_settled") or 0); d = float(e.get("delta_end") or 0); tp = float(ef.get("tilt_peak") or 0)
    if e.get("face_change"):
        return "flip"
    if ang >= 20:
        return "tilt_return" if tp >= 20 else "yaw_large"
    if ang >= 5:
        return "refine"
    return "push" if d >= 0.02 else ("small" if d >= 0.005 else "none")


V = collections.Counter(); F = collections.defaultdict(collections.Counter); O = collections.defaultdict(collections.Counter); cell = collections.defaultdict(collections.Counter); contact = collections.Counter()
for rf in glob.glob(str(D / "br" / "*" / "*" / "j*" / "rec_*.json")):
    p = Path(rf); c, t = p.parts[-4], p.parts[-3]
    for e in json.loads(p.read_text()):
        if (e.get("branch") or {}).get("perturb_of"):
            continue
        v = ver_of.get((c, t, int(str(e["root"]).lstrip("r"))), "unknown"); V[v] += 1; F[v][e.get("family")] += 1; O[v][cls(e)] += 1; cell[c][v] += 1
        contact[(v, bool((e.get("effect") or {}).get("contact")))] += 1
n = sum(V.values()); out = dict(total=n, by_version=dict(V), family={v: dict(x) for v, x in F.items()}, outcome={v: dict(x) for v, x in O.items()}, per_cell={c: dict(x) for c, x in cell.items()}, contact={f"{k[0]}|{k[1]}": v for k, v in contact.items()})
Path("results/phase_6_1/compose61.json").write_text(json.dumps(out, indent=1))
vs = [v for v in ("v1", "v2", "v3", "unknown") if V[v]]
print(f"total transitions {n}"); print("by version: " + ", ".join(f"{v} {V[v]} ({V[v] / n:.1%})" for v in vs))
print("tool-object contact: " + ", ".join(f"{v} {contact[(v, True)] / max(1, V[v]):.1%}" for v in vs))
for name, T in (("outcome class", O), ("primitive family", F)):
    keys = sorted({k for v in vs for k in T[v]}, key=lambda k: -sum(T[v][k] for v in vs)); print(f"\n{name}".ljust(16) + "".join(v.rjust(16) for v in vs) + "all".rjust(16))
    for k in keys:
        print(str(k).ljust(15) + "".join(f"{T[v][k] / max(1, V[v]):8.1%} {T[v][k]:7d}" for v in vs) + f"{sum(T[v][k] for v in vs) / n:8.1%} {sum(T[v][k] for v in vs):7d}")
tot = np.array([sum(x.values()) for x in cell.values()]); v3 = np.array([x.get("v3", 0) for x in cell.values()])
print(f"\nper cell ({len(cell)} cells with data): total min {tot.min()} p10 {np.percentile(tot, 10):.0f} median {np.median(tot):.0f} p90 {np.percentile(tot, 90):.0f} max {tot.max()} (CV {tot.std() / tot.mean():.2f})")
print(f"per cell v3: min {v3.min()} p10 {np.percentile(v3, 10):.0f} median {np.median(v3):.0f} p90 {np.percentile(v3, 90):.0f} max {v3.max()}")
