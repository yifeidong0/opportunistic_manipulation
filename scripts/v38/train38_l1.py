"""Phase 3.8 tick-model (L1-38) training: the Phase 3.1/3.6 GeomWM31 trainer (scripts/v31/train31.py) with the tool-relative increment loss (gres) REMOVED (rigid attachment: its target is identically zero, instructions §6.3) and the dataset glob changed to play38 layout (<root>/<ctx>/index.json). Otherwise identical: same architecture, schedule, checkpointing. Reuses the Phase 2.8 trainer's data loader, sampler, schedule and checkpointing
(models/train28.py; the loader now carries gR / gt = T_GT per tick) and adds the tool-relative increment loss. From scratch (no previous
weights). Open-loop validation reports target rotation / position errors and the relative tool-pose error, with the constant-relative baseline.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v38/train38_l1.py --roots results/phase_3_8/play/A ... --out results/phase_3_8/models/l1_pilot --steps 3000 --members 5 --width 512"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn

sys.path.insert(0, "src")
import opportunistic_play.models.train28 as T28
from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import OUT, SCALE
from opportunistic_play.models.wm31 import GeomWM31, OUT31, SCALE_GT, SCALE_GTH
from opportunistic_play.common import dump_json


def losses31(wm, D, i0, K):
    M = wm.n_members; s = D.state(i0); L = 0.0; log = {}
    for k in range(K):
        i = i0 + k; a = D.a[i]; y, RF, aux = wm.predict(s, a); s2 = wm.compose(s, a, y, RF, aux, hard=False); t = D.state(i + 1)
        rot = so3.geodesic(s2["cR"], t["cR"]); pos = (s2["com"] - t["com"]).norm(dim=-1)
        L_pose = Fn.smooth_l1_loss(pos / 0.01, torch.zeros_like(pos)) + Fn.smooth_l1_loss(rot / 0.08, torch.zeros_like(rot))
        g = lambda n: y[:, OUT[n][0]:OUT[n][1]]
        L_gate = Fn.binary_cross_entropy_with_logits(g("gate")[:, 0], D.moved[i]); L_c = Fn.binary_cross_entropy_with_logits(g("contact"), (D.active[i + 1] > 0).float(), pos_weight=torch.tensor([2.0, 1.0, 2.0], device=y.device))
        L_f = Fn.smooth_l1_loss(g("force")[:, 0], torch.log1p(D.F[i + 1]))
        L_tw = Fn.smooth_l1_loss((s2["cv"] - t["cv"]) / 0.15, 0 * t["cv"]) + Fn.smooth_l1_loss((s2["cw"] - t["cw"]) / 1.5, 0 * t["cw"]); L_tcp = Fn.smooth_l1_loss((s2["tp"] - t["tp"]) / 0.005, 0 * t["tp"])
        grot = so3.geodesic(s2["gR"], t["gR"]); gpos = (s2["gt"] - t["gt"]).norm(dim=-1); L_g = Fn.smooth_l1_loss(gpos / SCALE_GT, torch.zeros_like(gpos)) + Fn.smooth_l1_loss(grot / SCALE_GTH, torch.zeros_like(grot))
        if k == 0:
            toF = lambda v: (v[:, None] @ RF)[:, 0]
            dp_t = toF(t["com"] - s["com"]) / SCALE["dp"]; dth_t = toF(so3.log(t["cR"] @ s["cR"].transpose(1, 2))) / SCALE["dth"]; m = D.moved[i][:, None]
            L_inc = (Fn.smooth_l1_loss(g("dp"), dp_t, reduction="none") * m).mean() + (Fn.smooth_l1_loss(g("dth"), dth_t, reduction="none") * m).mean()
            gg = y[:, OUT31["gres"][0]:OUT31["gres"][1]]; gt_t = (t["gt"] - s["gt"]) / SCALE_GT; gth_t = so3.log(t["gR"] @ s["gR"].transpose(1, 2)) / SCALE_GTH
            L_ginc = Fn.smooth_l1_loss(gg[:, :3], gt_t) + Fn.smooth_l1_loss(gg[:, 3:], gth_t); L = L + L_inc; log["inc"] = float(L_inc); log["ginc"] = float(L_ginc)
        L = L + (L_pose + 0.3 * L_tw + 0.2 * L_tcp + 0.3 * L_gate + 0.3 * L_c + 0.1 * L_f) / K
        log["rot"] = float(torch.rad2deg(rot).mean()); log["pos_cm"] = float(100 * pos.mean()); log["g_mm"] = float(1000 * gpos.mean()); log["g_deg"] = float(torch.rad2deg(grot).mean())
        s = s2
    return L, log


@torch.no_grad()
def open_loop31(wm, D, horizons=(1, 5, 10), n=768, seed=1, regime="all", freeze_rel=False):
    wm.net.eval(); H = max(horizons); M = wm.n_members; rng = np.random.default_rng(seed); ok = D.val & (D.left_np >= H)
    if regime == "contact":
        ok = ok & D.contact
    idx = np.where(ok)[0]
    if len(idx) == 0:
        return {}
    idx = rng.choice(idx, min(n, len(idx)), replace=False); i0 = torch.as_tensor(np.tile(idx, M), device=D.dev); s = D.state(i0); s0 = dict(s); out = {}; old = wm.freeze_rel; wm.freeze_rel = freeze_rel
    for k in range(H):
        a = D.a[i0 + k]; y, RF, aux = wm.predict(s, a); s = wm.compose(s, a, y, RF, aux, hard=True)
        if k + 1 in horizons:
            t = D.state(i0 + k + 1); rm = so3.mean_rotation(s["cR"].reshape(M, -1, 3, 3), 0); e = torch.rad2deg(so3.geodesic(rm, t["cR"].reshape(M, -1, 3, 3)[0])); p = 100 * (s["com"].reshape(M, -1, 3).mean(0) - t["com"].reshape(M, -1, 3)[0]).norm(dim=-1)
            grm = so3.mean_rotation(s["gR"].reshape(M, -1, 3, 3), 0); ge = torch.rad2deg(so3.geodesic(grm, t["gR"].reshape(M, -1, 3, 3)[0])); gp = 1000 * (s["gt"].reshape(M, -1, 3).mean(0) - t["gt"].reshape(M, -1, 3)[0]).norm(dim=-1)
            ge0 = torch.rad2deg(so3.geodesic(s0["gR"].reshape(M, -1, 3, 3)[0], t["gR"].reshape(M, -1, 3, 3)[0])); gp0 = 1000 * (s0["gt"].reshape(M, -1, 3)[0] - t["gt"].reshape(M, -1, 3)[0]).norm(dim=-1)
            out[f"h{k + 1}"] = dict(rot_deg=float(e.mean()), pos_cm=float(p.mean()), rel_rot_deg=float(ge.mean()), rel_pos_mm=float(gp.mean()), rel_rot_const_deg=float(ge0.mean()), rel_pos_const_mm=float(gp0.mean()), n=int(len(idx)))
    wm.freeze_rel = old; return out


def seg_holdout_skip(dirs):
    """Root-level hold-out matching scripts/v38/seg38.py: an episode (scene si, trajectory key) belongs to the root of its play record; it is
    dropped when sha256(ctx|si:root)[:8] % 5 == 0 (seg38 'val') or ctx is a seg38 held-out context. Prints the dropped share."""
    import hashlib
    sys.path.insert(0, "scripts/v38"); from seg38 import HOLD, h16
    drop = set(); n_all = 0
    for d in dirs:
        ctx = d.name; I = json.loads((d / "index.json").read_text())
        for si in range(len(I["scenes"])):
            rf = d / f"rec_{si:05d}.json"
            if not rf.exists():
                continue
            for r in json.loads(rf.read_text()):
                if r.get("traj") is None:
                    continue
                n_all += 1
                if ctx in HOLD or h16(f"{ctx}|{si}:{r.get('root')}") % 5 == 0:
                    drop.add((str(d), si, r["traj"]))
    print(f"holdout-seg: dropping {len(drop)} of {n_all} recorded trajectories (seg38 val roots + held-out contexts)", flush=True)
    return lambda d, e: (str(d), int(e.get("scene", -1)), e.get("key")) in drop


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--steps", type=int, default=4000); ap.add_argument("--width", type=int, default=512); ap.add_argument("--members", type=int, default=5); ap.add_argument("--batch", type=int, default=256); ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--kmax", type=int, default=16); ap.add_argument("--working", default=""); ap.add_argument("--glob", default="*/index.json"); ap.add_argument("--local", action="store_true")
    ap.add_argument("--nfix", type=int, default=0, help="fixture slots with yaw in the training state (0 = Phase 3.8 encoding without yaw; Phase 3.9 uses 1)")
    ap.add_argument("--holdout-seg", action="store_true", help="drop every episode whose root is in the seg38 validation split or whose context is a seg38 held-out context (matched hold-out with the macro model)")
    a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed); rng = np.random.default_rng(a.seed)
    if dev.startswith("cuda") and torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(float(os.environ.get("OPLAY_GPU_FRACTION", "0.55")))
    dirs = sorted(p.parent for r in a.roots for p in Path(r).glob(a.glob)); print(len(dirs), "datasets", flush=True)
    ck = out / "train_state.json"; t0 = time.time(); start = 0
    if ck.exists() and (out / "ensemble.pt").exists():
        wm = GeomWM31.load(out); st = json.loads(ck.read_text()); start = int(st["it"]) + 1
    else:
        wm = GeomWM31(a.members, a.width, 3, cfg_extra=dict(working=json.loads(a.working) if a.working else {}, local=bool(a.local)))
    skip = seg_holdout_skip(dirs) if a.holdout_seg else None
    wm.to(dev); D = T28.Data(wm, dirs, dev, seed=a.seed, skip=skip, n_fix=a.nfix); wm._stack(); opt = torch.optim.Adam(wm.parameters(), lr=a.lr); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, a.steps)
    if start and (out / "optimizer.pt").exists():
        opt.load_state_dict(torch.load(out / "optimizer.pt", map_location=dev))
        for _ in range(start):
            sch.step()
    M = wm.n_members; h = dict(roots=a.roots, datasets=[str(d) for d in dirs], ticks=int(len(D.w)), episodes=int(D.n_ep), tools=list(wm.tool_ids), objects=list(wm.obj_ids), args=vars(a)); dump_json(h, out / "data_manifest.json")
    for it in range(start, a.steps):
        wm.net.train(); K = T28.schedule(it, a.steps, a.kmax); B = {1: a.batch * 2, 4: a.batch, 8: a.batch // 2 + 32, 16: a.batch // 3 + 16}[K]; i0 = D.sample(M * B, K, rng); opt.zero_grad(set_to_none=True)
        L, log = losses31(wm, D, i0, K); L.backward(); torch.nn.utils.clip_grad_norm_(wm.parameters(), 5.0); opt.step(); sch.step()
        if it % 200 == 0 or it == a.steps - 1:
            v = open_loop31(wm, D, n=384, regime="contact"); rec = dict(it=it, K=K, loss=float(L), **log, t=time.time() - t0, val_contact={k: {kk: round(vv, 2) for kk, vv in x.items()} for k, x in v.items()}); wm.train_log.append(rec); print(json.dumps(rec), flush=True)
        if it and it % 500 == 0:
            wm.save(out); torch.save(opt.state_dict(), out / "optimizer.pt"); dump_json(dict(it=it, steps=a.steps), ck)
    wm.save(out); torch.save(opt.state_dict(), out / "optimizer.pt"); dump_json(dict(it=a.steps - 1, steps=a.steps, finished=True), ck)
    m = dict(all=open_loop31(wm, D, n=1024, regime="all"), contact=open_loop31(wm, D, n=1024, regime="contact"), all_frozen_rel=open_loop31(wm, D, n=1024, regime="all", freeze_rel=True), contact_frozen_rel=open_loop31(wm, D, n=1024, regime="contact", freeze_rel=True), wall_s=time.time() - t0, **h)
    dump_json(m, out / "metrics.json"); print(json.dumps({k: m[k] for k in ("all", "contact", "all_frozen_rel")}), flush=True)


if __name__ == "__main__":
    main()
