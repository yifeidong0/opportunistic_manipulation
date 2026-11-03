"""Build the Phase 2.9 page from verified records only: TABLES.json, FAILURES.json, WM error tables, development summaries, clip manifests.  python scripts/v2/page29.py <status line>"""
import json, sys, glob, html
from pathlib import Path
D = Path("docs/cross_effector_wm_2_9"); T = json.load(open(D / "TABLES.json")); FA = json.load(open(D / "FAILURES.json")); E1 = json.load(open("results/oplay29/wm_err/free.json"))["table"]; E3 = json.load(open("results/oplay29/wm_err/free_w3.json"))["table"]; EF = json.load(open("results/oplay29/wm_err/free_wf.json"))["table"]; SS = json.load(open("results/oplay29/clips/same/same_scene.json"))
status = sys.argv[1] if len(sys.argv) > 1 else ""
pct = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.1f} %)"
def row(cells, num=()):
    return "<tr>" + "".join(f'<td class="n">{c}</td>' if i in num else f"<td>{c}</td>" for i, c in enumerate(cells)) + "</tr>"
A = T["A"]; At, Ar = A["test"], A["train"]
def goal(r, g):
    return f"{r[g][0]}/{r[g][1]}"
a_rows = []
for lab, r in (("Phase 2.9 controller, frozen", At["ours29"]), ("Phase 2.8 controller", At["ours28"]), ("Simulator dynamics + MPC (privileged, Phase 2.8 run)", At["sim28"])):
    a_rows.append(row([lab, pct(r["k"], r["n"]), f'{r["cluster95"][0]}-{r["cluster95"][1]}', goal(r, "yaw90"), goal(r, "yaw180"), goal(r, "reorient")], (1, 2, 3, 4, 5)))
if "rm29" in At:
    r = At["rm29"]; a_rows.insert(1, row(["Ablation: Phase 2.9 without retry (median reflex only)" + ("" if r.get("cells", 0) >= 120 else f", partial {r.get('cells')}/120 cells"), pct(r["k"], r["n"]), f'{r["cluster95"][0]}-{r["cluster95"][1]}', goal(r, "yaw90"), goal(r, "yaw180"), goal(r, "reorient")], (1, 2, 3, 4, 5)))
tr_rows = [row([lab, pct(r["k"], r["n"]), f'{r["cluster95"][0]}-{r["cluster95"][1]}', goal(r, "yaw90"), goal(r, "yaw180"), goal(r, "reorient")], (1, 2, 3, 4, 5)) for lab, r in (("Phase 2.9 controller, frozen", Ar["ours29"]), ("Phase 2.8 controller", Ar["ours28"]))]
pa, pr = At["ours29_vs_28"], Ar["ours29_vs_28"]
B = T["B"]["test"]; Ct = T["C"]["test"]
b_rows = []
for n, lab in (("0", "0 fixtures"), ("1", "1 fixture"), ("2", "2 fixtures"), ("3", "3 fixtures"), ("all", "all, equal numbers")):
    p = B[f"pair_n{n}"]; b_rows.append(row([lab, f'{p["a"]}/{p["n"]}', f'{p["b"]}/{p["n"]}', f'+{p["only_a"]} / -{p["only_b"]}', f'{p["diff_points"]:+.1f} ({p["cluster95"][0]} to {p["cluster95"][1]})'], (1, 2, 3, 4)))
c_rows = []
for n, lab in (("1", "1 fixture"), ("2", "2 fixtures"), ("3", "3 fixtures"), ("all", "all")):
    p = Ct[f"pair_n{n}"]; c_rows.append(row([lab, f'{p["a"]}/{p["n"]}', f'{p["b"]}/{p["n"]}', f'+{p["only_a"]} / -{p["only_b"]}'], (1, 2, 3)))
bt = T["B"].get("train", {}); btxt = ""
if "pair_nall" in bt:
    p = bt["pair_nall"]; btxt = f'<p class="note">Training objects in the same kind of scenes, start 0, first tool: Phase 2.9 {p["a"]}/{p["n"]}, Phase 2.8 {p["b"]}/{p["n"]}, paired difference {p["diff_points"]:+.1f} points ({p["cluster95"][0]} to {p["cluster95"][1]}).</p>'
