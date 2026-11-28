"""Phase 3.11 S3b (user plan step 3, development; PRIVILEGED replay): do the macro models (L2) rank the S1 second-flip candidates the way the
simulator does? S1 (scripts/v311/second311.py) executed every candidate -- the frozen repertoire and the targeted tipping generator -- from
the SAME real post-first-flip state s1 (fresh scene + route replay + 8 cm lift / 3 s dwell; replay deterministic, 0.0 mm). This script
rebuilds that state once per case (same scene, same route, same release) and scores every executed candidate with each L2 variant WITHOUT
executing anything; measured outcomes come from results/phase_3_11/second/*.json (same frozen candidate sets, different predictors).

Score of candidate i for goal face C under model M (members k, or pseudo-members of the tip-direction model): p_C = fraction of members whose
predicted settled rotation R_k = R_s1 * exp(mu_k[6:9]) puts face C down (obj.pose_bin); ties broken by the members' mean angle between the
predicted down direction (object frame) and C's outward normal (smaller = better). Input rows exactly as the planner builds them
(Planner311._x_row / Planner310._x_row on the measured state with contact tokens).
Rows: executed candidates only (entry failures excluded: a planner filters them by preparation). Metrics (summary()): per goal with >= 1
success and >= 1 failure -- within-goal AUC (success vs failure, ties 0.5), top-1 hit, successes among the model's top 3; pooled over all
goals -- share of the targeted generator among each goal's top 3, mean p_C for successes vs failures. The historical L2 cannot encode the
newer families (edge flip v5.1, yaw arc); its rows of those families stay unscored, so the summary is given per variant on its scorable rows
and, under '_common_rows', for every variant on the rows all variants score.
Variants: historical L2 (Phase 3.8; anchor311), L2-G2 (ours311), L2-P, L2-U, pooled averaging L2 (ours311_pavg), pooled tip-direction L2
with prior (ours311_pmode). Output results/phase_3_11/analysis/s1rank311.json (per case, atomic, resumable) + summary in the same file.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python scripts/v311/s1rank311.py [--summary-only]"""
import argparse, glob, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v311"))
OUT = ROOT / "results/phase_3_11/analysis/s1rank311.json"
VARIANTS = ("anchor311", "ours311", "h311_P", "h311_U", "ours311_pavg", "ours311_pmode")


def load_l2(spec, feat):
    from opportunistic_play.phase38.macro38 import Macro38
    if spec.get("l2_kind") == "311":
        from opportunistic_play.phase311.macro311 import Macro311
        return Macro311.load(Path(spec["l2"]), feat, "cpu")
    if spec.get("l2_kind") == "311m":
        from opportunistic_play.phase311.l2mode_adapter import ModeEnsembleL2
        from opportunistic_play.phase311.macro311m import Macro311M
        return ModeEnsembleL2(Macro311M.load(Path(spec["l2"]), feat, "cpu"), int(spec.get("n_per", 4)))
    return Macro38.load(Path("results/phase_3_8/models") / f"l2_{spec['l2']}", feat, "cpu")


def auc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); P_, N_ = s[y], s[~y]
    if not len(P_) or not len(N_):
        return None
    return float(np.mean([(p > n) + 0.5 * (p == n) for p in P_ for n in N_]))


