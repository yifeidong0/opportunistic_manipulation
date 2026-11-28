"""Phase 3.11 S3c (development; PRIVILEGED replay): does the PLANNER'S route cost rank S1's executed second-flip candidates the way the
simulator does? S3b (s1rank311.py) scored the same rows by each L2's predicted probability of ending on the goal face (p_C) and found every
L2 favours the targeted candidates; in the closed-loop smoke (S1-CL) no targeted candidate was chosen. The planner does not use p_C: it
shortlists the n_top = 2 candidates with the lowest L2 sequence cost Jm (Planner._l2_cost + _l2_sequence: per member, goal error / tol +
w_time x duration + w_risk x predicted failure-endpoint probability, minimised over a second primitive at the composed state, mean over
members) and then imagines them with L1. This script computes exactly that Jm for the executed rows of each S1 goal.
Goal for face C (S1 judged face C down, flat, at rest): R_C = the rotation that tips the real state s1 straight onto C (minimal rotation
taking C's outward normal at s1 to -z, applied to R_s1), tol 30 deg, rotation only. Same rebuilt states as S3b (fresh scene + route replay +
8 cm lift / 3 s dwell). Rows: executed candidates (entry failures excluded); the historical L2 scores only Phase 3.8 families.
Per variant and goal: Jm, J1 (one primitive), and J1's three terms (goal error, time, risk), each a member mean. Summary: within-goal AUC
of -Jm and of -J1 (success vs failure), successes in the cost's top 2 (the L1 shortlist), share of targeted rows in the top 2, mean terms
for targeted vs frozen rows. Output results/phase_3_11/analysis/s1cost311.json (per case, atomic, resumable).
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v311/s1cost311.py [--summary-only]"""
import argparse, glob, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311"))
OUT = ROOT / "results/phase_3_11/analysis/s1cost311.json"
VARIANTS = ("anchor311", "ours311", "ours311_pavg", "ours311_pmode")


