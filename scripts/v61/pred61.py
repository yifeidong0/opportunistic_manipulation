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
import pc55b as PC
import pred58 as P58
import train61 as T61
from opportunistic_play.phase54 import model54 as W

FIX = dict(rail10=[0.15, 0.005, 0.005], rail20=[0.15, 0.010, 0.010], step8=[0.15, 0.030, 0.004], wall40=[0.15, 0.005, 0.020], rail15=[0.15, 0.0075, 0.0075], ledge15=[0.15, 0.015, 0.0075], ledge12=[0.15, 0.020, 0.006])   # every kind ever drawn: v1 + v2 (DW1) + the laptop rule (its D26)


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
        if self.B["family"].startswith("o_mlp"):                                                          # outcome ensemble MLP: pc55b face-head decode, members' face probabilities as modes
            P = PC.decode(torch.stack([self.model.member(k, xn, oid, gid, fid, self.T) for k in range(len(self.model.nets))]).cpu(), Y, "face"); K_ = len(Y)
            out = dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=np.zeros(K_), members=dict(com=P["com"][None], R=P["R"][None]), modes=dict(prob=P["face_prob"], com=P["cf"], R=P["Rf"]))
            self.lat.append(time.time() - t_); return out
        xf = torch.cat([xn, self.model.geo(oid, gid, fid, self.T)], -1); pl = D7.p_lost(self.model.dit, xf).cpu().numpy(); ys = D7.sample(self.model.dit, xf, self.K, self.steps, self.seed)
        ys = ys.cpu() if torch.is_tensor(ys) else ys
        com, Rm = D7.decode_samples(ys, Y, self.B["y_mu"], self.B["y_sd"]); P = D7.plan_dict(com, Rm, pl)
        self.lat.append(time.time() - t_); return dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=P["spread"], members=P["members"], modes=P["modes"])


class L61Pred(G61Pred):
    """Per-step world model (scripts/v61/l161.py: L1 MLP ensemble / L1 DiT + PointNet geometry): every candidate is rolled out tick by tick from
    the planning-time start state (l158.plan_state: object at the decision pose, TCP at the intended pre-contact pose, first-tick modes = training
    marginal) on the nominal command until the cumulative end probability exceeds 0.5 (state clamped to the training mean +- 8 sd), as pred58.L1Core;
    the end states of the members (MLP) / samples (DiT) are the predicted post-primitive poses."""

    def __init__(self, path, system, grasp, samples=2, steps=2, seed=0):
        import l161 as L61
        self.dev = os.environ.get("OPLAY_PRED_DEVICE", "cpu"); self.model, self.B = L61.load(path, self.dev); self.T, ids = T61.tables(self.dev)
        self.oi = ids["obj"][system]; self.gi = ids["grasp"][grasp]; self.fids = ids["fix"]; self.m0 = np.asarray(self.B["m0_prior"])
        self.path = f"{path}|{system}|{grasp}"; self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.head = "face"; self.prior_ratio = None; self.samples = samples; self.steps = steps; self.seed = seed
        self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

    @torch.no_grad()
    def __call__(self, ctx):
        import l158 as L
        t_ = time.time(); x, meta, nom = P58.features(ctx, self.flat); K = x.shape[0]
        C = torch.as_tensor(np.concatenate([x[:, a:b] for a, b in P58.SEG_C], 1), dtype=torch.float32, device=self.dev); s0, m0 = L.plan_state(C, self.m0)
        ids = lambda v: torch.full((K,), v, device=self.dev); c = torch.cat([C, self.model.geo(ids(self.oi), ids(self.gi), ids(self.fids[self.fix_kind(ctx)]), self.T)], 1)
        o = L.rollout(self.model.core, s0, m0, P58.window(ctx["A"]).to(self.dev), torch.as_tensor(nom, device=self.dev), c, samples=self.samples, steps=self.steps, seed=self.seed, end_rule="cum", clamp=True)
        com, Rw = P58.world_pose(o["S_end"].cpu(), meta["RF"].numpy(), meta["com_d"].numpy()); Rw = D7.proj_so3(Rw); P = D7.plan_dict(com, Rw, o["p_lost"].mean(0).cpu().numpy())
        self.lat.append(time.time() - t_); return dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=P["spread"], members=P["members"], modes=P["modes"])


def make(spec, seed=0):
    """g61:<model dir>|<system>|<grasp>; the model family stored in model.pt selects the predictor (o_dit / o_mlp outcome, mlp / dit per-step)."""
    path, system, grasp = spec.split(":", 1)[1].split("|"); fam = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu")["family"]
    return L61Pred(path, system, grasp, seed=seed) if fam in ("mlp", "dit") else G61Pred(path, system, grasp, seed=seed)
