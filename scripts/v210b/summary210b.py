"""Phase 2.10b result tables from trial records -> results/oplay210b/summary.json (+ HTML snippets for the page). Counts over trials valid by the
controller-free check; partial runs are labelled with their denominators; paired comparisons use only trials both runs finished.
  python scripts/v210b/summary210b.py"""
import json
from pathlib import Path

import numpy as np

E = Path("results/oplay210b/eval"); D = Path("docs/cross_effector_wm_2_11"); OUT = Path("results/oplay210b/summary.json")
NAMES = {"ours210": "M0 · Phase 2.10 controller (24 scored, original order)", "ours210_k48": "M1 · 48 scored proposals", "m2_geo": "M2 · 256 cheap → distance pre-rank → 24",
         "m2r_rand": "control · 256 cheap → random order → 24", "m3_val": "M3 · 256 cheap → V pre-rank → 24", "m4_term": "M4 · original + terminal V", "m5_both": "M5 · V pre-rank + terminal V"}


def validity(man):
    f = D / f"VALIDITY_210B_{man}.json"; return json.loads(f.read_text())["trials"] if f.exists() else {}


def load(ctrl, sub, cap=None):
    man = sub.split("_t")[0]; V = validity(man); out = {}
    for f in sorted((E / ctrl / sub).glob("*.json")):
        r = json.loads(f.read_text())
        if V and not V.get(r["id"], {}).get("valid", True):
            continue
        ok = bool(r["success"]) and (cap is None or (r["t_success"] or 10 ** 9) <= cap)
        out[r["id"]] = dict(ok=ok, fam=r["family"], fix=r["n_fix"] > 0, id=r["id"], wall=r["wall_s"], plan=r["plan_ms"], n=min(r["n_actions"], cap or 10 ** 9), t=r["t_success"] if ok else None, reason=r["reason"])
    return out


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def rate(rows):
    k = sum(r["ok"] for r in rows); n = len(rows); return dict(k=int(k), n=n, pct=round(100 * k / n, 1) if n else None, ci=wilson(k, n))


def paired(A, B, seed=0):
    ids = sorted(set(A) & set(B)); d = np.array([float(A[i]["ok"]) - float(B[i]["ok"]) for i in ids])
    if not len(d):
        return None
    bs = [np.mean(np.random.default_rng(seed + b).choice(d, len(d))) for b in range(2000)]
    return dict(n=len(ids), pts=round(100 * float(d.mean()), 1), ci=[round(100 * float(np.percentile(bs, 2.5)), 1), round(100 * float(np.percentile(bs, 97.5)), 1)], only_a=int((d > 0).sum()), only_b=int((d < 0).sum()))


def groups_dev(rows):
    G = dict(all=rows, ID=[r for r in rows if r["id"].split("_")[1] == "id"], OOD=[r for r in rows if r["id"].split("_")[1] == "ood"], fixture=[r for r in rows if r["fix"]], no_fixture=[r for r in rows if not r["fix"]])
    for f in ("reorientation", "reposition", "repose"):
        G[f] = [r for r in rows if r["fam"] == f]
    return G


def h2_dev():
    m0 = load("ours210", "dev_t800", cap=600); out = {}
    for c in ("ours210", "ours210_k48", "m2r_rand", "m2_geo", "m3_val", "m4_term", "m5_both"):
        R_ = m0 if c == "ours210" else load(c, "dev_t600")
        if not R_:
            continue
        rows = list(R_.values()); out[c] = dict(name=NAMES[c], n=len(rows), sr={g: rate(v) for g, v in groups_dev(rows).items()}, vs_m0=(paired(R_, m0) if c != "ours210" else None),
                                               vs_m2=(paired(R_, load("m2_geo", "dev_t600")) if c in ("m3_val", "m5_both") else None), plan_ms=round(float(np.mean([r["plan"] for r in rows])), 0), wall_s=round(float(np.mean([r["wall"] for r in rows])), 1))
    return out


