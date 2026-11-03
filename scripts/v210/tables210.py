"""Official Phase 2.10 tables from trial files: aggregates pre-registered in PLAN_210.md.
  ID aggregate   = training target × training tool × fixtures none or in-domain (6 cells, 240 trials)
  OOD aggregate  = every cell with at least one held-out axis (target test, tool test or fixture OOD; 30 cells)
  triple OOD     = test target × test tool × OOD fixtures
Per task family, the 2 × 2 × 3 generalisation matrix, single / double / triple OOD, fixture count, rotation kind, failure classes, paired differences to
the reference controller with 95 % bootstrap intervals over target objects. Invalid starts are excluded from both sides of a pair and reported.
  python scripts/v210/tables210.py --ctrl ours base29 --ref base29 --out docs/cross_effector_wm_2_10/TABLES_210.json"""
import argparse, json, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "scripts/v210")
from summary import boot, load, wilson  # noqa: E402

M = json.loads(Path("docs/cross_effector_wm_2_10/MANIFEST_official.json").read_text()); CELL = {t["id"]: (cn, c) for cn, c in M["cells"].items() for t in c["trials"]}


def axes(i):
    cn, c = CELL[i]; return dict(target=c["target"], tool=c["tool"], fix=c["fixtures"], family=c["family"], n_ood=int(c["target"] == "test") + int(c["tool"] == "test") + int(c["fixtures"] == "ood"))


def keys(r):
    a = axes(r["id"]); ood = a["n_ood"] > 0; out = ["all", "ID" if not ood else "OOD", f"{'ID' if not ood else 'OOD'}|{a['family']}", f"family|{a['family']}", f"cube|{a['target']}|{a['tool']}|{a['fix']}", f"cube|{a['target']}|{a['tool']}|{a['fix']}|{a['family']}", f"nood|{a['n_ood']}", f"nood|{a['n_ood']}|{a['family']}", f"nfix|{r['n_fix']}", f"fixstrat|{a['fix']}"]
    if a["n_ood"] == 3:
        out += ["triple", f"triple|{a['family']}"]
    if r.get("rot_kind"):
        out += [f"rot|{a['family']}|{r['rot_kind']}"]
    return out


def table(R):
    g = defaultdict(lambda: [0, 0, 0])
    for r in R.values():
        for k in keys(r):
            if r["invalid_start"]:
                g[k][2] += 1
            else:
                g[k][0] += int(r["success"]); g[k][1] += 1
    return {k: dict(k=v[0], n=v[1], invalid=v[2], sr=(v[0] / v[1] if v[1] else None), wilson=wilson(v[0], v[1])) for k, v in sorted(g.items())}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--ref", default="base29"); ap.add_argument("--manifest", default="official"); ap.add_argument("--out"); a = ap.parse_args()
    R = {c: load("results/oplay210/eval", c, a.manifest) for c in a.ctrl}; out = dict(n_manifest=M["n"], manifest_sha=M["sha256"], ctrl={})
    for c, T in R.items():
        res = dict(n_files=len(T), table=table(T))
        if c != a.ref and a.ref in R:
            common = [i for i in T if i in R[a.ref] and not T[i]["invalid_start"] and not R[a.ref][i]["invalid_start"]]; P = {}
            for key in sorted({k for i in common for k in keys(T[i])}):
                pp = [(T[i]["asset"], int(T[i]["success"]), int(R[a.ref][i]["success"])) for i in common if key in keys(T[i])]
                est, ci = boot(pp); P[key] = dict(n=len(pp), only_var=sum(p[1] > p[2] for p in pp), only_ref=sum(p[2] > p[1] for p in pp), diff=est, ci=ci)
            res["paired_vs_ref"] = P
        out["ctrl"][c] = res
        t = res["table"]; f = lambda k: f"{t[k]['k']}/{t[k]['n']} ({100 * t[k]['sr']:.1f} %)" if k in t and t[k]["n"] else "-"
        print(c, "files", len(T), "| ID", f("ID"), "| OOD", f("OOD"), "| triple", f("triple"), "| families:", {fam: f(f"family|{fam}") for fam in ("reorientation", "reposition", "repose")})
    if a.out:
        tmp = Path(a.out + ".tmp"); tmp.write_text(json.dumps(out, indent=1)); tmp.replace(a.out)


if __name__ == "__main__":
    main()
