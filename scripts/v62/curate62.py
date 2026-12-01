"""Phase 6.2 common training set for Tables I, II and IV (docs/cross_effector_wm_6_2/EXECUTION_62.md section 1; DECISIONS_62 E18-E19):
one explicit list of training samples (cell, task, root, decision, candidate) used by EVERY model (outcome DiT, per-step DiT, PETS-style
ensemble, flow-matching, Diffusion Policy), so the comparison is on identical data.

Composition (user, 12-01): 50 % class A, 25 % class B, 25 % class C, defined from the measured outcome and the skill (no object / tool names):
  C  face change (support face differs after settling) or a pivot / flip skill (tpivot, hpivot, eflip5: table, fixture and edge pivots,
     including failed attempts and the second stage of a staged route)
  B  otherwise: yaw >= 15 deg about the vertical, yaw-arc skill, refinement proposal (post-flip / post-reorientation refinement, src *refine*),
     route preparation toward a fixture or the edge (seat, to_edge), or planar COM displacement >= 3 cm (reposition)
  A  otherwise: ordinary push / slide / poke with < 3 cm and < 15 deg, including contact approaches that do not move the object
Losses follow the skill rule (a lost push is A, a lost pivot is C). "Second tip" and "recovery" have no label in the data; they are inside C
through the pivot families.
Versions: v3 first, v2 only where v3 runs out (share capped by --v2-max), v1 never. All objects and combinations are kept; within a class the
quota is water-filled over combinations (each combination gives min(available, level)), so combinations differ but stay as balanced as the
data allow. Total = the largest value with the exact 50 / 25 / 25 split, v2 share <= --v2-max, and <= --max-total (training-time / memory cap).
  python scripts/v62/curate62.py scan  --out results/phase_6_2/curate/scan          (per-cell class / version counts; resumable, --part/--parts)
  python scripts/v62/curate62.py select ...   (hard 50 / 25 / 25 split; superseded by E27, kept for reference)
  python scripts/v62/curate62.py plan --scan results/phase_6_2/curate/scan --out results/phase_6_2/curate/plan.json   (E27: counts, discarded share, per-step subset k)
"""
import argparse, glob, json, os, sys
from pathlib import Path

import numpy as np

PRIMARY = ["v3"]; PIVOT = {"tpivot", "hpivot", "eflip5"}; PREP = {"seat", "to_edge"}; FRAC = dict(A=0.5, B=0.25, C=0.25)


def classify(y, cand):
    fam = str(y.get("family")); mode = int(y.get("mode", 0))
    if mode == 3 or fam in PIVOT:
        return "C"
    disp = float(np.linalg.norm(np.asarray(y["ce"], float)[:2] - np.asarray(y["com0"], float)[:2]))
    src = str((cand or {}).get("src", "")); tag = str((cand or {}).get("tag", ""))
    if mode == 2 or fam == "yawarc" or "refine" in src or "refine" in tag or fam in PREP or tag in PREP or disp >= 0.03:
        return "B"
    return "A"


def root_info(rec_dir, cell, task, r):
    """version, and per decision the candidate dicts in valid order (index j of the shard rows)."""
    f = Path(rec_dir) / cell / task / "T61" / f"root_{int(r):03d}.json"
    R = json.loads(f.read_text()); ver = ((R.get("phase61") or {}).get("variant") or {}).get("collection_version") or "v1"
    cands = {}
    if R.get("record"):
        z = np.load(f.parent / R["record"])
        for dec in R.get("decisions", []):
            d = int(dec["decision"]); k = f"d{d}/valid"
            if k in z.files:
                cands[d] = [dec["cands"][int(i)] for i in z[k]]
    return ver, cands


def scan(a):
    import torch
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); cells = sorted(Path(f).stem for f in glob.glob(str(Path(a.shards) / "*.pt")))
    if a.cells:
        cells = [c for c in cells if c in set(a.cells.split(","))]
    for c in cells[a.part::a.parts]:
        o = out / f"{c}.json"
        if o.exists():
            continue
        S = torch.load(Path(a.shards) / f"{c}.pt", weights_only=False); Y = S["Y"]; info = {}; rows = []
        for y in Y:
            key = (y["task"], int(y["root"]))
            if key not in info:
                try:
                    info[key] = root_info(a.rec, c, *key)
                except Exception:
                    info[key] = ("missing", {})
            ver, cands = info[key]; cl = cands.get(int(y["d"]), []); cand = cl[int(y["j"])] if int(y["j"]) < len(cl) else None
            rows.append([y["task"], int(y["root"]), int(y["d"]), int(y["j"]), ver, classify(y, cand)])
        rows.sort(key=lambda t: (t[1], t[2], t[3], t[0])); t = o.with_suffix(".tmp"); t.write_text(json.dumps(dict(cell=c, system=S.get("system"), rows=rows))); os.replace(t, o)
        print(c, len(rows), flush=True)
    print("SCAN62_DONE", a.part, flush=True)


def waterfill(avail, Q):
    """level L with sum(min(n_c, L)) = Q (integer, deterministic); returns {cell: take}."""
    if Q <= 0:
        return {c: 0 for c in avail}
    tot = sum(avail.values())
    if Q >= tot:
        return dict(avail)
    lo, hi = 0, max(avail.values())
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if sum(min(n, mid) for n in avail.values()) <= Q:
            lo = mid
        else:
            hi = mid - 1
    take = {c: min(n, lo) for c, n in avail.items()}; rest = Q - sum(take.values())
    for c in sorted(avail, key=lambda c: (-(avail[c] - take[c]), c)):
        if rest <= 0:
            break
        if avail[c] > take[c]:
            take[c] += 1; rest -= 1
    return take