def h2_html(T):
    if len(T) < 2:
        return None
    rows = "".join(f"<tr><td>{v['name']}</td><td>{v['n']}{' (partial)' if v['n'] < 144 else ''}</td><td>{v['sr']['all']['k']}/{v['sr']['all']['n']} ({v['sr']['all']['pct']} %)</td><td>{v['sr']['ID']['pct']} %</td><td>{v['sr']['OOD']['pct']} %</td><td>{v['sr']['repose']['pct']} %</td><td>{v['sr']['fixture']['pct']} %</td>"
                   f"<td>{(str(v['vs_m0']['pts']) + ' [' + str(v['vs_m0']['ci'][0]) + ', ' + str(v['vs_m0']['ci'][1]) + '] (' + str(v['vs_m0']['only_a']) + '/' + str(v['vs_m0']['only_b']) + ')') if v['vs_m0'] else '–'}</td><td>{v['plan_ms']:.0f}</td></tr>" for v in T.values())
    return ("<h3>Closed-loop comparison of proposal rankers (development panel, 600 ticks, 24 scored proposals unless stated)</h3><div class='tw'><table><tr><th>Planner</th><th>trials</th><th>success</th><th>ID</th><th>OOD</th><th>repose</th><th>with fixture</th><th>paired points vs M0 [95 % CI] (only this / only M0)</th><th>planning ms / call</th></tr>"
            + rows + "</table></div><p class='cap'>Every planner uses the same world model (c5w), outcome model and execution; M2, M3 and the random control draw a pool of 256 cheap proposals and differ only in the order in which proposals reach the inverse-kinematics filter that keeps 24. Paired differences are over trials both runs finished. Development panel only; nothing here is an official result.</p>")


ARM = dict(A="P0 uniform", B="P1 disagreement", C="P2 disagreement + novelty", D="P3 Phase 2.10 library", E="P4 atlas transfer (new)", F="P5 shuffled atlas (control)", G="H2-play: E + V-guided goals", H="H2-play: E + distance-guided goals")


def wm_rows(f, models, ticks=("10", "30", "60")):
    if not Path(f).exists():
        return None
    W = json.loads(Path(f).read_text()); T = W["table"]; out = {}
    for m in models:
        if m not in T:
            continue
        r = {}
        for t in ticks:
            r[t] = dict(all=T[m].get("all", {}).get(t, {}).get("comb_mean"), modes=(round(float(np.mean([T[m][c][t]["comb_mean"] for c in ("tipped", "fell back", "slid", "stayed", "fixture contact") if c in T[m] and t in T[m][c]])), 3) if T[m] else None))
            for c in ("tipped", "fixture contact"):
                r[t][c] = T[m].get(c, {}).get(t, {}).get("comb_mean")
        out[m] = r
    return dict(rollouts=W.get("rollouts"), rows=out, tip=W.get("tip_onset"))


def h1():
    bud = [f"{a}40" for a in "ABCDEFGH"] + [f"{a}20" for a in "AEDF"] + ["A5", "E5"] + [f"{a}40_s2" for a in "AEDF"]
    W = wm_rows("results/oplay210b/wm_err/h1b_val.json", ["c5w", "r0"] + bud)             # equal-budget models only (the scene-capped first round is invalid, DECISIONS 13)
    base = load("ours210", "bpanel_t600"); M = {"c5w (no adaptation)": base}
    r0 = load("h1_r0", "bpanel_t600")
    if r0:
        M["r0"] = r0
    for n in bud:
        x = load(f"h1b_{n}", "bpanel_t600")
        if x:
            M[n] = x
    A25 = M.get("A40", {}); D25 = M.get("D40", {})
    sr = {k: dict(sr=rate(list(v.values())), vs_uniform=(paired(v, A25) if A25 and k != "A40" else None), vs_lib=(paired(v, D25) if D25 and k != "D40" else None)) for k, v in M.items()}
    return dict(wm=W, sr=sr)


def h1_md(H):
    L = []
    if H["wm"]:
        L += [f"World-model error on the fixed validation panel (uniform B play on 3 other training objects; {H['wm']['rollouts']} rollouts; combined error rot/30 deg + pos/3 cm, free-running; 'mode-balanced' = mean over realised motion classes):", "",
              "| model | B data | all @10 | all @30 | mode-balanced @30 | tipped @30 | fixture contact @30 | all @60 |", "|---|---|---|---|---|---|---|---|"]
        for m, r in H["wm"]["rows"].items():
            lab = "c5w, no adaptation" if m == "c5w" else ("base replay only" if m == "r0" else f"{ARM[m[0]]}, {m[1:].replace('_s2', 'k ticks, 2nd optimisation seed') if '_s2' in m else m[1:] + 'k ticks'}")
            L.append(f"| {m} | {lab} | {r['10']['all']} | {r['30']['all']} | {r['30']['modes']} | {r['30']['tipped']} | {r['30']['fixture contact']} | {r['60']['all']} |")
        L.append("")
    if H["sr"]:
        L += ["Downstream success on the B panel (banana and sponge on training objects, 96 trials, same planner):", "", "| model | success | paired vs P0 uniform 40k | paired vs P3 library 40k |", "|---|---|---|---|"]
        for k, v in H["sr"].items():
            f = lambda p: f"{p['pts']} [{p['ci'][0]}, {p['ci'][1]}] ({p['only_a']}/{p['only_b']})" if p else "-"
            L.append(f"| {k} | {v['sr']['k']}/{v['sr']['n']} ({v['sr']['pct']} %) | {f(v['vs_uniform'])} | {f(v['vs_lib'])} |")
    return "\n".join(L)


