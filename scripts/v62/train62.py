"""Phase 6.2 outcome-model training on the common training set (docs/cross_effector_wm_6_2/EXECUTION_62.md section 2; DECISIONS_62 E27).
scripts/v61/train61.py unchanged except two run-time patches (its source is patched in memory, the file is not edited):
  * data: every shard sample whose root has collection version in --versions (default v3,v2; v1 never; 'all' = no version filter, for shards that
    are already exact subsets, e.g. Table III results/phase_6_2/tab3/shards), optionally only the per-step subset
    (--step-subset k: workstation roots with sha256(cell|task|root) % 10000 < k, the rule of scripts/v62/curate62.py, so the matched OMO-WM
    sees exactly the per-step models' roots);
  * batch weights: train61's default (face changes 25 % of each batch, validated in Phase 6.1) multiplied by an input-side weight per sample,
    combination weight n_c^-cell_exp (default 0.5: each of the 1 206 combinations is learned, without fully flattening the data amounts) and
    version weight (default v2 0.5, v3 1.0). Input-side weights do not change the learned conditional outcome distribution. --plain: no
    input-side weights (the matched OMO-WM of the H2 comparison uses --step-subset k --plain, like the per-step models).
  * memory: feature mean / std and the device copy are computed chunk by chunk (about 4.2 M samples x 705 features = 12 GB float32).
  OPLAY_DEVICE=cuda PYTHONPATH=src ... python scripts/v62/train62.py --tag O62_s0 --seed 0 --steps 80000 [--shards results/phase_6_1/shards]
"""
import hashlib, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import train61 as T

REC = Path("results/phase_6_1/data/rec"); VER = {}; W62 = {}


def pop(flag, default=None, cast=str):
    if flag in sys.argv:
        i = sys.argv.index(flag); v = sys.argv[i + 1]; del sys.argv[i:i + 2]; return cast(v)
    return default


def in_step_subset(cell, task, root, k):
    return int(root) >= 50000 and int(hashlib.sha256(f"{cell}|{task}|{int(root)}".encode()).hexdigest(), 16) % 10000 < k


def version_of(cell, task, root):
    key = (cell, task, int(root))
    if key not in VER:
        try:
            R = json.loads((REC / cell / task / "T61" / f"root_{int(root):03d}.json").read_text())
            VER[key] = ((R.get("phase61") or {}).get("variant") or {}).get("collection_version") or "v1"
        except Exception:
            VER[key] = "missing"
    return VER[key]


def make_load(versions, k, plain, cell_exp, v2w):
    import torch

    def load_data(milestone=None, subset=None):
        X, Y, meta, wl = [], [], [], []
        for f in sorted(T.SH.glob("*.pt")):
            S = torch.load(f, weights_only=False); c = S["cell"]
            sel = [i for i, y in enumerate(S["Y"]) if ("all" in versions or version_of(c, y["task"], y["root"]) in versions) and (k is None or in_step_subset(c, y["task"], y["root"], k))]
            if not sel:
                continue
            n_c = len(sel); X.append(S["X"][sel]); Y += [S["Y"][i] for i in sel]
            meta += [(S["system"], S["grasp"], S["fix"][i] if S["fix"][i] != "none" else "rail10", c) for i in sel]
            wl += [1.0 if plain else (n_c ** -cell_exp) * (v2w if version_of(c, S["Y"][i]["task"], S["Y"][i]["root"]) == "v2" else 1.0) for i in sel]
        W62["w"] = np.asarray(wl, np.float64)
        vs = {}
        for c_, y in zip((m[3] for m in meta), Y):
            v = version_of(c_, y["task"], y["root"]); vs[v] = vs.get(v, 0) + 1
        print("[train62]", len(Y), "samples,", len({m[3] for m in meta}), "combinations, versions", vs, "step_subset", k, "plain", plain, flush=True)
        return np.concatenate(X).astype(np.float32), Y, meta
    return load_data


def _ms62(X, tr, chunk=200000):
    """mean / std over the training rows without copying X[tr] (float64 accumulation, chunked)."""
    import numpy as np
    s1 = np.zeros(X.shape[1]); s2 = np.zeros(X.shape[1]); n = 0
    for i in range(0, len(tr), chunk):
        b = X[np.sort(tr[i:i + chunk])].astype(np.float64); s1 += b.sum(0); s2 += (b * b).sum(0); n += len(b)
    mu = s1 / n; sd = np.sqrt(np.maximum(s2 / n - mu * mu, 0.0)).clip(1e-2); return mu.astype(np.float32), sd.astype(np.float32)


def _xt62(X, mu, sd, dev, chunk=200000):
    """normalized feature tensor on the device, filled chunk by chunk (host peak about one chunk instead of 2-3 copies of X)."""
    import torch
    xt = torch.empty((X.shape[0], X.shape[1]), dtype=torch.float32, device=dev)
    for i in range(0, X.shape[0], chunk):
        xt[i:i + chunk] = torch.as_tensor(np.clip((X[i:i + chunk] - mu) / sd, -8, 8), dtype=torch.float32, device=dev)
    return xt


if __name__ == "__main__":
    import inspect
    versions = set(pop("--versions", "v3,v2").split(",")); k = pop("--step-subset", None, int); plain = "--plain" in sys.argv
    if plain:
        sys.argv.remove("--plain")
    cell_exp = pop("--cell-exp", 0.5, float); v2w = pop("--v2-weight", 0.5, float); sh = pop("--shards", None); geo = pop("--geo", None)
    if sh:
        T.SH = Path(sh)
    if geo:                                                                                           # e.g. the workstation geometry table on the laptop
        T.GEO = Path(geo)
    T.MD = Path("results/phase_6_2/models"); T.load_data = make_load(versions, k, plain, cell_exp, v2w)
    src = inspect.getsource(T.main); old = "w /= w.sum()"
    assert src.count(old) == 1, "train61.main changed; update train62"
    old2 = "mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); xt = torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32, device=dev)"
    assert src.count(old2) == 1, "train61.main changed; update train62"
    ns = vars(T); ns["_W62"] = W62; ns["_ms62"] = _ms62; ns["_xt62"] = _xt62
    exec(src.replace(old, "w = w * _W62['w']; w /= w.sum()").replace(old2, "mu, sd = _ms62(X, tr); xt = _xt62(X, mu, sd, dev)"), ns); T.main = ns["main"]
    T.main()
