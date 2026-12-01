"""Phase 6.2 DAgger-model training (DECISIONS_62 E48): matched OMO-WM (train62 --step-subset 2500 --plain, i.e. the rows of O62m) with N_dagger
teacher rows replaced by ALL DAgger rows (results/phase_6_2/dagger/shards, scripts/v62/dagshard62.py), so the total equals the matched total
(equal data within Table I, E46). The removed teacher rows are spread uniformly over the combinations: every combination loses the same
quota (N_dagger // n_cells, +1 for a seeded random subset of cells to make the sum exact); a combination with fewer rows than its quota loses
all of them and the deficit is passed on to the others (reported). Rows within a combination are drawn at random (seed --mix-seed). Model,
features, --plain weights, validation split (train61: sha256(cell|task|root) % 32 == 7, both sources), best-validation checkpoint as train62.
Composition -> results/phase_6_2/models/<tag>/dagmix.json.
  OPLAY_DEVICE=cuda P39_CTX=p55 ... PYTHONPATH=src python scripts/v62/dagtrain62.py --tag O62d_s0 --seed 0 --steps 40000 [--mix-seed 0]
  python scripts/v62/dagtrain62.py --selftest   (quota rule check, no data)"""
import inspect, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v62"); sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
DSH = Path("results/phase_6_2/dagger/shards")


def quotas(n_by_cell, n_remove, seed):
    """per-cell number of teacher rows to remove: equal shares, exact total, capped by what a cell has (deficit moved on)."""
    cells = sorted(n_by_cell); rng = np.random.default_rng(seed); q = {c: 0 for c in cells}; left = n_remove
    while left > 0:
        open_ = [c for c in cells if q[c] < n_by_cell[c]]
        if not open_:
            raise SystemExit(f"cannot remove {n_remove} rows: only {sum(n_by_cell.values())} teacher rows")
        base, rem = divmod(left, len(open_)); extra = set(rng.choice(open_, size=rem, replace=False)) if rem else set()
        for c in open_:
            add = min(base + (c in extra), n_by_cell[c] - q[c]); q[c] += add; left -= add
    return q


def selftest():
    q = quotas({"a": 10, "b": 2, "c": 10}, 9, 0); assert sum(q.values()) == 9 and q["b"] == 2 and abs(q["a"] - q["c"]) <= 1, q
    q = quotas({"a": 5, "b": 5}, 4, 1); assert q == {"a": 2, "b": 2}, q
    print("DAGTRAIN62_SELFTEST ok")


def make_load(k, mix_seed, mix_out):
    import torch
    import train62 as T62
    teacher = T62.make_load({"v3", "v2"}, k, True, 0.5, 0.5)

    def load_data(milestone=None, subset=None):
        X, Y, meta = teacher(); cells = np.array([m[3] for m in meta]); n_t = len(Y)
        DX, DY, Dm = [], [], []
        for f in sorted(DSH.glob("*.pt")):
            S = torch.load(f, weights_only=False); DX.append(S["X"]); DY += list(S["Y"])
            Dm += [(S["system"], S["grasp"], S["fix"][i] if S["fix"][i] != "none" else "rail10", S["cell"]) for i in range(S["n"])]
        n_d = len(DY); u, cnt = np.unique(cells, return_counts=True); q = quotas(dict(zip(u, cnt)), n_d, mix_seed)
        rng = np.random.default_rng(mix_seed); drop = np.zeros(n_t, bool)
        for c in u:
            if q[c]:
                drop[rng.choice(np.where(cells == c)[0], size=q[c], replace=False)] = True
        keep = np.where(~drop)[0]
        Xm = np.concatenate([X[keep]] + [d.astype(np.float32) for d in DX]); Ym = [Y[i] for i in keep] + DY; Mm = [meta[i] for i in keep] + Dm
        T62.W62["w"] = np.ones(len(Ym))                                                             # --plain
        qv = np.array([q[c] for c in u]); full = [str(c) for c in u if q[c] >= dict(zip(u, cnt))[c]]
        mix_out.update(n_matched=int(n_t), n_dagger=int(n_d), n_teacher_kept=int(len(keep)), total=int(len(Ym)), dagger_share=round(n_d / len(Ym), 4),
                       quota_min=int(qv.min()), quota_max=int(qv.max()), cells_teacher=int(len(u)), cells_dagger=int(len({m[3] for m in Dm})),
                       cells_removed_all=full, mix_seed=mix_seed, step_subset=k, dagger_shards=str(DSH))
        assert len(Ym) == n_t, (len(Ym), n_t)
        print("[dagtrain62]", json.dumps(mix_out), flush=True)
        return Xm, Ym, Mm
    return load_data


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest(); sys.exit()
    import train62 as T62
    T = T62.T; mix_seed = T62.pop("--mix-seed", 0, int); k = T62.pop("--step-subset", 2500, int); mix = {}
    T.MD = Path("results/phase_6_2/models"); T.load_data = make_load(k, mix_seed, mix)
    src = inspect.getsource(T.main); old = "w /= w.sum()"                                            # the train62 run-time patches (weights, chunked normalization)
    old2 = "mu = X[tr].mean(0); sd = X[tr].std(0).clip(1e-2); xt = torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32, device=dev)"
    assert src.count(old) == 1 and src.count(old2) == 1, "train61.main changed; update dagtrain62"
    ns = vars(T); ns["_W62"] = T62.W62; ns["_ms62"] = T62._ms62; ns["_xt62"] = T62._xt62
    exec(src.replace(old, "w = w * _W62['w']; w /= w.sum()").replace(old2, "mu, sd = _ms62(X, tr); xt = _xt62(X, mu, sd, dev)"), ns); T.main = ns["main"]
    tag = sys.argv[sys.argv.index("--tag") + 1]; d = T.MD / tag; d.mkdir(parents=True, exist_ok=True)
    _ld = T.load_data

    def load_and_log(*a, **kw):
        r = _ld(*a, **kw); (d / "dagmix.json").write_text(json.dumps(mix, indent=1)); return r
    T.load_data = load_and_log; T.main()
