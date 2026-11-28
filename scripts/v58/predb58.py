"""Phase 5.8 Gate B planner adapter for the geometry-conditioned outcome models of scripts/v58/trainb58.py (spec gb58:<model dir>|<combo>).
Candidate features are built exactly as mpc55b.PCPred builds them (scripts/v58/pred58.features). Geometry inputs of the scene's object / held tool /
rail come from results/phase_5_8/data/geom58_<combo>.npz (built from the measured assets by scripts/v58/geom58.py; the evaluation launcher names
the combination it simulates, as Phase 5.7 passed OPLAY_GEOM57); the per-candidate contact / support patch is computed at planning time with
geom58.patch_one from the candidate's contact point and push direction and the decision pose. O-MLP output = pc55b.decode (face head, as PCPred);
O-DiT output = dit57.plan_dict of K = 8 DDIM samples (10 steps), as DiT57Pred."""
import json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import geom58 as GM
import pc55b as PC
import pred58 as P58
import trainb58 as TB
from opportunistic_play.phase54 import model54 as W


class OGeoPred:
    def __init__(self, path, combo, K=8, steps=10, seed=0):
        self.model, self.B = TB.load(Path(path).name); g = np.load(TB.DATA / f"geom58_{combo}.npz"); self.cl = TB.clouds_of([g], "cpu")
        com = np.asarray(json.loads(str(g["meta"]))["com_decomp"]); self.obj_body = (g["obj"][:, :3] + com).astype(float); self.nrm = g["obj"][:, 3:].astype(float)
        self.path = f"{path}|{combo}"; self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.head = "face"; self.prior_ratio = None; self.K = K; self.steps = steps; self.seed = seed
        self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

    @torch.no_grad()
    def __call__(self, ctx):
        t_ = time.time(); x, meta, nom = P58.features(ctx, self.flat); K = x.shape[0]; RF = meta["RF"].numpy(); Rd = meta["R_d"].numpy()
        pn = [GM.patch_one(u, RF[k], Rd[k], self.obj_body, self.nrm) for k, u in enumerate(ctx["cands"])]; patch = np.stack([p[0] for p in pn]); nt = np.stack([p[1] for p in pn])
        Y = [dict(RF=RF[k].astype(float), R0=Rd[k].astype(float), com0=meta["com_d"][k].numpy().astype(float)) for k in range(K)]
        xn = torch.as_tensor(np.clip((x - self.B["mu"]) / self.B["sd"], -8, 8), dtype=torch.float32); cid = torch.zeros(K, dtype=torch.long); pt = torch.as_tensor(patch); ntt = torch.as_tensor(nt)
        if self.B["family"] == "o_mlp":
            P = PC.decode(torch.stack([self.model.member(k, xn, cid, self.cl, pt, ntt) for k in range(len(self.model.nets))]), Y, "face")
            out = dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=np.zeros(K), members=dict(com=P["com"][None], R=P["R"][None]), modes=dict(prob=P["face_prob"], com=P["cf"], R=P["Rf"]))
        else:
            xf = torch.cat([xn, self.model.geo(cid, self.cl, pt, ntt)], -1); pl = D7.p_lost(self.model.dit, xf).numpy(); ys = D7.sample(self.model.dit, xf, self.K, self.steps, self.seed)
            com, Rm = D7.decode_samples(ys, Y, self.B["y_mu"], self.B["y_sd"]); P = D7.plan_dict(com, Rm, pl)
            out = dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=P["spread"], members=P["members"], modes=P["modes"])
        self.lat.append(time.time() - t_); return out


def make(spec, seed=0):
    path, combo = spec.split(":", 1)[1].split("|"); return OGeoPred(path, combo, seed=seed)
