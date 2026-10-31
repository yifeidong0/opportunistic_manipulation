"""Phase 2.7 cross-object results -> docs/cross_effector_wm_2_7/AUTO_SUMMARY.md (run by scripts/p27_finish.sh)."""
import json, glob, collections
O = {o["asset"]: o for o in json.load(open("configs/oplay/objects_2_7.json"))["objects"]}; S = json.load(open("configs/oplay/objects_split_2_7.json")); test = set(S["test"])
def cell_sum(pattern):
    K = N = 0; F = [0, 0]
    for f in glob.glob(pattern):
        d = json.load(open(f))
        for t in d["trials"]:
            s = bool(t["success30"]); K += s; N += 1
            if t["goal_class"] == "flip90":
                F[0] += s; F[1] += 1
    return K, N, F
rows = ["# Auto summary: Phase 2.7 (zero-shot from cube vs cross-object library + model)\n", "| configuration | train objects (8) | unseen objects (4) | all |", "|---|---|---|---|"]
for pol, lab in (("eval_zs/hyb_w40_cube_a300", "zero-shot: cube library L40 + cube model W40, hybrid"), ("eval_xobj/hyb_wobj_a300", "cross-object: L-obj + W-obj, hybrid"), ("eval_xobj/lib_lobj_a300", "cross-object: L-obj, library-only")):
    parts = []
    for grp in ("train", "unseen", "all"):
        K = N = 0; F = [0, 0]
        for o in O:
            if grp == "train" and o in test or grp == "unseen" and o not in test:
                continue
            k, n, f = cell_sum(f"results/oplay27/{pol}/{o}/*/eval.json"); K += k; N += n; F[0] += f[0]; F[1] += f[1]
        parts.append(f"{K}/{N} ({100 * K / max(1, N):.0f} %), flip {F[0]}/{F[1]}" if N else "not run")
    rows.append(f"| {lab} | " + " | ".join(parts) + " |")
rows += ["", "## Per object (hybrid cross-object / library-only / zero-shot), k/n", "| object | family | split | cross-object hybrid | cross-object library | zero-shot |", "|---|---|---|---|---|---|"]
for o, info in O.items():
    a = cell_sum(f"results/oplay27/eval_xobj/hyb_wobj_a300/{o}/*/eval.json"); b = cell_sum(f"results/oplay27/eval_xobj/lib_lobj_a300/{o}/*/eval.json"); c = cell_sum(f"results/oplay27/eval_zs/hyb_w40_cube_a300/{o}/*/eval.json")
    fmt = lambda r: f"{r[0]}/{r[1]}" if r[1] else "—"
    rows.append(f"| {o} | {info['family']} | {'unseen' if o in test else 'train'} | {fmt(a)} | {fmt(b)} | {fmt(c)} |")
m = "results/oplay27/wm/wobj/metrics.json"
try:
    mj = json.load(open(m)); h = mj["heldout"]["overall"]
    rows += ["", f"W-obj held-out rollout error: {h['rot_deg_h1']['mean']:.2f}° / {h['rot_deg_h5']['mean']:.2f}° / {h['rot_deg_h15']['mean']:.2f}° at 1 / 5 / 15 steps; per object (15-step): " + ", ".join(f"{k} {v['overall']['rot_deg_h15']['mean']:.1f}°" for k, v in mj.get("heldout_by_object", {}).items())]
except Exception:
    pass
open("docs/cross_effector_wm_2_7/AUTO_SUMMARY.md", "w").write("\n".join(rows) + "\n"); print("\n".join(rows))
