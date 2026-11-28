"""Phase 4.1 closed-loop analysis (partial-safe): per arm counts with denominators (valid = not invalid_start, Phase 3.11 rule), Wilson 95 %
intervals, support-change success, object loss, and the PAIRED comparison against Anchor-MPC (results/phase_3_11/eval/final/anchor311, the
FINAL311 records of the same scenes, previously evaluated) with discordant counts and the exact McNemar / binomial p. Also records the DiT
rollout latency. -> results/phase_4_1/analysis/closed_<panel>.{json,md}
  python3 scripts/v41/anal41.py --panel gateD [--arms ditmpc41_A4 ditmpc41_A4_p]"""
import argparse, json, math, os
from pathlib import Path

MAN = {t["id"]: t for t in json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())["trials"]}; ANCHOR = Path("results/phase_3_11/eval/final/anchor311")
IDS = dict(gateD="docs/cross_effector_wm_4_1/SMOKE41_gateD_ids.txt", smoke="docs/cross_effector_wm_4_1/SMOKE41_ids.txt")


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def load(d, ids):
    R = {}
    for i in ids:
        f = Path(d) / f"{i}.json"
        if f.exists():
            R[i] = json.loads(f.read_text())
    return R


def valid(r):
    return not r.get("invalid_start")


def lost(r):
    return ("lost" in (r.get("reason") or "")) or r.get("drop_tick") is not None


def summary(R):
    V = {i: r for i, r in R.items() if valid(r)}; S = [i for i, r in V.items() if r["success"]]; face = [i for i in V if "transition" in MAN[i]["task_class"]]
    lat = [r["dit"]["rollout_ms_mean"] for r in V.values() if r.get("dit") and r["dit"].get("rollout_ms_mean")]; calls = [r["dit"]["rollout_calls"] for r in V.values() if r.get("dit")]
    return dict(records=len(R), valid=len(V), success=len(S), rate=len(S) / max(1, len(V)), wilson=wilson(len(S), len(V)), face_valid=len(face), face_success=sum(1 for i in face if V[i]["success"]), lost=sum(lost(r) for r in V.values()), wall_s_mean=sum(r.get("wall_s", 0) for r in V.values()) / max(1, len(V)),
                dit_rollout_ms_mean=(sum(lat) / len(lat)) if lat else None, dit_calls_mean=(sum(calls) / len(calls)) if calls else None, by_stratum={s: [sum(1 for i in S if MAN[i]["stratum311"] == s), sum(1 for i in V if MAN[i]["stratum311"] == s)] for s in ("id", "instance_ood", "category_ood")})


def paired(A, B):
    com = [i for i in A if i in B and valid(A[i]) and valid(B[i])]; a = sum(1 for i in com if A[i]["success"]); b = sum(1 for i in com if B[i]["success"]); n01 = sum(1 for i in com if A[i]["success"] and not B[i]["success"]); n10 = sum(1 for i in com if B[i]["success"] and not A[i]["success"])
    n = n01 + n10; p = sum(math.comb(n, k) for k in range(0, min(n01, n10) + 1)) / 2 ** n * 2 if n else 1.0; return dict(common=len(com), anchor=a, arm=b, discordant_anchor_only=n01, discordant_arm_only=n10, net=b - a, p_exact=min(1.0, p))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="gateD"); ap.add_argument("--arms", nargs="*", default=None); a = ap.parse_args()
    ids = [l.strip() for l in open(IDS[a.panel]) if l.strip()]; base = Path(f"results/phase_4_1/eval/{a.panel}"); arms = a.arms or sorted(p.name for p in base.iterdir() if p.is_dir()); anc = load(ANCHOR, ids); out = dict(panel=a.panel, n_ids=len(ids), anchor=summary(anc), arms={})
    L = [f"# Phase 4.1 closed loop — panel {a.panel} ({len(ids)} scenes); Anchor-MPC = FINAL311 anchor311 records (previously evaluated)", "", "| arm | records | valid | successes | rate (Wilson 95 %) | support-change | lost | wall s | DiT ms / call | calls | paired vs Anchor: common, anchor, arm, net (anchor-only / arm-only), p |", "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|"]
    s = out["anchor"]; L.append(f"| Anchor-MPC | {s['records']} | {s['valid']} | {s['success']} | {100 * s['rate']:.1f} % ({100 * s['wilson'][0]:.0f}–{100 * s['wilson'][1]:.0f}) | {s['face_success']} / {s['face_valid']} | {s['lost']} | {s['wall_s_mean']:.0f} | – | – | – |")
    for arm in arms:
        R = load(base / arm, ids); s = summary(R); pr = paired(anc, R); out["arms"][arm] = dict(summary=s, paired=pr)
        L.append(f"| {arm} | {s['records']} | {s['valid']} | {s['success']} | {100 * s['rate']:.1f} % ({100 * s['wilson'][0]:.0f}–{100 * s['wilson'][1]:.0f}) | {s['face_success']} / {s['face_valid']} | {s['lost']} | {s['wall_s_mean']:.0f} | {s['dit_rollout_ms_mean'] or 0:.0f} | {s['dit_calls_mean'] or 0:.1f} | {pr['common']}, {pr['anchor']}, {pr['arm']}, {pr['net']:+d} ({pr['discordant_anchor_only']} / {pr['discordant_arm_only']}), p = {pr['p_exact']:.2f} |")
    od = Path("results/phase_4_1/analysis"); t = od / f"closed_{a.panel}.json.tmp"; t.write_text(json.dumps(out, indent=1)); os.replace(t, od / f"closed_{a.panel}.json"); (od / f"closed_{a.panel}.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
