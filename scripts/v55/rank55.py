"""Phase 5.5 Route B training terms (PLAN_55 §8.4): small-motion precision weighting and same-root goal-cost ranking on recorded candidate groups.
Groups: mpc55 --record decision files (root_XXX_dec.npz) of simulator-teacher trials. For one decision: the PLANNING-TIME model inputs of every
admissible candidate (state tensors, history, nominal commands, descriptor, candidate parameters -> the same tokens Predictor54 builds) and the
simulated settled-end outcome of each candidate from the same snapshot (centre of mass, rotation, physical loss). Goal cost = Phase 5.4 cost54
(rotation error in degrees; reposition: 2 x position error (cm) + max(rotation - 45, 0); repose: rotation + staged 2 x position; + 180 x loss),
without the preparation-progress term. Relabeled goals (training only): random yaw goal Rz(+-U(30, 90) deg) R_now, planar goal 5-15 cm from the
current centre of mass (loose rotation), and 90-deg tilt goal; costs of the SAME simulated outcomes are recomputed under each goal."""
import glob, json, math, sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.models import so3

DELTA, T_R = 5.0, 10.0; W_POS = 2.0; STAGE_W = 0.25; LOOSE = 45.0; LOST = 180.0
TRAIN_RANGE = (1000, 1999)


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def cost_np(com, Rm, goal, face_now, lost):
    Rm = np.array(Rm, float); bad = np.abs(np.linalg.det(Rm) - 1.0) > 0.1; Rm[bad] = np.eye(3)                       # not-simulated candidates (entry failure) carry zero matrices; masked by ok downstream
    rot = np.degrees((R.from_matrix(Rm) * goal["Rg"].inv()).magnitude())
    pos = 100.0 * np.linalg.norm(com[:, :2] - np.asarray(goal["xy"])[None, :2], axis=1) if goal["scored_pos"] else np.zeros(len(com))
    if goal["kind"] in ("yaw", "tilt"):
        J = rot
    elif goal["kind"] == "pos":
        J = W_POS * pos + np.maximum(rot - LOOSE, 0.0)
    else:
        w = W_POS * (STAGE_W if (goal["needs_face"] and face_now is not None and face_now != goal["face"]) else 1.0); J = rot + w * pos
    return J + LOST * np.asarray(lost, float)


def cost_t(com, Rm, goal, face_now, p_lost):
    """torch version: com (..., 3), Rm (..., 3, 3), p_lost (...)."""
    Rg = torch.as_tensor(goal["Rg"].as_matrix(), dtype=torch.float32, device=com.device); tr = (Rm.float() * Rg).sum((-1, -2)); rot = torch.rad2deg(torch.acos(((tr - 1) / 2).clamp(-1 + 1e-6, 1 - 1e-6)))
    pos = 100.0 * (com[..., :2].float() - torch.as_tensor(np.asarray(goal["xy"], np.float32)[:2], device=com.device)).norm(dim=-1) if goal["scored_pos"] else torch.zeros_like(rot)
    if goal["kind"] in ("yaw", "tilt"):
        J = rot
    elif goal["kind"] == "pos":
        J = W_POS * pos + Fn.relu(rot - LOOSE)
    else:
        w = W_POS * (STAGE_W if (goal["needs_face"] and face_now is not None and face_now != goal["face"]) else 1.0); J = rot + w * pos
    return J + LOST * p_lost.float()


def relabel_goals(com_now, R_now, rng, n):
    out = []
    for k in range(n):
        kind = ("yaw", "pos", "tilt")[k % 3]
        if kind == "yaw":
            th = np.radians(rng.uniform(30, 90)) * rng.choice([-1, 1]); Rg = R.from_euler("z", th) * R.from_matrix(R_now); out.append(dict(kind="yaw", Rg=Rg, xy=com_now[:2].copy(), scored_pos=False, needs_face=False, face=face_of(Rg.as_matrix())))
        elif kind == "pos":
            ang = rng.uniform(-np.pi, np.pi); dist = rng.uniform(0.05, 0.15); out.append(dict(kind="pos", Rg=R.from_matrix(R_now), xy=com_now[:2] + dist * np.array([np.cos(ang), np.sin(ang)]), scored_pos=True, needs_face=False, face=face_of(R_now)))
        else:
            ax = rng.choice(["x", "y"]); Rg = R.from_euler(ax, np.pi / 2 * rng.choice([-1, 1])) * R.from_matrix(R_now); out.append(dict(kind="tilt", Rg=Rg, xy=com_now[:2].copy(), scored_pos=False, needs_face=True, face=face_of(Rg.as_matrix())))
    return out


