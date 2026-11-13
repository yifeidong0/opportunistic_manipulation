"""Training of the Phase 2.8 world model: mixed-object batches, balanced windows, one-step + free-running 4/8/16-step rollout losses, resume, held-out metrics.
  python -m opportunistic_play.models.train28 --roots results/oplay28/play/w1 --out results/oplay28/wm/s1 --steps 6000 [--objects a,b,c] [--width 768]
Validation = 20 % of the episodes by hash; open-loop metrics reported for all windows and for contact windows, with the persistence baseline."""
from __future__ import annotations

import argparse, os, hashlib, json, os, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn

from opportunistic_play.common import dump_json, split_file, wxyz_to_R
from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import GeomWM, OUT, SCALE, N_OUT as N_OUT_BASE

KEYS = ("com", "cR", "cv", "cw", "tp", "tR", "tv", "tw", "fix", "gR", "gt")
# Phase 3.1: gR / gt = the held tool's pose in the TCP frame (T_GT) per tick; identity / zero for rigid-tool data
SHARD_KEYS = ("action", "cube_q", "cube_p", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "agg_J", "modes")
LEGACY_SPLIT = False


def ev210_labels(com, R_, v, w, act, left, ep):
    """Phase 2.10 generic object events of the NEXT tick (multi-label, from kinematics and contact flags only; training labels, never planner inputs):
    slide = touching the table or a fixture, planar speed > 1 cm/s, angular speed < 0.3 rad/s; pivot = touching, angular speed about a horizontal axis
    > 0.3 rad/s; tip_soon = the body-frame gravity direction turns by > 30 deg within the next 15 ticks of the episode (change of the load-bearing face);
    impact = linear velocity changes by > 0.15 m/s in one tick; settle = moving now (> 1 cm/s or > 0.2 rad/s) and at rest within 5 ticks with no robot
    contact; rest = |v| < 5 mm/s and |w| < 0.05 rad/s."""
    n = len(com); nx = np.minimum(np.arange(n) + 1, n - 1); same = (ep[nx] == ep) & (left > 0); sup = (act[:, 1] > 0) | (act[:, 2] > 0); sp = np.linalg.norm(v[:, :2], axis=1); wn = np.linalg.norm(w, axis=1); wh = np.linalg.norm(w[:, :2], axis=1)
    rest = (np.linalg.norm(v, axis=1) < 0.005) & (wn < 0.05); slide = sup & (sp > 0.01) & (wn < 0.3); pivot = sup & (wh > 0.3)
    dn = R_[:, 2, :]; j = np.minimum(np.arange(n) + 15, n - 1); tip = np.zeros(n, bool)
    for k in (5, 10, 15):
        jj = np.minimum(np.arange(n) + k, n - 1); tip |= (ep[jj] == ep) & ((dn * dn[jj]).sum(1) < np.cos(np.radians(30.0)))
    imp = np.zeros(n, bool); imp[:-1] = np.linalg.norm(v[1:] - v[:-1], axis=1) > 0.15; moving = (np.linalg.norm(v, axis=1) > 0.01) | (wn > 0.2); settle = np.zeros(n, bool)
    for k in range(1, 6):
        jj = np.minimum(np.arange(n) + k, n - 1); settle |= moving & (ep[jj] == ep) & rest[jj] & (act[jj, 0] == 0)
    L = np.stack([slide, pivot, tip, imp, settle, rest], 1)[nx] & same[:, None]
    print("ev210 label rates", dict(zip(("slide", "pivot", "tip_soon", "impact", "settle", "rest"), np.round(L.mean(0), 4).tolist())), flush=True)
    return L.astype(np.float32)


