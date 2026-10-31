"""Same-split, same-window open-loop comparison of the Phase 2.7 model W-obj and a W28 model trained on the same play (results/oplay28/wm/same27).
Identical validation episodes (2.7 hash split), identical window starts, identical executed actions; ensemble-mean rotation error; all windows and contact windows."""
import json, sys
import numpy as np, torch
from pathlib import Path
from opportunistic_play.models.dataset import TransitionSet, load_episodes, split_episodes
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
from opportunistic_play.models.wm28 import GeomWM
from opportunistic_play.models import so3
from opportunistic_play.objects import MeshObject

OBJ = ["065-g_cups", "050_medium_clamp", "016_pear", "005_tomato_soup_can", "072-c_toy_airplane", "058_golf_ball"]; HS = (1, 5, 15)
old = EnsembleWorldModel.load("results/oplay27/wm/wobj"); new = GeomWM.load(sys.argv[1] if len(sys.argv) > 1 else "results/oplay28/wm/same27"); old.net.eval(); new.net.eval(); new.tcp_mode = "projected"; old.tcp_mode = "projected"
rows = {}; agg = {k: {h: [[], []] for h in HS} for k in ("all", "contact")}
for o in OBJ:
    dirs = sorted(str(p.parent) for p in Path(f"results/oplay27/play/o1/{o}").glob("*/ds/index.json")); eps = load_episodes(dirs); _, va = split_episodes(eps, 0.2, 0)
    ob = MeshObject(o); old.set_object(ob); eff_map = {e: i for i, e in enumerate(old.effector_ids)}; ts = TransitionSet(va, eff_map=eff_map); rng = np.random.default_rng(3); st_i = ts.sample_windows(384, 15, rng)
    s_idx = ts.t_idx[st_i]; tk = ts.state["tok"]; contact = np.array([bool((tk[np.arange(i, i + 5), 0, 0] > 0.5).any()) for i in s_idx]); M = old.n_members; K = len(s_idx)
    with torch.no_grad():
        Ro = np.zeros((M, K, 15, 3, 3)); s = None
        for mi in range(M):
            s = ts.gather_state(s_idx)
            for k in range(15):
                s, _, _ = old.step(s, ts.action[ts.ix(st_i + k)], mi); Ro[mi, :, k] = s["cR"].numpy()
        oid = new.add_object(o, ob); com_b = torch.as_tensor(new.O["com"][oid]); S0 = ts.gather_state(s_idx); cR = S0["cR"]; n = M * K
        rep = lambda x: x.repeat(new.n_members, *([1] * (x.dim() - 1)))
        tids = torch.tensor([new.tool_ids[ts.eps[int(np.searchsorted(ts.offsets, i, side="right") - 1)]["effector"]] for i in s_idx])
        ss = dict(com=rep(S0["cp"] + (cR @ com_b[..., None])[..., 0]), cR=rep(cR), cv=rep(S0["cv"]), cw=rep(S0["cw"]), tp=rep(S0["tp"]), tR=rep(S0["tR"]), tv=rep(S0["tv"]), tw=rep(S0["tw"]), oid=torch.full((new.n_members * K,), oid), tid=rep(tids), fix=rep(S0["step"]))
        Rn = np.zeros((new.n_members, K, 15, 3, 3))
        for k in range(15):
            ss, _ = new.step_members(ss, rep(ts.action[ts.ix(st_i + k)]), hard=True); Rn[:, :, k] = ss["cR"].reshape(new.n_members, K, 3, 3).numpy()
    res = {}
    for h in HS:
        tR = ts.gather_state(s_idx + h)["cR"]; Rmo = so3.mean_rotation(torch.as_tensor(Ro[:, :, h - 1], dtype=torch.float32), 0); Rmn = so3.mean_rotation(torch.as_tensor(Rn[:, :, h - 1], dtype=torch.float32), 0)
        eo = torch.rad2deg(so3.geodesic(Rmo, tR)).numpy(); en = torch.rad2deg(so3.geodesic(Rmn, tR)).numpy(); ep = torch.rad2deg(so3.geodesic(S0["cR"], tR)).numpy()
        res[h] = dict(wobj=round(float(eo.mean()), 2), w28=round(float(en.mean()), 2), persist=round(float(ep.mean()), 2), wobj_c=round(float(eo[contact].mean()), 2), w28_c=round(float(en[contact].mean()), 2), persist_c=round(float(ep[contact].mean()), 2), wobj_p90=round(float(np.quantile(eo, .9)), 1), w28_p90=round(float(np.quantile(en, .9)), 1))
        agg["all"][h][0].append(eo); agg["all"][h][1].append(en); agg["contact"][h][0].append(eo[contact]); agg["contact"][h][1].append(en[contact])
    rows[o] = res; print(o, "n", K, "contact", int(contact.sum()), res[15], flush=True)
tot = {k: {h: dict(wobj=float(np.concatenate(v[0]).mean()), w28=float(np.concatenate(v[1]).mean())) for h, v in d.items()} for k, d in agg.items()}
print(json.dumps(tot, indent=0)); json.dump(dict(rows=rows, total=tot), open("docs/cross_object_2_8/SAME_SPLIT_WM.json", "w"), indent=1)
