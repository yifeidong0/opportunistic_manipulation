"""Phase 2.12 page (H1 failure diagnosis) from result files -> artifacts/phase-2-12-h1-diagnosis/index.html. Numbers only from
results/phase_2_12/{e1_summary,e2_summary,verdict}.json; videos only if their files exist in assets/; pending parts are labelled pending.
  python scripts/v212/page212.py "<status>" """
import html, json, sys, time
from pathlib import Path

OUT = Path("artifacts/phase-2-12-h1-diagnosis"); R = Path("results/phase_2_12"); esc = html.escape
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
CSS = """:root{--ink:#1d2329;--mut:#5b6670;--line:#dde2e6;--bg:#fbfbfa}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1080px;margin:0 auto;padding:26px 22px 80px}h1{font-size:28px;line-height:1.2;margin:8px 0 6px}h2{font-size:21px;margin:40px 0 10px;padding-top:6px;border-top:1px solid var(--line)}h3{font-size:17px;margin:22px 0 6px}
.sub{color:var(--mut)}.status{display:inline-block;padding:3px 10px;border-radius:12px;background:#fff3d6;color:#6b4b00;font-size:13px;font-weight:600}.box{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0}
table{border-collapse:collapse;width:100%;font-size:14px;background:#fff}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f5f6}.tw{overflow-x:auto;margin:10px 0}
.cap{color:var(--mut);font-size:14px;margin:4px 0 18px}.pend{color:#9a6a00;font-weight:600}video{width:100%;border-radius:8px;background:#000}code{font-size:13px;background:#f1f3f4;padding:1px 4px;border-radius:4px}"""


