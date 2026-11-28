"""Phase 3.11 L1 offline gate (GATES_311 G2, tick level): held-out play311 segments (seg311 'val' / 'ctx_holdout' lineages of the given
collection arms) replayed through each tick model with the RECORDED actions (open loop, free-running from the segment's first tick): settled
object rotation / position error at the segment end, error at support-cell changes vs elsewhere, one-step error, and the no-motion baseline.
  PYTHONPATH=src python scripts/v311/wmeval311.py --seed 0 --arms U P G1 G2 --models results/phase_3_8/models/l1_38b results/phase_3_11/models/l1_G2_s0 ... [--n 300]"""
import argparse, hashlib, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")


ROOT = "results/phase_3_11/play/s{seed}"; ROOT_ALL = bool(os.environ.get("WMEVAL_ALL"))


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def segments(seed, arms, n, rng):
    out = []
    for arm in arms:
        base = Path(ROOT.format(seed=seed)) / arm
        for ctx in sorted(base.iterdir()) if base.exists() else []:
            I = json.loads((ctx / "index.json").read_text()) if (ctx / "index.json").exists() else None
            if I is None:
                continue
            hold = h16(ctx.name) % 8 == 0
            for si, sc in enumerate(I["scenes"]):
                rf = ctx / f"rec_{si:05d}.json"
                if not rf.exists():
                    continue
                for r in json.loads(rf.read_text()):
                    if r.get("traj") is None or r["endpoint"] == "entry_fail":
                        continue
                    sp = "ctx_holdout" if hold else ("val" if h16(f"{ctx.name}|{si}:{r.get('root')}") % 5 == 0 else "train")
                    if sp != "train" or ROOT_ALL:
                        out.append(dict(arm=arm, ctx=str(ctx), scene=si, traj=r["traj"], split=sp, face=bool(r.get("face_change")), family=r["family"], fixtures=sc["fixtures"][:1], asset=I["manifest"]["object_spec"].get("name"), tool=I["manifest"]["tool"]))
    rng.shuffle(out); return out[:n]


@torch.no_grad()
def rollout(wm, Z, j, fx):
    """Free-running open-loop rollout of the recorded actions from tick 0; returns (end rotation error deg, end COM-position error cm, one-step rot err)."""
    k = lambda nm: Z[f"{j}/{nm}"]
    q = k("cube_q"); p = k("cube_p"); a = k("action"); T = len(a)
    m0 = dict(p=p[0], q=q[0], v=k("cube_v")[0], w=k("cube_w")[0], tcp_p=k("tcp_p")[0], tcp_q=k("tcp_q")[0], tcp_v=k("tcp_v")[0], tcp_w=k("tcp_w")[0], tool_p=k("tool_p")[0], tool_q=k("tool_q")[0], T_GT=k("T_GT")[0].reshape(4, 4), qpos=k("qpos")[0])
    st = wm.state_from_measure(m0, fx); s = {kk: v[None].expand(wm.n_members, *v.shape).clone() for kk, v in st.items()}; one = None
    for t in range(T):
        s, y = wm.step_members(s, torch.as_tensor(np.repeat(a[t][None], wm.n_members, 0), device=wm.dev), hard=True)
        if t == 0:
            Rp = R.from_matrix(s["cR"].mean(0).cpu().numpy()); one = float(np.degrees((Rp * R.from_quat(np.roll(q[1], -1)).inv()).magnitude()))
    cR = s["cR"].cpu().numpy(); com = s["com"].cpu().numpy().mean(0); Rt = R.from_quat(np.roll(q[T], -1))
    rot = float(np.mean([np.degrees((R.from_matrix(cR[i]) * Rt.inv()).magnitude()) for i in range(len(cR))]))
    com_b = np.asarray(wm.O["com"][int(st["oid"])], float); com_t = p[T] + Rt.apply(com_b); return rot, float(100 * np.linalg.norm(com[:3] - com_t)), one, float(np.degrees((R.from_quat(np.roll(q[0], -1)) * Rt.inv()).magnitude())), float(100 * np.linalg.norm((p[0] + R.from_quat(np.roll(q[0], -1)).apply(com_b)) - com_t))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--arms", nargs="+", default=["U", "P", "G1", "G2"]); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--n", type=int, default=300); ap.add_argument("--out", default=None); ap.add_argument("--root", default=None); a = ap.parse_args()
    global ROOT
    ROOT = a.root or ROOT
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.planning.eval28 import object_spec
    split = json.loads(Path(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")).read_text()); rng = np.random.default_rng(311 + a.seed); segs = segments(a.seed, a.arms, a.n, rng); res = dict(n=len(segs), models={})
    for mp in a.models:
        wm = load_any(mp); wm.freeze_rel = True; rows = []
        for sg in segs:
            Z = np.load(Path(sg["ctx"]) / f"sc_{sg['scene']:05d}.npz"); base, _, sc_ = sg["asset"].partition("@s")
            obj = ObjectModel.from_spec(dict(object_spec(split, base), scale=float(sc_) if sc_ else 1.0, name=sg["asset"])); wm.set_object(obj); wm.ensure_effector(sg["tool"])
            fx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sg["fixtures"]] or None
            try:
                rot, pos, one, rot0, pos0 = rollout(wm, Z, sg["traj"], fx[0] if fx else None)
            except Exception as e:
                continue
            rows.append(dict(rot=rot, pos=pos, one=one, rot_nm=rot0, pos_nm=pos0, face=sg["face"], split=sg["split"], family=sg["family"]))
        A = lambda key, sel=lambda r: True: [r[key] for r in rows if sel(r)]
        summ = lambda v: dict(n=len(v), mean=round(float(np.mean(v)), 2) if v else None, median=round(float(np.median(v)), 2) if v else None, p90=round(float(np.percentile(v, 90)), 2) if v else None)
        res["models"][mp] = dict(rot_end=summ(A("rot")), rot_end_face=summ(A("rot", lambda r: r["face"])), rot_end_nonface=summ(A("rot", lambda r: not r["face"])), pos_end_cm=summ(A("pos")), one_step_rot=summ(A("one")), no_motion_rot=summ(A("rot_nm")), no_motion_pos_cm=summ(A("pos_nm")))
        print(mp, json.dumps(res["models"][mp]), flush=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(a.out + ".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
