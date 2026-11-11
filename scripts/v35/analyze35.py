"""Phase 3.5 analysis -> docs/cross_effector_wm_3_5/RESULTS_35.md (+ results/phase_3_5/analysis/summary_35.json). Reads immutable records only.
  python scripts/v35/analyze35.py"""
import glob, json, math, os, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_5"); E = Path("results/phase_3_5/eval"); OUT = Path("results/phase_3_5/analysis"); OUT.mkdir(parents=True, exist_ok=True)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def mcnemar(b, c):
    """Exact two-sided McNemar p for discordant counts b (A only), c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c); p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2; return min(1.0, p)


def pct(k, n):
    return f"{k}/{n} = {100 * k / n:.1f} %" if n else "0/0"


def load(d):
    out = {}
    for f in glob.glob(str(d / "*.json")):
        try:
            r = json.load(open(f))
        except Exception:
            continue
        out[Path(f).stem] = {k: v for k, v in r.items() if k != "log"}
    return out


def paired(A, B, keys=None):
    keys = [k for k in (keys or A) if k in A and k in B]; a = sum(int(A[k]["success"]) for k in keys); b = sum(int(B[k]["success"]) for k in keys)
    d10 = sum(1 for k in keys if A[k]["success"] and not B[k]["success"]); d01 = sum(1 for k in keys if B[k]["success"] and not A[k]["success"]); n = len(keys)
    return dict(n=n, a=a, b=b, diff_pp=(100 * (a - b) / n if n else 0.0), d10=d10, d01=d01, p=mcnemar(d10, d01), ci=wilson(a, n), ci_b=wilson(b, n))


def strat(R, key):
    c = defaultdict(lambda: [0, 0])
    for r in R.values():
        k = key(r); c[k][0] += int(r["success"]); c[k][1] += 1
    return dict(sorted(c.items(), key=lambda kv: str(kv[0])))


def bucket(r):
    """Failure taxonomy for face-change trials from the record's measured fields (declared buckets)."""
    if r.get("invalid_start"):
        return "invalid start"
    if r.get("init_status") == "init_collision":
        return "init collision"
    if r.get("reason") == "cube_lost":
        return "object lost"
    if r.get("reason"):
        return str(r["reason"])
    if not r.get("contact_ticks"):
        return "no contact"
    tp = r.get("tilt_peak_deg")
    if tp is None:
        return "timeout (no tilt record)"
    if tp < 20:
        return "no tip (< 20 deg)"
    if tp >= 60 and (r.get("tilt_end_deg") or 0) < 30:
        return "tipped and fell back"
    if tp >= 60:
        return "tipped, wrong face / not settled"
    return "partial tilt 20-60 deg"


def tilt_fields(path):
    """Peak / final gravity-direction change (deg) from the per-tick log of a record."""
    from scipy.spatial.transform import Rotation as R
    try:
        q = np.asarray(json.load(open(path))["log"]["q"], float)
    except Exception:
        return None, None
    g = lambda qq: R.from_quat(qq[[1, 2, 3, 0]]).inv().apply([0, 0, -1.0]); g0 = g(q[0]); t = [float(np.degrees(np.arccos(np.clip(g(qq) @ g0, -1, 1)))) for qq in q[::5]]
    return max(t), t[-1]


def md_table(hdr, rows):
    return "| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n" + "".join("| " + " | ".join(str(x) for x in r) + " |\n" for r in rows)


