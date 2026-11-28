"""Phase 5.7 results document generated from trial records only -> docs/cross_effector_wm_5_7/RESULTS_57.md (atomic).
  python3 scripts/v57/res57.py
Sections: 1 Dev55 minimal recipe (data / source / model / planner arms; analysis/dev57.md from devtab57.py), 2 Conf57 fresh confirmation (paired vs
Ours56_D24, conftab57.py), 3 Phase 5.5 / 5.5b / 5.6 / privileged on Conf56 + Conf56b, 4 other tool-object combinations (privileged, geo57.md;
learned closed loop from eval/geox), 5 cross-category models (offline, models/geo/*/metrics.json). Partial arms are labelled partial."""
import glob, json, os, subprocess, sys, time
from pathlib import Path

TASKS = ("reorient", "reposition", "repose"); A = Path("results/phase_5_7/analysis"); OUT = Path("docs/cross_effector_wm_5_7/RESULTS_57.md")
PY = sys.executable


def trials(base, tag):
    out = {}
    for t in TASKS:
        for f in glob.glob(f"{base}/{t}/{tag}/root_*.json"):
            s = Path(f).stem.split("_")[-1]
            if s.isdigit():
                r = json.loads(Path(f).read_text()); out[(t, int(s))] = (bool(r["success"]), bool(r["lost"]))
    return out


def cell(X, full):
    if not X:
        return "–"
    k = sum(v[0] for v in X.values()); n = len(X); return f"{k}/{n}" + ("" if n >= full else " (partial)")


def by_task(X, t):
    S = {k: v for k, v in X.items() if k[0] == t}; return f"{sum(v[0] for v in S.values())}/{len(S)}" if S else "–"


GEO5 = ("a_B2_flat", "b_B2_knife", "c_FB_phillips", "d_OD_marker", "e_CP_wrench")
GEO_ARMS = (("Privileged planner (simulated outcomes; upper reference)", "geo", "O_geo"), ("C_all, block-trained, no new data (Z_Call)", "geox", "Z_Call"),
            ("One MLP ensemble per combination (P_<combination>)", "geox", "P_{c}"), ("Joint MLP ensemble (J5)", "geox", "J5"),
            ("Joint MLP ensemble + geometry vector (J5g)", "geox", "J5g"), ("Joint diffusion transformer (DIT_J5)", "geox", "DIT_J5"))


def geo_trials(sub, tag, combos):
    out = {}
    for c in combos:
        for t in TASKS:
            for f in glob.glob(f"results/phase_5_7/eval/{sub}/{c}/{t}/{tag.format(c=c)}/root_*.json"):
                s = Path(f).stem.split("_")[-1]
                if s.isdigit():
                    r = json.loads(Path(f).read_text())
                    if r.get("status", "DONE") == "DONE":
                        out[(c, t, int(s))] = dict(s=bool(r["success"]), l=bool(r["lost"]), fc=bool((r.get("goal") or {}).get("needs_face")))
    return out


def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    from math import comb
    k = min(a, b); return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def geo_matched():
    """4c: every arm on the same 120 trials of combinations a-e (8 roots x 3 tasks each), plus the unseen-by-the-new-data combination f."""
    L = ["### 4c. Cross-category outcome models on the same trials (combinations a–e, 5 × 24 = 120 trials; Ours 5.6 controller for every learned model)", "",
         "| Model | Success (a–e) | Face-change goals | Lost | a | b | c | d | e | f (24) |", "|---|---|---|---|---|---|---|---|---|---|"]
    R = {}
    for name, sub, tag in GEO_ARMS:
        X = geo_trials(sub, tag, GEO5); R[tag] = X; Fx = geo_trials(sub, tag, ("f_B2_phillips",)) if "{c}" not in tag else {}
        if not X:
            continue
        fc = [v for v in X.values() if v["fc"]]; per = [f"{sum(v['s'] for k, v in X.items() if k[0] == c)}/{sum(1 for k in X if k[0] == c)}" for c in GEO5]
        L.append(f"| {name} | {cell({k: (v['s'], v['l']) for k, v in X.items()}, 120)} | {sum(v['s'] for v in fc)}/{len(fc)} | {sum(v['l'] for v in X.values())} | " + " | ".join(per) + f" | {cell({k: (v['s'], v['l']) for k, v in Fx.items()}, 24)} |")
    L += ["", "Paired on matched trials (exact two-sided sign test on discordant trials):", ""]
    for a_, b_ in (("J5", "P_{c}"), ("J5g", "J5"), ("DIT_J5", "J5"), ("DIT_J5", "P_{c}"), ("P_{c}", "Z_Call"), ("J5", "Z_Call")):
        A_, B_ = R.get(a_, {}), R.get(b_, {}); keys = sorted(set(A_) & set(B_))
        if len(keys) < 120:
            continue
        x = sum(A_[k]["s"] and not B_[k]["s"] for k in keys); y = sum(B_[k]["s"] and not A_[k]["s"] for k in keys)
        L.append(f"- {a_.replace('_{c}', '_<combination>')} vs {b_.replace('_{c}', '_<combination>')}: {sum(A_[k]['s'] for k in keys)} vs {sum(B_[k]['s'] for k in keys)} of {len(keys)}; discordant {x} / {y}, p = {sign_p(x, y):.3f}.")
    return L + [""]


