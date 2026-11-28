"""Phase 3.11 macro-segment dataset (seg38 schema extended to the v311 families). One row per executed segment of a play311 context with a
saved tick trajectory. X = start state (seg38 blocks, 135 columns) + u_vec311 (28) = 163 columns; Y = the 27 seg38 targets (end / settled object
rotvec and displacement in the start object frame, TCP motion, end twist, log ticks, log settle ticks, tilt peak / 90); EP = endpoint type
(exec38 ENDPOINTS; any other endpoint -> 'aborted'); FL = [support-cell change, handoff, end in contact, end fixture contact, at rest].
Split by root lineage: every branch / restore of a root shares (ctx, scene:root); val = sha256(ctx|root) % 5 == 0; contexts with
sha256(ctx) % 8 == 0 are 'ctx_holdout' (unseen tool-target-grasp combinations of the in-domain library). Physical targets only: no goal, no
success label. Output results/phase_3_11/segments/seg311_<tag>.npz + .json.
  PYTHONPATH=src python scripts/v311/seg311.py --roots results/phase_3_11/play/G2 ... --tag G2_s0"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.phase311.exec311 import FAMILIES311, u_vec311
from opportunistic_play.phase38.prims38 import ENDPOINTS

EP_IDX = {e: i for i, e in enumerate(ENDPOINTS)}


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def rows_of(ctx_dir, arm):
    out = []; I = json.loads((ctx_dir / "index.json").read_text()); ctx = ctx_dir.name; M = I["manifest"]
    for si, sc in enumerate(I["scenes"]):
        rf = ctx_dir / f"rec_{si:05d}.json"; nf = ctx_dir / f"sc_{si:05d}.npz"
        if not rf.exists() or not nf.exists():
            continue
        recs = json.loads(rf.read_text()); Z = np.load(nf); fx = sc["fixtures"][:1]
        for r in recs:
            if r.get("traj") is None or r["endpoint"] == "entry_fail" or "graph" not in r or "q1" not in r["graph"]:
                continue
            j = r["traj"]; k = lambda n: Z[f"{j}/{n}"]
            try:
                p0 = k("cube_p")[0]; q0 = k("cube_q")[0]
            except KeyError:
                continue
            R0 = wxyz_to_R(q0); Rb = R0.inv(); tok = k("tokens")[0].reshape(-1); T_GT = k("T_GT")[0].reshape(16); qp = k("qpos")[0][:13]
            x = np.concatenate([R0.as_matrix().ravel(), [p0[2]], k("cube_v")[0], k("cube_w")[0], k("tcp_p")[0] - p0, wxyz_to_R(k("tcp_q")[0]).as_matrix().ravel(), k("tcp_v")[0], k("tcp_w")[0], k("tool_p")[0] - p0, wxyz_to_R(k("tool_q")[0]).as_matrix().ravel(), np.pad(qp, (0, max(0, 13 - len(qp)))), tok, T_GT,
                                (np.concatenate([np.asarray(fx[0]["center"]) - p0, fx[0]["half"], [np.sin(fx[0].get("yaw", 0.0)), np.cos(fx[0].get("yaw", 0.0)), 1.0]]) if fx else np.zeros(9)), u_vec311(r["u"])]).astype(np.float32)
            g = r["graph"]; R1 = wxyz_to_R(g["q1"]); R2 = wxyz_to_R(g["q2"]); dR1 = (Rb * R1).as_rotvec(); dR2 = (Rb * R2).as_rotvec(); dp1 = Rb.apply(np.asarray(g["p1"]) - p0); dp2 = Rb.apply(np.asarray(g["p2"]) - p0)
            tcp0 = np.asarray(r["tcp0"][0]); Rt0 = wxyz_to_R(r["tcp0"][1]); tcp_e = np.asarray(r["end"]["tcp_p"]); Rte = wxyz_to_R(r["end"]["tcp_q"]); dtcp = Rb.apply(tcp_e - tcp0); dRt = (Rt0.inv() * Rte).as_rotvec()
            y = np.concatenate([dR1, dp1, dR2, dp2, dtcp, dRt, Rb.apply(r["end"]["v"]), Rb.apply(r["end"]["w"]), [np.log1p(r["ticks"]), np.log1p(r["settle_ticks"]), r["effect"]["tilt_peak"] / 90.0]]).astype(np.float32)
            fl = np.array([float(r.get("face_change", False)), float(r.get("handoff", False)), float(r["end"]["in_contact"]), float(r["end"]["step_contact"]), float(r["effect"]["rest"])], np.float32)
            out.append(dict(x=x, y=y, fl=fl, ep=EP_IDX.get(r["endpoint"], EP_IDX["aborted"]), fam=FAMILIES311.index(r["family"]), ctx=ctx, arm=arm, root=f"{si}:{r.get('root')}", scene=si, grp=f"{ctx}|{si}|{r.get('decision')}|{r.get('parent')}", asset=M["object_spec"].get("name", M["object_spec"]["asset"]), tool=M["tool"],
                            cell_src=r.get("cell_src"), cell_dst=r.get("cell_dst"), version=r["version"], bucket=r.get("bucket"), n_ticks=int(r["charged"]), lost=bool(r["endpoint"] in ("lost", "safety"))))
    return out


def build(roots, tag, out_dir="results/phase_3_11/segments"):
    rows = []
    for root in roots:
        arm = Path(root).name
        for d in sorted(Path(root).iterdir()):
            if (d / "index.json").exists():
                rows += rows_of(d, arm)
    X = np.stack([r["x"] for r in rows]); Y = np.stack([r["y"] for r in rows]); FL = np.stack([r["fl"] for r in rows]); EP = np.array([r["ep"] for r in rows]); FAM = np.array([r["fam"] for r in rows])
    split = np.array(["ctx_holdout" if h16(r["ctx"]) % 8 == 0 else ("val" if h16(f"{r['ctx']}|{r['root']}") % 5 == 0 else "train") for r in rows]); assets = sorted({r["asset"] for r in rows}); tools = sorted({r["tool"] for r in rows})
    oid = np.array([assets.index(r["asset"]) for r in rows]); tid = np.array([tools.index(r["tool"]) for r in rows]); arm = np.array([r["arm"] for r in rows]); ctx = np.array([r["ctx"] for r in rows]); grp = np.array([r["grp"] for r in rows])
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True); f = out / f"seg311_{tag}.npz"; tmp = out / f"seg311_{tag}.tmp.npz"
    np.savez_compressed(tmp, X=X, Y=Y, FL=FL, EP=EP, FAM=FAM, split=split, oid=oid, tid=tid, arm=arm, ctx=ctx, grp=grp, assets=np.array(assets), tools=np.array(tools)); tmp.replace(f)
    gprim = {}
    for r in rows:
        kk = f"{r['arm']}|{r['cell_src']}>{FAMILIES311[r['fam']]}>{r['cell_dst']}|{ENDPOINTS[r['ep']]}"; gprim[kk] = gprim.get(kk, 0) + 1
    by_arm = {a: dict(n=int((arm == a).sum()), face=int(FL[arm == a, 0].sum()), lost=int(sum(r["lost"] for r in rows if r["arm"] == a)), ticks=int(sum(r["n_ticks"] for r in rows if r["arm"] == a)), distinct_macro=len({k_ for k_ in gprim if k_.startswith(a + "|")}),
                  endpoints={e: int((EP[arm == a] == i).sum()) for e, i in EP_IDX.items()}, families={fm: int((FAM[arm == a] == i).sum()) for i, fm in enumerate(FAMILIES311)}) for a in sorted(set(arm))}
    meta = dict(tag=tag, n=len(rows), n_x=int(X.shape[1]), n_y=int(Y.shape[1]), split={s: int((split == s).sum()) for s in ("train", "val", "ctx_holdout")}, assets=assets, tools=tools, by_arm=by_arm, n_gprim=len(gprim), sha=hashlib.sha256(f.read_bytes()).hexdigest()[:16],
                x_blocks="seg38 blocks (135) + u_vec311 (28) = 163", y_blocks="seg38 (27)")
    (out / f"seg311_{tag}.json").write_text(json.dumps(meta, indent=1)); return meta


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--out", default="results/phase_3_11/segments"); x = ap.parse_args()
    meta = build(x.roots, x.tag, x.out); print(json.dumps(meta, indent=1)[:2500])


if __name__ == "__main__":
    main()
