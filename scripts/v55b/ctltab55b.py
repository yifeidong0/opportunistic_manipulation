"""Phase 5.5b attribution controls (DECISIONS E23): offline held-out metrics and closed-loop results of the control arms and the chosen N = 10 000
grid cell against PC_face_flip, PC_face, B-combined and S20_f25 on matched trials (exact two-sided sign test on discordant pairs), with the
retrain difference |C_plan_s1 - PC_face_flip| that the reading rule uses.  python3 scripts/v55b/ctltab55b.py -> analysis/ctl55b.{json,md}"""
import json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v55b")
from sweeptab55b import A, DEV, PANEL, TASKS, arm, compare

CTL = ["C_all", "C_plan_s1", "C_plan_u", "S20p_f25"]
pick = json.loads((A / "grid_pick.json").read_text())["pick"] if (A / "grid_pick.json").exists() else None
ARMS = CTL + ([f"G10_{pick}"] if pick else [])
DEV_REFS = ["PC_face_flip", "PC_face", "Bcomb2_all", "S20_f25"]; PANEL_REFS = ["PL_" + r if not r.startswith("PL_") else r for r in ["pc_face_flip", "pc_face", "Bcomb2_all", "S20_f25"]]


def offline(path):
    if not path.exists():
        return None
    m = json.loads(path.read_text()); nat = m["natural"]
    return dict(n=m["n"], composition=m["composition"], by_source=m["by_source"], face_auroc=nat["detect"]["auroc"], face_ap=nat["detect"]["ap"], flip_recall=nat["detect"]["recall"],
                face_right=nat["detect"]["face_right"], refine_rot_med=nat["refine"]["rot_med"], other_rot_med=nat["other"]["rot_med"], top1_recall=nat["top1_recall"], regret_mean=nat["regret_mean"],
                edge_val_ap=m["edge_val"]["detect"]["ap"] if "edge_val" in m else None)


def main():
    res = dict(offline={}, dev55={}, panel={}, grid_pick=pick)
    for t in CTL:
        res["offline"][t] = offline(Path(f"results/phase_5_5b/models/ctl/{t}/metrics.json"))
    if pick:
        res["offline"][f"G10_{pick}"] = offline(Path(f"results/phase_5_5b/models/grid/{pick}/metrics.json"))
    res["offline"]["S20_f25 (reference)"] = offline(Path("results/phase_5_5b/models/grid/f25_gnat_n20k/metrics.json"))
    refs_d = {r: arm([(t, DEV / t / r) for t in TASKS]) for r in DEV_REFS}
    for tg in ARMS + DEV_REFS:
        X = arm([(t, DEV / t / tg) for t in TASKS])
        if not X:
            continue
        row = dict(n=len(X), success=sum(v["success"] for v in X.values()), lost=sum(v["lost"] for v in X.values()), complete=len(X) == 72,
                   by_task={t: f'{sum(v["success"] for k, v in X.items() if k[0] == t)}/{sum(1 for k in X if k[0] == t)}' for t in TASKS})
        if tg in ARMS:
            row["vs"] = {r: compare(X, refs_d[r]) for r in DEV_REFS if refs_d[r]}
        res["dev55"][tg] = row
    refs_p = {r: arm([("repose", PANEL / r)]) for r in PANEL_REFS}
    for tg in ["PL_" + t for t in ARMS] + PANEL_REFS:
        X = arm([("repose", PANEL / tg)])
        if not X:
            continue
        row = dict(n=len(X), success=sum(v["success"] for v in X.values()), lost=sum(v["lost"] for v in X.values()), complete=len(X) == 48)
        if tg not in PANEL_REFS:
            row["vs"] = {r: compare(X, refs_p[r]) for r in PANEL_REFS if refs_p[r]}
        res["panel"][tg] = row
    d = res["dev55"]
    if "C_plan_s1" in d and d["C_plan_s1"]["complete"]:
        res["retrain_diff_dev55"] = abs(d["C_plan_s1"]["success"] - d["PC_face_flip"]["success"])
    t = A / "ctl55b.json.tmp"; t.write_text(json.dumps(res, indent=1)); os.replace(t, A / "ctl55b.json")
    fmt = lambda x, k=2: "–" if x is None else (f"{x:.{k}f}" if isinstance(x, float) else str(x))
    L = ["# Attribution controls for the face-share sweep (DECISIONS E23)", "", f"Chosen N = 10 000 grid cell (PLAN_55b_DATA rule): {pick or 'pending'}. Retrain difference |C_plan_s1 − PC_face_flip| on Dev55: {res.get('retrain_diff_dev55', 'pending')} trials.", "",
         "| Model | N | Face / refine / other | Old / T1flip / edge / refine sources | Face AUROC | Face AP | Flip recall | Landing face right | Refinement err | Other err | Top-1 recall | Edge-val AP |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in res["offline"].items():
        if r is None:
            L.append(f"| {k} | pending |" + " |" * 10); continue
        c, s = r["composition"], r["by_source"]
        L.append(f'| {k} | {r["n"]} | {c["face"]} / {c["refine"]} / {c["other"]} | {s.get("old", 0)} / {s.get("T1flip", 0)} / {s.get("edge", 0)} / {s.get("refine", 0)} | {fmt(r["face_auroc"])} | {fmt(r["face_ap"])} | {fmt(r["flip_recall"])} | {fmt(r["face_right"])} | {fmt(r["refine_rot_med"], 1)}° | {fmt(r["other_rot_med"], 1)}° | {fmt(r["top1_recall"])} | {fmt(r["edge_val_ap"])} |')
    for name, key, refs in (("Dev55 closed loop (72 trials)", "dev55", DEV_REFS), ("Placement panel (48 trials)", "panel", PANEL_REFS)):
        L += ["", f"## {name}", "", "| Arm | Success | Lost | By task | " + " | ".join(f"vs {r} (arm-only / ref-only, p)" for r in refs) + " |", "|---|---|---|---|" + "---|" * len(refs)]
        for tg, r in res[key].items():
            vs = r.get("vs", {}); cols = [(f'{vs[x]["arm"]} vs {vs[x]["ref"]} of {vs[x]["n"]} ({vs[x]["arm_only"]} / {vs[x]["ref_only"]}, p {fmt(vs[x]["p_sign"], 3)})' if x in vs else "") for x in refs]
            L.append(f'| {tg}{"" if r["complete"] else " (partial)"} | {r["success"]}/{r["n"]} | {r["lost"]} | {" ".join(f"{k} {v}" for k, v in r.get("by_task", {}).items())} | ' + " | ".join(cols) + " |")
    t = A / "ctl55b.md.tmp"; t.write_text("\n".join(L) + "\n"); os.replace(t, A / "ctl55b.md"); print("\n".join(L))


if __name__ == "__main__":
    main()