def main():
    L = [f"# Phase 5.7 results (generated)", "", f"Generated {time.strftime('%Y-%m-%d %H:%M %Z')} by scripts/v57/res57.py from trial records. Success = final rotation error ≤ 15° (reposition ≤ 45°) and COM error ≤ 3 cm when scored, after a 30-tick hold, object not lost. Partial = not all trials finished.", ""]
    # 1 Dev55
    subprocess.run([PY, "scripts/v57/devtab57.py"], capture_output=True)
    L += ["## 1. Dev55 minimal recipe (development set, 72 trials)", ""]
    p = A / "dev57.md"
    L += [p.read_text().strip() if p.exists() else "(dev57.md missing)", ""]
    # 2 Conf57
    L += ["## 2. Conf57 fresh confirmation (roots 648–671, frozen 07:14 before use; each arm once)", ""]
    arms = [l.split("|")[0] for l in Path("results/phase_5_7/manifests/conf57_arms.txt").read_text().splitlines() if l and not l.startswith("#")]
    L += ["| Arm | Success | Reorient | Reposition | Repose | Lost |", "|---|---|---|---|---|---|"]
    for a in arms:
        X = trials("results/phase_5_7/eval/conf57", a); L.append(f"| {a} | {cell(X, 72)} | {by_task(X, 'reorient')} | {by_task(X, 'reposition')} | {by_task(X, 'repose')} | {sum(v[1] for v in X.values()) if X else '–'} |")
    L.append("")
    ref = trials("results/phase_5_7/eval/conf57", "Ours56_D24")
    for a in arms[1:]:
        X = trials("results/phase_5_7/eval/conf57", a)
        if len(X) == 72 and len(ref) == 72:
            r = subprocess.run([PY, "scripts/v57/conftab57.py", "conf57", a, "Ours56_D24"], capture_output=True, text=True); L += [r.stdout.strip().splitlines()[0] if r.stdout else f"{a}: table failed", ""]
    # 3 comparison
    L += ["## 3. Phase 5.5 / 5.5b / 5.6 / privileged on the fresh suites Conf56 + Conf56b (144 trials)", "", "| Method | Conf56 | Conf56b | Pooled | Lost (pooled) |", "|---|---|---|---|---|"]
    for name, tag in (("Phase 5.5 learned world-model ensemble + MPC (B55_comb)", "B55_comb"), ("Phase 5.5b C_all + Phase 5.5 controller", "C_all"), ("Ours 5.6 (C_all + controller fixes, 48 decisions)", "L_all_stop"), ("Privileged planner, Ours 5.6 settings (O_Lall_stop)", "O_Lall_stop")):
        A1 = trials("results/phase_5_6/eval/conf", tag); B1 = trials("results/phase_5_6/eval/conf56b", tag); P = {**{("a",) + k: v for k, v in A1.items()}, **{("b",) + k: v for k, v in B1.items()}}
        L.append(f"| {name} | {cell(A1, 72)} | {cell(B1, 72)} | {cell(P, 144)} | {sum(v[1] for v in P.values()) if P else '–'} |")
    L += ["", "Figure: results/phase_5_7/figures/compare57.png.", ""]
    # 4 geometry
    L += ["## 4. Other tool–object combinations (rail fixture fixed; roots 200–207 × 3 tasks per combination)", ""]
    g = A / "geo57.md"
    if g.exists():
        L += ["### 4a. Privileged planner (simulated outcomes, Ours 5.6 settings)", "", "\n".join(l for l in g.read_text().splitlines() if "**" in l or l.startswith("| Combination") or l.startswith("|---")), ""]
    tags = sorted({Path(d).name for d in glob.glob("results/phase_5_7/eval/geox/*/*/*")} - {"_smoke"})
    if tags:
        combos = sorted({Path(d).parts[-3] for d in glob.glob("results/phase_5_7/eval/geox/*/*/*")})
        L += ["### 4b. Learned closed loop (Ours 5.6 controller, 24 decisions + stop)", "", "| Model | " + " | ".join(combos) + " | All |", "|---|" + "---|" * (len(combos) + 1)]
        for tg in tags:
            row, P = [], {}
            for c in combos:
                X = trials(f"results/phase_5_7/eval/geox/{c}", tg); row.append(cell(X, 24)); P.update({(c,) + k: v for k, v in X.items()})
            L.append(f"| {tg} | " + " | ".join(row) + f" | {cell(P, 24 * len(combos))} |")
        L += ["", "P_<combination> is trained and evaluated on its own combination only. f_B2_phillips (wood block + Phillips screwdriver) is the configuration on which C_all (Z_Call) was trained and is absent from the cross-category data.", ""]
        L += geo_matched()
    # 5 cross-category offline
    ms = sorted(m for m in glob.glob("results/phase_5_7/models/geo/*/metrics.json") if not Path(m).parent.name.startswith("_"))
    if ms:
        L += ["## 5. Cross-category outcome models: offline held-out accuracy (roots ≡ 7 mod 8)", "", "| Model | Training combos | Candidates | Combo | Face-change AP | Refine rot. median (°) | Other rot. median (°) | Face-change rot. median (°) |", "|---|---|---|---|---|---|---|---|"]
        for m in ms:
            r = json.loads(Path(m).read_text())
            for c, v in r["val"].items():
                d = v.get("detect", {}); f = lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else "–"
                L.append(f"| {r['tag']}{' (geom)' if r.get('geom') else ''} | {len(r['combos'])} | {r['n']} | {c}{'' if v.get('in_training') else ' (unseen)'} | {f(d.get('ap'))} | {f(v['refine']['rot_med'])} | {f(v['other']['rot_med'])} | {f(v['face']['rot_med'])} |")
        L.append("")
    md = "\n".join(L) + "\n"; t_ = OUT.with_suffix(".tmp"); t_.write_text(md); os.replace(t_, OUT); print("RES57_DONE", len(md))


if __name__ == "__main__":
    main()