class Data:
    def __init__(self, wm, dirs, device, val_frac=0.2, seed=0, max_eps=None, event_weight=0.0, n_fix=0, tick_limit=None, cap=None, skip=None):
        from opportunistic_play.objects import ObjectModel
        self.n_fix = n_fix; shard = (None, None); self.cum = {}
        arr = {k: [] for k in KEYS}; A = []; act = []; F = []; MD = []; oid = []; tid = []; left = []; ep = []; val = []; pair = []; pairs = {}; n_ep = 0; objs = {}
        for d in map(Path, dirs):
            idx = json.loads((d / "index.json").read_text()); spec = idx["manifest"]["object_spec"]; key = spec.get("name") if spec.get("scale") else spec.get("asset", spec.get("name"))
            if key not in objs:
                objs[key] = ObjectModel.from_spec(spec)
            o = wm.add_object(key, objs[key]); com_b = np.asarray(wm.O["com"][o], float)
            keep_sc = None
            if cap is not None and idx.get("scenes") and "ticks" in idx["scenes"][0]:                # play budget (Phase 2.10 play): scenes in collection order while their simulated ticks fit in `cap`
                cs = np.cumsum([s_["ticks"] for s_ in idx["scenes"]]); keep_sc = set(int(k) for k in np.flatnonzero(cs <= cap))
                part = None
                if os.environ.get("OPLAY_CAP_MODE") == "frac" and len(keep_sc) < len(cs):        # Phase 2.10b: the next scene counts in part, its first episodes in proportion to the budget left (equal budgets across arms)
                    j = len(keep_sc); b_left = cap - (cs[j - 1] if j else 0); ne = sum(1 for e_ in idx["episodes"] if int(e_.get("scene", -1)) == j); part = (j, int(np.floor(ne * b_left / max(idx["scenes"][j]["ticks"], 1))))
                    keep_sc.add(j); seen_part = [0]
            for e in idx["episodes"]:
                if keep_sc is not None and int(e.get("scene", -1)) not in keep_sc:
                    continue
                if keep_sc is not None and part is not None and int(e.get("scene", -1)) == part[0]:
                    seen_part[0] += 1
                    if seen_part[0] > part[1]:
                        continue
                # skip(d, e) -> True drops an episode entirely (Phase 3.8 root-level hold-out); None keeps every episode (all earlier phases)
                if skip is not None and skip(d, e):
                    continue
                if e["n_ticks"] < 8 or (tick_limit is not None and int(hashlib.sha256(f"{d}{e['file']}{e.get('key', '')}".encode()).hexdigest(), 16) % 1000 >= 1000 * tick_limit):
                    continue
                t = wm.add_tool(e["effector_id"])
                if "key" in e:                                                                    # Phase 2.9 shard: many rollouts in one file, keys "<rollout>/<array>"
                    if shard[0] != d / e["file"]:
                        shard = (d / e["file"], dict(np.load(d / e["file"], allow_pickle=True)))
                    z = {k.split("/", 1)[1]: v for k, v in ((f"{e['key']}/{n}", shard[1][f"{e['key']}/{n}"]) for n in SHARD_KEYS + (("T_GT",) if f"{e['key']}/T_GT" in shard[1] else ()))}
                else:
                    z = np.load(d / e["file"], allow_pickle=True)
                T = len(z["action"]); q = z["cube_q"]
                from scipy.spatial.transform import Rotation as R
                Rm = R.from_quat(q[:, [1, 2, 3, 0]]).as_matrix().astype(np.float32); Rt = R.from_quat(z["tcp_q"][:, [1, 2, 3, 0]]).as_matrix().astype(np.float32)
                arr["com"].append((z["cube_p"] + (Rm @ com_b.astype(np.float32))).astype(np.float32)); arr["cR"].append(Rm); arr["cv"].append(z["cube_v"].astype(np.float32)); arr["cw"].append(z["cube_w"].astype(np.float32))
                arr["tp"].append(z["tcp_p"].astype(np.float32)); arr["tR"].append(Rt); arr["tv"].append(z["tcp_v"].astype(np.float32)); arr["tw"].append(z["tcp_w"].astype(np.float32))
                has_g = "T_GT" in (z.files if hasattr(z, "files") else z)
                Tg = np.asarray(z["T_GT"], np.float32).reshape(-1, 4, 4) if has_g else np.tile(np.eye(4, dtype=np.float32), (T + 1, 1, 1))
                arr["gR"].append(Tg[:, :3, :3].astype(np.float32)); arr["gt"].append(Tg[:, :3, 3].astype(np.float32))
                sg = e.get("step_geometry"); fl = e.get("fixtures"); f = np.zeros(7, np.float32) if self.n_fix == 0 else np.zeros((self.n_fix, 8), np.float32); bx = fl if fl is not None else ([sg] if sg else [])
                for i_, b_ in enumerate(bx):
                    if self.n_fix:
                        f[i_, 0] = 1.0; f[i_, 1:4] = b_["center"]; f[i_, 4:7] = b_["half"]; f[i_, 7] = b_.get("yaw", 0.0)
                    else:
                        f[0] = 1.0; f[1:4] = b_["center"]; f[4:7] = b_["half"]
                arr["fix"].append(np.tile(f, (T + 1, *([1] * f.ndim))))
                A.append(np.concatenate([z["action"].astype(np.float32), np.zeros((1, 7), np.float32)])); act.append(z["tokens"][:, :, 0].astype(np.float32)); F.append(z["agg_J"][:, 0].astype(np.float32)); MD.append(z["modes"].astype(np.int8))
                oid.append(np.full(T + 1, o)); tid.append(np.full(T + 1, t)); left.append(T - np.arange(T + 1)); ep.append(np.full(T + 1, n_ep))
                key = (e["episode_id"] + str(seed)) if LEGACY_SPLIT else (str(d) + e["file"] + str(seed))                 # legacy = the exact Phase 2.7 episode split, for same-split comparisons
                h = int(hashlib.sha256(key.encode()).hexdigest(), 16) % 1000; val.append(np.full(T + 1, h < val_frac * 1000))
                pk = (o, t); pairs.setdefault(pk, len(pairs)); pair.append(np.full(T + 1, pairs[pk])); n_ep += 1
        self.dev = device; self.n_ep = n_ep
        self.s = {k: torch.as_tensor(np.concatenate(v), device=device) for k, v in arr.items()}
        self.a = torch.as_tensor(np.concatenate(A), device=device); self.active = torch.as_tensor(np.concatenate(act), device=device); self.F = torch.as_tensor(np.concatenate(F), device=device); self.modes = torch.as_tensor(np.concatenate(MD).astype(np.int64), device=device)
        self.oid = torch.as_tensor(np.concatenate(oid), device=device); self.tid = torch.as_tensor(np.concatenate(tid), device=device)
        left = np.concatenate(left); val = np.concatenate(val); pair = np.concatenate(pair); self.left = torch.as_tensor(left, device=device)
        com = np.concatenate(arr["com"]); R_ = np.concatenate(arr["cR"]); act_ = np.concatenate(act)
        # per-tick regime labels from the next tick
        nxt = np.minimum(np.arange(len(com)) + 1, len(com) - 1); dp = np.linalg.norm(com[nxt] - com, axis=1); tr = np.einsum("ijk,ijk->i", R_, R_[nxt]); dth = np.arccos(np.clip((tr - 1) / 2, -1, 1))
        moved = ((dp > 5e-4) | (dth > np.radians(0.3))) & (left > 0); self.moved = torch.as_tensor(moved, device=device, dtype=torch.float32)
        change = (np.abs(act_[nxt] - act_).sum(1) > 0) & (left > 0)
        w = 1.0 + 6.0 * (act_[:, 0] > 0) + 10.0 * (dth > np.radians(1.0)) + 10.0 * change
        if event_weight > 0:                                                                  # support-changing events are rare and decide tilts: windows where the body-frame gravity direction turns by more than 30 deg within 15 ticks count extra
            dn = R_[:, 2, :]; j = np.minimum(np.arange(len(com)) + 15, len(com) - 1); same = np.concatenate(ep)[j] == np.concatenate(ep); ev = same & ((dn * dn[j]).sum(1) < np.cos(np.radians(30.0))); w = w + event_weight * np.convolve(ev.astype(float), np.ones(15), mode="same"); print("support-change ticks", round(float(ev.mean()), 4), flush=True)
        ker = np.ones(8) / 8.0; w = np.convolve(w, ker, mode="same")                          # windows that contain the event, not only their first tick
        tot = np.bincount(pair, weights=w, minlength=len(pairs)); w = w / tot[pair]; w[val | (left < 1)] = 0.0
        self.w = w; self.val = val; self.left_np = left; self.contact = np.convolve(act_[:, 0], np.ones(5)[::-1] / 5, mode="same") > 0
        self.ev = torch.as_tensor(ev210_labels(com, R_, np.concatenate(arr["cv"]), np.concatenate(arr["cw"]), act_, left, np.concatenate(ep)), device=device)
        print(f"data: {len(com)} ticks, {n_ep} episodes, {len(pairs)} pairs, {len(objs)} objects, moved {moved.mean():.3f}, robot contact {(act_[:, 0] > 0).mean():.3f}, val {val.mean():.3f}", flush=True)

    def sample(self, n, K, rng):
        if K not in self.cum:                                                                 # inverse-CDF table per window length: rng.choice with p costs a full cumsum per batch, too slow at millions of ticks
            w = self.w * (self.left_np >= K); c = np.cumsum(w); self.cum[K] = c / c[-1]
        return torch.as_tensor(np.searchsorted(self.cum[K], rng.random(n)), device=self.dev)

    def state(self, i):
        d = {k: self.s[k][i] for k in KEYS}; d["oid"] = self.oid[i]; d["tid"] = self.tid[i]; return d


