"""Phase 6.1 planner adapter for the default model (scripts/v61/train61.py): spec g61:<model dir>|<system id>|<grasp id>.
Candidate features exactly as mpc55b.PCPred / scripts/v58/pred58.features build them; geometry = the PointNet tables of
results/phase_6_1/geom61.npz for the scene's object (system), held tool with its grasp, and fixture kind (matched from the scene fixture's half
extents; a parked 'none' fixture uses the rail10 cloud as in training). Output = dit57.plan_dict of K = 8 DDIM samples (10 steps), as
DiT57Pred / predb58. Inference on the GPU if OPLAY_PRED_DEVICE=cuda (default cpu)."""
import os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58"); sys.path.insert(0, "scripts/v61")
import dit57 as D7
import pred58 as P58
import train61 as T61
from opportunistic_play.phase54 import model54 as W

FIX = dict(rail10=[0.15, 0.005, 0.005], rail20=[0.15, 0.010, 0.010], step8=[0.15, 0.030, 0.004], wall40=[0.15, 0.005, 0.020], rail15=[0.15, 0.0075, 0.0075], ledge15=[0.15, 0.015, 0.0075])   # v1 + v2 kinds (mpc61.FIXTURES61_V1 | FIXTURES61, D25)


class G61Pred:
    def __init__(self, path, system, grasp, K=8, steps=10, seed=0):
        self.dev = os.environ.get("OPLAY_PRED_DEVICE", "cpu"); self.model, self.B = T61.load(path, self.dev); self.T, ids = T61.tables(self.dev)
        self.oi = ids["obj"][system]; self.gi = ids["grasp"][grasp]; self.fids = ids["fix"]
        self.path = f"{path}|{system}|{grasp}"; self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.head = "face"; self.prior_ratio = None; self.K = K; self.steps = steps; self.seed = seed
        self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

    def fix_kind(self, ctx):
        bx = ctx.get("bx") or []
        if not bx:
            return "rail10"
        h = np.asarray(bx[0]["half"], float); return min(FIX, key=lambda k: float(np.abs(np.asarray(FIX[k]) - h).sum()))

    @torch.no_grad()
    def __call__(self, ctx):
        t_ = time.time(); x, meta, nom = P58.features(ctx, self.flat); K = x.shape[0]; RF = meta["RF"].numpy(); Rd = meta["R_d"].numpy()
        Y = [dict(RF=RF[k].astype(float), R0=Rd[k].astype(float), com0=meta["com_d"][k].numpy().astype(float)) for k in range(K)]
        xn = torch.as_tensor(np.clip((x - self.B["mu"]) / self.B["sd"], -8, 8), dtype=torch.float32, device=self.dev)
        oid = torch.full((K,), self.oi, device=self.dev); gid = torch.full((K,), self.gi, device=self.dev); fid = torch.full((K,), self.fids[self.fix_kind(ctx)], device=self.dev)
        xf = torch.cat([xn, self.model.geo(oid, gid, fid, self.T)], -1); pl = D7.p_lost(self.model.dit, xf).cpu().numpy(); ys = D7.sample(self.model.dit, xf, self.K, self.steps, self.seed)
        ys = ys.cpu() if torch.is_tensor(ys) else ys
        com, Rm = D7.decode_samples(ys, Y, self.B["y_mu"], self.B["y_sd"]); P = D7.plan_dict(com, Rm, pl)
        self.lat.append(time.time() - t_); return dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=P["spread"], members=P["members"], modes=P["modes"])


def make(spec, seed=0):
    path, system, grasp = spec.split(":", 1)[1].split("|"); return G61Pred(path, system, grasp, seed=seed)
