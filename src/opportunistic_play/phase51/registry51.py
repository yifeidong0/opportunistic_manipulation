"""Phase 5.1 append-only registry (CLAUDE_INSTRUCTIONS_51 §5.1): one JSONL file per record type under <run>/registry/, every line written with
an fsync'd append (a sudden power loss can lose at most the line being written; a truncated last line is skipped on load). Record types:
state (StateRecord), transition (TransitionRecord), reset (ResetRecord), proposal (ProposalRecord), charge (charged-tick ledger entries).
Full snapshots are stored content-addressed in <run>/snapshots/<hash>.npz (deduplicated); trajectories stay in the play5 shard format."""
from __future__ import annotations

import json, os, time
from pathlib import Path

import numpy as np

TYPES = ("state", "transition", "reset", "proposal", "charge")


def flatten(d, pre=""):
    """Nested dict of arrays -> {'a/b/c': array} (the play36gr.flat convention)."""
    out = {}
    for k, v in d.items():
        kk = f"{pre}/{k}" if pre else str(k)
        if isinstance(v, dict):
            out.update(flatten(v, kk))
        else:
            out[kk] = np.asarray(v)
    return out


def unflatten(flat):
    out = {}
    for k, v in flat.items():
        parts = k.split("/"); d = out
        for q in parts[:-1]:
            d = d.setdefault(q, {})
        d[parts[-1]] = v
    return out


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(str(type(o)))


class Registry:
    def __init__(self, run_dir, run_id):
        self.dir = Path(run_dir) / "registry"; self.dir.mkdir(parents=True, exist_ok=True); self.snap = Path(run_dir) / "snapshots"; self.snap.mkdir(parents=True, exist_ok=True); self.run_id = run_id
        self.n = {t: self.count(t) for t in TYPES}

    def path(self, t):
        return self.dir / f"{t}.jsonl"

    def count(self, t):
        p = self.path(t)
        if not p.exists():
            return 0
        return sum(1 for line in p.read_text().splitlines() if line.strip().endswith("}"))

    def append(self, t, rec):
        rec = dict(rec); rec.setdefault("run_id", self.run_id); rec.setdefault("t_wall", time.time()); line = json.dumps(rec, default=_default) + "\n"
        with open(self.path(t), "a") as f:
            f.write(line); f.flush(); os.fsync(f.fileno())
        self.n[t] += 1; return rec

    def next_id(self, t):
        return f"{t[0]}{self.run_id}-{self.n[t]:06d}"

    def load(self, t):
        p = self.path(t)
        if not p.exists():
            return []
        out = []
        for line in p.read_text().splitlines():
            line = line.strip()
            if line.endswith("}"):
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
        return out

    def save_snapshot(self, h, state_np):
        f = self.snap / f"{h}.npz"
        if not f.exists():
            tmp = self.snap / f"{h}.tmp.npz"; np.savez_compressed(tmp, **flatten(state_np)); os.replace(tmp, f)
        return str(f.relative_to(self.snap.parent))

    def load_snapshot(self, ref):
        return unflatten(dict(np.load(self.snap.parent / ref, allow_pickle=True)))


def load_runs(run_dirs):
    """Concatenate the registries of several run directories (e.g. seeds) -> dict of lists."""
    out = {t: [] for t in TYPES}
    for d in run_dirs:
        r = Registry(d, Path(d).name)
        for t in TYPES:
            out[t] += r.load(t)
    return out
