"""Phase 3.10 failure decomposition (PLAN_310 §0) from shadow-audited anchor runs (anchor310_shadow: anchor choices unchanged, every route
pool additionally executed from the saved state; PRIVILEGED, diagnosis only). Per failed trial, the earliest supported cause over its route
decisions, in this order:
  (v)   refinement — the support face reached the goal face at some tick (orientation error <= tolerance at least once) but the trial failed;
  (i)   coverage   — no audited decision had a useful candidate (measured e38 at least 20 units below the goal error at that decision, not failed);
  (ii)  pruned     — a useful candidate existed but none was in the learned top-2 shortlist;
  (iii) ranking    — a useful candidate was in the shortlist but the learned choice was not useful;
  (iv)  gate       — the learned choice was useful but the route was not executed (gate: MPC error margin or uncertainty);
  (vi)  execution  — a useful route was chosen and executed and the trial still failed (outcome after execution differs from the audit);
  unclassified otherwise (e.g. no route decision at all). Audits are single samples (RESULTS §1.3), so labels are noisy.
  python3 scripts/v310/fail310.py [--set dev] [--json results/phase_3_10/analysis/fail310.json]"""
import argparse, json, os
from pathlib import Path

import numpy as np

FAIL = ("lost", "safety", "aborted", "timeout", "no_contact")


def classify(r):
    tol = 30.0; eR = np.asarray(r["log"]["eR"], float); ep = np.asarray(r["log"]["ep"], float)
    if (eR <= tol).any() and r["family"] != "reposition":
        return "refinement", {}
    tr = [x for x in r["planner"]["trace"] if x.get("audit")]
    if not tr:
        return "unclassified", dict(why="no audited route decision")
    have = pruned = ranked = gated = executed = 0
    for x in tr:
        k = min(int(x.get("tick", 0)), len(eR) - 1); mR, mp = {"reorientation": (1, 0), "reposition": (0, 1)}.get(r["family"], (1, 0) if x.get("stage") == "A" else (1, 1))
        e_now = mR * eR[k] + mp * 600.0 * ep[k]                                    # goal error now, in the route step's units (deg + 600 x m, staged)
        useful = [i for i, o in enumerate(x["audit"]) if o is not None and o[1] not in FAIL and o[2] <= e_now - 20.0]
        if not useful:
            continue
        have += 1; top = set(x.get("top") or [])
        if top and not (top & set(useful)):
            pruned += 1; continue
        if x.get("idx") not in useful:
            ranked += 1; continue
        if not x.get("use38"):
            gated += 1; continue
        executed += 1
    d = dict(decisions=len(tr), with_useful=have, pruned=pruned, ranking=ranked, gate=gated, executed=executed)
    if have == 0:
        return "coverage", d
    for k in ("pruned", "ranking", "gate", "executed"):
        if d[k]:
            return {"executed": "execution"}.get(k, k), d
    return "unclassified", d


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="dev"); ap.add_argument("--json", default=None); a = ap.parse_args()
    S = Path(f"results/phase_3_10/eval/{a.set}/anchor310_shadow"); rows = []
    for f in sorted(S.glob("*.json")):
        r = json.loads(f.read_text())
        if r.get("invalid_start") or r.get("init_status", "ok") != "ok" or r["success"]:
            continue
        c, d = classify(r); rows.append(dict(id=r["id"], cause=c, reason=r.get("reason") or "timeout", **d))
    cnt = {}
    for x in rows:
        cnt[x["cause"]] = cnt.get(x["cause"], 0) + 1
    out = dict(set=a.set, n_failed_audited=len(rows), counts=cnt, rows=rows); print(json.dumps(dict(n=len(rows), counts=cnt)))
    if a.json:
        p = Path(a.json); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