def losses(wm, D, i0, K):
    M = wm.n_members; s = D.state(i0); L = 0.0; log = {}
    for k in range(K):
        i = i0 + k; a = D.a[i]; y, RF, aux = wm.predict(s, a); s2 = wm.compose(s, a, y, RF, aux, hard=False); t = D.state(i + 1)
        rot = so3.geodesic(s2["cR"], t["cR"]); pos = (s2["com"] - t["com"]).norm(dim=-1)
        L_pose = Fn.smooth_l1_loss(pos / 0.01, torch.zeros_like(pos)) + Fn.smooth_l1_loss(rot / 0.08, torch.zeros_like(rot))
        g = lambda n: y[:, OUT[n][0]:OUT[n][1]]
        L_gate = Fn.binary_cross_entropy_with_logits(g("gate")[:, 0], D.moved[i]); L_c = Fn.binary_cross_entropy_with_logits(g("contact"), (D.active[i + 1] > 0).float(), pos_weight=torch.tensor([2.0, 1.0, 2.0], device=y.device))
        L_f = Fn.smooth_l1_loss(g("force")[:, 0], torch.log1p(D.F[i + 1]))
        L_tw = Fn.smooth_l1_loss((s2["cv"] - t["cv"]) / 0.15, 0 * t["cv"]) + Fn.smooth_l1_loss((s2["cw"] - t["cw"]) / 1.5, 0 * t["cw"]); L_tcp = Fn.smooth_l1_loss((s2["tp"] - t["tp"]) / 0.005, 0 * t["tp"])
        if k == 0:                                                                     # teacher-forced one-step targets in the interaction frame
            toF = lambda v: (v[:, None] @ RF)[:, 0]
            dp_t = toF(t["com"] - s["com"]) / SCALE["dp"]; dth_t = toF(so3.log(t["cR"] @ s["cR"].transpose(1, 2))) / SCALE["dth"]; m = D.moved[i][:, None]
            L_inc = (Fn.smooth_l1_loss(g("dp"), dp_t, reduction="none") * m).mean() + (Fn.smooth_l1_loss(g("dth"), dth_t, reduction="none") * m).mean()
            L = L + L_inc; log["inc"] = float(L_inc)
        L = L + (L_pose + 0.3 * L_tw + 0.2 * L_tcp + 0.3 * L_gate + 0.3 * L_c + 0.1 * L_f) / K
        if wm.cfg.get("ev210"):                                                        # Phase 2.10 auxiliary event heads, class-balanced
            o = N_OUT_BASE + (18 if wm.cfg.get("events") else 0); ye = y[:, o:o + 6]; te = D.ev[i]; pw = D.ev_pw
            L_ev = Fn.binary_cross_entropy_with_logits(ye, te, pos_weight=pw); L = L + float(wm.cfg.get("ev_w", 0.3)) * L_ev / K; log["ev"] = float(L_ev)
        if wm.cfg.get("events"):                                                       # contact modes of the next tick, one label per pair and mode, overlapping allowed
            ym = y[:, 20:38]; tm = Fn.one_hot(D.modes[i + 1], 8)[..., 1:7].reshape(ym.shape).float(); L = L + 0.3 * Fn.binary_cross_entropy_with_logits(ym, tm, pos_weight=torch.full_like(ym[0], 4.0)) / K
        log["rot"] = float(torch.rad2deg(rot).mean()); log["pos_cm"] = float(100 * pos.mean())
        s = s2
    return L, log


