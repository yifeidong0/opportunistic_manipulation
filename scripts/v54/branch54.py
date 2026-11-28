"""Phase 5.4 on-policy branch store (CLAUDE_INSTRUCTIONS_54 §5; PLAN_54 §5 A1). Every candidate that mpc54 simulates from a saved decision
snapshot (--rank-all) is written as a training / evaluation episode in the play-run format read by chunks312 / chunks52 / model54:
  <run>/rec_<k>.json + sc_<k>.npz per root (k = sequential scene index; sibling group = (scene, decision)), registry/{state, transition,
  annotation}.jsonl (source descriptor, primitive parameters, route / stage / axis / moment arm / gap / overhang), index.json (manifest with the
  object spec, episodes, scenes with edge_y; atomic, rewritten after every root).
Each record carries `branch` flags — selected (the controller's executed choice), wm_rank (rank under the WM cost, 0 = best), sim_best,
max_spread (highest ensemble spread), random_pick (the random selector's draw), perturb_of ('wm' / 'sim' for the matched local perturbations,
else None), S (state priority) — and `mpc` (task, root, decision, true stage cost, goal, decision-state facts) so that the dataset variants
(selected-only / selected + random / matched / matched-count / full-count) are filters of one store and the development-root stores serve as
the frozen on-policy test set. The state priority S = novelty + uncertainty + measured regret + mode-boundary (each scaled to ≈ [0, 1], λ = 1)
decides which states get the matched perturbations (S ≥ running median of the run; the first decision always)."""
import hashlib, json, os
from pathlib import Path

import numpy as np


def _js(x):
    if isinstance(x, dict):
        return {str(k): _js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_js(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return x


def _atomic_json(obj, f):
    f = Path(f); tmp = f.with_suffix(f.suffix + ".tmp"); tmp.write_text(json.dumps(_js(obj))); os.replace(tmp, f)


def _tup(x):
    return tuple(_tup(y) for y in x) if isinstance(x, (list, tuple)) else x


class BranchStore:
    def __init__(self, run_dir, manifest):
        self.run = Path(run_dir); self.run.mkdir(parents=True, exist_ok=True); (self.run / "registry").mkdir(exist_ok=True); f = self.run / "index.json"
        self.index = json.loads(f.read_text()) if f.exists() else dict(manifest=manifest, episodes=[], scenes=[], status="RUNNING", roots={})
        self.S_hist = list(self.index.get("S_hist", [])); self.cells = set(_tup(x) for x in self.index.get("cells", []))   # resume fix (Phase 5.5, 2026-11-25 23:52): JSON turns nested cell tuples into lists; self.buf = None

    def has_root(self, r):
        return str(r) in self.index["roots"]

    def begin_root(self, r, scene):
        self.buf = dict(r=r, k=len(self.index["scenes"]), scene=scene, recs=[], trajs=[], reg=dict(state=[], transition=[], annotation=[]))

    def priority(self, d_now, spread, regret, outcomes_faces, face_now):
        """S(s) = novelty (1 / sqrt(1 + visits of the (support, 30° orientation, proximity) cell in this store)) + uncertainty (mean ensemble spread / 30°) +
        regret (measured online regret of the WM choice / 30) + mode boundary (1 if the simulated candidates end on >= 2 different support faces incl. the current)."""
        rv = np.asarray(d_now.get("rotvec_red", [0, 0, 0]), float); cell = (str(d_now.get("support")), tuple(np.floor(rv / np.radians(30.0)).astype(int).tolist()), "rail" if (d_now.get("step_gap") is not None and d_now["step_gap"] < 0.03) else ("edge" if (d_now.get("edge_margin") is not None and d_now["edge_margin"] < 0.03) else "free"))
        n_vis = sum(1 for c in self.cells if c == cell); nov = 1.0 / np.sqrt(1.0 + n_vis); self.cells.add(cell)
        unc = float(np.clip(np.nanmean(spread) / 30.0, 0, 2)) if spread is not None and len(spread) else 0.0; reg = float(np.clip((regret or 0.0) / 30.0, 0, 2)); bnd = float(len(set(outcomes_faces) | {face_now}) >= 2)
        S = nov + unc + reg + bnd; admit = (not self.S_hist) or S >= float(np.median(self.S_hist)); self.S_hist.append(S); return S, admit, dict(novelty=nov, uncertainty=unc, regret=reg, boundary=bnd)

    def add_state(self, sid, d_now):
        self.buf["reg"]["state"].append(dict(state_id=sid, phi_raw=d_now, origin="mpc_decision"))

    def add(self, rec, tr, u, sid, d, j, flags, mpc, ann):
        b = self.buf; tid = f"r{b['r']}d{d}b{j}"; rec = dict(rec, traj=len(b["trajs"]), transition_id=tid, root=f"r{b['r']}", decision=int(d), parent=0, scene=b["k"], branch=flags, mpc=mpc)
        b["recs"].append(rec); b["trajs"].append({k: (v.astype(np.float32) if hasattr(v, "dtype") and v.dtype == np.float64 else v) for k, v in tr.items()})
        b["reg"]["transition"].append(dict(transition_id=tid, source_state_id=sid, primitive_family=u["family"], full_action_parameters={k: v for k, v in u.items() if k != "pert"}, pert=u.get("pert"), branch=flags))
        b["reg"]["annotation"].append(dict(transition_id=tid, **ann))

    def end_root(self, fixtures, height_m, effector_id, grasp_id, edge_y, extra=None):
        b = self.buf; k = b["k"]
        if b["trajs"]:
            arrs = {f"{j}/{n}": v for j, z in enumerate(b["trajs"]) for n, v in z.items()}; tmp = self.run / f"sc_{k:05d}.tmp.npz"; np.savez_compressed(tmp, **arrs); os.replace(tmp, self.run / f"sc_{k:05d}.npz")
        _atomic_json(b["recs"], self.run / f"rec_{k:05d}.json")
        for nm, rows in b["reg"].items():
            with open(self.run / "registry" / f"{nm}.jsonl", "a") as f:
                for x in rows:
                    f.write(json.dumps(_js(x)) + "\n")
                f.flush(); os.fsync(f.fileno())
        self.index["episodes"] += [dict(file=f"sc_{k:05d}.npz", key=j, effector_id=effector_id, n_ticks=int(len(z["action"])), fixtures=fixtures, scene=k, grasp_id=grasp_id, grasp_split="catalog", height_m=height_m) for j, z in enumerate(b["trajs"])]
        self.index["scenes"].append(dict(b["scene"], edge_y=edge_y, root=b["r"], n_rec=len(b["recs"]), **(extra or {}))); self.index["roots"][str(b["r"])] = k; self.index["S_hist"] = self.S_hist; self.index["cells"] = [list(c) for c in self.cells]
        self.index["n_branches"] = len(self.index["episodes"]); _atomic_json(self.index, self.run / "index.json"); self.buf = None

    def close(self, complete):
        self.index["status"] = "COMPLETE" if complete else "RUNNING"; _atomic_json(self.index, self.run / "index.json")