class Groups:
    def __init__(self, srcs, relabel=2, seed=0, split="train", max_groups=20000):
        self.relabel = relabel; self.groups = []; self.cache = {}; n_files = 0
        for src in srcs:
            for f in sorted(glob.glob(f"{src}/*/*/root_*.json")):
                if not Path(f).stem.split("_")[-1].isdigit():
                    continue
                res = json.loads(Path(f).read_text()); r = int(res["root"])
                if res.get("status") != "DONE" or not res.get("record"):
                    continue
                if split == "train" and not (TRAIN_RANGE[0] <= r <= TRAIN_RANGE[1]):
                    continue
                d_ = Path(f).parent; z = np.load(d_ / res["record"]); g = torch.load(d_ / res["goal_pickle"], weights_only=False); n_files += 1
                decs = {int(x["decision"]): x for x in res["decisions"]}
                for d in sorted({int(k.split("/")[0][1:]) for k in z.files}):
                    if f"d{d}/valid" not in z.files or d not in decs:
                        continue
                    ok = z[f"d{d}/ok"].astype(bool); valid = z[f"d{d}/valid"]
                    if ok.sum() < 3:
                        continue
                    pre = f"d{d}/"; st = {k[len(pre) + 3:]: z[k] for k in z.files if k.startswith(pre + "st_")}; hraw = {k[len(pre) + 2:]: z[k] for k in z.files if k.startswith(pre + "h_")}
                    cands = [decs[d]["cands"][int(i)]["u"] for i in valid]
                    self.groups.append(dict(file=f, root=r, task=res["task"], d=d, st=st, A=z[pre + "A_nom"], desc=z[pre + "desc"], nominal=z[pre + "nominal"].astype(bool), hraw=hraw or None, cands=cands, valid=np.asarray(valid), tag=Path(f).parent.name, ok=ok, end_com=z[pre + "end_com"], end_R=z[pre + "end_R"], lost=z[pre + "lost"], goal=g["goal"], face_now=decs[d].get("face_now")))
                    if len(self.groups) >= max_groups:
                        break
        print(f"[rank55] {len(self.groups)} groups from {n_files} trials ({split})", flush=True)

    def tokens(self, i, dev):
        if i in self.cache:
            mv = lambda v: v.to(dev) if torch.is_tensor(v) else ({kk: mv(vv) for kk, vv in v.items()} if isinstance(v, dict) else v)
            return {k: mv(v) for k, v in self.cache[i].items()}
        from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
        g = self.groups[i]; K = len(g["cands"]); st = {k: torch.as_tensor(v) for k, v in g["st"].items()}; hraw = {k: torch.as_tensor(v) for k, v in g["hraw"].items()} if g["hraw"] else None
        tok = C5.build_tokens5(st, torch.as_tensor(g["A"]), np.full(K, W.H41), hraw, np.full(K, -0.22), "cpu"); tok = M5.prepare5(tok, "cpu"); tok["desc"] = torch.as_tensor(np.asarray(g["desc"], np.float32))
        for k in ("ctx", "hist", "appr", "act"):
            tok[k] = tok[k].clamp(-8.0, 8.0)
        meta = tok["meta"]; raw = torch.as_tensor(np.stack([W.prim_raw(u, 0.0, False, bool(n)) for u, n in zip(g["cands"], g["nominal"])])); tok["prim"] = W.prim_tokens(raw, meta["R_d"], meta["RF"]).clamp(-8, 8); tok["nominal"] = torch.as_tensor(g["nominal"])
        tok.pop("fut", None); tok = M5.prepare5(tok, "cpu"); self.cache[i] = tok; return self.tokens(i, dev)

    def pred_cost(self, model, tok, goal, face_now):
        P = model(tok); meta = tok["meta"]
        if model.cfg["head"] == "mix":
            pm = P["mode"].float().softmax(-1); dt = W.decode_term(P["term_m"].float(), dict(RF=meta["RF"][:, None], com_d=meta["com_d"][:, None], R_d=meta["R_d"][:, None]))
            J = cost_t(dt["com"], dt["R"], goal, face_now, dt["p_lost"]); return (pm * J).sum(-1).mean(0)
        dt = W.decode_term(P["term"].float(), meta); return cost_t(dt["com"], dt["R"], goal, face_now, dt["p_lost"]).mean(0)

    def loss(self, model, rng, n, dev):
        Ls = []; npair = 0
        for i in rng.choice(len(self.groups), min(n, len(self.groups)), replace=False):
            g = self.groups[int(i)]; tok = self.tokens(int(i), dev); ok = g["ok"]; com_now = g["st"]["com"][0].astype(float); R_now = g["st"]["cR"][0].astype(float)
            goals = [(g["goal"], g["face_now"])] + [(x, None) for x in relabel_goals(com_now, R_now, rng, self.relabel)]
            for goal, fn in goals:
                Js = cost_np(g["end_com"].astype(float), g["end_R"].astype(float), goal, fn, g["lost"]); Js = np.where(ok, Js, np.nan)
                Jp = self.pred_cost(model, tok, goal, fn); idx = np.where(ok)[0]
                a_, b_ = np.meshgrid(idx, idx, indexing="ij"); m = (Js[a_] + DELTA < Js[b_])
                if m.sum() == 0:
                    continue
                ia = torch.as_tensor(a_[m], device=dev); ib = torch.as_tensor(b_[m], device=dev); Ls.append(Fn.softplus((Jp[ia] - Jp[ib]) / T_R).mean()); npair += int(m.sum())
        if not Ls:
            return torch.zeros((), device=dev), 0
        return torch.stack(Ls).mean(), npair

    @torch.no_grad()
    def evaluate(self, model, dev, max_groups=400):
        reg, rec, rho = [], [], []
        from scipy.stats import spearmanr
        for i in range(min(len(self.groups), max_groups)):
            g = self.groups[i]; tok = self.tokens(i, dev); ok = g["ok"]; Js = cost_np(g["end_com"].astype(float), g["end_R"].astype(float), g["goal"], g["face_now"], g["lost"]); Jp = self.pred_cost(model, tok, g["goal"], g["face_now"]).cpu().numpy()
            Jp = np.where(ok, Jp, np.inf); Js_ = np.where(ok, Js, np.inf); k = int(np.argmin(Jp)); best = float(Js_.min()); reg.append(float(Js_[k] - best)); rec.append(float(Js_[k] <= best + DELTA))
            if ok.sum() >= 3 and np.ptp(Js[ok]) > 1e-6:
                rho.append(float(spearmanr(Jp[ok], Js[ok]).correlation))
        return dict(n=len(reg), regret_mean=float(np.mean(reg)) if reg else None, regret_median=float(np.median(reg)) if reg else None, top1_recall=float(np.mean(rec)) if rec else None, spearman=float(np.nanmean(rho)) if rho else None)