def table(head, rows):
    return "<div class='tw'><table><tr>" + "".join(f"<th>{esc(str(h))}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"


def ci(x, pct=True):
    if not x:
        return "–"
    f = (lambda v: f"{100 * v:.0f} %") if pct else (lambda v: f"{v:.2f}"); return f"{f(x[0])} [{f(x[1])}, {f(x[2])}] (n={x[3]})"


def main():
    status = sys.argv[1] if len(sys.argv) > 1 else "Running"; E1 = J(R / "e1_summary.json"); E2 = J(R / "e2_summary.json"); V = J(R / "verdict.json") or {}; A = OUT / "assets"
    h = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Why did transfer-guided play not beat uniform play? (Phase 2.12)</title><style>{CSS}</style></head><body><main>",
         f"<span class='status'>{esc(status)}</span><h1>Why did transfer-guided play not beat uniform play for a new held tool?</h1>",
         f"<p class='sub'>A diagnostic study (Phase 2.12, simulation, ManiSkill 3, xArm7 holding an everyday object as a tool). It follows each candidate contact from what the source-tool knowledge proposes, through what the new tool can actually execute, to what physically happens, and compares the four play strategies on identical scenes. Page built {time.strftime('%Y-%m-%d %H:%M')} CET from result files.</p>"]
    vids = V.get("videos") or []
    vh = "".join(f"<figure><video controls preload='none' poster='assets/{v['name']}.jpg' src='assets/{v['name']}.mp4'></video><figcaption class='cap'>{esc(v['caption'])}</figcaption></figure>" for v in vids if (A / f"{v['name']}.mp4").exists())
    h.append("<h2>Videos</h2>" + (vh or "<p class='pend'>Rendering.</p>"))
    h.append("<h2>Verdict so far</h2>" + (V.get("verdict_html") or "<div class='box'><span class='pend'>Pending.</span> Experiments E1 (contact transfer) and E2 (full play) are running; statements appear here only with their evidence.</div>"))
    h.append("<h2>Starting point: the Phase 2.10b H1 result</h2>" + table(["arm (new tools banana + sponge, 40k play ticks)", "world-model error at 30 ticks (lower is better)", "downstream MPC success"],
             [["A — uniform feasible contacts", "<b>1.238</b>", "60/96 (62.5 %)"], ["D — Phase 2.10 cross-tool effect library", "1.293", "<b>62/96 (64.6 %)</b>"], ["E — geometry-aware contact atlas (H1)", "1.299", "60/96 (62.5 %)"], ["F — E with shuffled atlas labels (control)", "1.327", "41/69 (59.4 %, incomplete panel)"]])
             + "<p class='cap'>Uniform play had the lowest world-model error, the old library the highest complete-panel success, and the shuffled control is on an incomplete panel, so no arm wins every metric. The 2.10b validation set contained no tipped rollout at 30 ticks: rare tipping was never measured. This page asks where the transfer pipeline loses its advantage.</p>")
    h.append("<h2>How the diagnosis works</h2><div class='box'><b>E1 — paired contact transfer.</b> 24 frozen states (flat wide box and an edge-pivot block; banana and sponge as the new tool; without and with one wall; 3 resting poses each). For each state one pool of 150 candidate contacts (object-frame contact point, approach, push) is scored by the atlas, the shuffled atlas, the old library and a random order <i>before</i> anything is executed. Then every candidate is executed from the identical saved state with the new tool and, separately, with a source training tool of similar shape (large marker for banana, sugar box for sponge), with the unchanged Phase 2.10b play rules. Each candidate is followed through <b>proposed → instantiated → IK-feasible → executed → contacted → realised mode → settled effect</b>. The best executed outcome in a pool is the simulator oracle (privileged, diagnostic only).<br><b>E2 — full play.</b> The four play strategies on identical scenes (arm-independent seeds), 2 tools × 2 scenes × 2 seeds, 4,000 charged simulator ticks each, every proposal, feasibility check, selection and executed branch logged.<br><b>E3 — flipping.</b> Tip onset versus settled support-face change, and whether any candidate in the pools achieves it at all.</div>")
    if E1 and E1.get("n_states_B"):
        F = E1["funnel"]; fr = lambda r, k: F.get(r, {}).get(k, 0)
        rows = [[f"{role} ({'new tool' if role == 'B' else 'source tool'})", fr(role, "proposed"), fr(role, "instantiated"), fr(role, "feasible"), fr(role, "contacted"), fr(role, "mode_tip"), fr(role, "face_change"), fr(role, "mode_fixture"), fr(role, "mode_slide")] for role in ("B", "S") if F.get(role)]
        h.append(f"<h2>E1: does source knowledge rank contacts that work for the new tool?</h2><p>{E1['n_states_B']} of 24 states complete for the new tool, {E1['n_states_pair']} with the source tool too.</p>" + table(["tool", "proposed", "instantiated", "IK-feasible = executed", "contacted", "tip (settled face change)", "settled tilt ≥ 25°", "fixture contact", "slide"], rows))
        rk = E1["ranking"]; rows = []
        for m in ("tip", "fixture", "pivot", "slide"):
            for r in ("atlas", "shuffled", "library", "random"):
                x = rk[m][r]; rows.append([m, r, ci(x["p2"]), ci(x["e2e2"]), ci(x["auc"], False), ci(x["ap"], False)])
        h.append("<h3>Ranking among the executed new-tool candidates of each state</h3>" + table(["target mode", "ranker", "precision of top-2 (same feasible set)", "top-2 of all 150 proposals realised (end to end)", "AUC", "average precision"], rows)
                 + f"<p class='cap'>Mean over states with a cluster bootstrap 95 % interval; n = states where the statistic is defined. Oracle coverage (a state has at least one executed new-tool candidate realising the mode): tip {ci(E1['oracle_coverage'].get('tip'))}, fixture {ci(E1['oracle_coverage'].get('fixture'))}, pivot {ci(E1['oracle_coverage'].get('pivot'))}. Source → new tool agreement of the realised mode on candidates executed with both: {E1['agreement']['k']}/{E1['agreement']['n']}.</p>")
    else:
        h.append("<h2>E1: does source knowledge rank contacts that work for the new tool?</h2><p class='pend'>Running.</p>")
    if E2 and E2.get("n_sessions"):
        rows = [[a, x["sessions"], x["unique_per_1k"], f"{100 * x['no_contact']:.0f} %", f"{100 * x['repeat']:.0f} %", f"{100 * x['top_bin']:.0f} %", x["hf_per_1k"], x["onset"], x["settled"], ", ".join(f"{k} {100 * v:.0f} %" for k, v in sorted(x["mode_share"].items(), key=lambda z: -z[1]))] for a, x in E2["arms"].items()]
        h.append(f"<h2>E2: what each play strategy actually does</h2><p>{E2['n_sessions']} of 32 sessions complete (4,000 charged ticks each).</p>" + table(["arm", "sessions", "unique (mode × contact face × approach) per 1k ticks", "no contact", "same bin as previous branch", "most frequent bin", "ticks above 45 N per 1k", "tip onsets", "settled face changes", "realised modes"], rows))
    else:
        h.append("<h2>E2: what each play strategy actually does</h2><p class='pend'>Running.</p>")
    h.append("<h2>Reproduction</h2><div class='box' style='font-size:14px'>Branch <code>nov_5_h1_diagnosis_2_12</code>; design <code>results/phase_2_12/DESIGN_212.json</code> (frozen before outcomes; copy in <code>docs/cross_effector_wm_2_12/</code>); code <code>src/opportunistic_play/diag212/lab.py</code>, <code>scripts/v212/</code>; records <code>results/phase_2_12/e1/&lt;state&gt;/</code>, <code>results/phase_2_12/e2/&lt;arm&gt;/&lt;tool&gt;/&lt;scene&gt;/s&lt;seed&gt;/ds/</code>; decisions, run log and handoff in <code>docs/cross_effector_wm_2_12/</code>.</div></main></body></html>")
    OUT.mkdir(parents=True, exist_ok=True); tmp = OUT / "index.html.tmp"; tmp.write_text("".join(h)); tmp.replace(OUT / "index.html"); print(OUT / "index.html")


if __name__ == "__main__":
    main()
