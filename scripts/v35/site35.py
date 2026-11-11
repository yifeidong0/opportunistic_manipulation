"""Phase 3.5 page: builds results/phase_3_5/artifact/page.html (+ files.json) from RESULTS_35.md / REPORT_35.md tables, summary_35.json, figures and
the rendered mosaics (web parts via the Phase 3.2 helpers). Sections: question / attachment assumption / pipeline / main paired result / mechanism
evidence (skill, failure taxonomy) / collection and world models / tool-grasp selection / failures and limits / reproduction.
  python scripts/v35/site35.py"""
import json, re, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34")
import site34
from site34 import Page, md_table, inline, CSS, JS, linkify

D = Path("docs/cross_effector_wm_3_5"); RES = Path("results/phase_3_5"); VD = RES / "videos"; A = RES / "artifact"; A.mkdir(parents=True, exist_ok=True)
site34.VD = VD
# the shared Page.video helper reads the module-level VD of site34: point it at the Phase 3.5 mosaics (it found Phase 3.4 videos otherwise)


def section_md(md, title_prefix):
    """Markdown text of the section whose heading starts with title_prefix (until the next heading of the same level)."""
    lines = md.splitlines(); out = []; on = False; lvl = None
    for l in lines:
        if l.startswith("#"):
            h = l.lstrip("#"); n = len(l) - len(h)
            if on and n <= lvl:
                break
            if h.strip().startswith(title_prefix):
                on = True; lvl = n; continue
        if on:
            out.append(l)
    return "\n".join(out)


def paras(md):
    """Markdown paragraphs / bullet lists (no tables) -> HTML."""
    h = []; buf = []; lst = []
    def flush():
        nonlocal buf, lst
        if lst:
            h.append("<ul>" + "".join(f"<li>{inline(linkify(escape(x)))}</li>" for x in lst) + "</ul>"); lst = []
        if buf:
            h.append(f"<p>{inline(linkify(escape(' '.join(buf))))}</p>"); buf = []
    for l in md.splitlines():
        if l.startswith("|") or l.startswith("#"):
            flush(); continue
        if l.strip().startswith("- "):
            if buf:
                flush()
            lst.append(l.strip()[2:]); continue
        if not l.strip():
            flush(); continue
        buf.append(l.strip())
    flush(); return "\n".join(h)