def cell_of(i):
    return i.rsplit("_", 1)[0]


def official():
    """Official matrix: ID = training object and tool with no or in-domain fixture; OOD = any held-out axis. Macro = mean over the three families."""
    A = load("c10b_m0", "official_t600"); B = load("ours210", "official_t600")
    if not A:
        return None
    def split(R):
        G = {"ID": [], "OOD": []}
        for i, r in R.items():
            c = cell_of(i).split("_"); idd = c[1] == "trtr" and c[2] in ("none", "id"); G["ID" if idd else "OOD"].append(r)
        return G
    def summ(R):
        out = {}
        for k, rows in split(R).items():
            fam = {f: rate([r for r in rows if r["fam"] == f]) for f in ("reorientation", "reposition", "repose")}
            out[k] = dict(micro=rate(rows), fam=fam, macro=round(float(np.mean([v["pct"] for v in fam.values() if v["pct"] is not None])), 1) if rows else None)
        axes = {}
        for name, test in (("object held out", lambda c: c[1][:2] == "te"), ("tool held out", lambda c: c[1][2:] == "te"), ("fixture OOD", lambda c: c[2] == "ood"), ("no fixture", lambda c: c[2] == "none"), ("in-domain fixture", lambda c: c[2] == "id"),
                           ("all three held out", lambda c: c[1] == "tete" and c[2] == "ood")):
            axes[name] = rate([r for i, r in R.items() if test(cell_of(i).split("_"))])
        cells = {}
        for i, r in R.items():
            cells.setdefault(cell_of(i), []).append(r)
        out["axes"] = axes; out["cells"] = {k: rate(v) for k, v in sorted(cells.items())}; out["all"] = rate(list(R.values()))
        return out
    res = dict(ours=summ(A), base=summ(B) if B else None, n_ours=len(A), n_base=len(B), paired=paired(A, B) if B else None)
    if B:
        sp = split({i: A[i] for i in A if i in B}); res["paired_split"] = {k: paired({r["id"]: A[r["id"]] for r in v}, B) for k, v in sp.items()}
    return res


def official_md(O):
    if not O:
        return None
    f = lambda r: f"{r['k']}/{r['n']} ({r['pct']} %)" if r and r.get("n") else "-"
    o, b = O["ours"], O["base"] or {}; L = [f"Frozen 2.10b controller (c10b world model + Phase 2.10 planner) on {O['n_ours']} valid trials{' (partial)' if O['n_ours'] < 1075 else ''}; baseline (Phase 2.10 frozen controller, same protocol) on {O['n_base']}{' (partial)' if O['n_base'] < 1075 else ''}. Success within 30 deg / 3 cm, 600 ticks.", "",
                                         "| | ours | baseline |", "|---|---|---|"]
    for k in ("ID", "OOD"):
        L.append(f"| {k} (micro) | {f(o[k]['micro'])} | {f(b.get(k, {}).get('micro'))} |"); L.append(f"| {k} macro over families (target 80 %) | {o[k]['macro']} % | {b.get(k, {}).get('macro', '-')} % |")
        for fam in ("reorientation", "reposition", "repose"):
            L.append(f"| {k} · {fam} | {f(o[k]['fam'][fam])} | {f(b.get(k, {}).get('fam', {}).get(fam))} |")
    for ax, r in o["axes"].items():
        L.append(f"| {ax} | {f(r)} | {f(b.get('axes', {}).get(ax))} |")
    p = O.get("paired")
    if p:
        L += ["", f"Paired on {p['n']} trials both finished: {p['pts']} points [{p['ci'][0]}, {p['ci'][1]}], {p['only_a']} only ours / {p['only_b']} only baseline." + " By split: " + "; ".join(f"{k} {v['pts']} [{v['ci'][0]}, {v['ci'][1]}] ({v['n']} trials)" for k, v in O.get("paired_split", {}).items() if v)]
    return "\n".join(L)