def main():
    S = dict(generated=time.strftime("%Y-%m-%d %H:%M CET")); md = [f"# Phase 3.5 results\n\nGenerated {S['generated']} by `scripts/v35/analyze35.py` from immutable records under `results/phase_3_5/`. Counts with denominators; paired exact McNemar tests; Wilson 95 % intervals. Pending work is marked.\n"]
    M = json.load(open(D / "MANIFEST_35_full.json")); core_ids = [t["id"] for t in M["trials"]]; SM = json.load(open(D / "MANIFEST_35_smoke.json")); smoke_ids = [t["id"] for t in SM["trials"]]
    # ---- core
    md.append("## 1. Broad core (Phase 2.10b suite, 1,039 trials, rigid attachment)\n")
    ctrls = sorted(p.name for p in (E / "core").glob("*") if p.is_dir()); core = {c: load(E / "core" / c) for c in ctrls}
    sub_f = OUT / "core_t35_engaged_ids.txt"; SUBSET = {"t35b": set(sub_f.read_text().split())} if sub_f.exists() else {}      # post-hoc t35b runs only the core trials where the frozen t35 skill engaged (class gate open)
    SUBSET_BASE = {"t35b": ("t35", "engaged subset", "t35")}
    rep_ids = {t["id"] for t in M["trials"] if t["family"] == "repose"}
    if (E / "core" / "a2r").exists():
        SUBSET["a2r"] = rep_ids; SUBSET_BASE["a2r"] = ("a1f", "repose subset", "a1f")
    for c_ in ("a3p", "a3d", "a1k"):
        if (E / "core" / c_).exists():
            SUBSET[c_] = rep_ids; SUBSET_BASE[c_] = ("a2rk", "repose subset", "a2rk")
    rows = []
    for c in ctrls:
        R = {k: v for k, v in core[c].items() if k in set(core_ids)}; n = len(R); k = sum(int(r["success"]) for r in R.values()); inv = sum(int(bool(r.get("invalid_start"))) for r in R.values()); drift = sum(int(bool(r.get("mount_drift_flag"))) for r in R.values())
        lo, hi = wilson(k, n); status = f"{len(core_ids) - n} pending"
        if c in SUBSET:
            status = f"{len(SUBSET[c]) - n} pending of the {len(SUBSET[c])}-trial {SUBSET_BASE[c][1]} (post-hoc variant; identical to {SUBSET_BASE[c][2]} elsewhere)"
        rows.append([c, pct(k, n), f"[{100 * lo:.1f}, {100 * hi:.1f}]", status, inv, drift, Counter(r.get("reason") for r in R.values()).most_common(4)])
    md.append(md_table(["controller", "success", "95 % CI", "status", "invalid starts", "mount drift > 2 mm/2°", "end reasons"], rows))
    S["core"] = {c: dict(n=len(core[c]), k=sum(int(r["success"]) for r in core[c].values())) for c in ctrls}
    for c in ctrls:
        R = core[c]
        if len(R) >= 50:
            md.append(f"\n**{c} by stratum / fixture** (n so far):\n")
            st = strat(R, lambda r: f"{r['family']}/{r.get('stratum')}"); fx = strat(R, lambda r: r.get("constraint")); tl = strat(R, lambda r: r["tool"][4:])
            md.append(md_table(["stratum", "success"], [[k, pct(v[0], v[1])] for k, v in st.items()]) + "\n" + md_table(["fixture", "success"], [[k, pct(v[0], v[1])] for k, v in fx.items()]))
            md.append("\n" + md_table(["tool (historical assignment)", "success"], [[k, pct(v[0], v[1])] for k, v in tl.items()]))
    # failure taxonomy (face trials) per controller
    for c in ctrls:
        F = [(k, r) for k, r in core[c].items() if r.get("stratum") == "face" and not r["success"]]
        if len(F) >= 20:
            cache = OUT / f"tilt_core_{c}.json"; T = json.load(open(cache)) if cache.exists() else {}
            for k, r in F:
                if k not in T:
                    T[k] = tilt_fields(E / "core" / c / f"{k}.json")
            json.dump(T, open(cache, "w"))
            cnt = Counter(bucket(dict(r, tilt_peak_deg=T[k][0], tilt_end_deg=T[k][1])) for k, r in F); n_face = sum(1 for r in core[c].values() if r.get("stratum") == "face")
            md.append(f"\n**{c} face-change failure taxonomy** ({len(F)} failed of {n_face} face trials so far):\n" + md_table(["bucket", "count"], [[k, v] for k, v in cnt.most_common()]))
    if len(ctrls) >= 2 and "a1f" in core:
        for c in ctrls:
            if c == "a1f":
                continue
            P = paired(core[c], core["a1f"]); md.append(f"\n**Paired {c} vs a1f (core, {P['n']} common trials):** {c} {pct(P['a'], P['n'])} vs a1f {pct(P['b'], P['n'])}; Δ {P['diff_pp']:+.1f} pp; discordant {P['d10']}/{P['d01']}; exact McNemar p = {P['p']:.3f}.\n"); S[f"core_paired_{c}"] = P
    for c, ids in SUBSET.items():
        fill, sub_name, _ = SUBSET_BASE[c]
        if c in core and fill in core and "a1f" in core:
            R = {k: v for k, v in core[c].items() if k in ids}
            for base in sorted({fill, "a1f"}):
                P = paired(R, core[base]); md.append(f"\n**Post-hoc {c} vs {base} on the {sub_name} ({P['n']} of {len(ids)} trials done; the core is previously evaluated for this variant):** {c} {pct(P['a'], P['n'])} vs {base} {pct(P['b'], P['n'])}; Δ {P['diff_pp']:+.1f} pp; discordant {P['d10']}/{P['d01']}; exact McNemar p = {P['p']:.3f}.\n"); S[f"core_subset_{c}_vs_{base}"] = P
            if len(R) == len(ids):
                full = {k: (R[k] if k in R else v) for k, v in core[fill].items()}; kf = sum(int(r["success"]) for r in full.values()); P = paired(full, core["a1f"])
                md.append(f"\n**Implied full-core {c} (subset re-run + {fill} records elsewhere, post-hoc):** {pct(kf, len(full))} vs a1f {pct(P['b'], P['n'])}; Δ {P['diff_pp']:+.1f} pp; discordant {P['d10']}/{P['d01']}; p = {P['p']:.3f}.\n"); S[f"core_implied_{c}"] = dict(k=kf, n=len(full), paired=P)
    # ---- smoke
    md.append("\n## 2. Smoke matrix (6 tools × 4 grasps × 6 development objects × {none, fixture} = 288 cells; development-exposed scenes)\n")
    sctrls = sorted(p.name for p in (E / "smoke").glob("*") if p.is_dir()); smoke = {c: {k: v for k, v in load(E / "smoke" / c).items() if k in set(smoke_ids)} for c in sctrls}
    rows = []
    for c in sctrls:
        R = smoke[c]; n = len(R); k = sum(int(r["success"]) for r in R.values()); lo, hi = wilson(k, n); inv = sum(int(bool(r.get("init_status") == "init_collision")) for r in R.values())
        rows.append([c, pct(k, n), f"[{100 * lo:.1f}, {100 * hi:.1f}]", (f"{288 - n} pending" if c != "t35b" else f"{75 - n} pending of the 75 face cells (dev validation of the post-hoc variant)"), inv])
    md.append(md_table(["controller", "success", "95 % CI", "status", "init collisions"], rows)); S["smoke"] = {c: dict(n=len(smoke[c]), k=sum(int(r["success"]) for r in smoke[c].values())) for c in sctrls}
    if "a1f" in smoke:
        for c in sctrls:
            if c == "a1f":
                continue
            P = paired(smoke[c], smoke["a1f"]); S[f"smoke_paired_{c}"] = P
            md.append(f"\n**Paired {c} vs a1f (smoke, {P['n']} common cells):** {c} {pct(P['a'], P['n'])} vs a1f {pct(P['b'], P['n'])}; Δ {P['diff_pp']:+.1f} pp; discordant {P['d10']}/{P['d01']}; p = {P['p']:.3f}.\n")
            keys = [k for k in smoke[c] if k in smoke["a1f"]]; rows = []
            for name, f in (("stratum", lambda r: f"{r['family']}/{r.get('stratum')}"), ("fixture", lambda r: r.get("constraint")), ("tool", lambda r: r["tool"][4:]), ("grasp family", lambda r: r.get("grasp_family")), ("object", lambda r: r["asset"][:18])):
                g = defaultdict(lambda: [0, 0, 0])
                for k in keys:
                    kk = f(smoke[c][k]); g[kk][0] += int(smoke[c][k]["success"]); g[kk][1] += int(smoke["a1f"][k]["success"]); g[kk][2] += 1
                for kk, v in sorted(g.items(), key=lambda kv: str(kv[0])):
                    rows.append([name, kk, pct(v[0], v[2]), pct(v[1], v[2]), f"{100 * (v[0] - v[1]) / v[2]:+.1f}"])
            md.append(md_table(["by", "level", c, "a1f", "Δ pp"], rows))
            # skill mechanism metrics
            R = smoke[c]; sk = [r["planner"].get("skill") for r in R.values() if r.get("planner") and r["planner"].get("skill")]; face = [r for r in R.values() if r.get("stratum") == "face"]
            att = [s for s in sk if s.get("attempts", 0) > 0]; comp = sum(1 for s in att if any(e.get("ev") == "release" for e in s.get("events", []))); fc = sum(1 for s in att if (s.get("outcome") or {}).get("face_changed")); reasons = Counter((s.get("outcome") or {}).get("reason") or ("face_changed" if (s.get("outcome") or {}).get("face_changed") else "none") for s in att)
            piv = Counter(s.get("pivot_kind") for s in att); sup = sum(1 for s in att if s.get("support"))
            md.append(f"\n**{c} skill mechanism (cells where the skill was attempted: {len(att)} of {len(R)}; face cells {len(face)}):** complete support→rotate→release sequences {comp}; settled face changes {fc}; blocker available {sup}; pivot kinds {dict(piv)}; termination reasons {dict(reasons.most_common(8))}.\n")
            S[f"smoke_skill_{c}"] = dict(attempted=len(att), complete=comp, face_changed=fc, reasons=dict(reasons))
    # ---- development variants on blocker tasks and the confirmation set
    md.append("\n## 2b. Development controllers (smoke blocker cells; confirmation set = 105 face tasks on the 30 non-smoke objects, v2 scenes)\n")
    conf = {c: load(E / "confirm" / c) for c in sorted(p.name for p in (E / "confirm").glob("*") if p.is_dir())}
    for c, R in conf.items():
        n = len(R); k = sum(int(r["success"]) for r in R.values()); md.append(f"- confirm {c}: {pct(k, n)} ({105 - n} pending)")
    if "a1f" in conf:
        for c in conf:
            if c != "a1f" and conf[c]:
                P = paired(conf[c], conf["a1f"]); md.append(f"  - paired {c} vs a1f on {P['n']} common confirm tasks: {pct(P['a'], P['n'])} vs {pct(P['b'], P['n'])}, Δ {P['diff_pp']:+.1f} pp, discordant {P['d10']}/{P['d01']}, p = {P['p']:.3f}"); S[f"confirm_paired_{c}"] = P
    for c in sctrls:
        if c not in ("a1f",) and smoke.get(c) and "a1f" in smoke:
            P = paired(smoke[c], smoke["a1f"]); md.append(f"- smoke {c} vs a1f on {P['n']} common cells: {pct(P['a'], P['n'])} vs {pct(P['b'], P['n'])}, Δ {P['diff_pp']:+.1f} pp, discordant {P['d10']}/{P['d01']}, p = {P['p']:.3f}")
    gj = OUT / "gate35.json"
    if gj.exists():
        G = json.load(open(gj)); md.append(f"\n**Offline tick-0 gate table** (gate35.py, {G['n']} paired smoke cells, {G['n_face']} face cells; a gated controller's outcome equals the chosen record's outcome):\n" + md_table(["gate", "success", "cells where the skill fires", "Δ vs a1f (pp)", "p"], [[r["gate"], pct(r["success"], r["n"]), r["fired"], f"{r['d_vs_a1f']:+.1f}", f"{r['p']:.3f}"] for r in G["rows"]]))
    # ---- gate
    gate = {s: load(E / "gate" / f"t35d_s{s}") for s in (1, 2)}; base = load(E / "test_skill") if (E / "test_skill").exists() else {}
    if gate[1] or gate[2]:
        md.append("\n## 3. Teacher gate (seed repeats of four development contexts)\n"); rows = []
        for k in sorted(set(gate[1]) | set(gate[2]) | set(base)):
            cells = []
            for s, R in ((0, base), (1, gate[1]), (2, gate[2])):
                if k in R:
                    sk = R[k]["planner"].get("skill") or {}; st = [e.get("stage") for e in sk.get("events", []) if e.get("ev") == "stage"]; o = sk.get("outcome") or {}
                    cells.append(f"s{s}: {'complete' if 'RELEASE' in st else 'incomplete'}, face {'yes' if o.get('face_changed') else 'no'}, episode {'ok' if R[k]['success'] else 'fail'}")
            rows.append([k[4:60], "; ".join(cells)])
        md.append(md_table(["context (tool-grasp, object, fixture, scene)", "seed outcomes"], rows))
    # ---- play
    md.append("\n## 4. Collection (play35; charged ticks include every counterfactual branch and settle tick)\n"); rows = []; S["play"] = {}
    for arm in ("U", "G", "GB"):
        idx = sorted(glob.glob(f"results/phase_3_5/play/{arm}/s1/*/index.json")); tot = defaultdict(float); n_done = 0; nodes = set(); edges = 0; fcs = 0
        for f in idx:
            I = json.load(open(f)); n_done += int(I.get("status") == "COMPLETE"); tot["ticks"] += I["ticks"]; tot["restores"] += I.get("restores", 0); tot["seconds"] += I.get("seconds", 0.0)
            for k, v in I.get("stat_total", {}).items():
                tot[k] += v
            gf = Path(f).parent / "graph.json"
            if gf.exists():
                G = json.load(open(gf)); nodes |= set(G.get("visits", {})); edges += G.get("n_edges", 0); fcs += sum(1 for e in G.get("edges", []) if e.get("face_change"))
        if idx:
            rows.append([arm, f"{n_done}/{len(idx)} complete (of 12)", int(tot["ticks"]), int(tot["decisions"]), int(tot["restores"]), len(nodes), edges, fcs, f"{1000 * fcs / max(tot['ticks'], 1):.2f}", f"{int(tot['teacher_complete'])}/{int(tot['teacher'])}", f"{int(tot['teacher_face'])}/{int(tot['teacher'])}", f"{tot['seconds'] / 3600:.2f}"])
            S["play"][arm] = dict(sessions=len(idx), complete=n_done, ticks=int(tot["ticks"]), nodes=len(nodes), edges=edges, face_changes=fcs, teacher=int(tot["teacher"]), teacher_complete=int(tot["teacher_complete"]), teacher_face=int(tot["teacher_face"]))
    md.append(md_table(["arm", "sessions", "charged ticks", "decisions", "restores", "unique nodes", "edges", "settled face changes", "face changes / 1k ticks", "teacher complete", "teacher face changes", "wall h"], rows) if rows else "No play sessions yet.\n")
    # ---- selection suite
    sj = D / "SELECTIONS_35.json"; sd = E / "selection" / "t35"
    if sj.exists() and sd.exists():
        SEL = json.load(open(sj)); arms = SEL["arms"]; R = {}
        for f in sd.glob("*.json"):
            try:
                r = json.load(open(f)); R[f.stem] = dict(success=bool(r["success"]), init=r.get("init_status"))
            except Exception:
                pass
        tasks = list(arms["fixed"]); rec_of = lambda arm, t: R.get(f"{t}__{arms[arm][t].replace(':', '-')}")
        md.append(f"\n## 4b. Tool/grasp selection suite (1,039 tasks; frozen selections SELECTIONS_FREEZE_35.json; inner controller t35; executed in salted-hash task order, so the completed prefix is a balanced subset)\n"); rows = []; S["selection"] = {}
        for arm in ("fixed", "random", "geo", "TG", "T", "G", "catfix"):
            got = [t for t in tasks if rec_of(arm, t) is not None]; k = sum(int(rec_of(arm, t)["success"]) for t in got); ic = sum(1 for t in got if rec_of(arm, t)["init"] == "init_collision")
            lo, hi = wilson(k, len(got)) if got else (0, 0); rows.append([arm, pct(k, len(got)), f"[{100 * lo:.1f}, {100 * hi:.1f}]", f"{len(tasks) - len(got)} pending", ic, len({arms[arm][t] for t in tasks})]); S["selection"][arm] = dict(k=k, n=len(got))
        md.append(md_table(["arm", "success (completed tasks)", "95 % CI", "status", "init collisions (counted as failures)", "distinct configurations"], rows))
        for a_, b_ in (("TG", "fixed"), ("TG", "geo"), ("TG", "random"), ("geo", "fixed"), ("random", "fixed")):
            common = [t for t in tasks if rec_of(a_, t) is not None and rec_of(b_, t) is not None]
            if common:
                ka = sum(int(rec_of(a_, t)["success"]) for t in common); kb = sum(int(rec_of(b_, t)["success"]) for t in common); d10 = sum(1 for t in common if rec_of(a_, t)["success"] and not rec_of(b_, t)["success"]); d01 = sum(1 for t in common if rec_of(b_, t)["success"] and not rec_of(a_, t)["success"])
                md.append(f"- paired {a_} vs {b_} on {len(common)} common tasks: {pct(ka, len(common))} vs {pct(kb, len(common))}, Δ {100 * (ka - kb) / len(common):+.1f} pp, discordant {d10}/{d01}, exact McNemar p = {mcnemar(d10, d01):.3f}"); S[f"sel_paired_{a_}_{b_}"] = dict(n=len(common), a=ka, b=kb, d10=d10, d01=d01, p=mcnemar(d10, d01))
        # Holm over H1 (core t35 vs a1f) and H2 (TG vs fixed)
        ps = {k: S[k]["p"] for k in ("core_paired_t35", "sel_paired_TG_fixed") if k in S}
        if len(ps) == 2:
            order = sorted(ps, key=lambda k: ps[k]); adj = {order[0]: min(1.0, 2 * ps[order[0]]), order[1]: min(1.0, max(ps[order[1]], 2 * ps[order[0]]))}; S["holm"] = adj
            md.append(f"\n**Holm correction over H1 (core, t35 vs a1f) and H2 (selection, TG vs fixed):** adjusted p = {adj.get('core_paired_t35', float('nan')):.3f} (H1), {adj.get('sel_paired_TG_fixed', float('nan')):.3f} (H2).\n")
    # ---- world models (matched held-out evaluation)
    wj = OUT / "wmeval35.json"
    if wj.exists():
        W = json.load(open(wj)); md.append(f"\n## 5. World models on the same held-out set ({W.get('held_out_ticks')} ticks, {W.get('held_out_contact_ticks')} contact ticks; hash-defined 20 % validation episodes of the U+G+GB play, never in any W35 training; free-running rollouts, rotation deg / COM position cm; smaller is better)\n")
        rows = [["no-motion baseline"] + [f"{W['no_motion']['contact'][h]['rot_deg']:.2f} / {W['no_motion']['contact'][h]['pos_cm']:.2f}" for h in ("h1", "h5", "h10")] + [f"{W['no_motion']['all']['h10']['rot_deg']:.2f} / {W['no_motion']['all']['h10']['pos_cm']:.2f}"]]
        for k, v in W["models"].items():
            if isinstance(v, dict) and "contact" in v and "h10" in v["contact"]:
                rows.append([k] + [f"{v['contact'][h]['rot_deg']:.2f} / {v['contact'][h]['pos_cm']:.2f}" for h in ("h1", "h5", "h10")] + [f"{v['all']['h10']['rot_deg']:.2f} / {v['all']['h10']['pos_cm']:.2f}"])
        md.append(md_table(["model (training data)", "contact h1", "contact h5", "contact h10", "all windows h10"], rows)); S["wmeval"] = {k: (v["contact"]["h10"] if isinstance(v, dict) and "contact" in v and "h10" in v["contact"] else None) for k, v in W["models"].items()}
    oj = Path("results/phase_3_5/models/o35.json")
    if oj.exists():
        O = json.load(open(oj)); md.append(f"\n## 6. Skill outcome model O35 ({O['n']} tip35 attempts; leave-one-object-out)\n" + md_table(["head", "rate", "LOO AUC", "Brier (model / base)"], [[h, f"{O['heads'][h]['rate']:.3f}", f"{O['loo'][h]['auc']:.3f}", f"{O['loo'][h]['brier']:.3f} / {O['loo'][h]['base_brier']:.3f}"] for h in ("face", "complete", "loss")]))
    (D / "RESULTS_35.md").write_text("\n".join(md)); json.dump(S, open(OUT / "summary_35.json", "w"), indent=1); print("RESULTS_35.md written", S.get("core"), S.get("smoke"))


if __name__ == "__main__":
    main()