def plan(R, Q):
    """per class quota (exact split), water-filled over cells on v3-first ordered rows; returns selection and its v2 share."""
    sel = {}; n2 = 0; n = 0
    for k, fr in FRAC.items():
        qk = int(round(Q * fr)); avail = {c: len(R[c][k]) for c in R}; take = waterfill(avail, qk)
        for c, m in take.items():
            if m:
                rows = R[c][k][:m]; sel.setdefault(c, []).extend(rows); n2 += sum(1 for r in rows if r[4] != PRIMARY[0]); n += m
    return sel, (n2 / max(1, n)), n


def select(a):
    R = {}; sysof = {}; PRIMARY[0] = a.versions.split(",")[0]                                     # share cap applies to every version but the first
    for f in sorted(glob.glob(str(Path(a.scan) / "*.json"))):
        D = json.loads(Path(f).read_text()); c = D["cell"]; sysof[c] = D.get("system") or c.split("_")[-1]; R[c] = {k: [] for k in FRAC}
        rows = [r for r in D["rows"] if r[4] in a.versions.split(",")]
        for v in a.versions.split(","):                                                               # --versions order = priority (default v3 first, then v2)
            for r in rows:
                if r[4] == v:
                    R[c][r[5]].append(r)
    cap = min(sum(len(R[c][k]) for c in R) / fr for k, fr in FRAC.items())
    if a.max_total:
        cap = min(cap, a.max_total)
    lo, hi = 0, int(cap)
    while lo < hi:                                                                                    # largest total with v2 share <= v2_max
        mid = (lo + hi + 1) // 2
        if plan(R, mid)[1] <= a.v2_max + 1e-9:
            lo = mid
        else:
            hi = mid - 1
    sel, sh2, n = plan(R, lo)
    by = lambda f: {k: sum(1 for c in sel for r in sel[c] if f(c, r) == k) for k in sorted({f(c, r) for c in sel for r in sel[c]})}
    per_cell = sorted(len(v) for v in sel.values())
    info = dict(total=n, v2_share=round(sh2, 4), classes=by(lambda c, r: r[5]), versions=by(lambda c, r: r[4]), objects=by(lambda c, r: sysof[c]),
                cells=len(sel), per_cell=dict(min=per_cell[0], median=per_cell[len(per_cell) // 2], max=per_cell[-1]) if per_cell else {},
                available={k: sum(len(R[c][k]) for c in R) for k in FRAC}, rule="A 50 / B 25 / C 25; v3 first, v2 <= %.2f; water-filled per class" % a.v2_max,
                max_total=a.max_total, versions_allowed=a.versions)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); t = Path(str(out) + ".tmp")
    t.write_text(json.dumps(dict(info=info, cells={c: [r[:4] for r in sel[c]] for c in sorted(sel)}))); os.replace(t, out)
    print(json.dumps(info, indent=1))


def plan_set(a):
    """E27 training set (user 12-01, replaces the hard 50 / 25 / 25 split): every v3 + v2 sample of both machines for the outcome models,
    input-side weights at training time (train62); per-step subset = workstation roots with sha256(cell|task|root) % 10000 < k, k chosen so
    that the subset has about --step-rows samples (per-step tick budget of the 11-29 run: 22 M ticks, about 0.85 M episodes)."""
    import hashlib
    tot = {}; ws = 0; per_obj = {}
    for f in sorted(glob.glob(str(Path(a.scan) / "*.json"))):
        D = json.loads(Path(f).read_text()); o = D.get("system") or D["cell"].split("_")[-1]
        for t, r, d, j, v, cl in D["rows"]:
            m = "W" if int(r) >= 50000 else "L"; tot[(m, v)] = tot.get((m, v), 0) + 1
            if v in ("v3", "v2"):
                per_obj[o] = per_obj.get(o, 0) + 1
                if m == "W":
                    ws += 1
    used = sum(n for (m, v), n in tot.items() if v in ("v3", "v2")); allr = sum(tot.values())
    k = int(round(min(10000, a.step_rows / max(1, ws) * 10000)))
    info = dict(rows={f"{m}_{v}": n for (m, v), n in sorted(tot.items())}, used_v3_v2=used, all_rows=allr, discarded_share=round(1 - used / max(1, allr), 4),
                workstation_v3_v2=ws, step_rows_target=a.step_rows, step_subset_k=k, step_rows_expected=int(ws * k / 10000), objects=len(per_obj),
                min_object_rows=min(per_obj.values()) if per_obj else 0)
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); t = Path(str(out) + ".tmp"); t.write_text(json.dumps(info, indent=1)); os.replace(t, out)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["scan", "select", "plan"]); ap.add_argument("--shards", default="results/phase_6_1/shards")
    ap.add_argument("--rec", default="results/phase_6_1/data/rec"); ap.add_argument("--out", default="results/phase_6_2/curate/scan"); ap.add_argument("--cells", default=None)
    ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1); ap.add_argument("--scan", default="results/phase_6_2/curate/scan")
    ap.add_argument("--max-total", type=int, default=None); ap.add_argument("--v2-max", type=float, default=0.3); ap.add_argument("--versions", default="v3,v2")
    ap.add_argument("--step-rows", type=int, default=940000)
    a = ap.parse_args(); dict(scan=scan, select=select, plan=plan_set)[a.mode](a)