def main():
    S = json.loads(OUT.read_text()) if OUT.exists() else {}
    S["official"] = official(); S["official_md"] = official_md(S["official"])
    W = load("ours210", "dev_t800", cap=600); N = load("ours210", "devnofix_t600"); ids = [i for i in W if i + "_nf" in N]
    if ids:
        A = {i: W[i] for i in ids}; Bn = {i: dict(N[i + "_nf"], id=i) for i in ids}; p = paired(A, Bn); Fa = load("m6_fixaff", "dev_t600"); pf = paired(Fa, W) if Fa else None
        fam = "; ".join(f"{f}: {sum(W[i]['ok'] for i in ids if W[i]['fam'] == f)} with / {sum(N[i + '_nf']['ok'] for i in ids if W[i]['fam'] == f)} without of {sum(1 for i in ids if W[i]['fam'] == f)}" for f in ("reorientation", "reposition", "repose"))
        S["fix_md"] = (f"Development trials with one fixture, run again with the box removed (same start and goal; Phase 2.10 controller): with the fixture {A and rate(list(A.values()))['k']}/{len(ids)}, without {rate(list(Bn.values()))['k']}/{len(ids)}; "
                       f"paired {p['pts']} points [{p['ci'][0]}, {p['ci'][1]}]: the fixture helped in {p['only_a']} trials and hindered in {p['only_b']}. {fam}. "
                       + (f"Fixture-affordance proposals (drive into / brace against / slide along / pivot on the box) instead of collision avoidance only: {rate(list(Fa.values()))['k']}/{len(Fa)}, paired {pf['pts']} [{pf['ci'][0]}, {pf['ci'][1]}] ({pf['only_a']}/{pf['only_b']})." if pf else "")
                       + " A single passive fixture did not show positive utility; it obstructs slightly more often than it helps.")
    S["h2_dev"] = h2_dev(); S["h2_html"] = h2_html(S["h2_dev"])
    cv = Path("results/oplay210b/cov/c1_score.json")
    if cv.exists():
        c = json.loads(cv.read_text()); nm = dict(gen="generator order (what M0 sees)", geo="outcome-model successor distance (M2)", val="V of the outcome-model successor (M3)", rand="random order")
        rows = [(nm[k], c[k]) for k in ("gen", "geo", "val", "rand")]
        S["cov_md"] = (f"First decision of {c['gen']['n']} development trials; the same frozen pool of up to 256 cheap proposals ordered by four rankers; each ranker's first 12 feasible proposals (fixture sweep + IK) executed in the simulator from the saved state (privileged diagnostic). "
                       f"Union of all heads within tolerance after one primitive: {c['_union_within_tol']} of {c['gen']['n']} decisions; median initial error {c['_e0_median']} deg-equivalent.\n\n| ranker | head within tolerance | head with >= 20 deg-eq. progress | median best error in head |\n|---|---|---|---|\n"
                       + "\n".join(f"| {n} | {v['within_tol']}/{v['n']} | {v['progress20']}/{v['n']} | {v['best_err_median']} |" for n, v in rows))
        S["cov_html"] = ("<h3>Proposal coverage on frozen pools (offline, simulator-labelled)</h3><div class='tw'><table><tr><th>Order of the 256-proposal pool</th><th>first 12 feasible contain a one-step success</th><th>contain ≥ 20° progress</th><th>median best error (deg-eq.)</th></tr>"
                         + "".join(f"<tr><td>{n}</td><td>{v['within_tol']}/{v['n']}</td><td>{v['progress20']}/{v['n']}</td><td>{v['best_err_median']}</td></tr>" for n, v in rows)
                         + f"</table></div><p class='cap'>Same pool, four orders, first decision of each development trial; every proposal in the heads executed in the simulator from the saved state (a privileged diagnostic, not available to the controller). Any ranker's head reaches tolerance in at most {c['_union_within_tol']} of {c['gen']['n']} decisions: one-step success is rare and most goals need several contacts.</p>")
    S["h1"] = h1(); S["h1_md"] = h1_md(S["h1"])
    wf = Path("results/oplay210b/wm_err/wmtest_all.json")
    if wf.exists():
        W = json.loads(wf.read_text()); T = W["table"]; cols = ["all", "obj:id", "obj:ood", "tool:id", "tool:ood", "fix:none", "fix:id", "fix:ood", "tipped", "fixture contact"]
        ms = [m for m in ("no motion", "a", "c5w", "c10b") if m in T]; nm = {"no motion": "no-motion baseline", "a": "Phase 2.8 model a", "c5w": "c5w (Phase 2.10)", "c10b": "c10b (2.10b, 15 tools)"}
        L = [f"Held-out prediction pool (never trained on): uniform play in 12 groups = object ID/OOD x tool ID/OOD x fixture none/ID/OOD, 3 object-tool pairs each, {W['rollouts']} free-running rollouts from saved states. Combined error rot/30 deg + pos/3 cm (lower is better); rows = model, columns = subgroup, at 10 / 30 / 60 ticks.", ""]
        for t in ("10", "30", "60"):
            L += [f"At {t} ticks:", "", "| model | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
            for m in ms:
                L.append(f"| {nm[m]} | " + " | ".join(str(T[m].get(c, {}).get(t, {}).get("comb_mean", "-")) for c in cols) + " |")
            L.append("")
        S["wm_md"] = "\n".join(L)
    S["iter"] = None; It = {i: r for i, r in load("r1_m3h", "official_t600").items() if int(i.rsplit("_", 1)[1]) < 15}; Fz = load("c10b_m0", "official_t600")   # declared subset: first 15 trials of every cell (DECISIONS 28)
    if It:
        ids = [i for i in It if i in Fz]; spl = lambda i: "ID" if (cell_of(i).split("_")[1] == "trtr" and cell_of(i).split("_")[2] in ("none", "id")) else "OOD"
        S["iter"] = dict(n=len(It), all=rate(list(It.values())), ID=rate([r for i, r in It.items() if spl(i) == "ID"]), OOD=rate([r for i, r in It.items() if spl(i) == "OOD"]),
                         fam={f: rate([r for r in It.values() if r["fam"] == f]) for f in ("reorientation", "reposition", "repose")}, vs_frozen=paired({i: It[i] for i in ids}, Fz))
    O = S.get("official")
    if O and O["n_ours"] >= 1075:
        o, b, p = O["ours"], O["base"], O["paired"]; it = S["iter"]
        it_txt = (f" After the freeze, on the user's request, development-guided improvement (value-guided proposal ranking + holding near the goal) was run once on the now-seen official matrix: {it['all']['k']}/{it['all']['n']} ({it['all']['pct']} %), ID {it['ID']['pct']} %, OOD {it['OOD']['pct']} %, paired vs the frozen controller {it['vs_frozen']['pts']} points [{it['vs_frozen']['ci'][0]}, {it['vs_frozen']['ci'][1]}] on {it['vs_frozen']['n']} trials{' (partial)' if it['n'] < 537 else ''} (declared subset: the first 15 trials of every cell); a seen-test-set result, reported separately." if it and it.get("vs_frozen") else "")
        S["verdict_md"] = (f"**Both 80 % targets are missed.** Frozen 2.10b controller on the official matrix (1,075 valid trials): in-domain {o['ID']['micro']['k']}/{o['ID']['micro']['n']} ({o['ID']['micro']['pct']} %, macro {o['ID']['macro']} %), out-of-domain {o['OOD']['micro']['k']}/{o['OOD']['micro']['n']} ({o['OOD']['micro']['pct']} %, macro {o['OOD']['macro']} %); "
                           f"level with the Phase 2.10 controller under the same protocol ({b['ID']['micro']['pct']} / {b['OOD']['micro']['pct']} %; paired {p['pts']} points [{p['ci'][0]}, {p['ci'][1]}]). Reposition is largely solved (about 87-90 %), repose is about 33 %; support-face changes are the bottleneck. "
                           "**H1 (transfer-guided play) is not supported:** at equal budgets the geometry-aware transfer arm is not better than uniform play in world-model error on the new tools, only marginally better than its shuffled-atlas control. "
                           "**H2 (play-learned reachability):** calibrated on held-out objects and better than goal distance at longer horizons; as an MPC proposal ranker it is +3.7 points [-0.7, +8.5] on 295 development trials and clearly better than distance ranking of the same pool, but it did not pass the pre-declared selection bar and is not in the frozen controller; as a play guide it is within seed noise. "
                           "More scored proposals (48-192) and longer episodes (800) add at most a few points." + it_txt)
        S["verdict_html"] = "<div class='box'>" + S["verdict_md"].replace("**", "") + "</div>"
    tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(S, indent=1)); tmp.replace(OUT)
    for c, v in S["h2_dev"].items():
        print(c, v["n"], v["sr"]["all"]["pct"], v["vs_m0"], v["plan_ms"])


if __name__ == "__main__":
    main()
