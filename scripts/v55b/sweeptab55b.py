"""Phase 5.5b face-change share sweep at N = 20 000 (DECISIONS E20): offline held-out metrics of the sweep cells and closed-loop results on
Dev55 (72 trials per arm) and the placement panel (48), each arm against fixed references on matched trials (exact two-sided sign test on the
discordant pairs). Partial arms are tabulated as they stand and flagged.
  python3 scripts/v55b/sweeptab55b.py  -> results/phase_5_5b/analysis/sweep20k.json and sweep20k.md"""
import glob, json, os
from math import comb
from pathlib import Path

MG = Path("results/phase_5_5b/models/grid"); A = Path("results/phase_5_5b/analysis")
DEV = Path("results/phase_5_5/eval/dev55"); PANEL = Path("results/phase_5_5b/eval/panel/repose")
CELLS = ["f00_gnat_n20k", "f03_gnat_n20k", "f10_gnat_n20k", "f25_gnat_n20k", "f50_gnat_n20k"]
TASKS = ("reorient", "reposition", "repose")
DEV_REFS = ["PC_face_flip", "PC_face", "Bcomb2_all"]; PANEL_REFS = ["PL_pc_face_flip", "PL_pc_face", "PL_Bcomb2_all"]


def sign_p(a, b):
    n = a + b
    if n == 0:
        return None
    k = min(a, b); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def trials(d):
    out = {}
    for f in glob.glob(f"{d}/root_*.json"):
        s = Path(f).stem.split("_")[-1]
        if s.isdigit():
            r = json.loads(Path(f).read_text()); out[s] = dict(success=bool(r.get("success")), lost=bool(r.get("lost")))
    return out


def arm(dirs):
    T = {}
    for task, d in dirs:
        for k, v in trials(d).items():
            T[(task, k)] = v
    return T


def compare(X, Y):
    keys = [k for k in X if k in Y]; a = sum(X[k]["success"] and not Y[k]["success"] for k in keys); b = sum(Y[k]["success"] and not X[k]["success"] for k in keys)
    return dict(n=len(keys), arm=sum(X[k]["success"] for k in keys), ref=sum(Y[k]["success"] for k in keys), arm_only=a, ref_only=b, p_sign=sign_p(a, b))


def main():
    res = dict(offline={}, dev55={}, panel={})
    for c in CELLS:
        f = MG / c / "metrics.json"
        if not f.exists():
            continue
        m = json.loads(f.read_text()); nat = m["natural"]
        row = dict(composition=m["composition"], by_source=m["by_source"], shortfall=m["shortfall"], wall_s=m.get("wall_s"),
                   face_auroc=nat["detect"]["auroc"], face_ap=nat["detect"]["ap"], flip_recall=nat["detect"]["recall"], flip_precision=nat["detect"]["precision"],
                   face_right=nat["detect"]["face_right"], refine_rot_med=nat["refine"]["rot_med"], other_rot_med=nat["other"]["rot_med"], top1_recall=nat["top1_recall"])
        for nm in ("edge_val", "refine_val"):
            if nm in m:
                row[nm] = dict(face_ap=m[nm]["detect"]["ap"], face_auroc=m[nm]["detect"]["auroc"], face_right=m[nm]["detect"]["face_right"], refine_rot_med=m[nm]["refine"]["rot_med"])
        res["offline"][c] = row
    tags = ["S20_" + c.split("_")[0] for c in CELLS]
    refs_d = {r: arm([(t, DEV / t / r) for t in TASKS]) for r in DEV_REFS}
    for tg in tags + DEV_REFS:
        X = arm([(t, DEV / t / tg) for t in TASKS])
        if not X:
            continue
        row = dict(n=len(X), success=sum(v["success"] for v in X.values()), lost=sum(v["lost"] for v in X.values()), complete=len(X) == 72,
                   by_task={t: f'{sum(v["success"] for k, v in X.items() if k[0] == t)}/{sum(1 for k in X if k[0] == t)}' for t in TASKS})
        if tg in tags:
            row["vs"] = {r: compare(X, refs_d[r]) for r in DEV_REFS}
        res["dev55"][tg] = row
    refs_p = {r: arm([("repose", PANEL / r)]) for r in PANEL_REFS}
    for tg in ["PL_" + t for t in tags] + PANEL_REFS:
        X = arm([("repose", PANEL / tg)])
        if not X:
            continue
        row = dict(n=len(X), success=sum(v["success"] for v in X.values()), lost=sum(v["lost"] for v in X.values()), complete=len(X) == 48)
        if not tg in PANEL_REFS:
            row["vs"] = {r: compare(X, refs_p[r]) for r in PANEL_REFS if refs_p[r]}
        res["panel"][tg] = row
    t = A / "sweep20k.json.tmp"; t.write_text(json.dumps(res, indent=1)); os.replace(t, A / "sweep20k.json")
    L = ["# Face-change share sweep, N = 20 000 (rest drawn uniformly from non-face candidates)", "",
         "| Cell | Face / refine / other | Shortfall | Face AUROC | Face AP | Flip recall | Landing face right | Refinement err | Other err | Top-1 recall | Edge-val AP |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    fmt = lambda x, d=2: "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))
    for c, r in res["offline"].items():
        cp = r["composition"]; L.append(f'| {c} | {cp["face"]} / {cp["refine"]} / {cp["other"]} | {r["shortfall"] or "none"} | {fmt(r["face_auroc"])} | {fmt(r["face_ap"])} | {fmt(r["flip_recall"])} | {fmt(r["face_right"])} | {fmt(r["refine_rot_med"], 1)}° | {fmt(r["other_rot_med"], 1)}° | {fmt(r["top1_recall"])} | {fmt(r.get("edge_val", {}).get("face_ap"))} |')
    for name, key, refs in (("Dev55 closed loop (72 trials)", "dev55", DEV_REFS), ("Placement panel (48 trials)", "panel", PANEL_REFS)):
        L += ["", f"## {name}", "", "| Arm | Success | Lost | By task | " + " | ".join(f"vs {r} (arm-only / ref-only, p)" for r in refs) + " |", "|---|---|---|---|" + "---|" * len(refs)]
        for tg, r in res[key].items():
            vs = r.get("vs", {}); cols = [(f'{vs[x]["arm"]} vs {vs[x]["ref"]} of {vs[x]["n"]} ({vs[x]["arm_only"]} / {vs[x]["ref_only"]}, p {fmt(vs[x]["p_sign"], 3)})' if x in vs else "") for x in refs]
            L.append(f'| {tg}{"" if r["complete"] else " (partial)"} | {r["success"]}/{r["n"]} | {r["lost"]} | {" ".join(f"{k} {v}" for k, v in r.get("by_task", {}).items())} | ' + " | ".join(cols) + " |")
    t = A / "sweep20k.md.tmp"; t.write_text("\n".join(L) + "\n"); os.replace(t, A / "sweep20k.md"); print("\n".join(L))


if __name__ == "__main__":
    main()