def loss_prec(model, tok, w_fut_pose, w_term, member_weights, prec_w):
    """Ens54.loss with the terminal pose term of small-motion episodes (physical modes 0-2: no motion, planar, yaw) weighted by (1 + prec_w)."""
    P = model(tok); y = tok["fut"][None]; w = torch.ones(W.DIMS5["fut"], device=y.device); w[:9] = w_fut_pose; l = (((P["fut"].float() - y) ** 2) * w).mean((2, 3)); parts = dict(fut=float(l.mean()))
    t = tok["term"].float(); fe = tok["face_end"]; mo = tok["pmode"]; wp = 1.0 + prec_w * (mo <= 2).float()

    def term_loss(pt):
        pt = pt.float(); M_ = pt.shape[0]
        se = ((pt[..., :9] - t[None, :, :9]) ** 2).mean(-1) * w_fut_pose * wp[None] + ((pt[..., 9:12] - t[None, :, 9:12]) ** 2).mean(-1)
        bce = Fn.binary_cross_entropy_with_logits(pt[..., 12:16], t[None, :, 12:16].expand(M_, -1, -1), reduction="none").mean(-1)
        ce = Fn.cross_entropy(pt[..., 16:22].reshape(-1, 6), fe.repeat(M_), reduction="none").reshape(M_, -1)
        return se + bce + 0.5 * ce
    head = model.cfg["head"]
    if head in ("term", "shared"):
        lt = term_loss(P["term"])
    else:
        M_, B_ = P["term_m"].shape[:2]; lt = term_loss(P["term_m"][torch.arange(M_, device=y.device)[:, None], torch.arange(B_, device=y.device)[None, :], mo[None, :].expand(M_, -1)])
    l = l + w_term * lt; parts["term"] = float(lt.mean())
    if head in ("mix", "shared"):
        M_ = P["mode"].shape[0]; lm = Fn.cross_entropy(P["mode"].float().reshape(-1, W.N_MODES), mo.repeat(M_), reduction="none").reshape(M_, -1); l = l + 0.5 * lm; parts["mode"] = float(lm.mean())
    if member_weights is not None:
        l = l * member_weights
    return l.mean(), parts
