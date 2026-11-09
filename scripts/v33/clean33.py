"""Phase 3.3 world-model data cleaning (second round, 2026-11-09). Reads every play dataset under results/phase_3_2/wmdata (*/*/ds), writes cleaned
copies to results/phase_3_3/wmdata_clean/<object>/<tool>/ds (same shard layout, new npz files):
  * episodes in scenes with more than one fixture box are removed (the evaluation environment now has 0 or 1 fixture);
  * an episode is cut at the first tick the tool is no longer retained (after a drop the tool lies on the table; those ticks teach nothing);
  * episodes with physically implausible motion are removed: object or tool translation > 3 cm or rotation > 45 deg in one 0.1 s tick, object
    speed > 2 m/s, object outside |xy| <= 0.42 m or below the table;
  * episodes shorter than 8 ticks after cutting are removed.
Counts per rule go to results/phase_3_3/wmdata_clean/clean_report.json.  python scripts/v33/clean33.py"""
import json, os
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

SRC = Path("results/phase_3_2/wmdata"); DST = Path("results/phase_3_3/wmdata_clean"); KEYS = ("action", "cube_q", "cube_p", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "agg_J", "modes", "T_GT", "tool_p", "tool_q", "tool_v", "tool_w", "retained", "jaw_cmd")


def ang(q):
    Rq = R.from_quat(np.asarray(q, float)[:, [1, 2, 3, 0]]); return np.degrees((Rq[1:] * Rq[:-1].inv()).magnitude()) if len(q) > 1 else np.zeros(0)


def main():
    rep = dict(datasets=0, episodes_in=0, ticks_in=0, two_fixtures=0, cut_at_drop=0, implausible=0, too_short=0, episodes_out=0, ticks_out=0)
    for idxf in sorted(SRC.glob("*/*/ds/index.json")):
        d = idxf.parent; I = json.loads(idxf.read_text()); rel = d.relative_to(SRC); od = DST / rel; od.mkdir(parents=True, exist_ok=True); rep["datasets"] += 1
        eps_out = []; shards = {}; cache = {}
        for e in I["episodes"]:
            rep["episodes_in"] += 1; rep["ticks_in"] += int(e["n_ticks"])
            if len(e.get("fixtures") or []) > 1:
                rep["two_fixtures"] += 1; continue
            if e["file"] not in cache:
                cache = {e["file"]: dict(np.load(d / e["file"], allow_pickle=True))}
            z = cache[e["file"]]; k = e.get("key"); g = (lambda n: z[f"{k}/{n}"]) if k is not None else (lambda n: z[n]); has = (lambda n: f"{k}/{n}" in z) if k is not None else (lambda n: n in z)
            A = {n: g(n) for n in KEYS if has(n)}; T = len(A["action"])
            if "retained" in A:
                ret = np.asarray(A["retained"], float)
                if (ret < 0.5).any():
                    j = int(np.argmax(ret < 0.5)); rep["cut_at_drop"] += 1; T = max(0, j - 1)
            if T < 8:
                rep["too_short"] += 1; continue
            p = np.asarray(A["cube_p"][:T + 1], float); bad = (np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.03).any() or (ang(A["cube_q"][:T + 1]) > 45).any() or (np.linalg.norm(np.asarray(A["cube_v"][:T + 1], float), axis=1) > 2.0).any() or (np.abs(p[:, :2]) > 0.42).any() or (p[:, 2] < -0.03).any()
            if "tool_p" in A:
                tp = np.asarray(A["tool_p"][:T + 1], float); bad = bad or (np.linalg.norm(np.diff(tp, axis=0), axis=1) > 0.03).any() or (ang(A["tool_q"][:T + 1]) > 45).any()
            if bad:
                rep["implausible"] += 1; continue
            fn = f"c_{e['file']}"; j = len(shards.setdefault(fn, {})) // len(A)
            for n, v in A.items():
                shards[fn][f"{j}/{n}"] = v[:T] if n == "action" else v[:T + 1]
            eps_out.append(dict(e, file=fn, key=j, n_ticks=T)); rep["episodes_out"] += 1; rep["ticks_out"] += T
        for fn, arrs in shards.items():
            tmp = od / (fn + ".tmp.npz"); np.savez_compressed(tmp, **arrs); os.replace(tmp, od / fn)
        I2 = dict(I, episodes=eps_out, cleaned=dict(source=str(d), rules="<=1 fixture; cut at drop; implausible removed; >= 8 ticks")); tmp = od / "index.json.tmp"; tmp.write_text(json.dumps(I2)); os.replace(tmp, od / "index.json")
    (DST / "clean_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))


if __name__ == "__main__":
    main()