@torch.no_grad()
def open_loop(wm, D, horizons=(1, 5, 15), n=768, seed=1, regime="all"):
    wm.net.eval(); H = max(horizons); M = wm.n_members; rng = np.random.default_rng(seed); ok = D.val & (D.left_np >= H)
    if regime == "contact":
        ok = ok & D.contact
    idx = np.where(ok)[0]
    if len(idx) == 0:
        return {}
    idx = rng.choice(idx, min(n, len(idx)), replace=False); i0 = torch.as_tensor(np.tile(idx, M), device=D.dev); s = D.state(i0); s0 = dict(s); out = {}
    for k in range(H):
        a = D.a[i0 + k]; y, RF, aux = wm.predict(s, a); s = wm.compose(s, a, y, RF, aux, hard=True)
        if k + 1 in horizons:
            t = D.state(i0 + k + 1); r = torch.rad2deg(so3.geodesic(s["cR"], t["cR"])).reshape(M, -1); p = 100 * (s["com"] - t["com"]).norm(dim=-1).reshape(M, -1)
            rm = so3.mean_rotation(s["cR"].reshape(M, -1, 3, 3), 0); e = torch.rad2deg(so3.geodesic(rm, t["cR"].reshape(M, -1, 3, 3)[0])); p0 = torch.rad2deg(so3.geodesic(s0["cR"], t["cR"])).reshape(M, -1)[0]
            out[f"rot_h{k + 1}"] = dict(mean=float(e.mean()), median=float(e.median()), p90=float(e.quantile(0.9)), member_mean=float(r.mean()), persist=float(p0.mean())); out[f"pos_h{k + 1}"] = dict(mean=float(p.mean()), median=float(p.median()))
    return out


