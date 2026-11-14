"""Phase 3.9 two-seed LOCKED39 summary (PLAN §5h): per seed and pooled over (trial, seed) pairs, exact two-sided McNemar, for ours39 vs each
baseline; only trials with records for every controller in a seed are counted (partial seeds are labelled PARTIAL).
  python scripts/v39/pool39.py [--json results/phase_3_9/analysis/pool39_locked39.json]"""
import argparse, json, os
from math import comb
from pathlib import Path

EV = Path("results/phase_3_9/eval"); D = Path("docs/cross_effector_wm_3_9"); CTRLS = ["ours39", "ours38b_s", "ours36"]
IDS = [l.strip() for l in open(D / "LOCKED39_ids.txt") if l.strip()]
T = {t["id"]: t for t in json.loads((D / "MANIFEST_39_full.json").read_text())["trials"]}
STRATA = [("face goals", lambda t: t.get("stratum") == "face"), ("yaw goals", lambda t: t.get("stratum") == "yaw"),
          ("reposition", lambda t: t["family"] == "reposition"), ("tool train split", lambda t: t["cell"]["tool"] == "train"),
          ("tool test split", lambda t: t["cell"]["tool"] == "test"), ("no fixture", lambda t: t["n_fix"] == 0), ("one fixture", lambda t: t["n_fix"] == 1)]


def mcnemar(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


def load(sd, c):
    out = {}
    for f in (EV / sd / c).glob("*.json"):
        r = json.loads(f.read_text()); out[r["id"]] = r
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--json", default=None); x = ap.parse_args(); res = {}
    for sd in ("locked39", "locked39_s1"):
        R = {c: load(sd, c) for c in CTRLS}; ids = [i for i in IDS if all(i in R[c] for c in CTRLS)]
        res[sd] = dict(n=len(ids), status="FINAL" if len(ids) == len(IDS) else f"PARTIAL {len(ids)} / {len(IDS)}", R=R, ids=ids)
    out = {}
    for tag, sds in (("seed0", ["locked39"]), ("seed1", ["locked39_s1"]), ("pooled", ["locked39", "locked39_s1"])):
        pairs = [(sd, i) for sd in sds for i in res[sd]["ids"]]; o = dict(n=len(pairs), status=" + ".join(res[sd]["status"] for sd in sds))
        for c in CTRLS:
            o[c] = sum(bool(res[sd]["R"][c][i]["success"]) for sd, i in pairs)
        for b in CTRLS[1:]:
            w = sum(bool(res[sd]["R"]["ours39"][i]["success"]) and not res[sd]["R"][b][i]["success"] for sd, i in pairs)
            l = sum(bool(res[sd]["R"][b][i]["success"]) and not res[sd]["R"]["ours39"][i]["success"] for sd, i in pairs)
            o[f"vs_{b}"] = dict(delta=o["ours39"] - o[b], delta_pp=100 * (o["ours39"] - o[b]) / max(len(pairs), 1), wins=w, losses=l, p=mcnemar(w, l))
        o["strata"] = {}
        for nm, fn in STRATA:
            sp = [(sd, i) for sd, i in pairs if fn(T[i])]; so = {c: sum(bool(res[sd]["R"][c][i]["success"]) for sd, i in sp) for c in CTRLS}
            for bl in CTRLS[1:]:
                w = sum(bool(res[sd]["R"]["ours39"][i]["success"]) and not res[sd]["R"][bl][i]["success"] for sd, i in sp)
                l = sum(bool(res[sd]["R"][bl][i]["success"]) and not res[sd]["R"]["ours39"][i]["success"] for sd, i in sp)
                so[f"vs_{bl}"] = dict(wins=w, losses=l, p=mcnemar(w, l))
            o["strata"][nm] = dict(n=len(sp), **so)
        out[tag] = o
        print(f"{tag:7s} n={o['n']:4d} [{o['status']}]  " + "  ".join(f"{c} {o[c]}" for c in CTRLS) + "  |  " +
              "  ".join(f"vs {b}: {o[f'vs_{b}']['delta']:+d} ({o[f'vs_{b}']['delta_pp']:+.1f} pp) {o[f'vs_{b}']['wins']}/{o[f'vs_{b}']['losses']} p={o[f'vs_{b}']['p']:.3g}" for b in CTRLS[1:]))
    for tag in ("seed1", "pooled"):
        for nm, so in out[tag]["strata"].items():
            print(f"  {tag:6s} {nm:17s} n={so['n']:4d}  " + "  ".join(f"{c} {so[c]}" for c in CTRLS) + "  |  " +
                  "  ".join(f"vs {b}: {so[f'vs_{b}']['wins']}/{so[f'vs_{b}']['losses']} p={so[f'vs_{b}']['p']:.3g}" for b in CTRLS[1:]))
    # per-controller seed-to-seed change on trials complete in both seeds
    both = [i for i in res["locked39"]["ids"] if i in set(res["locked39_s1"]["ids"])]
    for c in CTRLS:
        a = res["locked39"]["R"][c]; b = res["locked39_s1"]["R"][c]; fl = sum(bool(a[i]["success"]) != bool(b[i]["success"]) for i in both)
        out.setdefault("seed_flip", {})[c] = dict(n=len(both), s0=sum(bool(a[i]["success"]) for i in both), s1=sum(bool(b[i]["success"]) for i in both), flips=fl)
        print(f"seed flip {c:10s} on {len(both)} common trials: seed0 {out['seed_flip'][c]['s0']} seed1 {out['seed_flip'][c]['s1']} flipped {fl}")
    if x.json:
        p = Path(x.json); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)


if __name__ == "__main__":
    main()
