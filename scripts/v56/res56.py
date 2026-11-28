"""Phase 5.6 RESULTS_56.md from verified analysis files only (screen, offline model table, Dev55, collection, confirmation).
  python3 scripts/v56/res56.py   (runs screentab56.py first)"""
import json, os, subprocess, time
from pathlib import Path

A = Path("results/phase_5_6/analysis"); D = Path("docs/cross_effector_wm_5_6")
subprocess.run(["python3", "scripts/v56/screentab56.py"], capture_output=True)
if any(Path("results/phase_5_6/eval/dev").glob("*/*")):
    subprocess.run(["python3", "scripts/v56/screentab56.py", "--dev"], capture_output=True)


def body(p):
    p = Path(p)
    return "\n".join(l for l in p.read_text().splitlines() if not l.startswith("# ")).strip() + "\n" if p.exists() else "Pending.\n"


def offline():
    rows = [("C_all (batch 25 %, seed 0; Phase 5.5b)", "results/phase_5_5b/models/ctl/C_all")] + [(Path(p).parent.name, str(Path(p).parent)) for p in sorted(Path("results/phase_5_6/models").glob("*/metrics.json"))]
    L = ["Natural held-out set (Dev55 / ValPred55 groups, 4.4 % face changes); AP / AUROC = face-change detection; errors = median settled rotation error; top-1 / regret = same-root ranking.", "",
         "| Model | Candidates | AP | AUROC | Flip recall | Landing face right | Refinement (med / p90) | Other (med / p90) | Top-1 | Mean regret | Edge-state AP |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, p in rows:
        m = json.loads((Path(p) / "metrics.json").read_text()); a = m["natural"]; d = a["detect"]
        L.append(f"| {n} | {m['n']} | {d['ap']:.3f} | {d['auroc']:.3f} | {d['recall']:.2f} | {d['face_right']:.2f} | {a['refine']['rot_med']:.2f}° / {a['refine']['rot_p90']:.1f}° | {a['other']['rot_med']:.2f}° / {a['other']['rot_p90']:.1f}° | {a['top1_recall']:.3f} | {a['regret_mean']:.2f} | {m['edge_val']['detect']['ap']:.3f} |")
    return "\n".join(L) + "\n"


def fresh():
    import glob as _g
    TT = ("reorient", "reposition", "repose"); L = ["Each arm run once per suite; suites frozen before use (splits56.json, splits56b.json). Seeds 1 / 2 = the C_all recipe retrained with other seeds; R_stop and O_Lall_stop were added after the main comparison (DECISIONS G17, G18).", "",
         "| Suite | Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost |", "|---|---|---|---|---|---|---|---|"]
    for suite, base in (("Conf56", "results/phase_5_6/eval/conf"), ("Conf56b", "results/phase_5_6/eval/conf56b")):
        for tag in ("C_all", "L_all_stop", "L_all_stop_s1", "L_all_stop_s2", "R_stop", "O_Lall_stop"):
            rows = []
            for t in TT:
                for f in _g.glob(f"{base}/{t}/{tag}/root_*.json"):
                    if Path(f).stem.split("_")[-1].isdigit():
                        r = json.loads(Path(f).read_text()); rows.append((t, r["success"], r["lost"], r["goal"]["face"] != r["start"]["face"]))
            if not rows:
                continue
            bt = lambda t: f"{sum(1 for x in rows if x[0] == t and x[1])}/{sum(1 for x in rows if x[0] == t)}"
            fc = f"{sum(1 for x in rows if x[3] and x[1])}/{sum(1 for x in rows if x[3])}"
            L.append(f"| {suite} | {tag}{'' if len(rows) == 72 else ' (partial)'} | {sum(x[1] for x in rows)}/{len(rows)} | {bt('reorient')} | {bt('reposition')} | {bt('repose')} | {fc} | {sum(x[2] for x in rows)} |")
    for nm in ("conf56.md", "conf56b.md"):
        if (A / nm).exists():
            L += ["", body(A / nm)]
    if (A / "fresh_pooled.json").exists():
        q = json.loads((A / "fresh_pooled.json").read_text()); L += ["", f"Pooled fresh (Ours 5.6 seed 0 vs C_all, 144 trials, {q['roots']} roots): {q['arm']} vs {q['ref']}, discordant {q['arm_only']} / {q['ref_only']}, exact sign test p = {q['p_sign']:.1e}, root-bootstrap 95 % [{q['boot95_pp'][0]:+.1f}, {q['boot95_pp'][1]:+.1f}] pp."]
    return "\n".join(L) + "\n"


doc = f"""# Phase 5.6 results (generated)

Updated: {time.strftime('%Y-%m-%d %H:%M %Z')} by scripts/v56/res56.py from results/phase_5_6/analysis. Rows marked by n < 24 (screen) or n < 72 (Dev55) are partial. Screen56 and Dev55 are development data (tuned on); only Conf56 is fresh.

## 1. Screen56 closed loop (24 frozen Dev55 episodes; C_all frozen in every learned arm)

{body(A / 'screen56.md')}
## 2. Model ablations offline (D1 second seed, D2 batch face-change share)

{offline()}
## 3. Dev55 closed loop (72 trials; promoted variants)

{body(A / 'dev56.md')}
## 4. Targeted data

{body(A / 'collect56.md')}
## 5. Fresh confirmation suites (Conf56, roots 600–623; Conf56b, roots 624–647)

{fresh()}
## 6. Failure attribution of L_all on Dev55

{body(A / 'attrib_L_all.md')}
"""
p = D / "RESULTS_56.md"; t = Path(str(p) + ".tmp"); t.write_text(doc); os.replace(t, p); print(p, len(doc))
