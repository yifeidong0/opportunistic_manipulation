"""Phase 5.6 Screen56 / Dev55 table: per-arm success by task, face-change subset, losses, termination causes, entry failures, against C_all on
matched trials (exact sign test on discordant pairs). python3 scripts/v56/screentab56.py [--dev] -> results/phase_5_6/analysis/screen56.{json,md}"""
import collections, glob, json, os, sys
from math import comb
from pathlib import Path

SPL = json.loads(Path("results/phase_5_6/manifests/splits56.json").read_text())
TASKS = ("reorient", "reposition", "repose"); A = Path("results/phase_5_6/analysis"); A.mkdir(parents=True, exist_ok=True)
DEV = "--dev" in sys.argv
SRC = {"C_all": "results/phase_5_5/eval/dev55", "T0 (default limits)": "results/phase_5_5/eval/dev55:T0", "T1a (partial)": "results/phase_5_5/eval/dev55:T1a", "OM_face (PC_face poses)": "results/phase_5_5/eval/dev55:OM_face"}
NEW = "results/phase_5_6/eval/dev" if DEV else "results/phase_5_6/eval/screen"


def sp(a, b):
    n = a + b; k = min(a, b); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n) if n else None


def load(base, tag):
    out = {}
    for t in TASKS:
        keep = None if DEV else set(SPL["screen56"][t]["roots"])
        for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
            s = Path(f).stem.split("_")[-1]
            if not s.isdigit() or (keep is not None and int(s) not in keep):
                continue
            r = json.loads(Path(f).read_text()); g = r["goal"]; fc = g["face"] != r["start"]["face"]
            lim = r["limit"]; d = r["n_decisions"]; tk = r.get("ticks", 0)
            term = r.get("termination") or ("success" if r["success"] else ("lost" if r["lost"] else ("early_stop_not_held" if r["early_stop"] else ("decision_limit" if d >= lim["decisions"] else ("tick_cap" if tk >= lim["cap"] else "other")))))
            ef = sum(1 for x in r["decisions"] if (x.get("exec") or {}).get("endpoint") == "entry_fail")
            out[(t, int(s))] = dict(success=bool(r["success"]), lost=bool(r["lost"]), fc=fc, term=term, entry_fail=ef, dec=d, ticks=tk, face_ok=bool(r.get("goal_face_reached")),
                                    rot=(r.get("final") or {}).get("rot"), pos=(r.get("final") or {}).get("pos_cm"))
    return out


def summ(X, ref):
    n = len(X); row = dict(n=n, success=sum(v["success"] for v in X.values()), lost=sum(v["lost"] for v in X.values()),
                          by_task={t: f'{sum(v["success"] for k, v in X.items() if k[0] == t)}/{sum(1 for k in X if k[0] == t)}' for t in TASKS},
                          fc=f'{sum(v["success"] for v in X.values() if v["fc"])}/{sum(1 for v in X.values() if v["fc"])}', term=dict(collections.Counter(v["term"] for v in X.values())),
                          entry_fail=sum(v["entry_fail"] for v in X.values()), decisions=sum(v["dec"] for v in X.values()))
    if ref is not None:
        ks = [k for k in X if k in ref]; a = sum(X[k]["success"] and not ref[k]["success"] for k in ks); b = sum(ref[k]["success"] and not X[k]["success"] for k in ks)
        row["vs_C_all"] = dict(n=len(ks), arm=sum(X[k]["success"] for k in ks), ref=sum(ref[k]["success"] for k in ks), arm_only=a, ref_only=b, p=sp(a, b))
    return row


def main():
    ref = load("results/phase_5_5/eval/dev55", "C_all"); res = {"C_all (O0)": summ(ref, None)}
    for name, spec in SRC.items():
        if ":" in spec:
            base, tag = spec.split(":"); X = load(base, tag)
            if X:
                res[name] = summ(X, ref)
    for d in sorted(glob.glob(f"{NEW}/*/*")):
        tag = Path(d).name
        if tag in res:
            continue
        X = load(NEW, tag)
        if X:
            res[tag] = summ(X, ref)
    out = A / ("dev56" if DEV else "screen56")
    t_ = Path(str(out) + ".json.tmp"); t_.write_text(json.dumps(res, indent=1)); os.replace(t_, str(out) + ".json")
    L = [f"# {'Dev55 (72)' if DEV else 'Screen56 (24 Dev55 episodes)'} — Phase 5.6", "", "| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | Entry failures / decisions | Termination | vs C_all (arm-only / C_all-only, p) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        v = r.get("vs_C_all"); vs = f'{v["arm"]} vs {v["ref"]} of {v["n"]} ({v["arm_only"]} / {v["ref_only"]}, p {v["p"]:.3f})' if v and v["p"] is not None else ""
        L.append(f'| {k} | {r["success"]}/{r["n"]} | {r["by_task"]["reorient"]} | {r["by_task"]["reposition"]} | {r["by_task"]["repose"]} | {r["fc"]} | {r["lost"]} | {r["entry_fail"]} / {r["decisions"]} | {", ".join(f"{a} {b}" for a, b in sorted(r["term"].items()))} | {vs} |')
    t_ = Path(str(out) + ".md.tmp"); t_.write_text("\n".join(L) + "\n"); os.replace(t_, str(out) + ".md"); print("\n".join(L))


if __name__ == "__main__":
    main()
