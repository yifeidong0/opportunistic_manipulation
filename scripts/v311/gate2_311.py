"""GATES_311 G2 verdicts (offline model promotion) from results/phase_3_11/analysis/l2eval_s<S>.json (train311_l2.py eval) and
wmeval311_s<S>.json (wmeval311.py): per collector arm, the L2 and L1 trained on its data versus the historical models and no-motion on held-out
lineages. Rule (registered 15:21): (a) median and mean physical prediction error improve on the historical checkpoint and on no-motion at
support changes, without > 10 % relative regression on non-face transitions; (b) fixed-pool useful-candidate ranking (within-group regret or
rank correlation) improves on the historical model. L2 is compared with the historical L2 on the rows it can encode (Phase 3.8 families);
the L1 with l1_38b on all held-out segments. Writes results/phase_3_11/analysis/gate2_s<S>.json and prints a Markdown table.
  python3 scripts/v311/gate2_311.py --seed 0"""
import argparse, json, os
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args(); A = Path("results/phase_3_11/analysis")
    L2 = json.loads((A / f"l2eval_s{a.seed}.json").read_text()) if (A / f"l2eval_s{a.seed}.json").exists() else None; L1 = json.loads((A / f"wmeval311_s{a.seed}.json").read_text()) if (A / f"wmeval311_s{a.seed}.json").exists() else None
    out = dict(seed=a.seed, l2={}, l1={})
    if L2:
        M = L2["models"]; h = M.get("hist_38b", {}).get("val_oldfam", {}); nm = M["no_motion"].get("val", {})
        for arm in [x + v for v in ("", "h") for x in ("U", "P", "G1", "G2")]:
            k = f"{arm.rstrip('h')}_s{a.seed}" + ("h" if arm.endswith("h") else "")
            if k not in M:
                continue
            v = M[k].get("val", {}); vo = M[k].get("val_oldfam", {}); ch = M[k].get("ctx_holdout", {})
            face_ok = (v.get("rot_settled_face") is not None and nm.get("rot_settled_face") is not None and v["rot_settled_face"] < nm["rot_settled_face"]) and (vo.get("rot_settled_face") is not None and h.get("rot_settled_face") is not None and vo["rot_settled_face"] < h["rot_settled_face"])
            nonface_ok = vo.get("rot_settled_nonface") is not None and h.get("rot_settled_nonface") is not None and vo["rot_settled_nonface"] <= 1.10 * h["rot_settled_nonface"]
            rank_ok = (vo.get("rank_regret") is not None and h.get("rank_regret") is not None and vo["rank_regret"] < h["rank_regret"]) or (vo.get("rank_rho") is not None and h.get("rank_rho") is not None and vo["rank_rho"] > h["rank_rho"])
            out["l2"][arm] = dict(val=v, val_oldfam=vo, ctx_holdout=ch, hist_oldfam=h, no_motion=nm, face_better=face_ok, nonface_within_10pct=nonface_ok, ranking_better=rank_ok, promote=bool(face_ok and nonface_ok and rank_ok))
    if L1:
        M = L1["models"]; hist = next((v for k, v in M.items() if "l1_38b" in k), None)
        for arm in ("U", "P", "G1", "G2"):
            k = next((kk for kk in M if kk.endswith(f"l1_{arm}_s{a.seed}")), None)
            if k is None or hist is None:
                continue
            m = M[k]; out["l1"][arm] = dict(model=m, hist=hist, face_better=bool(m["rot_end_face"]["median"] is not None and m["rot_end_face"]["median"] < hist["rot_end_face"]["median"] and m["rot_end_face"]["mean"] < hist["rot_end_face"]["mean"]),
                                             nonface_within_10pct=bool(m["rot_end_nonface"]["mean"] <= 1.10 * hist["rot_end_nonface"]["mean"]), better_than_no_motion=bool(m["rot_end"]["mean"] < m["no_motion_rot"]["mean"]))
            rk = (L1.get("ranking") or {}).get("models", {}); rh = next((v for kk, v in rk.items() if "l1_38b" in kk), None); rm = next((v for kk, v in rk.items() if kk.endswith(f"l1_{arm}_s{a.seed}")), None)
            nm = L1.get("no_motion_split"); out["l1"][arm]["no_motion_split"] = nm
            if nm:
                out["l1"][arm]["face_better_than_no_motion"] = bool(m["rot_end_face"]["median"] < nm["rot_end_face"]["median"] and m["rot_end_face"]["mean"] < nm["rot_end_face"]["mean"])
            out["l1"][arm]["ranking"] = rm; out["l1"][arm]["ranking_hist"] = rh
            out["l1"][arm]["ranking_better"] = None if (rm is None or rh is None) else bool(rm["rank_regret"] < rh["rank_regret"] or rm["rank_rho"] > rh["rank_rho"])
            out["l1"][arm]["promote"] = bool(out["l1"][arm]["face_better"] and out["l1"][arm]["nonface_within_10pct"] and out["l1"][arm].get("face_better_than_no_motion", False) and out["l1"][arm]["ranking_better"])
    o = A / f"gate2_s{a.seed}.json"; tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, o)
    print("| model | settled rotation error, support changes (val) | non-face | ranking regret / rho (old-family rows) | promote |"); print("|---|---|---|---|---|")
    for arm, r in out["l2"].items():
        print(f"| L2 {arm} | {r['val'].get('rot_settled_face')} (no-motion {r['no_motion'].get('rot_settled_face')}; hist {r['hist_oldfam'].get('rot_settled_face')} on old-family rows vs {r['val_oldfam'].get('rot_settled_face')}) | {r['val_oldfam'].get('rot_settled_nonface')} vs hist {r['hist_oldfam'].get('rot_settled_nonface')} | {r['val_oldfam'].get('rank_regret')} / {r['val_oldfam'].get('rank_rho')} vs hist {r['hist_oldfam'].get('rank_regret')} / {r['hist_oldfam'].get('rank_rho')} | {r['promote']} |")
    for arm, r in out["l1"].items():
        rk = r.get("ranking") or {}; rh = r.get("ranking_hist") or {}
        print(f"| L1 {arm} | median / mean {r['model']['rot_end_face']['median']} / {r['model']['rot_end_face']['mean']} vs l1_38b {r['hist']['rot_end_face']['median']} / {r['hist']['rot_end_face']['mean']} | {r['model']['rot_end_nonface']['mean']} vs {r['hist']['rot_end_nonface']['mean']} | {rk.get('rank_regret')} / {rk.get('rank_rho')} vs hist {rh.get('rank_regret')} / {rh.get('rank_rho')} | {r['promote']} |")


if __name__ == "__main__":
    main()