def summary(res, common=False):
    """Metrics per variant; common=True restricts every variant to the rows that ALL variants could score (matched comparison)."""
    out = {}
    if not common:
        out["_common_rows"] = summary(res, common=True)
    for v in VARIANTS:
        A = []; top1 = []; top3 = []; share = []; pc_s = []; pc_f = []; n_goals = 0
        for c in res["cases"].values():
            for G in c["goals"]:
                rows = [r for r in G["rows"] if (all(w in r["score"] for w in VARIANTS) if common else v in r["score"])]
                if not rows:
                    continue
                key = [(-r["score"][v][0], r["score"][v][1]) for r in rows]; order = sorted(range(len(rows)), key=lambda i: key[i]); y = [r["success"] for r in rows]
                s = [r["score"][v][0] - 1e-3 * r["score"][v][1] for r in rows]
                share.append(np.mean([rows[i]["gen"] == "targeted" for i in order[:3]]))
                pc_s += [r["score"][v][0] for r in rows if r["success"]]; pc_f += [r["score"][v][0] for r in rows if not r["success"]]
                if any(y) and not all(y):
                    n_goals += 1; A.append(auc(s, y)); top1.append(bool(y[order[0]])); top3.append(sum(y[i] for i in order[:3]))
        out[v] = dict(goals_mixed=n_goals, auc=round(float(np.mean(A)), 3) if A else None, top1_hits=f"{sum(top1)} / {len(top1)}", top3_successes=int(sum(top3)), targeted_share_top3=round(float(np.mean(share)), 3) if share else None,
                      mean_pC_success=round(float(np.mean(pc_s)), 3) if pc_s else None, mean_pC_failure=round(float(np.mean(pc_f)), 3) if pc_f else None, n_rows=len(pc_s) + len(pc_f))
    base = dict(goals_mixed=0, random_top1=0.0, random_top3=0.0)
    for c in res["cases"].values():
        for G in c["goals"]:
            y = [r["success"] for r in G["rows"] if (all(w in r["score"] for w in VARIANTS) if common else True)]
            if any(y) and not all(y):
                base["goals_mixed"] += 1; base["random_top1"] += float(np.mean(y)); base["random_top3"] += 3 * float(np.mean(y))
    out["_random_expectation"] = {k: (round(v_, 2) if isinstance(v_, float) else v_) for k, v_ in base.items()}
    R_ = [r for c in res["cases"].values() for G in c["goals"] for r in G["rows"] if (all(w in r["score"] for w in VARIANTS) if common else True)]
    out["_targeted_share_all_rows"] = round(float(np.mean([r["gen"] == "targeted" for r in R_])), 3) if R_ else None
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--summary-only", action="store_true"); a = ap.parse_args()
    res = json.loads(OUT.read_text()) if OUT.exists() else dict(cases={}); res.setdefault("cases", {})
    if a.summary_only:
        res["summary"] = summary(res); print(json.dumps(res["summary"], indent=1)); return
    import coverage311 as C
    import second311 as SF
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
        Rc = wxyz_to_R(m1["q"]); mt = dict(m1, tokens=contact_tokens(aggregate_pairs(m1), np.zeros(3, int))); goal0 = GoalSpec(p=None, R=Rc, tol_deg=30.0, tol_m=0.03); case = dict(asset=rec["asset"], tool=rec["tool"], s1_dev_mm=round(dev_mm, 3), goals=[])
        pls = {}
        for v, (spec, l2) in L2.items():
            cls = Planner311 if spec.get("planner311") else Planner310
            pls[v] = cls(env, u, g, obj, bx, goal0, None, l2, feat, "ours38", dict(spec.get("planner") or {}, n_first=2, variants=0), np.random.default_rng(0))
        for G in rec["goals"]:
            fc = int(G["face_C"]); nC = np.asarray(obj.face_normals[fc], float); rows = []
            for gen in ("base", "targeted"):
                for j, r in enumerate((G["gens"].get(gen) or {}).get("rows") or []):
                    if r["endpoint"] == "entry_fail":
                        continue
                    rows.append(dict(gen=gen, j=j, family=r["family"], success=bool(r["success"]), endpoint=r["endpoint"], uu=dict(r["u"], family=r["family"], tag=r.get("tag")), score={}))
            if not rows:
                continue
            for v, pl in pls.items():
                # the historical L2 encodes only the Phase 3.8 families (prims38.FAM_IDX): rows of newer families (edge flip v5.1, yaw arc)
                # are not scorable by it and are left without a score for that variant (counted in the summary's n_rows)
                ok = [i for i, rw in enumerate(rows) if getattr(pl, "l2_311", False) or rw["uu"]["family"] in FAM_IDX]
                if not ok:
                    continue
                X = np.stack([pl._x_row(mt, rows[i]["uu"]) for i in ok]); P = pl.l2.predict(X, np.repeat(pl.oid, len(X)), np.repeat(pl.tid, len(X))); MU = P["mu"]
                for col, i in enumerate(ok):
                    rw = rows[i]; hits = []; angs = []
                    for kk in range(MU.shape[0]):
                        R2 = Rc * R.from_rotvec(MU[kk, col, 6:9]); hits.append(int(obj.pose_bin(R2)[0]) == fc); dn = R2.inv().apply([0.0, 0.0, -1.0]); angs.append(float(np.degrees(np.arccos(np.clip(dn @ nC, -1, 1)))))
                    rw["score"][v] = [round(float(np.mean(hits)), 4), round(float(np.mean(angs)), 2)]
            for rw in rows:
                rw.pop("uu")
            case["goals"].append(dict(face_C=fc, rows=rows))
        env.close(); case["wall_s"] = round(time.time() - t0, 1); res["cases"][key] = case; res["summary"] = summary(res)
        tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT)
        print(f"[s1rank] {key} goals={len(case['goals'])} s1_dev={dev_mm:.2f}mm {case['wall_s']}s", flush=True)
    res["summary"] = summary(res); tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT)
    print(json.dumps(res["summary"], indent=1), f"wall {time.time() - t_all:.0f}s", flush=True)


if __name__ == "__main__":
    main()
