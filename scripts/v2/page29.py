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
MZ = json.load(open("results/oplay29/clips/mosaic/manifest.json")) if Path("results/oplay29/clips/mosaic/manifest.json").exists() else None
if MZ:
    nm = "; ".join(f"{p['name']} ({p['successes']} + {p['failures']})" for p in MZ["panels"]); nr = sum(1 for p in MZ["panels"] for u in p["not_used"] if u["why"].startswith("not reproduced")); mosaic_note = f"Frozen Phase 2.9 controller. Six training panels (top two rows) and three test panels (bottom row), each up to 20 real episodes, 15 successes then 5 failures, 6 s per episode, 0.4 s of white between episodes. Large view: simulation; upper right: goal pose; lower right: current pose. Panels, row by row: {nm}. Curated qualitative evidence, not an estimate of success rate. Episodes were chosen from counted locked trials by a fixed diversity rule and re-run with rendering; an episode appears only if its re-run reproduced the counted outcome and action count ({nr} re-runs did not and were skipped); the status shown is the re-run's measured outcome. Individual panels, 960x540: " + " · ".join(f'<a href=\"assets/panels/panel_{p["panel"]}.mp4\">{html.escape(p["name"])}</a>' for p in MZ["panels"]) + "."
else:
    mosaic_note = "Mosaic not rendered yet."
VZ = json.load(open("results/oplay29/clips/mpcviz/shown.json")) if Path("results/oplay29/clips/mpcviz/shown.json").exists() else []
mpcviz = "".join(f'<video controls preload="metadata" playsinline src="assets/{v["file"]}"></video><p class="note">{html.escape(v["caption"])}</p>' for v in VZ)
W5 = [json.load(open(f"results/oplay29/clips/{n}/manifest.json")) for n in ("wm5_dev", "wm5_train")]
wm5_note = f"World model trained on all Phase 2.9 data (<code>wf</code>), 52 logged rollouts, about 5.7 minutes: first {len(W5[0])} on the 3 development objects it never trained on, then {len(W5[1])} on training objects and their stretched copies with 0-3 fixtures (seen in training). Left: logged simulation with the prediction's outline in orange; right: the object at the predicted pose with the simulator's outline in blue; bottom: rotation error over the rollout. Clips chosen by a fixed rule with equal numbers per outcome (stayed, fell back, tipped, tipped with a fixture), so this is not an error estimate; the table above is. The earlier model <code>w1</code> on 16 development clips: <a href=\"assets/wm_vs_sim.mp4\">video</a>."
page = open("artifacts/cross-effector-wm-2-9/template.html").read()
for k, v in dict(STATUS=status, A_ROWS="".join(a_rows), TR_ROWS="".join(tr_rows), PA=f'{pa["a"]}/{pa["n"]} against {pa["b"]}/{pa["n"]}: {pa["diff_points"]:+.1f} points (cluster interval {pa["cluster95"][0]} to {pa["cluster95"][1]}); Phase 2.9 alone succeeded {pa["only_a"]} times, Phase 2.8 alone {pa["only_b"]} times', PR=f'{pr["a"]}/{pr["n"]} against {pr["b"]}/{pr["n"]}: {pr["diff_points"]:+.1f} points ({pr["cluster95"][0]} to {pr["cluster95"][1]})', B_ROWS="".join(b_rows), C_ROWS="".join(c_rows), BTRAIN=btxt, WM_ROWS="".join(wm_rows), F_ROWS="".join(fr), DEV_ROWS="".join(dev_rows), SS=ss, NOTREP=str(len(SS["not_reproduced"])), MOSAIC_NOTE=mosaic_note, FORCE_PANELS=(" · ".join(f'<a href="assets/panels/panel_force_{p["panel"]}.mp4">{html.escape(p["name"])}</a>' for p in MZ["panels"]) if MZ else ""), MPCVIZ=mpcviz, WM5_NOTE=wm5_note).items():
    page = page.replace("{{" + k + "}}", v)
if not MZ:                                                                 # no mosaic yet: leave its section out rather than show a broken video
    a_, b_ = page.find("<h2>Overall qualitative results</h2>"), page.find("<h2>The controllers compared</h2>"); page = page[:a_] + page[b_:]
assert "{{" not in page; open("artifacts/cross-effector-wm-2-9/index.html", "w").write(page); print("ok", len(page))
