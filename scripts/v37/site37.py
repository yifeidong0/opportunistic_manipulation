"""Phase 3.7 page: results/phase_3_7/artifact/page.html (+ files.json) from REPORT_37.md (question, answers), METHOD_37.md, RESULTS_37.md tables,
FAILURES_37.md, the prediction figure and the same-trial comparison video. Reuses the Phase 3.4-3.6 page helpers.
  python scripts/v37/site37.py"""
import json, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v36")
import site34, site36
from site34 import Page, md_table, CSS
from site35 import section_md, paras

D = Path("docs/cross_effector_wm_3_7"); RES = Path("results/phase_3_7"); VD = RES / "videos"; A = RES / "artifact"; A.mkdir(parents=True, exist_ok=True); site34.VD = VD; site36.VD = VD
tables = site36.tables


def build():
    pg = Page(); RP = (D / "REPORT_37.md").read_text(); RM = (D / "RESULTS_37.md").read_text(); MM = (D / "METHOD_37.md").read_text(); FM = (D / "FAILURES_37.md").read_text() if (D / "FAILURES_37.md").exists() else ""
    body = []; add = body.append
    add("<title>Hierarchical Tool Dynamics</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">"); add(f"<style>{CSS}</style><div class=\"wrap\">")
    add("<h1>Dual-graph play and a two-level learned dynamics model for tool-mounted non-prehensile manipulation over low fixtures: a negative result</h1>")
    add('<p class="lede">Phase 3.7 of the opportunistic-manipulation project. An xArm7 holds a rigidly mounted everyday tool and must push, pivot or re-pose a free object on a table with no fixture or one fixture no taller than 10 mm. The phase tests whether a primitive-conditioned macro dynamics model (ensemble MLP or conditional diffusion), a depth-2 search over it, a bounded contact-feedback executor and reset-based play that targets under-covered contact transitions improve on the frozen Phase 3.6 controller.</p>')
    add(f'<p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_7, results/phase_3_6). Authoritative report: docs/cross_effector_wm_3_7/REPORT_37.md. Every count is given with its denominator; PARTIAL rows carry their pending count.</p>')
    add("<h2>Question and setting</h2>" + paras(section_md(RP, "0.")))
    add("<h2>Answers</h2>" + paras(section_md(RP, "1.")))
    add("<h2>Closure and what to do next</h2>" + paras(section_md(RP, "3.")))
    fig = RES / "figures" / "gateB_scatter.png"
    if fig.exists():
        add("<h2>Can a macro model predict where a primitive leaves the object?</h2>" + pg.img(fig, "predicted vs measured settled rotation", "Held-out macro segments (root-disjoint validation; 300 measured face changes in red, 300 others in blue): the tick-level model unrolled over the recorded actions (left) follows the measured ~90° tips; both macro models (middle, right) predict the conditional mean, i.e. almost no rotation, for every start state and primitive."))
    for h, title in (("2.", "Macro-segment dataset and the observed contact-primitive graph"), ("3.", "Gate B — prediction, composition and ranking"), ("5.", "Gate B diagnosis — data-size curve")):
        sec = section_md(RM, h); add(f"<h2>{escape(title)}</h2>" + paras(sec) + tables(sec))
    sec = section_md(RM, "4."); add("<h2>Gate C — paired control against the frozen Phase 3.6 controller</h2>" + paras(sec) + tables(sec))
    sec = section_md(RM, "4b."); add("<h2>Gate C on the full 288-configuration smoke set (Holm-corrected)</h2>" + paras(sec) + tables(sec))
    add(site36.cvideo(pg, "cmp37", "Same SMOKE36 trial under the frozen Phase 3.6 controller (left), the same planner with the bounded contact-feedback executor (middle) and the hierarchical planner with the L2 ensemble macro cost (right); rows where the frozen controller succeeds and the executor arm fails first, then the reverse, then the rest. Curated qualitative evidence, never a rate."))
    for h in ("6.", "7."):
        sec = section_md(RM, h)
        if sec.strip(): add(f"<h2>{escape(next((l.lstrip('# ').strip().split(' ', 1)[1] for l in RM.splitlines() if l.startswith('## ' + h)), h))}</h2>" + paras(sec) + tables(sec))
    add("<h2>Method as implemented</h2>" + paras(section_md(MM, "5.")) + paras(section_md(MM, "4.")) + paras(section_md(MM, "3.")))
    if FM: add("<h2>Failure taxonomy (generated)</h2>" + md_table(FM, "| controller"))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · records results/phase_3_7/eval and results/phase_3_6/eval · controllers docs/cross_effector_wm_3_7/CONTROLLERS_37.json · plan PLAN_37.md (frozen 01:25 CET) · ledger RUN_LOG_37.md</footer></div>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files")


if __name__ == "__main__":
    build()
