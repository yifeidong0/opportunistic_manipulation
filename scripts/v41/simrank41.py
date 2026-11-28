"""Phase 4.1 / 4.2 simulator-as-world-model diagnostic (PLAN_41 §6 'simulator rollout as a training-free upper-bound diagnostic', PLAN_42 §6 S):
for held-out same-start sibling groups of ONE play context (Phase 3.11 common scene: Phase 3.11 play or the Phase 4.1 matched-sibling play),
restore the exact archived simulator state of the group's parent entry (arch_<scene>.npz, as the collector did: set state, controller reset,
one zero-action settling step — two for in-contact entries as play38.restore), replay the RECORDED tick actions of every sibling open-loop and
measure the object. Reports replay integrity (restore pose error vs the record's start pose; rotation error between the replayed and the
recorded object at the 40-tick window end and at the record end; divergence tick), the simulator-ranked same-start metrics (Spearman rho /
top-1 regret / top-1 / top-3 of the replayed rotation magnitude at the window end vs the recorded one — the ranking ceiling of a predictor
that is the simulator itself, degraded only by restore error and chaotic divergence) and wall-clock latency per replayed tick. Group selection
replicates the chunks41 split rules (val lineages: sha256(root key) % 5 == 0; test scenes: sha256('test41|ctx|scene') % 8 == 0; Phase 3.11
held-out contexts: sha256(prefixed ctx) % 8 == 0), so the groups are the held-out ones the learned models are scored on.
  P39_CTX=<name> P39_SCALE=<s> OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \
    python scripts/v41/simrank41.py --ctx results/phase_4_1/play/M/<dir> --name <chunks41 ctx name> --out results/phase_4_1/analysis/simrank/<name>.json [--max-groups 12]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts/v41"))
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs

H41 = 40; HOLD38 = ("T12-O6-step-g0", "T14-O16-block-g0", "T5-O7-none-g0", "T23-O7-rail-g0")


def h16(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def unflat(z, j):
    out = {}
    for k in z.files:
        if k.startswith(f"{j}/"):
            parts = k.split("/")[1:]; d = out
            for p in parts[:-1]:
                d = d.setdefault(p, {})
            d[parts[-1]] = z[k]
    return out


def rot_mag(q_from, q_to):
    return float(geodesic_deg(wxyz_to_R(np.asarray(q_from, float)), wxyz_to_R(np.asarray(q_to, float))))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctx", required=True); ap.add_argument("--name", required=True); ap.add_argument("--out", required=True); ap.add_argument("--max-groups", type=int, default=12); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--all-groups", action="store_true", help="Phase 5 replay variance: every sibling group of the context, not only the held-out ones"); a = ap.parse_args()
    d = Path(a.ctx); I = json.loads((d / "index.json").read_text()); man = I["manifest"]; src = 1 if "phase_3_11" in str(d.resolve()) else 2
    import play41 as P41; P311 = P41.P311; P38 = P41.P38; P39 = P311.P39
    from play36gr import to_torch
    split = json.loads(P38.P31.split_file().read_text()); grasp = P38.CAT["grasps"][man["grasp_id"]]; x = man["args"]
    ns = __import__("argparse").Namespace(asset=x["asset"], tool=x["tool"], seed=0, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture=x.get("fixture", "none"), save_all=True)
    C = P41.Collector41(ns, split, grasp); T_GT = C.T_GT; spec = C.spec
    # held-out sibling groups of this context (chunks41 rules)
    ctx = a.name; ctx_hold = (src == 1 and h16(ctx) % 8 == 0); groups = []
    for si, sc in enumerate(I["scenes"]):
        rf = d / f"rec_{si:05d}.json"
        if not rf.exists() or not sc.get("start_valid"):
            continue
        recs = [r for r in json.loads(rf.read_text()) if r.get("traj") is not None and r["endpoint"] != "entry_fail"]; by = {}
        for r in recs:
            root_key = f"{ctx}|{si}:{r.get('root')}"; sp = 2 if ctx_hold else (1 if h16(root_key) % 5 == 0 else 0)
            if sp == 0 and h16(f"test41|{ctx}|{si}") % 8 == 0:
                sp = 3
            if sp == 0 and not a.all_groups:
                continue
            by.setdefault((si, r.get("decision"), r.get("parent")), []).append((r, sp))
        for k, mem in by.items():
            if len(mem) >= 3:
                groups.append((k, mem))
    groups.sort(key=lambda g: hashlib.sha256(f"simrank41|{ctx}|{g[0]}".encode()).hexdigest()); groups = groups[:a.max_groups]
    out = dict(ctx=str(d), name=ctx, src=src, n_groups=len(groups), groups=[], tool=x["tool"], asset=x["asset"], fixture=x.get("fixture"))
    if not groups:
        atomic(out, a.out); print("no held-out groups"); return
    env = None; cur_scene = None; t_job = time.time(); rows = []
    for (si, dec, parent), mem in groups:
        sc = I["scenes"][si]
        if cur_scene != si:
            if env is not None:
                env.close()
            P39._cur["phys"] = sc["phys"]; fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])] or None
            env = P38.make_rigid_env(x["tool"], T_GT, grasp_width=grasp["width"], tool_collision="coacd", object_spec=spec, fixtures=fx); u = env.unwrapped; env.reset(seed=int(sc["seed"])); cur_scene = si
            Z = np.load(d / f"arch_{si:05d}.npz"); A = json.loads((d / f"arch_{si:05d}.json").read_text()); kinds = {e["j"]: e["kind"] for e in A["entries"]}; S = np.load(d / f"sc_{si:05d}.npz")
        state = unflat(Z, parent); g = dict(scene=si, decision=dec, parent=parent, kind=kinds.get(parent), members=[])
        for r, sp in mem:
            j = r["traj"]; act = S[f"{j}/action"]; q_rec = S[f"{j}/cube_q"]; p_rec = S[f"{j}/cube_p"]; ph = S[f"{j}/phase"]; nav = np.array([str(p) == "NAV" for p in ph]); t_acq = int(np.argmin(nav)) if not nav.all() else 0; T = len(q_rec)
            t0 = time.time(); u.set_state_dict(to_torch(state, u.get_state_dict())); u.agent.controller.reset(); need = kinds.get(parent) in ("transient", "handoff")
            for _ in range(2 if need else 1):
                env.step(torch.zeros(1, 7)); m = u.measure(); touching = bool(aggregate_pairs(m)["active"][PAIR_IDX["robot"]])
                if touching or not need:
                    break
            u.agent.controller.reset(); m = u.measure(); dp0 = float(np.linalg.norm(np.asarray(m["p"]) - np.asarray(r["p0"]))); dq0 = rot_mag(m["q"], r["q0"])
            qs = [np.asarray(m["q"], float)]; ps = [np.asarray(m["p"], float)]; lost = False
            for t in range(len(act)):
                env.step(torch.as_tensor(act[t], dtype=torch.float32)[None]); m = u.measure(); qs.append(np.asarray(m["q"], float)); ps.append(np.asarray(m["p"], float))
            qs = np.array(qs); ps = np.array(ps); n = min(len(qs), T); te = min(t_acq + H41, T - 1); te_s = min(te, len(qs) - 1)
            err_t = [rot_mag(qs[t], q_rec[t]) for t in range(n)]; div = next((t for t, e in enumerate(err_t) if e > 10.0), None)
            g["members"].append(dict(traj=j, endpoint=r["endpoint"], face_change=bool(r.get("face_change")), restore_dp_mm=1000 * dp0, restore_dq_deg=dq0, ticks=len(act), t_acq=t_acq, rot_err_end_deg=err_t[te_s] if te_s < n else None, rot_err_last_deg=err_t[n - 1], pos_err_end_cm=100 * float(np.linalg.norm(ps[te_s] - p_rec[te_s])) if te_s < n else None,
                                     diverge_tick=div, mag_sim=rot_mag(qs[0], qs[te_s]), mag_rec=rot_mag(q_rec[0], q_rec[te]), wall_s=time.time() - t0, split=sp))
        ms = g["members"]; mt = np.array([m_["mag_rec"] for m_ in ms]); mp = np.array([m_["mag_sim"] for m_ in ms])
        if np.ptp(mt) > 1.0:
            rho = spearmanr(mp, mt).correlation; ib = int(np.argmax(mt)); ip = int(np.argmax(mp)); g["rank"] = dict(rho=0.0 if np.isnan(rho) else float(rho), regret=float(mt[ib] - mt[ip]), top1=float(ip == ib), top3=float(ib in set(np.argsort(-mp)[:3].tolist())), size=len(ms))
        out["groups"].append(g); rows += ms; print(f"group s{si} d{dec} p{parent} ({kinds.get(parent)}): {len(ms)} siblings, rot err end median {np.median([m_['rot_err_end_deg'] for m_ in ms if m_['rot_err_end_deg'] is not None]):.1f} deg, rank {g.get('rank')}", flush=True)
    if env is not None:
        env.close()
    e_end = [m_["rot_err_end_deg"] for m_ in rows if m_["rot_err_end_deg"] is not None]; rk = [g["rank"] for g in out["groups"] if "rank" in g]
    out["summary"] = dict(n_members=len(rows), restore_dp_mm_median=float(np.median([m_["restore_dp_mm"] for m_ in rows])), restore_dq_deg_median=float(np.median([m_["restore_dq_deg"] for m_ in rows])), restore_ok_frac=float(np.mean([(m_["restore_dp_mm"] < 5.0 and m_["restore_dq_deg"] < 3.0) for m_ in rows])),
                          rot_err_end_median=float(np.median(e_end)) if e_end else None, rot_err_end_mean=float(np.mean(e_end)) if e_end else None, frac_end_within_10deg=float(np.mean([e < 10.0 for e in e_end])) if e_end else None, frac_diverged=float(np.mean([m_["diverge_tick"] is not None for m_ in rows])),
                          wall_s_per_tick=float(sum(m_["wall_s"] for m_ in rows) / max(1, sum(m_["ticks"] for m_ in rows))), rank=dict(groups=len(rk), rho=float(np.mean([r["rho"] for r in rk])), regret=float(np.mean([r["regret"] for r in rk])), top1=float(np.mean([r["top1"] for r in rk])), top3=float(np.mean([r["top3"] for r in rk]))) if rk else None, wall_s=time.time() - t_job)
    atomic(out, a.out); print(json.dumps(out["summary"]), flush=True)


if __name__ == "__main__":
    main()
