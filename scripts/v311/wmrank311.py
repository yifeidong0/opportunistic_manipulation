"""L1 ranking part of the offline gate G2 (GATES_311 G2 (b)), with the same definition as the L2 evaluation (phase38/macro38.metrics):
within same-start groups of held-out play (the K sibling branches of one decision, executed from the same restored state; >= 3 branches with
a saved trajectory, measured rotation magnitudes not all equal), Spearman correlation between predicted and measured end-of-segment rotation
magnitude, and the top-1 regret (measured magnitude of the best sibling minus that of the predicted best). Predictions: free-running open-loop
rollout of the recorded actions (as wmeval311.py). Held-out = the 'ctx_holdout' / 'val' lineages of wmeval311.segments. Groups are sampled
with a fixed seed independent of the models. Adds 'ranking' to results/phase_3_11/analysis/wmeval311_s<S>.json (atomic).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/wmrank311.py --seed 0 --models <dirs> [--groups 120]"""
import argparse, json, os, sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import wmeval311 as W


def groups(seed, arms, n, rng):
    G = defaultdict(list)
    for arm in arms:
        base = Path(W.ROOT.format(seed=seed)) / arm
        for ctx in sorted(base.iterdir()) if base.exists() else []:
            if not (ctx / "index.json").exists():
                continue
            I = json.loads((ctx / "index.json").read_text()); hold = W.h16(ctx.name) % 8 == 0
            for si, sc in enumerate(I["scenes"]):
                rf = ctx / f"rec_{si:05d}.json"
                if not rf.exists():
                    continue
                for r in json.loads(rf.read_text()):
                    if r.get("traj") is None or r["endpoint"] == "entry_fail":
                        continue
                    sp = "ctx_holdout" if hold else ("val" if W.h16(f"{ctx.name}|{si}:{r.get('root')}") % 5 == 0 else "train")
                    if sp == "train":
                        continue
                    G[(str(ctx), si, r.get("decision"))].append(dict(arm=arm, ctx=str(ctx), scene=si, traj=r["traj"], face=bool(r.get("face_change")), fixtures=sc["fixtures"][:1], asset=I["manifest"]["object_spec"].get("name"), tool=I["manifest"]["tool"], split=sp))
    keys = [k for k, v in G.items() if len(v) >= 3]; keys.sort(); rng.shuffle(keys); return [G[k] for k in keys[:n]]


@torch.no_grad()
def pred_mag(wm, Z, j, fx):
    k = lambda nm: Z[f"{j}/{nm}"]
    q = k("cube_q"); p = k("cube_p"); a = k("action"); T = len(a)
    m0 = dict(p=p[0], q=q[0], v=k("cube_v")[0], w=k("cube_w")[0], tcp_p=k("tcp_p")[0], tcp_q=k("tcp_q")[0], tcp_v=k("tcp_v")[0], tcp_w=k("tcp_w")[0], tool_p=k("tool_p")[0], tool_q=k("tool_q")[0], T_GT=k("T_GT")[0].reshape(4, 4), qpos=k("qpos")[0])
    st = wm.state_from_measure(m0, fx); s = {kk: v[None].expand(wm.n_members, *v.shape).clone() for kk, v in st.items()}
    for t in range(T):
        s, _ = wm.step_members(s, torch.as_tensor(np.repeat(a[t][None], wm.n_members, 0), device=wm.dev), hard=True)
    R0 = R.from_quat(np.roll(q[0], -1)); cR = s["cR"].cpu().numpy()
    mp = float(np.mean([np.degrees((R.from_matrix(cR[i]) * R0.inv()).magnitude()) for i in range(len(cR))])); mt = float(np.degrees((R.from_quat(np.roll(q[T], -1)) * R0.inv()).magnitude())); return mp, mt


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--arms", nargs="+", default=["U", "P", "G1", "G2"]); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--groups", type=int, default=120); a = ap.parse_args()
    from opportunistic_play.models.wm28 import load_any
    from opportunistic_play.objects import ObjectModel
    from opportunistic_play.planning.eval28 import object_spec
    split = json.loads(Path(os.environ.get("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")).read_text()); rng = np.random.default_rng(1311 + a.seed); GS = groups(a.seed, a.arms, a.groups, rng)
    res = dict(n_groups=len(GS), n_rows=sum(len(g) for g in GS), models={})
    for mp in a.models:
        wm = load_any(mp); wm.freeze_rel = True; rho = []; reg = []; fail = 0
        for g in GS:
            P = []; T_ = []
            for sg in g:
                Z = np.load(Path(sg["ctx"]) / f"sc_{sg['scene']:05d}.npz"); base, _, sc_ = sg["asset"].partition("@s")
                obj = ObjectModel.from_spec(dict(object_spec(split, base), scale=float(sc_) if sc_ else 1.0, name=sg["asset"])); wm.set_object(obj); wm.ensure_effector(sg["tool"])
                fx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sg["fixtures"]] or None
                try:
                    x, y = pred_mag(wm, Z, sg["traj"], fx[0] if fx else None)
                except Exception as e:
                    fail += 1; continue
                P.append(x); T_.append(y)
            P = np.array(P); T_ = np.array(T_)
            if len(P) >= 3 and T_.std() > 1.0:
                r = spearmanr(P, T_).correlation
                if np.isfinite(r):
                    rho.append(float(r))
                reg.append(float(T_.max() - T_[int(np.argmax(P))]))
        res["models"][mp] = dict(rank_rho=round(float(np.mean(rho)), 4) if rho else None, rank_regret=round(float(np.mean(reg)), 3) if reg else None, n_groups=len(reg), rollout_failures=fail)
        print(mp, json.dumps(res["models"][mp]), flush=True)
    f = Path(f"results/phase_3_11/analysis/wmeval311_s{a.seed}.json"); d = json.loads(f.read_text()); d["ranking"] = res
    tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=1)); os.replace(tmp, f)


if __name__ == "__main__":
    main()
