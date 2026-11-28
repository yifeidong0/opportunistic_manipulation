"""Phase 5.5 RecoveryDev55 analysis (PLAN_55 §7.2 step 5): success from disturbed, still-recoverable states, separately from ordinary starts.
Disturbed states = the settled state after a labeled sub-optimal, non-lost primitive executed by T0 at decision 1 on roots 400-423
(scripts/v55/mkstarts55.py). Reference = T0's own continuation from that state (same trial; privileged). Policies start from the saved state with
the original goal, root reference and remaining tick budget (dprun55 --start-file). Pairs are matched by (task, root).
  python scripts/v55/rec55.py --tags A_DP_S1 A_DP_SR1 A_DP_DA1 --out results/phase_5_5/analysis/recdev55"""
import argparse, glob, json, os
from pathlib import Path

from scipy.stats import binomtest

OFF = dict(reorient=0, reposition=300, repose=600); BASE = 2_000_000


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tags", nargs="+", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    idx = json.loads(Path("results/phase_5_5/eval/recdev55/starts/index.json").read_text()); starts = {(m["task"], int(m["root"])) for m in idx["made"]}
    ref = {}
    for f in glob.glob("results/phase_5_5/eval/recdev55/*/T0rec1/root_*.json"):
        if Path(f).stem.split("_")[-1].isdigit():
            r = json.loads(Path(f).read_text()); k = (r["task"], int(r["root"]))
            if k in starts:
                ref[k] = bool(r["success"])
    out = dict(n_starts=len(starts), T0_continuation=dict(success=sum(ref.values()), n=len(ref), per_task={t: [sum(v for k, v in ref.items() if k[0] == t), sum(1 for k in ref if k[0] == t)] for t in OFF}), arms={})
    L = ["| Controller from the disturbed state | Reorientation | Reposition | Repose | Total | Paired vs T0 continuation (arm only / T0 only, p) |", "|---|---|---|---|---|---|"]
    pt = out["T0_continuation"]["per_task"]; L.append(f"| T0 teacher continuation (privileged) | {pt['reorient'][0]}/{pt['reorient'][1]} | {pt['reposition'][0]}/{pt['reposition'][1]} | {pt['repose'][0]}/{pt['repose'][1]} | {out['T0_continuation']['success']}/{out['T0_continuation']['n']} | – |")
    for tag in a.tags:
        res = {}
        for f in glob.glob(f"results/phase_5_5/eval/recdev55/*/{tag}/root_*.json"):
            if not Path(f).stem.split("_")[-1].isdigit():
                continue
            r = json.loads(Path(f).read_text()); cid = int(r["root"]) - BASE; t = r["task"]; root = cid - OFF[t] * 10
            if (t, root) in starts and r.get("status") == "DONE":
                res[(t, root)] = bool(r["success"])
        common = sorted(set(res) & set(ref)); a1 = sum(1 for k in common if res[k] and not ref[k]); b1 = sum(1 for k in common if ref[k] and not res[k]); p = binomtest(a1, a1 + b1, 0.5).pvalue if a1 + b1 else 1.0
        per = {t: [sum(v for k, v in res.items() if k[0] == t), sum(1 for k in res if k[0] == t)] for t in OFF}; out["arms"][tag] = dict(success=sum(res.values()), n=len(res), per_task=per, vs_T0=dict(common=len(common), arm_only=a1, T0_only=b1, p=p))
        L.append(f"| {tag} | {per['reorient'][0]}/{per['reorient'][1]} | {per['reposition'][0]}/{per['reposition'][1]} | {per['repose'][0]}/{per['repose'][1]} | {sum(res.values())}/{len(res)} | {a1} / {b1}, p = {p:.3f} |")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); Path(a.out + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