def schedule(it, steps, kmax=16):
    f = it / steps
    if f < 0.08:
        return 1
    if kmax > 16:
        return int(np.random.choice([4, 8, 16, kmax], p=[0.45, 0.3, 0.2, 0.05] if f < 0.5 else [0.25, 0.3, 0.3, 0.15]))
    return int(np.random.choice([4, 8, 16], p=[0.5, 0.3, 0.2] if f < 0.5 else [0.3, 0.35, 0.35]))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--objects", default=None); ap.add_argument("--width", type=int, default=768); ap.add_argument("--members", type=int, default=7); ap.add_argument("--batch", type=int, default=192); ap.add_argument("--lr", type=float, default=7e-4); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--legacy-split", action="store_true"); ap.add_argument("--local", action="store_true"); ap.add_argument("--events", action="store_true"); ap.add_argument("--film", action="store_true"); ap.add_argument("--event-weight", type=float, default=0.0); ap.add_argument("--kmax", type=int, default=16); ap.add_argument("--n-fix", dest="n_fix", type=int, default=0, help="fixture slots per state; 0 = the Phase 2.8 single box"); ap.add_argument("--keep-frac", dest="max_ticks", type=float, default=None, help="matched-data ablations: keep this share of the episodes, by hash"); ap.add_argument("--init", default=None, help="warm start from this checkpoint (extra output rows start at zero)"); ap.add_argument("--tools", default=None, help="comma list: only these held tools"); ap.add_argument("--ev210", action="store_true"); ap.add_argument("--ev-w", dest="ev_w", type=float, default=0.3); ap.add_argument("--max-ticks-per", dest="cap", type=int, default=None, help="only the first N simulated ticks of each dataset (play budgets)")
    a = ap.parse_args(); globals()["LEGACY_SPLIT"] = a.legacy_split; dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out)
    if str(os.environ.get("OPLAY_DEVICE", "cpu")).startswith("cuda") and torch.cuda.is_available():                    # leave GPU memory to the desktop: a full GPU stalls other programs
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.55")))
    out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed); rng = np.random.default_rng(a.seed)
    allowed = set(a.objects.split(",")) if a.objects else None
    sp_ = json.loads(split_file().read_text()); sealed = set(sp_["test"]) | set(sp_.get("dev_exposed", []))
    dirs = sorted(p.parent for r in a.roots for p in Path(r).glob("*/*/ds/index.json")); dirs = [d for d in dirs if d.parent.parent.name not in sealed and (allowed is None or d.parent.parent.name in allowed)]
    if a.tools:
        tl = {t.split(":")[-1] for t in a.tools.split(",")}; dirs = [d for d in dirs if d.parent.name in tl]
    assert not any(d.parent.parent.name in sealed for d in dirs); print(len(dirs), "datasets", flush=True)
    ck = out / "train_state.json"; t0 = time.time(); start = 0
    if ck.exists() and (out / "ensemble.pt").exists():
        wm = GeomWM.load(out); st = json.loads(ck.read_text()); start = int(st["it"]) + 1
    elif a.init:
        wm = GeomWM.load(a.init); w0 = {k: v.clone() for k, v in wm.net.state_dict().items()}; c = dict(wm.cfg, ev210=a.ev210, ev_w=a.ev_w, init=a.init)
        wm = GeomWM(c["n_members"], c["width"], c["depth"], c["pw"], {k: c[k] for k in ("local", "events", "film", "ev210") if k in c}); wm.cfg = c; sd = wm.net.state_dict()
        for k, v in w0.items():
            if sd[k].shape == v.shape:
                sd[k] = v
            else:                                                             # last layer with extra event rows: copy the old rows, new rows start at zero
                sd[k] = torch.zeros_like(sd[k]); sl = tuple(slice(0, n) for n in v.shape); sd[k][sl] = v
        wm.net.load_state_dict(sd); old = GeomWM.load(a.init); wm.O, wm.T, wm.obj_ids, wm.tool_ids = old.O, old.T, old.obj_ids, old.tool_ids; wm._stack(); print("warm start from", a.init, flush=True)
    else:
        wm = GeomWM(a.members, a.width, 3, cfg_extra=dict(local=a.local, events=a.events, film=a.film, ev210=a.ev210)); wm.cfg["ev_w"] = a.ev_w
    wm.to(dev); D = Data(wm, dirs, dev, seed=a.seed, event_weight=a.event_weight, n_fix=a.n_fix, tick_limit=a.max_ticks, cap=a.cap); wm._stack(); fr = D.ev[torch.as_tensor(~D.val, device=D.ev.device)].mean(0).clamp(1e-4, 0.5); D.ev_pw = ((1 - fr) / fr).clamp(1.0, 50.0); opt = torch.optim.Adam(wm.parameters(), lr=a.lr); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, a.steps, eta_min=a.lr * 0.05)
    if start and (out / "optimizer.pt").exists():
        opt.load_state_dict(torch.load(out / "optimizer.pt", map_location=dev))
        for _ in range(start):
            sch.step()
    M = wm.n_members
    for it in range(start, a.steps):
        wm.net.train(); K = schedule(it, a.steps, a.kmax); B = {1: a.batch * 2, 4: a.batch, 8: a.batch // 2 + 32, a.kmax: a.batch // 5 + 8, 16: a.batch // 3 + 16}[K]; i0 = D.sample(M * B, K, rng); opt.zero_grad(set_to_none=True)
        L, log = losses(wm, D, i0, K); L.backward(); torch.nn.utils.clip_grad_norm_(wm.parameters(), 5.0); opt.step(); sch.step()
        if it % 250 == 0 or it == a.steps - 1:
            v = open_loop(wm, D, n=384, regime="contact"); rec = dict(it=it, K=K, loss=float(L), **log, t=time.time() - t0, val_contact={k: round(x["mean"], 2) for k, x in v.items()})
            wm.train_log.append(rec); print(json.dumps(rec), flush=True)
        if it and it % 500 == 0:
            wm.save(out); torch.save(opt.state_dict(), out / "optimizer.pt"); dump_json(dict(it=it, steps=a.steps), ck)
    wm.save(out); torch.save(opt.state_dict(), out / "optimizer.pt"); dump_json(dict(it=a.steps - 1, steps=a.steps, finished=True), ck)
    m = dict(all=open_loop(wm, D, n=1024, regime="all"), contact=open_loop(wm, D, n=1024, regime="contact"), wall_s=time.time() - t0, datasets=[str(d) for d in dirs], ticks=int(len(D.w)), objects=list(wm.obj_ids), tools=list(wm.tool_ids), args=vars(a))
    dump_json(m, out / "metrics.json"); print(json.dumps({k: m[k] for k in ("all", "contact")}), flush=True)


if __name__ == "__main__":
    main()