def wm(E, m, c, t):
    v = E[m][c].get(t)
    return f'{v["rot_mean"]} / {v["pos_cm_mean"]}' if v else "-"
wm_rows = [row([lab, wm(E, m, "stayed", "10"), wm(E, m, "stayed", "30"), wm(E, m, "fell back", "30"), wm(E, m, "tipped", "10"), wm(E, m, "tipped", "30")], (1, 2, 3, 4, 5)) for lab, E, m in (("No motion (baseline)", E1, "no motion"), ("Phase 2.8 model (a)", E1, "a"), ("+ round f1 (w1)", E1, "w1"), ("+ rounds f1, c1 (w2)", E1, "w2"), ("+ f1, c1, tips weighted 10x, 30-tick training rollouts (w3)", E3, "w3"), ("w3 fine-tuned on all 3.9 M ticks, tips weighted 4x (wf)", EF, "wf"))]
F = FA; fr = []
for cl in ("success", "reorient never tipped", "tipped, wrong pose or not held", "yaw goal knocked over", "no progress", "close but not held", "lost", "safety stop", "no robot contact", "invalid start"):
    fr.append(row([cl] + [str(F[k]["all"].get(cl, 0)) for k in ("A test ours29", "A test ours28", "A train ours29", "A train ours28", "B test ours29", "B test ours28")], (1, 2, 3, 4, 5, 6)))
dev = [("Phase 2.8 models + median reflex (rm)", "121/161", "117/161", "10 / 6"), ("rm + retry (m1), frozen", "123/161", "117/161", "13 / 7"), ("m1 + arc servo, follow-through (m2)", "35/54", "41/54", "3 / 9, stopped"), ("m1 + fixture proposals (m3)", "106/146", "m1 110/146", "11 / 15"), ("m1 + wait for rest (m4)", "89/123", "m1 93/123", "4 / 8"), ("Goal head + world model w1 (s1)", "110/157", "113/157", "14 / 17"), ("Goal head + Phase 2.8 world model (s2)", "111/157", "114/157", "8 / 11"), ("m1 with world model w3 (m1w3)", "107/157", "m1 118/157", "7 / 18"), ("m1 with world model wf (m1wf)", "111/158", "m1 119/158", "9 / 17")]
dev_rows = [row(list(x), (1, 2, 3)) for x in dev]
ss = "".join(f"<li>{html.escape(c['caption'])}: {html.escape(c['asset'].replace('_', ' '))}, held {html.escape(c['tool'].split(':')[1].replace('_', ' '))}.</li>" for c in SS["clips"])
page = open("artifacts/cross-effector-wm-2-9/template.html").read()
for k, v in dict(STATUS=status, A_ROWS="".join(a_rows), TR_ROWS="".join(tr_rows), PA=f'{pa["a"]}/{pa["n"]} against {pa["b"]}/{pa["n"]}: {pa["diff_points"]:+.1f} points (cluster interval {pa["cluster95"][0]} to {pa["cluster95"][1]}); Phase 2.9 alone succeeded {pa["only_a"]} times, Phase 2.8 alone {pa["only_b"]} times', PR=f'{pr["a"]}/{pr["n"]} against {pr["b"]}/{pr["n"]}: {pr["diff_points"]:+.1f} points ({pr["cluster95"][0]} to {pr["cluster95"][1]})', B_ROWS="".join(b_rows), C_ROWS="".join(c_rows), BTRAIN=btxt, WM_ROWS="".join(wm_rows), F_ROWS="".join(fr), DEV_ROWS="".join(dev_rows), SS=ss, NOTREP=str(len(SS["not_reproduced"]))).items():
    page = page.replace("{{" + k + "}}", v)
assert "{{" not in page; open("artifacts/cross-effector-wm-2-9/index.html", "w").write(page); print("ok", len(page))