def build():
    pg = Page(); RM = (D / "RESULTS_35.md").read_text(); RP = (D / "REPORT_35.md").read_text() if (D / "REPORT_35.md").exists() else ""; S = json.load(open(RES / "analysis/summary_35.json")) if (RES / "analysis/summary_35.json").exists() else {}
    body = []; add = body.append
    add("<title>Rigid Tool Contact Planning</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">")
    add(f"<style>{CSS}</style><div class=\"wrap\">")
    add("<h1>Contact-mode control and tool/grasp selection with a rigidly attached tool</h1>")
    add('<p class="lede">Phase 3.5 of the opportunistic-manipulation project: a fixed tool-to-gripper transform (no grasp acquisition, no slip), a contact-closed tipping skill with measured mode verification, graph-guided play collection, a new world model, and tool/grasp selection over a 47-tool catalog, all evaluated on the 1,039-trial broad historical core (Phase 2.10b suite, 20 tools, 36 objects, 0 or 1 fixture).</p>')
    add(f'<p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_5). Authoritative report: docs/cross_effector_wm_3_5/REPORT_35.md.</p>')
    for title, key in (("1. Question", "1. Question"), ("2. The attachment assumption and the method", "2. Method"), ("3. Main result", "3. Results")):
        sec = section_md(RP, key)
        if sec.strip():
            add(f"<h2>{escape(title)}</h2>" + paras(sec))
            for hp in ("| controller", "| arm", "| stratum", "| by", "| model", "| gate", "| bucket", "| variant"):
                t = md_table(sec, hp)
                if t:
                    add(t)
    if (RES / "videos/main_a2rk/mosaic.mp4").exists():
        add("<h2>Best verified controller after the extension (3×3 mosaic, post-hoc)</h2>" + pg.video("main_a2rk", "Legacy MPC with the Phase 3.3 candidate pre-filter restored and orientation-first staged joint goals (a2rk; 638/1,039 = 61.4 % on the core vs 52.7 % for the baseline, paired p < 0.001, defined after the core had been evaluated) on the same core: panels 1–6 development-exposed tool or object, 7–9 never used in Phase 3.5 development; per panel the first 6 of 9 slots are successes, then failures (curated qualitative evidence, not a rate)."))
    add("<h2>Frozen final controller (3×3 mosaic, pre-registered)</h2>" + pg.video("main", "Frozen final controller (class-gated tipping skill + legacy MPC, t35) on the broad core: panels 1–6 development-exposed tool or object, 7–9 never used in Phase 3.5 development; per panel the first two thirds of the slots are successes, then failures (curated qualitative evidence, not a rate)."))
    add("<h2>Legacy baseline on the same core (3×3 mosaic)</h2>" + pg.video("baseline", "Legacy baseline (Phase 3.3 MPC with the W32 world model under the rigid attachment, a1f) on the core: panels 1–6 development-exposed tool or object, 7–9 never used in Phase 3.5 development; per panel the first 6 of 9 slots are successes, then failures (curated qualitative evidence, not a rate). The sidebar header of this mosaic reads \"FROZEN tool\" (attachment condition); the controller is the baseline throughout."))
    add("<h2>Baseline and final controller on the same tasks</h2>" + pg.video("compare", "Rows = the same core task; columns = legacy baseline (a1f), final controller, final controller with learned TG selection."))
    add("<h2>Contact-mode sequences: complete, recovered, failed</h2>" + pg.video("modes", "The tipping skill's measured stages from the records' mode logs: complete support → rotate → release → settle without a recovery (top row), contact lost then recovered and released (middle), skill aborted (bottom). The label prefix names the skill class; the suffix is the measured task outcome, so an aborted skill can still end in a task success through the MPC that follows it."))
    sel_v = pg.video("selection", "Selection-suite tasks where the universal fixed configuration, the geometry rule and the learned TG selector chose different configurations.")
    if "not rendered" in sel_v:
        sel_v = '<p class="muted">No selection mosaic: the selection suite is incomplete at the end of the phase (completed counts in §8); the compare mosaic above shows the learned TG selection on 36 tasks next to the baseline and the final controller.</p>'
    add("<h2>Tool and grasp selection on the broad suite</h2>" + sel_v)
    for title, key in (("4. Failures and limits", "4. Failures"), ("5. Next", "5. Next"), ("6. Related work", "6. Related"), ("7. Reproduction", "7. Reproduction"), ("8. Counts: planned / completed / invalid / pending", "8. Counts")):
        sec = section_md(RP, key)
        if sec.strip():
            add(f"<h2>{escape(title)}</h2>" + paras(sec))
            for hp in ("| bucket", "| queue", "| step", "| run"):
                t = md_table(sec, hp)
                if t:
                    add(t)
    heading = lambda h: next((l.lstrip("# ").strip() for l in RM.splitlines() if l.startswith("## " + h)), h)
    add("<h2>Full result tables</h2>" + "".join(f"<h3>{escape(heading(h))}</h3>" + paras(section_md(RM, h)) + "".join(md_table(section_md(RM, h), hp) for hp in ("| controller", "| arm", "| stratum", "| by", "| gate", "| bucket", "| model", "| context")) for h in ("1.", "2.", "2b.", "4.", "5.", "6.")))
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()} · records results/phase_3_5/eval · catalog sha {json.load(open(D / "CATALOG_35.json"))["sha256"][:12]} · manifests MANIFEST_35_*.json</footer></div><script>{JS}</script>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files")


if __name__ == "__main__":
    build()
