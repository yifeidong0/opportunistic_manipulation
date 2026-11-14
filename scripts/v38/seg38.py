"""Phase 3.8 macro-segment dataset: one row per executed v38 primitive (play38 record with a saved tick trajectory). Inputs are the START
state (tick 0 of the segment's trajectory: object pose/velocity, TCP and tool pose/velocity, joints, contact tokens, T_GT, fixture box) plus the
primitive parameters (prims38.u_vec, 22) and the executor version; geometry enters at training time through the world-model point tables indexed
by asset id (deterministic point clouds, no learned id). Targets: endpoint type, end / settled object rotvec + dp (object frame at start),
TCP end dp + rotvec, end object velocity, log1p ticks, log1p settle ticks, tilt peak, support-cell transition flag, handoff flag.
Split by root family: every record carries (ctx, root id) and all branches/restores of a root share it; val = sha256(ctx|root) % 5 == 0; the
4 Phase 3.7 held-out contexts stay unseen combinations. Output results/phase_3_8/segments/seg38_<tag>.npz + .json (counts, G_prim statistics).
  PYTHONPATH=src python scripts/v38/seg38.py --roots results/phase_3_8/play/A results/phase_3_8/play/B ... --tag pilot"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase38.prims38 import ENDPOINTS, FAMILIES, u_vec

HOLD = ("T12-O6-step-g0", "T14-O16-block-g0", "T5-O7-none-g0", "T23-O7-rail-g0")
EP_IDX = {e: i for i, e in enumerate(ENDPOINTS)}


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def rows_of(ctx_dir, arm):
    out = []; I = json.loads((ctx_dir / "index.json").read_text()); ctx = ctx_dir.name; M = I["manifest"]
    for sc in I["scenes"]:
        i = sc["seed"]; si = I["scenes"].index(sc); rf = ctx_dir / f"rec_{si:05d}.json"; nf = ctx_dir / f"sc_{si:05d}.npz"
        if not rf.exists() or not nf.exists():
            continue
        recs = json.loads(rf.read_text()); Z = np.load(nf); fx = sc["fixtures"][:1]
        for r in recs:
            if r.get("traj") is None or r["endpoint"] == "entry_fail":
                continue
            j = r["traj"]; k = lambda n: Z[f"{j}/{n}"]
            try:
                p0 = k("cube_p")[0]; q0 = k("cube_q")[0]
            except KeyError:
                continue
            R0 = wxyz_to_R(q0); Rb = R0.inv(); tok = k("tokens")[0].reshape(-1); T_GT = k("T_GT")[0].reshape(16)
            x = np.concatenate([R0.as_matrix().ravel(), [p0[2]], k("cube_v")[0], k("cube_w")[0], k("tcp_p")[0] - p0, wxyz_to_R(k("tcp_q")[0]).as_matrix().ravel(), k("tcp_v")[0], k("tcp_w")[0], k("tool_p")[0] - p0, wxyz_to_R(k("tool_q")[0]).as_matrix().ravel(), np.pad(k("qpos")[0][:13], (0, max(0, 13 - len(k("qpos")[0][:13])))), tok, T_GT,
                                (np.concatenate([np.asarray(fx[0]["center"]) - p0, fx[0]["half"], [np.sin(fx[0].get("yaw", 0.0)), np.cos(fx[0].get("yaw", 0.0)), 1.0]]) if fx else np.zeros(9)), u_vec(r["u"])]).astype(np.float32)
            g = r["graph"]; R1 = wxyz_to_R(g["q1"]); R2 = wxyz_to_R(g["q2"]); dR1 = (Rb * R1).as_rotvec(); dR2 = (Rb * R2).as_rotvec(); dp1 = Rb.apply(np.asarray(g["p1"]) - p0); dp2 = Rb.apply(np.asarray(g["p2"]) - p0)
            tcp0 = np.asarray(r["tcp0"][0]); Rt0 = wxyz_to_R(r["tcp0"][1]); tcp_e = np.asarray(r["end"]["tcp_p"]); Rte = wxyz_to_R(r["end"]["tcp_q"]); dtcp = Rb.apply(tcp_e - tcp0); dRt = (Rt0.inv() * Rte).as_rotvec()
            y = np.concatenate([dR1, dp1, dR2, dp2, dtcp, dRt, Rb.apply(r["end"]["v"]), Rb.apply(r["end"]["w"]), [np.log1p(r["ticks"]), np.log1p(r["settle_ticks"]), r["effect"]["tilt_peak"] / 90.0]]).astype(np.float32)
            fl = np.array([float(r["face_change"]), float(r["handoff"]), float(r["end"]["in_contact"]), float(r["end"]["step_contact"]), float(r["effect"]["rest"])], np.float32)
            out.append(dict(x=x, y=y, fl=fl, ep=EP_IDX.get(r["endpoint"], EP_IDX["aborted"]), fam=FAMILIES.index(r["family"]), ctx=ctx, arm=arm, root=f"{si}:{r.get('root')}", scene=si, grp=f"{ctx}|{si}|{r.get('decision')}|{r.get('parent')}", asset=M["object_spec"].get("name", M["object_spec"]["asset"]), tool=M["tool"], cell_src=r.get("cell_src"), cell_dst=r.get("cell_dst"), version=r["version"], bucket=r.get("bucket"), n_ticks=int(r["charged"])))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--tag", default="pilot"); ap.add_argument("--out", default="results/phase_3_8/segments"); x = ap.parse_args()
    rows = []
    for root in x.roots:
        arm = Path(root).name
        for d in sorted(Path(root).iterdir()):
            if (d / "index.json").exists():
                rows += rows_of(d, arm)
    X = np.stack([r["x"] for r in rows]); Y = np.stack([r["y"] for r in rows]); FL = np.stack([r["fl"] for r in rows]); EP = np.array([r["ep"] for r in rows]); FAM = np.array([r["fam"] for r in rows])
    split = np.array(["ctx_holdout" if (r["ctx"] in HOLD or r["ctx"].rsplit("-G", 1)[0] in HOLD) else ("val" if h16(f"{r['ctx']}|{r['root']}") % 5 == 0 else "train") for r in rows]); assets = sorted({r["asset"] for r in rows}); tools = sorted({r["tool"] for r in rows})
    oid = np.array([assets.index(r["asset"]) for r in rows]); tid = np.array([tools.index(r["tool"]) for r in rows]); arm = np.array([r["arm"] for r in rows]); ctx = np.array([r["ctx"] for r in rows]); grp = np.array([r["grp"] for r in rows]); ver = sorted({r["version"] for r in rows})
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / f"seg38_{x.tag}.npz"; tmp = out.with_name(f.name + ".tmp.npz")
    np.savez_compressed(tmp, X=X, Y=Y, FL=FL, EP=EP, FAM=FAM, split=split, oid=oid, tid=tid, arm=arm, ctx=ctx, grp=grp); tmp.replace(f)
    gprim = {}
    for r in rows:
        k = f"{r['arm']}|{r['cell_src']}>{FAMILIES[r['fam']]}>{r['cell_dst']}|{ENDPOINTS[r['ep']]}"; gprim[k] = gprim.get(k, 0) + 1
    by_arm = {a: dict(n=int((arm == a).sum()), face=int(FL[arm == a, 0].sum()), handoff=int(FL[arm == a, 1].sum()), ticks=int(sum(r["n_ticks"] for r in rows if r["arm"] == a)), distinct_macro=len({k for k in gprim if k.startswith(a + "|")}), endpoints={e: int((EP[arm == a] == i).sum()) for e, i in EP_IDX.items()}, families={fm: int((FAM[arm == a] == i).sum()) for i, fm in enumerate(FAMILIES)}) for a in sorted(set(arm))}
    meta = dict(tag=x.tag, n=len(rows), n_x=int(X.shape[1]), n_y=int(Y.shape[1]), split={s: int((split == s).sum()) for s in ("train", "val", "ctx_holdout")}, assets=assets, tools=tools, versions=ver, by_arm=by_arm, gprim=gprim, sha=hashlib.sha256(f.read_bytes()).hexdigest()[:16], x_blocks="R0 9 | p0z 1 | v 3 | w 3 | tcp-p0 3 | Rtcp 9 | tcp_v 3 | tcp_w 3 | tool-p0 3 | Rtool 9 | qpos 13 | tokens 51 | T_GT 16 | fixture 9 | u 22 = 160",
                y_blocks="dR1 3 | dp1 3 | dR2 3 | dp2 3 | dtcp 3 | dRtcp 3 | v_end 3 | w_end 3 | log ticks | log settle | tilt_peak/90 = 27")
    (out / f"seg38_{x.tag}.json").write_text(json.dumps(meta, indent=1)); print(json.dumps({k: v for k, v in meta.items() if k != "gprim"}, indent=1)[:3000])


if __name__ == "__main__":
    main()