def summary(res):
    from s1rank311 import auc
    out = {}
    for v in VARIANTS:
        A_seq, A_1, hit2, top2_tgt, n_mixed, terms = [], [], [], [], 0, {"targeted": [], "base": []}; succ_rank = []
        for c in res["cases"].values():
            for G in c["goals"]:
                rows = [r for r in G["rows"] if v in r["cost"]]
                if not rows:
                    continue
                Jm = np.array([r["cost"][v]["Jm"] for r in rows]); J1 = np.array([r["cost"][v]["J1"] for r in rows]); y = [r["success"] for r in rows]; order = list(np.argsort(Jm))
                top2_tgt.append(np.mean([rows[i]["gen"] == "targeted" for i in order[:2]]))
                for r in rows:
                    terms[r["gen"]].append(r["cost"][v]["terms"])
                if any(y) and not all(y):
                    n_mixed += 1; A_seq.append(auc(-Jm, y)); A_1.append(auc(-J1, y)); hit2.append(sum(y[i] for i in order[:2]))
                    succ_rank.append(min(order.index(i) for i in range(len(rows)) if y[i]) / max(len(rows) - 1, 1))
        tm = {g: (np.round(np.mean(np.asarray(t, float), 0), 3).tolist() if t else None) for g, t in terms.items()}
        out[v] = dict(goals_mixed=n_mixed, auc_Jm=round(float(np.mean(A_seq)), 3) if A_seq else None, auc_J1=round(float(np.mean(A_1)), 3) if A_1 else None,
                      successes_in_top2=int(sum(hit2)), goals_with_success_in_top2=int(sum(h > 0 for h in hit2)), best_success_rank_frac_median=round(float(np.median(succ_rank)), 3) if succ_rank else None,
                      targeted_share_top2=round(float(np.mean(top2_tgt)), 3) if top2_tgt else None, mean_terms_err_time_risk=tm)
    rows_all = [r for c in res["cases"].values() for G in c["goals"] for r in G["rows"]]
    out["_rows"] = dict(n=len(rows_all), successes=int(sum(r["success"] for r in rows_all)), targeted_share=round(float(np.mean([r["gen"] == "targeted" for r in rows_all])), 3) if rows_all else None)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--summary-only", action="store_true"); a = ap.parse_args()
    res = json.loads(OUT.read_text()) if OUT.exists() else dict(cases={}); res.setdefault("cases", {})
    if a.summary_only:
        res["summary"] = summary(res); print(json.dumps(res["summary"], indent=1)); return
    import coverage311 as C
    import second311 as SF
    from s1rank311 import load_l2
    from opportunistic_play.common import wxyz_to_R
    from opportunistic_play.contacts.extract import aggregate_pairs, contact_tokens
    from opportunistic_play.bench210.eval210 import GoalSpec
    from opportunistic_play.phase38.macro38 import FeatWM
    from opportunistic_play.phase38.prims38 import FAM_IDX
    from opportunistic_play.phase310.plan310 import Planner310
    from opportunistic_play.phase311 import scene311 as S
    from opportunistic_play.phase311.plan311 import Planner311
    S.install(); man = json.loads(Path(SF.MANS["SMOKE311B"]).read_text()); cells = {x["id"]: x for p_ in man["pairs"] for x in p_["cells"]}
    C311 = json.loads((ROOT / "docs/cross_effector_wm_3_11/CONTROLLERS_311.json").read_text()); C311.update({k: v for k, v in json.loads((ROOT / "docs/cross_effector_wm_3_11/CONTROLLERS_311_dev.json").read_text()).items() if not k.startswith("_")})
    feat = FeatWM("results/phase_3_6/models/w36_G", "cpu"); L2 = {v: (C311[v], load_l2(C311[v], feat)) for v in VARIANTS}; t_all = time.time()
    for f in sorted(glob.glob(str(ROOT / "results/phase_3_11/second/SMOKE311B_*.json"))):
        rec = json.loads(Path(f).read_text()); cid = rec["id"]; pool = Path(f).name[len("SMOKE311B_"):-len(f"_{cid}.json")]; key = f"{pool}|{cid}"
        if key in res["cases"] or rec.get("status") != "done" or not any(G["gens"].get(g_, {}).get("rows") for G in rec["goals"] for g_ in ("base", "targeted")):
            continue
        t0 = time.time(); src = json.loads((ROOT / "results/phase_3_11/coverage/SMOKE311B" / pool / f"{cid}.json").read_text())
        nid_ok = next(v_["nid"] for v_ in src["verify"] if v_.get("ok")); rows_ = {w["nid"]: w for w in src["rows"] if "nid" in w}; route = []; k = nid_ok
        while k in rows_:
            route.insert(0, dict(rows_[k]["u"], family=rows_[k]["family"], tag=rows_[k].get("tag"))); k = rows_[k]["parent"]
        sc = C.cell_scene(cells[cid], man); env, u, g, obj, bx = SF.build(sc); okr, _ = SF.replay(env, u, g, obj, bx, route); SF.release(env, u); u.agent.controller.reset(); m1 = u.measure(); s1 = SF.face_state(obj, m1)
        dev_mm = float(1000 * np.linalg.norm(np.asarray(s1["p"]) - np.asarray(rec["first"]["s1"]["p"])))
        Rc = wxyz_to_R(m1["q"]); mt = dict(m1, tokens=contact_tokens(aggregate_pairs(m1), np.zeros(3, int))); case = dict(asset=rec["asset"], tool=rec["tool"], s1_dev_mm=round(dev_mm, 3), goals=[])
        for G in rec["goals"]:
            fc = int(G["face_C"]); nw = Rc.apply(np.asarray(obj.face_normals[fc], float)); ax = np.cross(nw, [0.0, 0.0, -1.0]); ang = float(np.arccos(np.clip(nw @ np.array([0.0, 0.0, -1.0]), -1, 1)))
            R_C = (R.from_rotvec(ax / max(np.linalg.norm(ax), 1e-9) * ang) if np.linalg.norm(ax) > 1e-9 else R.identity()) * Rc
            goal = GoalSpec(p=None, R=R_C, tol_deg=30.0, tol_m=0.03); rows = []
            for gen in ("base", "targeted"):
                for j, r in enumerate((G["gens"].get(gen) or {}).get("rows") or []):
                    if r["endpoint"] != "entry_fail":
                        rows.append(dict(gen=gen, j=j, family=r["family"], success=bool(r["success"]), endpoint=r["endpoint"], uu=dict(r["u"], family=r["family"], tag=r.get("tag") or ("tgt" if gen == "targeted" else "old")), cost={}))
            if not rows:
                continue
            for v, (spec, l2) in L2.items():
                cls = Planner311 if spec.get("planner311") else Planner310
                pl = cls(env, u, g, obj, bx, goal, None, l2, feat, "ours38", dict(spec.get("planner") or {}, variants=0), np.random.default_rng(0))
                ok = [i for i, rw in enumerate(rows) if getattr(pl, "l2_311", False) or rw["uu"]["family"] in FAM_IDX]
                if not ok:
                    continue
                cands = [(rows[i]["uu"], None) for i in ok]; J1, ends, P = pl._l2_cost(mt, cands); Jseq, _ = pl._l2_sequence(mt, cands, J1, ends); Jm = Jseq.mean(0)
                for col, i in enumerate(ok):
                    te, tt, tr = [], [], []
                    for kk in range(J1.shape[0]):
                        e = ends[col][kk]; mu = e["mu"]; ep = e["ep"]; com2 = e["p"] + e["R"].apply(pl.com_b)
                        te.append(pl._err(com2, e["R"])); tt.append(pl.c["w_time"] * float(np.expm1(mu[24])) / 100.0); tr.append(pl.c["w_risk"] * float(ep[2] + ep[4] + ep[5] + ep[6] + 0.5 * ep[7]))
                    rows[i]["cost"][v] = dict(Jm=round(float(Jm[col]), 4), J1=round(float(J1[:, col].mean()), 4), terms=[round(float(np.mean(te)), 4), round(float(np.mean(tt)), 4), round(float(np.mean(tr)), 4)])
            for rw in rows:
                rw.pop("uu")
            case["goals"].append(dict(face_C=fc, tip_deg=round(np.degrees(ang), 1), rows=rows))
        env.close(); case["wall_s"] = round(time.time() - t0, 1); res["cases"][key] = case; res["summary"] = summary(res)
        tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT)
        print(f"[s1cost] {key} goals={len(case['goals'])} s1_dev={dev_mm:.2f}mm {case['wall_s']}s", flush=True)
    res["summary"] = summary(res); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT)
    print(json.dumps(res["summary"], indent=1), f"wall {time.time() - t_all:.0f}s", flush=True)


if __name__ == "__main__":
    main()
