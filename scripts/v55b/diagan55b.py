"""Phase 5.5b: summary tables for wmdiag55b output (H1 audit, H3 token variants, H4 oracle mode / best-of, symmetry-modulo errors, H7 by family).
  python scripts/v55b/diagan55b.py --diag results/phase_5_5b/analysis/diag_T1rec.json --out results/phase_5_5b/analysis/diag_T1rec_summary"""
import argparse, json, os
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

CATS = ("refine", "other", "face", "lost")


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def sym_rots(long_axis):
    """Body-frame symmetry group: identity, 180 deg about x, y, z (exact for a cuboid); 90 / 270 deg about the long axis composed with those
    (near-symmetry for a 93 x 94 mm cross-section)."""
    ax = "xyz"; S = [R.identity()] + [R.from_euler(a, 180, degrees=True) for a in ax]
    near = [R.from_euler(ax[long_axis], ang, degrees=True) for ang in (90, 270)]
    return S, [n * s for n in near for s in S]


def q(x, p):
    x = [v for v in x if v is not None and np.isfinite(v)]; return float(np.percentile(x, p)) if x else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--diag", required=True); ap.add_argument("--out", required=True); ap.add_argument("--long-axis", type=int, default=None); a = ap.parse_args()
    D = json.loads(Path(a.diag).read_text()); rows = D["rows"]; models = sorted(rows[0]["pred"]); variants = ("PP", "PH", "PR", "RP", "RR", "RH", "TR", "TRd", "TRp")
    # long axis of the block from the object model
    if a.long_axis is None:
        import sys; sys.path.insert(0, "src")
        from opportunistic_play.objects import ObjectModel
        obj = ObjectModel.from_spec(dict(asset="036_wood_block", scale=1.0, name="036_wood_block@s1.0", kind="mesh")); ext = np.ptp(np.asarray(obj.hull.vertices), 0); a.long_axis = int(np.argmax(ext)); print("block extents (mm)", (1000 * ext).round(1), "long axis", a.long_axis)
    S_ex, S_near = sym_rots(a.long_axis); out = dict(n=len(rows), counts={c: sum(1 for r in rows if r["cat"] == c) for c in CATS})
    au = lambda k: dict(median=q([r[k] for r in rows], 50), max=q([r[k] for r in rows], 100))
    out["audit"] = {k: au(k) for k in ("audit_episode_vs_group_deg", "audit_episode_vs_group_cm", "audit_target_roundtrip_deg", "audit_target_roundtrip_cm")}
    out["desc_prim_hist"] = dict(desc_dist_med=q([r["desc_dist"] for r in rows], 50), prim_dist_med=q([r["prim_dist"] for r in rows], 50), hist_ok_plan_mean=float(np.mean([r["hist_ok_plan"] for r in rows])))
    out["token_distance_from_PP"] = {v: dict(median=q([r["tok_dist"][v] for r in rows], 50), p90=q([r["tok_dist"][v] for r in rows], 90)) for v in ("PR", "RP", "RR", "TR")}
    T = {}
    for m in models:
        for v in variants:
            d = {}
            for c in CATS[:3]:
                rs = [r for r in rows if r["cat"] == c]; d[c] = dict(n=len(rs), rot_med=q([r["pred"][m][v]["rot"] for r in rs], 50), rot_p90=q([r["pred"][m][v]["rot"] for r in rs], 90), pos_med=q([r["pred"][m][v]["pos"] for r in rs], 50))
            nl = [r for r in rows if r["cat"] != "lost"]; f0 = [face_of(R.from_quat(r["R0_q"]).as_matrix()) for r in nl]
            pf = [r["pred"][m][v]["face"] != f for r, f in zip(nl, f0)]; tf = [r["cat"] == "face" for r in nl]
            tp = sum(p and t for p, t in zip(pf, tf)); d["flip_recall"] = tp / max(1, sum(tf)); d["flip_precision"] = tp / max(1, sum(pf)); T[f"{m}|{v}"] = d
    out["variants"] = T
    O = {}
    for m in models:
        rs = [r for r in rows if r["cat"] != "lost"]
        o = {c: dict(best_of=q([r["pred"][m]["best_of"] for r in rs if r["cat"] == c], 50)) for c in CATS[:3]}
        if "oracle_mode" in rows[0]["pred"][m]:
            for c in CATS[:3]:
                o[c].update(oracle_mode_rot_med=q([r["pred"][m]["oracle_mode"]["rot"] for r in rs if r["cat"] == c], 50), oracle_mode_rot_p90=q([r["pred"][m]["oracle_mode"]["rot"] for r in rs if r["cat"] == c], 90), p_true_mode_med=q([r["pred"][m]["oracle_mode"]["p_true_mode"] for r in rs if r["cat"] == c], 50))
        # symmetry-modulo PP error
        for c in CATS[:3]:
            ex, nr = [], []
            for r in rs:
                if r["cat"] != c:
                    continue
                Rp = R.from_quat(r["pred"][m]["PP"]["q"]); Rt = R.from_quat(r["true_q"])
                ex.append(min(np.degrees((Rp * (Rt * s).inv()).magnitude()) for s in S_ex)); nr.append(min(np.degrees((Rp * (Rt * s).inv()).magnitude()) for s in S_ex + S_near))
            o[c].update(sym_exact_rot_med=q(ex, 50), sym_near_rot_med=q(nr, 50), sym_near_rot_p90=q(nr, 90))
        O[m] = o
    out["oracle"] = O
    fams = sorted({r["family"] for r in rows}); F = {}
    for m in models:
        F[m] = {f: dict(n=sum(1 for r in rows if r["family"] == f and r["cat"] != "lost"), rot_med=q([r["pred"][m]["PP"]["rot"] for r in rows if r["family"] == f and r["cat"] != "lost"], 50), rot_med_TR=q([r["pred"][m]["TR"]["rot"] for r in rows if r["family"] == f and r["cat"] != "lost"], 50), n_face=sum(1 for r in rows if r["family"] == f and r["cat"] == "face")) for f in fams}
    out["family"] = F
    Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json")
    f = lambda x: "–" if x is None else f"{x:.1f}"
    L = [f"Matched candidates: {out['n']} ({', '.join(f'{c} {n}' for c, n in out['counts'].items())}). Source: {a.diag}.", "", "Audit (median / max): " + "; ".join(f"{k} {f(v['median'])} / {f(v['max'])}" for k, v in out["audit"].items()), "",
         "| Model | Inputs | Refinement rot med / p90 | Other rot med / p90 | Face-change rot med / p90 | Flip recall / precision |", "|---|---|---|---|---|---|"]
    for k, d in T.items():
        m, v = k.split("|"); L.append(f"| {m} | {v} | {f(d['refine']['rot_med'])}° / {f(d['refine']['rot_p90'])}° | {f(d['other']['rot_med'])}° / {f(d['other']['rot_p90'])}° | {f(d['face']['rot_med'])}° / {f(d['face']['rot_p90'])}° | {100 * d['flip_recall']:.0f} % / {100 * d['flip_precision']:.0f} % |")
    L += ["", "| Model | Category | Oracle-mode rot med / p90 | p(true mode) med | Best-of rot med | Symmetry-modulo rot med (exact / near) |", "|---|---|---|---|---|---|"]
    for m, o in O.items():
        for c in CATS[:3]:
            x = o[c]; L.append(f"| {m} | {c} | {f(x.get('oracle_mode_rot_med'))}° / {f(x.get('oracle_mode_rot_p90'))}° | {f(x.get('p_true_mode_med'))} | {f(x['best_of'])}° | {f(x['sym_exact_rot_med'])}° / {f(x['sym_near_rot_med'])}° |")
    Path(a.out + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
