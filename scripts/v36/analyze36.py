"""Phase 3.6 analysis -> docs/cross_effector_wm_3_6/RESULTS_36.md (+ results/phase_3_6/analysis/summary_36.json). Reads immutable records only.
  OMP_NUM_THREADS=1 python scripts/v36/analyze36.py [--ours ours36]
Environment overrides for tests: P36_EVAL (records root), P36_OUT (summary dir), P36_MD (markdown path).
Record convention: results/phase_3_6/eval/<set>/<ctrl>/<id>[__<cfg>].json; cfg "a:gk" -> "a-gk" in the file name (eval36.py).
  factorial: <base_id>__<cond>.json (cond in tool_none / bare_fix / bare_none); tool_fix = eval/core/<ctrl>/<base_id>.json
  deploy:    <task_id>__<cfg>.json; arm -> {task_id: cfg} map in results/phase_3_6/selection/plan.json {"arms": {arm: {task_id: cfg}}}"""
import argparse, glob, json, math, os, subprocess, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_6"); E = Path(os.environ.get("P36_EVAL", "results/phase_3_6/eval")); OUT = Path(os.environ.get("P36_OUT", "results/phase_3_6/analysis")); PLAN = E.parent / "selection" / "plan.json"
SETS = ("core", "smoke", "cross_dev", "cross_test", "deploy", "catalog", "factorial"); REF = "a2rk_ref"; FIXED_ARM = "fixed36"; CONDS = ("tool_fix", "tool_none", "bare_fix", "bare_none")
PARENT = {"ours36": "ours36_w32", "ours36_u": "ours36", "ours36_e0": "ours36_w32", "ours36_e05": "ours36_w32", "ours36_nostage": "ours36_w32", "ours36_legacyfilter": "ours36_w32", "ours36_rand": "ours36_w32", "pddm36": REF, "kpam36": REF}
FCOUNT = ("f_proposed", "f_prescore", "f_ws_rej", "f_sweep_rej", "f_kin_seen", "f_kin_rej", "f_kept", "f_empty", "f_ws_empty", "f_sweep_empty", "f_kin_empty", "f_fallback_ws", "f_fallback_sweep", "f_fallback_kin", "f_calls", "f_ms", "edge_hits")
RATIO_BINS = ((0.0, 0.1, "< 0.1"), (0.1, 0.3, "0.1-0.3"), (0.3, float("inf"), "> 0.3"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def mcnemar(b, c):
    """Exact two-sided McNemar p for discordant counts b (A only), c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n)


def pct(k, n):
    return f"{k}/{n} = {100 * k / n:.1f} %" if n else "0/0"


def ci_s(k, n):
    lo, hi = wilson(k, n); return f"[{100 * lo:.1f}, {100 * hi:.1f}]" if n else "-"


def p_s(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def status_s(n, n_total):
    return "final" if n_total and n == n_total else ("pending" if n == 0 else f"partial ({n} of {n_total})")


def load(d):
    out = {}
    for f in sorted(glob.glob(str(Path(d) / "*.json"))):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        if "success" not in r:
            continue
        out[Path(f).stem] = {k: v for k, v in r.items() if k not in ("log", "T_GT_declared", "T_GT_start", "T_GT_end")}
    return out


def ctrls_of(s, known):
    return sorted(set(known) | {p.name for p in (E / s).glob("*") if p.is_dir()}) if (E / s).exists() else sorted(known)


def paired(A, B, keys=None):
    keys = [k for k in (keys or A) if k in A and k in B]; a = sum(int(A[k]["success"]) for k in keys); b = sum(int(B[k]["success"]) for k in keys)
    d10 = sum(1 for k in keys if A[k]["success"] and not B[k]["success"]); d01 = sum(1 for k in keys if B[k]["success"] and not A[k]["success"]); n = len(keys)
    return dict(n=n, a=a, b=b, diff_pp=(100 * (a - b) / n if n else 0.0), d10=d10, d01=d01, p=mcnemar(d10, d01), ci=wilson(a, n), ci_b=wilson(b, n))


def paired_line(name_a, name_b, P, what):
    return f"**Paired {name_a} vs {name_b} ({what}, {P['n']} common trials):** {name_a} {pct(P['a'], P['n'])} vs {name_b} {pct(P['b'], P['n'])}; Δ {P['diff_pp']:+.1f} pp; discordant {P['d10']}/{P['d01']}; exact McNemar p = {p_s(P['p'])}.\n"


def md_table(hdr, rows):
    return "| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n" + "".join("| " + " | ".join(str(x) for x in r) + " |\n" for r in rows) + "\n"


def reasons_s(R):
    return ", ".join(f"{k}: {v}" for k, v in Counter(str(r.get("reason")) for r in R.values() if not r["success"]).most_common(5)) or "-"


class Ctx:
    """Manifest, catalog and object-extent lookups shared by all stratifiers."""

    def __init__(self):
        self.M = {}
        for s in SETS:
            f = D / f"MANIFEST_36_{s}.json"; self.M[s] = json.load(open(f)) if f.exists() else {"trials": []}
        self.T = {s: {t["id"]: t for t in self.M[s]["trials"]} for s in SETS}
        cat = json.load(open(D / "CATALOG_36.json")) if (D / "CATALOG_36.json").exists() else {"targets": {}, "tools": {}}; self.tcat = {a: v.get("category") for a, v in cat["targets"].items()}; self.toolcat = {a: v.get("category") for a, v in cat["tools"].items()}
        sp = Path("docs/cross_object_2_8b/SPLIT_V3.json"); self.ext = {a: min(v["extents"]) for a, v in json.load(open(sp))["objects"].items()} if sp.exists() else {}
        cj = D / "CONTROLLERS_36.json"; self.ctrls = [k for k in json.load(open(cj)) if not k.startswith("_")] if cj.exists() else []

    def ratio_bin(self, r):
        e = self.ext.get(r["asset"])
        if e is None or r.get("height_m") is None:
            return "unknown"
        q = r["height_m"] / e; return next(lab for lo, hi, lab in RATIO_BINS if lo <= q < hi)

    def stratifiers(self, s):
        T = self.T[s]
        cell = lambda r, k: (T.get(r["id"], {}).get("cell") or {}).get(k, "?")
        return [("family/stratum", lambda r: f"{r['family']}/{r.get('stratum')}"), ("constraint", lambda r: str(r.get("constraint"))), ("height_mm", lambda r: str(int(round(1000 * (r.get("height_m") or 0.0))))), ("height/min-extent", self.ratio_bin), ("target category", lambda r: str(self.tcat.get(r["asset"]))), ("tool", lambda r: str(r.get("tool"))[4:] if str(r.get("tool")).startswith("ycb:") else str(r.get("tool"))),
                ("cell.fixtures", lambda r: str(cell(r, "fixtures"))), ("cell.target", lambda r: str(cell(r, "target"))), ("cell.tool", lambda r: str(cell(r, "tool")))]


def lvl_key(lev):
    try:
        return (0, float(lev), "")
    except (TypeError, ValueError):
        return (1 if lev != "unknown" else 2, 0.0, str(lev))


def strat_paired_table(A, B, name_a, name_b, strats, keys=None):
    keys = [k for k in (keys or A) if k in A and k in B]; rows = []
    for name, f in strats:
        g = defaultdict(list)
        for k in keys:
            g[f(A[k])].append(k)
        for lev, L in sorted(g.items(), key=lambda kv: lvl_key(kv[0])):
            P = paired(A, B, L); rows.append([name, lev, P["n"], pct(P["a"], P["n"]), pct(P["b"], P["n"]), f"{P['diff_pp']:+.1f}", f"{P['d10']}/{P['d01']}", p_s(P["p"])])
    return md_table(["by", "level", "n", name_a, name_b, "Δ pp", "discordant A/B", "McNemar p"], rows)


def strat_single_table(R, name, strats):
    rows = []
    for sname, f in strats:
        g = defaultdict(lambda: [0, 0])
        for r in R.values():
            k = f(r); g[k][0] += int(r["success"]); g[k][1] += 1
        for lev, (k, n) in sorted(g.items(), key=lambda kv: lvl_key(kv[0])):
            rows.append([sname, lev, pct(k, n), ci_s(k, n)])
    return md_table(["by", "level", f"{name} success", "95 % CI"], rows)


def summary_row(c, R, n_total):
    n = len(R); k = sum(int(r["success"]) for r in R.values()); pm = [r["plan_ms"] for r in R.values() if r.get("plan_ms") is not None]
    rs = Counter(str(r.get("reason")) for r in R.values())
    return [c, pct(k, n), ci_s(k, n), sum(int(bool(r.get("invalid_start"))) for r in R.values()), rs.get("cube_lost", 0), rs.get("None", 0) - sum(1 for r in R.values() if r.get("reason") is None and r["success"]), rs.get("tcp_out_of_workspace", 0), rs.get("unsafe_force", 0), f"{np.mean(pm):.0f}" if pm else "-", n_total - n, status_s(n, n_total)]


SUMMARY_HDR = ["controller", "success", "Wilson 95 % CI", "invalid starts", "objects lost", "timeouts (failed, no reason)", "workspace stops", "unsafe force", "mean plan_ms", "pending", "status"]


def section_overview(X, S, md, data):
    md.append("## 1. Per set and controller (counts over records present; a subset is never a full result)\n")
    for s in SETS:
        ids = set(X.T[s]); n_tot = len(ids); rows = []; S["sets"][s] = {}; pend = []
        for c, R in data[s].items():
            Rk = R if s == "deploy" else {k: v for k, v in R.items() if k in ids}
            S["sets"][s][c] = dict(n=len(Rk), k=sum(int(r["success"]) for r in Rk.values()), n_manifest=n_tot, status=status_s(len(Rk), n_tot), reasons=dict(Counter(str(r.get("reason")) for r in Rk.values())))
            if Rk:
                rows.append(summary_row(c, Rk, n_tot))
            else:
                pend.append(c)
        md.append(f"**{s.upper()}36** (manifest {n_tot} trials{'; factorial ids are <base_id>__<cond> for the 3 derived conditions' if s == 'factorial' else ''}{'; deploy counts the records present per controller directory, see section 7 for the per-arm denominators' if s == 'deploy' else ''}):\n\n" + (md_table(SUMMARY_HDR, rows) if rows else "pending (no records)\n") + (f"Pending (no records): {', '.join(pend)}\n\n" if pend and rows else ""))


def section_core(X, S, md, data, ours):
    md.append("## 2. CORE36: paired comparisons against the reference (a2rk_ref) on common trials\n"); core = data["core"]; strats = X.stratifiers("core"); ids = set(X.T["core"])
    if REF not in core or not core[REF]:
        md.append("pending (no a2rk_ref records in CORE36)\n"); return
    core = {c: {k: v for k, v in R.items() if k in ids} for c, R in core.items()}
    for c in core:
        if c == REF or not core[c]:
            continue
        P = paired(core[c], core[REF]); S["core_paired"][c] = P; md.append(paired_line(c, REF, P, f"CORE36, {c} {status_s(len(core[c]), len(ids))}"))
        md.append(strat_paired_table(core[c], core[REF], c, REF, strats))
    for c in (REF, ours):
        if c in core and core[c]:
            md.append(f"**{c} alone on CORE36 ({status_s(len(core[c]), len(ids))}):**\n\n" + strat_single_table(core[c], c, strats))


def section_smoke(X, S, md, data):
    md.append("## 3. SMOKE36 (development set; paired against a2rk_ref and against each variant's parent)\n"); sm = data["smoke"]; ids = set(X.T["smoke"]); sm = {c: {k: v for k, v in R.items() if k in ids} for c, R in sm.items()}
    rows = [[c, pct(sum(int(r["success"]) for r in R.values()), len(R)), ci_s(sum(int(r["success"]) for r in R.values()), len(R)), Counter(str(r.get("reason")) for r in R.values()).get("cube_lost", 0), status_s(len(R), len(ids))] for c, R in sm.items() if R]
    md.append((md_table(["controller", "success", "95 % CI", "objects lost", "status"], rows) if rows else "pending (no records)\n") + (f"Pending (no records): {', '.join(c for c, R in sm.items() if not R)}\n\n" if rows else ""))
    strats = [("context", lambda r: "none" if (r.get("n_fix") or 0) == 0 else "low")] + X.stratifiers("smoke")[:1]
    for c, R in sm.items():
        if not R:
            continue
        for base in dict.fromkeys([REF, PARENT.get(c)]):
            if base is None or base == c or base not in sm or not sm[base]:
                continue
            P = paired(R, sm[base]); S["smoke_paired"][f"{c}_vs_{base}"] = P; keys = [k for k in R if k in sm[base]]
            lost = (sum(1 for k in keys if R[k].get("reason") == "cube_lost"), sum(1 for k in keys if sm[base][k].get("reason") == "cube_lost"))
            md.append(paired_line(c, base, P, "SMOKE36" + (", parent" if base == PARENT.get(c) else "")) + f"Objects lost on the common trials: {c} {lost[0]}, {base} {lost[1]}.\n\n" + strat_paired_table(R, sm[base], c, base, strats))


def section_filters(X, S, md, data):
    md.append("## 4. MPC36 filter counters (sums over records whose planner reports f_* counters)\n"); rows = []
    for s in SETS:
        for c, R in data[s].items():
            Rf = [r for r in R.values() if (r.get("planner") or {}).get("counts", {}).get("f_calls") is not None]
            if not Rf:
                continue
            T = Counter()
            for r in Rf:
                T.update({k: r["planner"]["counts"].get(k, 0) for k in FCOUNT})
            frac = lambda a, b: f"{100 * T[a] / T[b]:.1f} %" if T[b] else "-"
            rows.append([s, c, len(Rf), T["f_proposed"], frac("f_prescore", "f_proposed"), frac("f_ws_rej", "f_proposed"), frac("f_sweep_rej", "f_proposed"), f"{T['f_kin_rej']}/{T['f_kin_seen']}", T["f_kept"], f"{T['f_fallback_ws']}/{T['f_fallback_sweep']}/{T['f_fallback_kin']}", f"{T['f_empty'] / len(Rf):.2f}", f"{T['f_ms'] / T['f_calls']:.0f}" if T["f_calls"] else "-", T["edge_hits"]])
            S["filters"][f"{s}/{c}"] = dict(T, n_records=len(Rf))
    md.append(md_table(["set", "controller", "records", "proposed", "prescore rej.", "workspace rej.", "sweep rej.", "kin rej./seen", "kept", "fallback ws/sweep/kin", "f_empty per trial", "mean f_ms per call", "edge hits"], rows) if rows else "pending (no MPC36 counters)\n")


def section_factorial(X, S, md, data):
    md.append("## 5. FACTORIAL36: effector (tool / bare) x fixture (low fixture / none), paired by base trial\n"); base_ids = X.M["factorial"].get("base_ids", []); rng = np.random.default_rng(0)
    if not base_ids or not any(data["factorial"].values()):
        md.append("pending (no factorial manifest or no factorial records)\n"); return
    for c, R in data["factorial"].items():
        core = data["core"].get(c, {})
        if not R:
            continue
        cells = {b: {"tool_fix": core.get(b), "tool_none": R.get(f"{b}__tool_none"), "bare_fix": R.get(f"{b}__bare_fix"), "bare_none": R.get(f"{b}__bare_none")} for b in base_ids}
        full = [b for b in base_ids if all(cells[b][q] is not None for q in CONDS)]; n_rec = {q: sum(1 for b in base_ids if cells[b][q] is not None) for q in CONDS}
        rows = [[q, pct(sum(int(cells[b][q]["success"]) for b in base_ids if cells[b][q]), n_rec[q]), pct(sum(int(cells[b][q]["success"]) for b in full), len(full)), f"{np.mean([cells[b][q]['env_ticks'] or 0 for b in full]):.1f}" if full else "-", status_s(n_rec[q], len(base_ids))] for q in CONDS]
        md.append(f"**{c}** (complete 2x2 quartets: {len(full)} of {len(base_ids)} base trials):\n\n" + md_table(["condition", "success (all records)", "success (complete quartets)", "mean fixture-contact ticks (quartets)", "status"], rows))
        if not full:
            md.append("paired analysis pending\n"); continue
        Y = np.array([[int(cells[b][q]["success"]) for q in CONDS] for b in full]); dod = lambda M: 100 * ((M[:, 0] - M[:, 1]).mean() - (M[:, 2] - M[:, 3]).mean())
        boot = [dod(Y[rng.integers(0, len(Y), len(Y))]) for _ in range(1000)]; lo, hi = np.percentile(boot, [2.5, 97.5])
        wins = {("tool", 0, 1): None, ("bare", 2, 3): None}; txt = []
        for name, i, j in (("tool", 0, 1), ("bare", 2, 3)):
            w = int(((Y[:, i] == 1) & (Y[:, j] == 0)).sum()); l = int(((Y[:, i] == 0) & (Y[:, j] == 1)).sum()); txt.append(f"{name}: fixture-assisted wins {w}, fixture-induced losses {l}, McNemar p = {p_s(mcnemar(w, l))}"); wins[(name, i, j)] = (w, l)
        md.append(f"Fixture effect (tool) = {100 * (Y[:, 0] - Y[:, 1]).mean():+.1f} pp; fixture effect (bare) = {100 * (Y[:, 2] - Y[:, 3]).mean():+.1f} pp; difference of differences = {dod(Y):+.1f} pp, task-group bootstrap 95 % CI [{lo:+.1f}, {hi:+.1f}] (1000 resamples over base ids). " + "; ".join(txt) + ".\n")
        S["factorial"][c] = dict(n_quartets=len(full), n_base=len(base_ids), success={q: int(Y[:, i].sum()) for i, q in enumerate(CONDS)}, dod_pp=dod(Y), dod_ci=[float(lo), float(hi)], wins={k[0]: v for k, v in wins.items()})


def section_cross(X, S, md, data):
    for s in ("cross_test", "cross_dev"):
        md.append(f"## 6{'a' if s == 'cross_test' else 'b'}. {s.upper()}36 panels (task group x configuration under the frozen inner controller)\n"); groups = X.M[s].get("groups", []); T = X.T[s]
        if not any(data[s].values()):
            md.append("pending (no records)\n")
        for c, R in data[s].items():
            Rk = {k: v for k, v in R.items() if k in T}
            if not Rk:
                continue
            by_g = defaultdict(list)
            for k, r in Rk.items():
                by_g[T[k].get("task_id") or T[k].get("pair_id")].append(r)
            uninf = sum(1 for g in by_g.values() if all(r["success"] for r in g) or not any(r["success"] for r in g)); full_g = sum(1 for g in groups if len(by_g.get(g["id"], [])) == len(g["configs"]))
            md.append(f"**{c}** ({status_s(len(Rk), len(T))}; {len(by_g)} of {len(groups)} groups touched, {full_g} complete; uninformative complete groups (all success or all failure): {sum(1 for g in groups if len(by_g.get(g['id'], [])) == len(g['configs']) and (all(r['success'] for r in by_g[g['id']]) or not any(r['success'] for r in by_g[g['id']])))} of {full_g}; overall success {pct(sum(int(r['success']) for r in Rk.values()), len(Rk))}):\n")
            rows = [[g["id"], g["asset"][:24], g["family"], f"{len(by_g.get(g['id'], []))}/{len(g['configs'])}", sum(int(r["success"]) for r in by_g.get(g["id"], [])), "all success" if by_g.get(g["id"]) and len(by_g[g["id"]]) == len(g["configs"]) and all(r["success"] for r in by_g[g["id"]]) else ("all failure" if by_g.get(g["id"]) and len(by_g[g["id"]]) == len(g["configs"]) and not any(r["success"] for r in by_g[g["id"]]) else "")] for g in groups if g["id"] in by_g]
            md.append(md_table(["group", "target", "family", "configs run", "successes", "note"], rows))
            cfg = defaultdict(lambda: [0, 0]); tl = defaultdict(lambda: [0, 0]); gf = defaultdict(lambda: [0, 0])
            for r in Rk.values():
                for dct, key in ((cfg, r.get("grasp_id")), (tl, str(r.get("tool"))[4:]), (gf, r.get("grasp_family"))):
                    dct[key][0] += int(r["success"]); dct[key][1] += 1
            md.append("Per configuration (grasp id):\n\n" + md_table(["configuration", "success"], [[k, pct(v[0], v[1])] for k, v in sorted(cfg.items())]) + "Per tool and per grasp family:\n\n" + md_table(["tool", "success"], [[k, pct(v[0], v[1])] for k, v in sorted(tl.items())]) + md_table(["grasp family", "success"], [[k, pct(v[0], v[1])] for k, v in sorted(gf.items())]))
            S[s][c] = dict(n=len(Rk), k=sum(int(r["success"]) for r in Rk.values()), groups=len(by_g), complete_groups=full_g, uninformative=uninf)


def section_deploy(X, S, md, data):
    md.append("## 7. DEPLOY36: selector arms on the common denominator (tasks where every arm has a record)\n"); T = X.T["deploy"]
    if not PLAN.exists():
        md.append("pending (results/phase_3_6/selection/plan.json absent)\n"); return
    arms = json.load(open(PLAN)).get("arms", {})
    if not any(data["deploy"].values()):
        md.append("pending (no deploy records)\n"); return
    for c, R in data["deploy"].items():
        if not R:
            continue
        rec = lambda arm, t: R.get(f"{t}__{str(arms[arm][t]).replace(':', '-')}") if t in arms.get(arm, {}) else None; tasks = sorted(T)
        common = [t for t in tasks if all(rec(a, t) is not None for a in arms)]; rows = []
        for a in arms:
            got = [t for t in tasks if rec(a, t) is not None]; k = sum(int(rec(a, t)["success"]) for t in got); kc = sum(int(rec(a, t)["success"]) for t in common)
            cats = defaultdict(lambda: [0, 0])
            for t in common:
                cats[X.tcat.get(T[t]["asset"])][0] += int(rec(a, t)["success"]); cats[X.tcat.get(T[t]["asset"])][1] += 1
            macro = f"{100 * np.mean([v[0] / v[1] for v in cats.values()]):.1f} % over {len(cats)} categories" if cats else "-"
            rows.append([a, pct(k, len(got)), pct(kc, len(common)), ci_s(kc, len(common)), macro, len({arms[a][t] for t in arms[a]}), status_s(len(got), len(tasks))]); S["deploy"][f"{c}/{a}"] = dict(n=len(got), k=k, n_common=len(common), k_common=kc)
        md.append(f"**{c}** (common denominator {len(common)} of {len(tasks)} tasks):\n\n" + md_table(["arm", "success (records)", "success (common)", "95 % CI (common)", "macro success by target category (common)", "distinct configurations", "status"], rows))
        if FIXED_ARM in arms and common:
            for a in arms:
                if a == FIXED_ARM:
                    continue
                A = {t: rec(a, t) for t in common}; B = {t: rec(FIXED_ARM, t) for t in common}; P = paired(A, B); S["deploy_paired"][f"{c}/{a}_vs_{FIXED_ARM}"] = P; md.append(paired_line(a, FIXED_ARM, P, "DEPLOY36 common tasks"))
        elif FIXED_ARM not in arms:
            md.append(f"paired tests pending (arm {FIXED_ARM} not in plan.json)\n")


def section_catalog(X, S, md, data):
    md.append("## 8. CATALOG36: per tool success (every usable tool instance, grasps cycled)\n"); T = X.T["catalog"]
    if not any(data["catalog"].values()):
        md.append("pending (no catalog records)\n")
    for c, R in data["catalog"].items():
        Rk = {k: v for k, v in R.items() if k in T}; g = defaultdict(lambda: [0, 0, set()])
        if not Rk:
            continue
        for r in Rk.values():
            key = str(r.get("tool"))[4:]; g[key][0] += int(r["success"]); g[key][1] += 1; g[key][2].add(r.get("grasp_family"))
        md.append(f"**{c}** ({status_s(len(Rk), len(T))}; overall {pct(sum(int(r['success']) for r in Rk.values()), len(Rk))}):\n\n" + md_table(["tool", "category", "grasp families seen", "success"], [[k, X.toolcat.get(f"ycb:{k}"), "/".join(sorted(str(x) for x in v[2])), pct(v[0], v[1])] for k, v in sorted(g.items())]))
        S["catalog"][c] = {k: dict(k=v[0], n=v[1]) for k, v in g.items()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ours", default="ours36"); a = ap.parse_args(); OUT.mkdir(parents=True, exist_ok=True); X = Ctx()
    data = {s: {c: load(E / s / c) for c in ctrls_of(s, X.ctrls)} for s in SETS}
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        commit = "unknown"
    S = dict(generated=time.strftime("%Y-%m-%d %H:%M %Z"), commit=commit, ours=a.ours, parent=PARENT, sets={}, core_paired={}, smoke_paired={}, filters={}, factorial={}, cross_test={}, cross_dev={}, deploy={}, deploy_paired={}, catalog={}); md = []
    section_overview(X, S, md, data); section_core(X, S, md, data, a.ours); section_smoke(X, S, md, data); section_filters(X, S, md, data); section_factorial(X, S, md, data); section_cross(X, S, md, data); section_deploy(X, S, md, data); section_catalog(X, S, md, data)
    st = [[s, c, v["n"], v["n_manifest"], v["status"]] for s in SETS for c, v in S["sets"].get(s, {}).items() if v["n"]] + [[s, "all other controllers", 0, len(X.T[s]), "pending"] for s in SETS if any(v["n"] == 0 for v in S["sets"].get(s, {}).values())]
    head = [f"# Phase 3.6 results\n\nGenerated {S['generated']} at commit `{commit}` by `scripts/v36/analyze36.py` from immutable records under `results/phase_3_6/eval/`. Counts with denominators; Wilson 95 % intervals; paired exact McNemar tests on common trials. Pending and partial work is marked; a partial controller is never reported as a full result. OURS = `{a.ours}`; parents for the development ablations: {', '.join(f'{k} -> {v}' for k, v in PARENT.items())}.\n\n## Status\n\n" + (md_table(["set", "controller", "records", "manifest", "status"], st) if st else "pending (no records)\n")]
    md_out = Path(os.environ.get("P36_MD", str(D / "RESULTS_36.md"))); tmp = md_out.with_suffix(".md.tmp"); tmp.write_text("\n".join(head + md)); tmp.replace(md_out); tj = OUT / "summary_36.json.tmp"; tj.write_text(json.dumps(S, indent=1, default=str)); tj.replace(OUT / "summary_36.json")
    print("RESULTS_36.md written;", {s: {c: f"{v['k']}/{v['n']}" for c, v in S["sets"][s].items() if v["n"]} for s in SETS})


if __name__ == "__main__":
    main()
