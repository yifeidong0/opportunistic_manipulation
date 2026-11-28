"""Phase 5.5b landing-face data scaling: held-out diagnostics (pcan55b outputs) of the face head trained on 25 % / 50 % / 100 % of the
training decision groups and on all groups plus the face-change-rich T1flip groups -> results/phase_5_5b/analysis/flipscale.{json,md}.
  python3 scripts/v55b/flipscale55b.py"""
import json, os
from pathlib import Path

A = Path("results/phase_5_5b/analysis"); M = Path("results/phase_5_5b/models"); J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
ROWS = [("curve_g415", "25 % of training groups"), ("curve_g830", "50 % of training groups"), ("pc_face", "all training groups"), ("pc_face_flip", "all training groups + T1flip groups")]


def main():
    out = []
    for m, lab in ROWS:
        X = J(M / m / "metrics.json"); P = J(A / f"pcan_{m}.json")
        if not (X and P):
            continue
        out.append(dict(model=m, label=lab, train_groups=X["n_train_groups"], train_cands=X["n_train"], train_face_changes=X["train_modes"][3], auroc=P["flip_auroc"], ap=P.get("flip_ap"), base_rate=P.get("flip_base_rate"), face_right=P["face"]["argmax_face_right"], p_true_med=P["face"]["p_true_face_med"], oracle_face_rot_med=P["face"]["oracle_face_rot_med"], refine_med=P["refine"]["rot_med"], other_med=P["other"]["rot_med"], face_med=P["face"]["rot_med"]))
    f = lambda x, d=2: "–" if x is None else f"{x:.{d}f}"
    L = ["Same held-out set for every row (Dev55 / ValPred55 groups). Face head, planning-consistent inputs, same recipe (ensemble of 3, 6 000 steps, 25 % face-change batches); subsets are hash-random decision groups.", "",
         "| Training data | Groups | Candidates | Face changes | Face-change AUROC | Average precision | Landing face right | Median P(true face) | Pose given true face (median) | Refinement error (median) | Other motion (median) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in out:
        L.append(f"| {r['label']} | {r['train_groups']} | {r['train_cands']} | {r['train_face_changes']} | {f(r['auroc'])} | {f(r['ap'])} | {100 * r['face_right']:.0f} % | {f(r['p_true_med'], 3)} | {f(r['oracle_face_rot_med'], 1)}° | {f(r['refine_med'], 1)}° | {f(r['other_med'], 1)}° |")
    if out and out[0].get("base_rate") is not None:
        L += ["", f"Held-out face-change base rate {100 * out[0]['base_rate']:.1f} % (the average precision of a random score)."]
    T = J(A / "dev55_55b.json")
    if T and "PC_face_flip" in T["summary"]:
        S = T["summary"]; L += ["", f"Closed loop (Dev55): face head + T1flip data {S['PC_face_flip']['all']['success']}/{S['PC_face_flip']['all']['n']} (reorientation {S['PC_face_flip']['reorient']['success']}, reposition {S['PC_face_flip']['reposition']['success']}, repose {S['PC_face_flip']['repose']['success']}; physical losses {S['PC_face_flip']['all']['lost']}) against the face head without it {S['PC_face']['all']['success']}/{S['PC_face']['all']['n']}."]
        x = (T.get("paired") or {}).get("PC_face_flip:PC_face")
        if x:
            L[-1] += f" Paired: {x['a_only']} / {x['b_only']} discordant, sign-test p {x['sign_p']:.3f}, {x['diff_pp']:+.1f} pp [{x['ci95_pp'][0]:+.1f}, {x['ci95_pp'][1]:+.1f}]."
    (A / "flipscale.json.tmp").write_text(json.dumps(out, indent=1)); os.replace(A / "flipscale.json.tmp", A / "flipscale.json"); (A / "flipscale.md.tmp").write_text("\n".join(L) + "\n"); os.replace(A / "flipscale.md.tmp", A / "flipscale.md"); print("\n".join(L))


if __name__ == "__main__":
    main()
