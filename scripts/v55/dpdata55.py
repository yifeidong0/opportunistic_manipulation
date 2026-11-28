"""Phase 5.5 Route A dataset builder (PLAN_55 §6.1 D_demo / D_recovery, §7): mpc55 trial records -> one compact npz of per-state policy features.
Sources (any mix of mpc55 output roots <out>/<task>/<tag>/root_XXX.json + _log.npz + _goal.pt):
  demo      T0 / T1 trials that SUCCEEDED (sustained success after the 30 hold ticks, no physical loss): every state with a valid action is a
            positive window start, except windows whose 16-step chunk overlaps a labeled perturbation segment;
  recovery  --recover-at trials that succeeded: states AFTER the labeled sub-optimal primitive are positive (recovery suffix); the
            perturbed prefix is excluded from positive supervision (kept in the file, flag pert = 1);
  dagger    --start teacher continuations from learner-visited states that succeeded: all states positive (source tag 'dagger').
Failed trials are stored as negatives only for diagnostics (pos = 0). Ancestor = (panel salt, scene root); train / val split by ancestor hash.
  python scripts/v55/dpdata55.py --src results/phase_5_5/data/t0 --tags T0 --out results/phase_5_5/data/dp/D1.npz"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase55 import dp55 as DP

TASKS = ("reorient", "reposition", "repose")
COM_B = None


def com_b():
    global COM_B
    if COM_B is None:
        m = json.loads(Path(glob.glob("results/phase_5_5/data/t0/*/T0/manifest.json")[0]).read_text()) if glob.glob("results/phase_5_5/data/t0/*/T0/manifest.json") else json.loads(Path("results/phase_5_4/mpc/confirm96/reorient/sim_full/manifest.json").read_text())
        COM_B = np.asarray(m["com_b"], float)
    return COM_B


def ancestor(rec):
    cont = rec.get("continuation") or {}
    if cont.get("source"):
        st = torch.load(cont["source"], weights_only=False); return int(st.get("ancestor_root", st.get("scene_root", rec["root"])))
    return int(rec["root"])


def load_trial(f):
    rec = json.loads(Path(f).read_text())
    if rec.get("status") != "DONE" or not rec.get("log"):
        return None
    d = Path(f).parent; z = np.load(d / rec["log"]); g = torch.load(d / rec["goal_pickle"], weights_only=False)
    return rec, z, g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", nargs="+", required=True); ap.add_argument("--tags", nargs="+", required=True); ap.add_argument("--out", required=True); ap.add_argument("--val-frac", type=float, default=0.1); ap.add_argument("--include-failed", action="store_true"); ap.add_argument("--same-as", default=None, help="dataset json whose trial files are the only allowed non-dagger trials (exact superset construction)"); ap.add_argument("--perturbed-only-tags", nargs="*", default=[], help="for these tags keep only trials with a labeled perturbation (recovery episodes)"); a = ap.parse_args()
    X, A, EP, POS, PERT, SRC, T_IDX = [], [], [], [], [], [], []; eps = []; n0 = 0; cb = com_b()
    allowed = {e["file"] for e in json.loads(Path(a.same_as).read_text())["episodes"]} if a.same_as else None
    files = sorted(f for s in a.src for t in a.tags for f in glob.glob(f"{s}/*/{t}/root_*.json") if f.split("_")[-1][:-5].isdigit())
    for f in files:
        x = load_trial(f)
        if x is None:
            continue
        rec, z, g = x
        if allowed is not None and not rec.get("continuation") and f not in allowed:
            continue
        if rec.get("tag") in a.perturbed_only_tags and rec.get("perturbed_at") is None:
            continue
        succ = bool(rec.get("success")); cont = rec.get("continuation"); src = "dagger" if cont else ("recovery" if rec.get("perturbed_at") is not None else "demo")
        if not succ and not a.include_failed:
            continue
        goal = g["goal"]; cap = int(rec["limit"]["cap"]) if rec.get("limit") else 900; t0 = int((cont or {}).get("ticks_before", 0))
        S = {k: z[k] for k in DP.OBS_KEYS}; T = len(S["cube_p"]); fn = DP.face_need_of(S["cube_q"], goal); Xe = DP.obs_features(S, goal, cb, cap, fn, t0_ticks=t0)
        act = z["action"][:, :DP.A_DIM].astype(np.float32); valid = ~np.isnan(act).any(1); pert = z["perturbed"].astype(bool) if "perturbed" in z.files else np.zeros(T, bool)
        # positive window starts: valid action, successful trial, chunk does not overlap a perturbed state, and (recovery) after the perturbation
        pos = valid & succ
        if pert.any():
            last = int(np.where(pert)[0].max()); pidx = np.where(pert)[0]
            for t in range(T):
                if pos[t] and ((t <= last and np.any((pidx >= t) & (pidx < t + DP.H_PRED))) or pert[t]):
                    pos[t] = False
        anc = ancestor(rec); h = int(hashlib.sha256(f"dp55|{anc}".encode()).hexdigest(), 16) % 1000; split = "val" if h < 1000 * a.val_frac else "train"
        eps.append(dict(file=f, task=rec["task"], tag=rec["tag"], root=int(rec["root"]), ancestor=anc, src=src, success=succ, split=split, start=n0, T=T, n_pos=int(pos.sum()), recovery_after=(int(np.where(pert)[0].max()) + 1 if pert.any() else None), goal_kind=goal["kind"], cap=cap, ticks=int(rec.get("ticks", 0))))
        X.append(Xe); A.append(np.nan_to_num(act, nan=0.0)); EP.append(np.full(T, len(eps) - 1, np.int32)); POS.append(pos); PERT.append(pert); T_IDX.append(np.arange(T, dtype=np.int32)); n0 += T
    if not eps:
        print("no episodes"); return
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, X=np.concatenate(X), A=np.concatenate(A), ep=np.concatenate(EP), pos=np.concatenate(POS), pert=np.concatenate(PERT), t=np.concatenate(T_IDX)); os.replace(tmp, out)
    meta = dict(created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), src=a.src, tags=a.tags, episodes=eps, obs_dim=int(X[0].shape[1]), goal_cols=list(DP.GOAL_SLICE), L=DP.L_HIST, H=DP.H_PRED, a_dim=DP.A_DIM, com_b=cb.tolist(),
                counts={s: dict(episodes=sum(1 for e in eps if e["src"] == s), pos_windows=sum(e["n_pos"] for e in eps if e["src"] == s), train_eps=sum(1 for e in eps if e["src"] == s and e["split"] == "train")) for s in ("demo", "recovery", "dagger")},
                per_task={t: sum(1 for e in eps if e["task"] == t and e["success"]) for t in TASKS}, unique_ancestors=len({e["ancestor"] for e in eps}))
    Path(str(out).replace(".npz", ".json") + ".tmp").write_text(json.dumps(meta, indent=1)); os.replace(str(out).replace(".npz", ".json") + ".tmp", str(out).replace(".npz", ".json"))
    print(json.dumps(dict(counts=meta["counts"], per_task=meta["per_task"], obs_dim=meta["obs_dim"], states=n0, ancestors=meta["unique_ancestors"]), indent=1))


if __name__ == "__main__":
    main()
