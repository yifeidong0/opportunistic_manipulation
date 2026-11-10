"""Phase 3.4 artifact page: results/phase_3_4/artifact/page.html + files.json (published once at the end, when no job runs; user 2026-11-09).
Content comes from verified records only: summary_34.json + RESULTS_34.md (analyze34.py), selections_<sel>.json, the dev crossed matrix, figures in
results/phase_3_4/figures and mosaics in results/phase_3_4/videos/<name>/mosaic.mp4 (native resolution; long videos as stream-copied parts <= 15 MB).
  python scripts/v34/site34.py --status "FINAL" [--sel main] [--xfer xfer]"""
import argparse, json, os, re, subprocess, sys, time
from collections import Counter
from html import escape
from pathlib import Path

import numpy as np
sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v32")
from lib34 import BYID, CAT, CID, D4, FIXS, GRASPS, NAMES, RES, TOOLS, J, admissible, eff, exec_id, load_outcomes, load_scores, tasks
from stats34 import wilson
import svg34

ART = RES / "artifact"; FIG = RES / "figures"; VD = RES / "videos"; TN = {t: t[8:].replace("phillips_screwdriver", "screwdriver") for t in TOOLS}; FIXN = dict(none="no fixture", wall_px="wall +x", wall_my="wall −y")
STRAT = dict(pos="reposition", yaw="yaw reorientation", face="face reorientation", pose_yaw="joint pose (yaw)", pose_face="joint pose (face)")


def cname(cid):
    c = BYID[cid]; return f"{TN[c['tool']]} :{c['grasp_id'].split(':')[1]} · {FIXN[c['fixture']]}"


def site32():
    import importlib.util
    spec = importlib.util.spec_from_file_location("site32", "scripts/v32/site32.py"); m = importlib.util.module_from_spec(spec)
    src = Path("scripts/v32/site32.py").read_text().split("\ndef build():")[0]; exec(compile(src, "site32_helpers", "exec"), m.__dict__); return m


class Page:
    def __init__(self):
        self.files = {}; self.S32 = site32()

    def add(self, path):
        p = Path(path); k = f"assets/{p.parent.name}_{p.name}"; self.files[k] = str(p); return k

    def img(self, path, alt, cap, key=None):
        p = Path(path)
        if not p.exists():
            return f'<p class="muted">Figure {escape(alt)}: not available.</p>'
        k = f"assets/{key or p.name}"; self.files[k] = str(p); return f'<figure><img src="{k}" alt="{escape(alt)}" loading="lazy"><figcaption>{cap}</figcaption></figure>'

    def video(self, name, cap):
        src = VD / name / "mosaic.mp4"
        if not src.exists():
            return f'<p class="muted">Video "{escape(name)}": not rendered.</p>'
        man = json.load(open(VD / name / "mosaic_manifest.json")); parts = self.S32.web_parts(src); pj = self.S32.poster(src); self.files[f"assets/{name}.jpg"] = str(pj)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip() or 0)
        for q in parts:
            self.files[f"assets/{name}_{q.name}"] = str(q)
        srcs = ",".join(f"assets/{name}_{q.name}" for q in parts)
        return (f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{name}.jpg" data-parts="{srcs}" src="assets/{name}_{parts[0].name}"></video>'
                f'<div class="muted plabel">part 1 / {len(parts)} (plays on)</div><figcaption>{cap} <span class="muted">({dur / 60:.1f} min at 1.0×, {man["n_slots"]} slots × 9 panels = {man["episodes"]} distinct counted episodes, no blank panels; curated qualitative evidence, never a rate)</span></figcaption></figure>')


def md_table(md, header_prefix):
    """First markdown table after the line starting with header_prefix -> HTML."""
    lines = md.splitlines(); i = next((k for k, l in enumerate(lines) if l.startswith(header_prefix)), None)
    if i is None:
        return ""
    T = []
    for l in lines[i:]:
        if l.startswith("|"):
            T.append(l)
        else:
            break
    if not T:
        return ""
    cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
    h = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{escape(c)}</th>" for c in cells(T[0])) + "</tr></thead><tbody>"
    for l in T[2:]:
        h += "<tr>" + "".join(f"<td>{inline(escape(c))}</td>" for c in cells(l)) + "</tr>"
    return h + "</tbody></table></div>"


def inline(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); return re.sub(r"`([^`]+?)`", r"<code>\1</code>", t)


CSS = """:root { --bg:#f6f7f4; --paper:#ffffff; --fg:#1c211d; --mut:#5d665f; --line:#d9ddd5; --acc:#2f6f4f; --acc-soft:#e3efe7; --bar:#9aa8a0; --ok:#3d9a62; --bad:#d06a55; --na:#d8dbd4; --mark:#111; --warn-bg:#fff2cc; --warn-fg:#5a4300;
 --font-body:"Source Sans 3","Segoe UI",Roboto,system-ui,sans-serif; --font-mono:"IBM Plex Mono",ui-monospace,Menlo,monospace; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#121513; --paper:#1a1e1b; --fg:#e5e9e4; --mut:#a3ada5; --line:#2d332e; --acc:#76c49a; --acc-soft:#1a3326; --bar:#5d6b62; --ok:#4fb97a; --bad:#e07c66; --na:#3a403b; --mark:#fff; --warn-bg:#4a3b0b; --warn-fg:#ffe5a0; color-scheme: dark } }
:root[data-theme="dark"] { --bg:#121513; --paper:#1a1e1b; --fg:#e5e9e4; --mut:#a3ada5; --line:#2d332e; --acc:#76c49a; --acc-soft:#1a3326; --bar:#5d6b62; --ok:#4fb97a; --bad:#e07c66; --na:#3a403b; --mark:#fff; --warn-bg:#4a3b0b; --warn-fg:#ffe5a0; color-scheme: dark }
body { background: var(--bg); color: var(--fg); font: 17px/1.55 var(--font-body); margin: 0; }
.wrap { max-width: 1180px; margin: 0 auto; padding-block: 28px 72px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
h1 { font-size: clamp(1.7rem, 3.2vw, 2.45rem); line-height: 1.15; margin: 0 0 8px; text-wrap: balance; } h2 { font-size: 1.38rem; margin: 46px 0 10px; padding-top: 14px; border-top: 1px solid var(--line); text-wrap: balance; } h3 { font-size: 1.06rem; margin: 26px 0 8px; }
p, li { max-width: 78ch; } .lede { font-size: 1.1rem; color: var(--mut); max-width: 80ch; } .pill { display: inline-block; background: var(--warn-bg); color: var(--warn-fg); border-radius: 999px; padding: 4px 12px; font-size: .9rem; font-weight: 600; margin: 8px 0 16px; letter-spacing: .02em; } .muted { color: var(--mut); font-size: .92rem; }
.finding { background: var(--paper); border: 1px solid var(--line); border-left: 4px solid var(--acc); border-radius: 6px; padding: 12px 16px; margin: 14px 0; max-width: 90ch; }
code { font: .86em var(--font-mono); background: var(--acc-soft); padding: 1px 5px; border-radius: 4px; } .tw { overflow-x: auto; margin: 10px 0 14px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); }
table { border-collapse: collapse; font-size: .86rem; min-width: 100%; font-variant-numeric: tabular-nums; } th, td { border-bottom: 1px solid var(--line); padding: 6px 9px; text-align: left; vertical-align: top; } th { background: var(--acc-soft); position: sticky; top: 0; }
figure { margin: 16px 0; } figure.video { background: var(--paper); border: 1px solid var(--line); border-radius: 8px; padding: 10px; } img, video { max-width: 100%; height: auto; display: block; border-radius: 4px; } figcaption { color: var(--mut); font-size: .9rem; margin-top: 8px; max-width: 110ch; }
.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; } .grid2 > * { min-width: 0; }
.legend span { display: inline-block; width: 12px; height: 12px; border-radius: 2px; margin: 0 4px -1px 10px; }
footer { margin-top: 48px; color: var(--mut); font-size: .86rem; border-top: 1px solid var(--line); padding-top: 12px; }"""
JS = """document.querySelectorAll('video.playlist').forEach(function(v){var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){if(i+1<parts.length){i+=1;v.src=parts[i];if(lab)lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}});});"""


def choice_grid(P, SEL, O, Tm, sub="test"):
    """Object x stratum grid of the WM TGF choice (tool, grasp, fixture) with the measured outcome; one cell per task (several per cell)."""
    objs = sorted({Tm[t]["asset"] for t in P}); strata = [s for s in STRAT if any(Tm[t]["strat"] == s for t in P)]
    h = '<div class="tw"><table><thead><tr><th>object</th>' + "".join(f"<th>{STRAT[s]}</th>" for s in strata) + "</tr></thead><tbody>"
    for o in objs:
        h += f"<tr><td>{escape(o.replace('_', ' ')[:30])}</td>"
        for s in strata:
            cells = []
            for tid in sorted(t for t in P if Tm[t]["asset"] == o and Tm[t]["strat"] == s):
                c = P[tid]["wm_TGF"]; x = O.get(exec_id(tid, c)); mark = "" if x is None else ("✓" if x["success"] else "✗")
                cells.append(f'<span title="{escape(tid)}">{escape(cname(c))} {mark}</span>')
            h += "<td>" + "<br>".join(cells) + "</td>"
        h += "</tr>"
    return h + "</tbody></table></div>"


def best_tool_section(pg, summ, SEL, Ot, Tm):
    """Visual table: per object (thumbnail) the dev-hindsight best tool-grasp(s) and the WM's most frequent test choice, each with its tile image."""
    bt = summ.get("dev_best_tg", {}); objs = [k.split(":", 1)[1] for k in bt if k.startswith("object:")]
    if not objs:
        return ""
    tile = lambda gid, w=150: (lambda p_: f'<img src="{pg.add(p_)}" alt="{escape(gid)}" style="width:{w}px;display:inline-block;margin:2px">' if Path(p_).exists() else escape(gid))(str(FIG / "grasps" / f"{gid.replace(':', '_')}.png"))
    h = '<div class="tw"><table><thead><tr><th>object</th><th>best tool + grasp on its 4 development tasks (hindsight)</th><th>world model\'s most frequent choice on its test tasks</th></tr></thead><tbody>'
    P = SEL["per_task"] if SEL else {}
    for o in objs:
        b = bt[f"object:{o}"]; oimg = FIG / "objects_crop" / f"{o}.png"
        wm = Counter(BYID[P[t]["wm_TGF"]]["grasp_id"] for t in P if Tm[t]["asset"] == o and "wm_TGF" in P[t]).most_common(1)
        wtxt = (tile(wm[0][0]) + f"<br><span class='muted'>{TN['ycb:' + wm[0][0].split(':')[0]]} :{wm[0][0].split(':')[1]} chosen in {wm[0][1]} of {sum(1 for t in P if Tm[t]['asset'] == o and 'wm_TGF' in P[t])} tasks</span>") if wm else "–"
        bts = b["best"][:3]
        h += (f'<tr><td><img src="{pg.add(str(oimg))}" alt="{escape(o)}" style="width:150px"><br>{escape(o.replace("_", " ")[:28])}</td><td>' + "".join(tile(g) for g in bts) +
              f"<br><span class='muted'>{', '.join(TN['ycb:' + g.split(':')[0]] + ' :' + g.split(':')[1] for g in bts)}{' (+' + str(len(b['best']) - 3) + ' tied)' if len(b['best']) > 3 else ''}: {100 * b['rate']:.0f} % of its dev task × fixture runs</span></td><td>{wtxt}</td></tr>")
    return h + "</tbody></table></div>"


def linkify(t):
    """Escaped text with bare http(s) URLs turned into links."""
    return re.sub(r"(https?://[^ )<]+)", lambda m: '<a href="' + m.group(1) + '">' + m.group(1) + "</a>", t)


def build(a):
    pg = Page(); summ = json.load(open(RES / "summary_34.json")) if (RES / "summary_34.json").exists() else {}; md = (D4 / "RESULTS_34.md").read_text()
    SEL = json.load(open(RES / f"selections_{a.sel}.json")) if (RES / f"selections_{a.sel}.json").exists() else None; Tm = {t["id"]: t for t in tasks()}; Ot = load_outcomes("test")
    rep = (D4 / "REPORT_34.md").read_text(); prim = summ.get("test_primary", {}); tst = summ.get("test", {}); B = []
    sec = lambda title: B.append(f"<h2>{title}</h2>")
    B.append('<h1>Choosing the tool, the grasp and the fixture with a learned world model</h1><p class="lede">A robot arm holds a tool by friction and must turn, move or re-pose an object on a table. The controller from the previous phase stays fixed. The new decision is which of 4 tools, which of 2 grasps on it, and which of 3 fixture options (no wall, or a wall on one of two sides of the object) to use, chosen once before the episode by imagining the outcome with the learned dynamics model W32. All results are simulated (ManiSkill3 / SAPIEN; the tools are physically held and can slip and drop).</p>' + f'<span class="pill">{escape(a.status)}</span>')
    if a.finding:
        B.append(f'<div class="finding">{inline(escape(a.finding))}</div>')
    if prim:
        rows = []
        for k in ["wm_TGF", "geo", "fixed", "random"]:
            if k in prim:
                v = prim[k]; lo, hi = wilson(v["k"], v["n"]); rows.append((NAMES[k].replace(" (ours)", "") + (" (ours)" if k == "wm_TGF" else ""), 100 * v["k"] / v["n"], lo, hi, k == "wm_TGF"))
        n_ = prim["wm_TGF"]["n"]; sec(f"Main comparison on {n_} test tasks")
        B.append(svg34.bars(rows, f"End-to-end success on the same {n_} test tasks (95 % Wilson intervals)"))
        B.append("<p class='muted'>End-to-end success = goal reached within 30° / 3 cm and held, with the tool still in the hand; pick-up failures, drops, lost objects and timeouts count as failures. Same tasks for every selector; paired comparisons below.</p>")
        B.append(md_table(md, "| selector | end-to-end success [95 %] | vs universal fixed"))
        hl = [l for l in md.splitlines() if l.startswith("* **H1**") or l.startswith("* **H2**")]
        B.append("<ul>" + "".join(f"<li>{inline(escape(l[2:]))}</li>" for l in hl) + "</ul>")
    B.append(pg.video("ours", "<b>Overall rollouts of the world-model selector on test tasks.</b> Each panel cycles through tools and task types; the sidebar names the tool, grasp and fixture the model chose, the goal and current orientation, the simulated finger-tool force, tool slip and the measured outcome. In every panel the first two thirds of the slots are successes, the rest failures."))
    sec("The decision: tool × grasp × fixture")
    B.append("<p>Each task is an object, a start pose and a goal: reposition (6–18 cm), turn about the vertical (≥ 60°), change the face it rests on, or a joint pose goal. The catalog offers 4 tools × 2 grasps × 3 fixture options = 24 configurations; walls that would overlap the goal or block a position goal's path are removed by geometry before anything runs. Every configuration is executed the same way: the wall (if any) is placed by the experimenter, the robot picks the tool up from a nest (two attempts), carries it to a ready pose and runs the Phase 3.3 controller for at most 600 actions.</p>")
    B.append('<div class="grid2">' + pg.img(FIG / "catalog_grasps.png", "tool and grasp catalog", "The eight tool-grasp choices, each physically re-acquired from the nest and carried to the ready pose. (a) = handle grasp, (b) = another grasp family. Red frames: grasp families never seen in the world model's training data. The spatula mid grasp :009 failed pick-up in 6 of 12 earlier trials; both the world-model and the geometry selector receive that reliability prior.") + pg.img(FIG / "fixture_options.png", "fixture options", "The three fixture options for one development task: none, a wall on the far (+x) side, a wall on the −y side; 1 cm from the object, moved out just enough to clear the goal pose.") + "</div>")
    sec("How the world model chooses")
    B.append(DIAGRAM)
    B.append("<p>For each candidate the selector builds the state the robot would be in after picking the tool (ready pose; tool in the hand at the transform measured when that grasp was screened, which matches the realized grasp within 2 mm and 2°), runs the controller's own first two decisions on that imagined state, rolls them forward with W32 plus a release tail, and scores the predicted goal error (30° or 3 cm = 1 unit), its ensemble spread, the predicted tool slip, and the chance of keeping the tool through pick-up and manipulation. The lowest score wins. The score variant was frozen on development data before any test episode ran.</p>")
    B.append("<ul>" + "".join(f"<li><b>{escape(NAMES[k])}</b>: {escape(v)}</li>" for k, v in BASELINE_DESC) + "</ul>")
    sec("Which tool and grasp is best, and what the model picks")
    P = {}
    if SEL:
        miss = set(SEL.get("missing", [])); P = {t: s_ for t, s_ in SEL["per_task"].items() if t not in miss and "wm_TGF" in s_ and exec_id(t, s_["wm_TGF"]) in Ot}       # every test task (blocks A + B) with its executed WM choice
        fr = Counter(BYID[s_["wm_TGF"]]["tool"] for s_ in P.values()); ff = Counter(BYID[s_["wm_TGF"]]["fixture"] for s_ in P.values())
        B.append(f"<p>Universal configuration chosen on development outcomes: <b>{escape(cname(SEL['univ']))}</b>. On the test tasks the world model chose " + ", ".join(f"<b>{TN[t]}</b> in {n}" for t, n in fr.most_common()) + f" of {len(P)} tasks, and " + ", ".join(f"{FIXN[f]} in {n}" for f, n in ff.most_common()) + ".</p>")
        B.append(best_tool_section(pg, summ, SEL, Ot, Tm))
    B.append(pg.video("tools", "<b>Same development task, three different tools</b> (each with its reference grasp, no wall). Each row is one task; at least one tool succeeds and one fails in every row."))
    B.append(md_table(md, "| group | n tasks |"))
    B.append(pg.video("ranking", "<b>The world model's ranking on development tasks.</b> One task per slot; panel k shows the configuration the frozen score ranks k-th for that task (read row by row). If the ranking were informative, successes would gather in the first panels."))
    if P:
        B.append("<h3>Every test choice of the world-model selector</h3>" + choice_grid(P, SEL, Ot, Tm) + "<p class='muted'>✓ / ✗ = measured end-to-end outcome of that episode.</p>")
    if "## Post-hoc follow-up" in md:
        sec("A lead that did not confirm: one configuration for all tasks")
        ph = md.split("## Post-hoc follow-up", 1)[1].split("\n## ", 1)[0]
        B.append("<p>The configuration with the best <i>average</i> imagined score over the 32 development tasks (mug handle grasp :037, no wall; fixed at the freeze, no outcomes used) beat the configuration with the most development successes on block A (+7.3 pp). Declared as a follow-up before running it, the same comparison on block B — tasks that did not generate the observation — gave:</p>" + md_table(ph, "| selector | block-B success") + "".join(f"<p class='muted'>{inline(escape(l[2:]))}</p>" for l in ph.split("\n") if l.startswith("* Blocks A + B")) + "<p>Block B looked like a replication (p ≈ 0.05), so the comparison was declared once more and run on 96 brand-new tasks (block C) — where it did not hold (below). The secondary arm shows why: most of the earlier gap came from the wall that the outcome-chosen configuration carried, not from the tool.</p>")
        if "## Confirmatory test on new tasks" in md:
            cf = md.split("## Confirmatory test on new tasks", 1)[1].split("\n## ", 1)[0]
            B.append("<h3>Confirmatory test on 96 new tasks (block C, declared before running)</h3>" + md_table(cf, "| configuration |") + "".join(f"<p>{inline(escape(l[2:]))}</p>" for l in cf.split("\n") if l.startswith("* ")))
        B.append(pg.video("universal", "<b>Block-B tasks where the two universal choices disagree</b>, in the measured proportion (13 tasks where only the model-average choice succeeds, 5 where only the outcome-count choice succeeds → 9 : 3 rows). Columns: universal configuration from development outcomes (screwdriver :014 + wall −y), universal configuration from the model's average score (mug :037, no wall), the model's per-task choice."))
    sec("Does a wall help?")
    B.append(md_table(md, "| comparison | pairs | success with wall"))
    B.append(pg.video("fixtures", "<b>Same task, same tool and grasp; columns: no fixture, wall +x, wall −y.</b> Rows where a wall succeeds with fixture contact while no fixture fails come first, then the reverse. Green arrows: simulated fixture-object force; orange: tool-object force."))
    if tst:
        sec("Which choice matters: eight arms and specialisation (block A)")
        B.append("<p>The world model selects inside nested candidate sets around the universal configuration: only the tool (T), only the grasp (G), only the fixture (F), pairs, or all three. Fixed configurations per object or per task type test specialisation.</p>")
        B.append(md_table(md, "| arm | success") + "".join(f"<p>{inline(escape(l[2:]))}</p>" for l in md.splitlines() if l.startswith("* Interaction")))
        blockA = md.split("### All selectors on block A", 1)[1] if "### All selectors on block A" in md else ""
        B.append(md_table(blockA, "| selector | end-to-end success"))
        B.append(pg.video("compare", "<b>Same test task, three selectors.</b> Rows: three different test tasks per slot; columns: universal fixed configuration, geometry selector, world-model selector, each running its own chosen configuration. Tasks where the world model's choice succeeds and the fixed one fails come first, then the reverse."))
        B.append("<h3>By task type</h3>" + md_table(md, "| stratum | n |") + "<h3>By object</h3>" + md_table(md, "| object | n |") + "<h3>Failure taxonomy</h3>" + md_table(md, "| selector | success | timeout"))
        rk = [l for l in md.splitlines() if l.startswith("**Ranking on test**") or l.startswith("**Compute.**")]
        B.append("".join(f"<p>{inline(escape(l))}</p>" for l in rk))
    sec("Why the world model's choice is weak: development diagnostics")
    dl = [l for l in md.splitlines() if l.startswith("**What explains") or l.startswith("**First-step diagnostic") or l.startswith("* Same outcome on both seeds") or l.startswith("* Honest oracle")]
    B.append("".join(f"<p>{inline(escape(l.lstrip('* ')))}</p>" for l in dl))
    if (FIG / "dev_matrix.svg").exists():
        B.append("<figure>" + (FIG / "dev_matrix.svg").read_text() + '<figcaption class="legend">Development crossed matrix (every admissible configuration executed once on each of 32 tasks).<span style="background:var(--ok)"></span>success<span style="background:var(--bad)"></span>failure<span style="background:var(--na)"></span>wall not admissible · ● world model’s first choice · ◆ universal configuration · ★ both. Rows are nearly uniform: the task decides more than the configuration.</figcaption></figure>')
    B.append(md_table(md, "| stratum | tasks | oracle") + md_table(md, "| variant | tasks scored") + md_table(md, "| score | tasks | within-task AUC"))
    B.append(md_table(md, "| configurations succeeding on seed 0"))
    for head in ("## Independent crossed matrix", "## Offline diagnostic", "## Post-hoc follow-up"):
        if head in md:
            part = md.split(head, 1)[1].split("\n## ", 1)[0]; title = part.split("\n", 1)[0].strip(" ()")
            B.append(f"<h3>{escape(head[3:])} {escape(title)}</h3>" + "".join(f"<p>{inline(escape(l.lstrip('* ')))}</p>" for l in part.split("\n")[1:] if l.strip() and not l.startswith("|")) + md_table(part, "| "))
    if a.xfer and "transfer_primary" in summ:
        sec("Objects outside the world model's training")
        tx = md.split("## Transfer comparison", 1)[1] if "## Transfer comparison" in md else ""
        B.append("<p>Four objects never in the world model's training data (Crayola crayons — an unseen object family — and three unseen instances: an armband, a plush figure, a pack of wooden blocks), 22 tasks, primary selectors only:</p>" + md_table(tx, "| selector | end-to-end success [95 %]"))
        if "## Transfer2 comparison" in md:
            tx2 = md.split("## Transfer2 comparison", 1)[1].split("\n## ", 1)[0]
            B.append("<p>Extension with four more such objects (letter holder, toy turtle, bunny rattle, toy sink; 24 tasks, declared before running):</p>" + md_table(tx2, "| selector | end-to-end success [95 %]"))
        B.append("".join(f"<p>{inline(escape(l))}</p>" for l in md.splitlines() if l.startswith("**Transfer, both sets pooled")))
        B.append(pg.video("transfer", "<b>Objects outside the world model's training: same task, three selectors.</b> Rows: three transfer tasks per slot; columns: universal fixed configuration, geometry selector, world-model selector (three different configurations)."))
    lim = rep.split("## 4.")[1].split("## 5.")[0] if "## 4." in rep else ""; nxt = rep.split("## 5.")[1].split("## 6.")[0] if "## 5." in rep else ""
    if lim.strip():
        sec("Failures and limits"); B.append("".join(f"<p>{inline(escape(x.strip()))}</p>" for x in lim.split("\n", 1)[1].split("\n\n") if x.strip()))
    if nxt.strip():
        sec("Next"); B.append("".join(f"<p>{inline(escape(x.strip()))}</p>" for x in nxt.split("\n", 1)[1].split("\n\n") if x.strip()))
    rw = rep.split("## 6.")[1].split("## 7.")[0] if "## 6." in rep else ""
    if rw.strip():
        sec("Related work"); B.append("<ul>" + "".join("<li>" + linkify(inline(escape(x[2:].strip()))) + "</li>" for x in rw.split("\n") if x.startswith("* ")) + "</ul>")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    sec("Reproduction")
    B.append(f"<p>Records: <code>results/phase_3_4/eval/&lt;set&gt;/physical/&lt;task&gt;__&lt;tool&gt;-&lt;grasp&gt;-&lt;fixture&gt;.json</code>, one per executed episode, shared by every selector that picked it. World-model scores: <code>results/phase_3_4/scores/r0/</code>. Selections: <code>results/phase_3_4/selections_{a.sel}.json</code> (freeze snapshot <code>docs/cross_effector_wm_3_4/SELECTIONS_FREEZE_34.json</code>). Tables: <code>python3 scripts/v34/analyze34.py</code> → <code>docs/cross_effector_wm_3_4/RESULTS_34.md</code>; report <code>REPORT_34.md</code>; resume commands <code>HANDOFF_34.md</code>; video copies <code>interesting_results/304/</code>.</p>")
    B.append(f'<footer>Built {time.strftime("%Y-%m-%d %H:%M CET")} · commit {commit} · Phase 3.4 · world model W32, controller a1 (Phase 3.3) · simulated, known geometry, no perception, no real robot.</footer>')
    page = '<title>Tool, Grasp, Fixture Selection</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n' + f"<style>{CSS}</style>\n" + '<div class="wrap">\n' + "\n".join(B) + "\n</div>\n" + f"<script>{JS}</script>\n"
    ART.mkdir(parents=True, exist_ok=True); tmp = ART / "page.tmp.html"; tmp.write_text(page); os.replace(tmp, ART / "page.html"); (ART / "files.json").write_text(json.dumps(pg.files, indent=1))
    print("wrote", ART / "page.html", len(pg.files), "files", f"{sum(os.path.getsize(v) for v in pg.files.values()) / 1e6:.1f} MB")


BASELINE_DESC = [
    ("fixed", "the single configuration with the most successes on the 32 development tasks, used for every task."),
    ("objfix", "per object, the configuration with the most development successes on that object's tasks."),
    ("stratfix", "per task type, the configuration with the most development successes on that type."),
    ("wm_univ", "one configuration for every task, chosen by the world model's average predicted score over the development tasks (no outcomes)."),
    ("geo", "same candidates, no learned dynamics: reach of the controller's proposals, grasp stability from screening, pick-up reliability, and whether a wall lies on the side the object must tip to."),
    ("random", "uniform tool, then grasp, then admissible fixture."),
    ("seq", "the world model picks the tool first, then the grasp, then the fixture (9 instead of 24 evaluations).")]

DIAGRAM = """<figure><svg viewBox="0 0 980 190" width="100%" style="max-width:980px;font:14px var(--font-body)" role="img" aria-label="method diagram">
<rect x="4" y="54" width="150" height="72" rx="8" fill="var(--paper)" stroke="var(--line)"/><text x="79" y="84" text-anchor="middle" fill="var(--fg)" font-weight="600">Task</text><text x="79" y="104" text-anchor="middle" fill="var(--mut)">object, start, goal</text>
<rect x="190" y="14" width="330" height="160" rx="10" fill="var(--acc-soft)" stroke="var(--acc)"/><text x="355" y="40" text-anchor="middle" fill="var(--fg)" font-weight="700">Selector (once, before acting)</text>
<text x="206" y="68" fill="var(--fg)">for each admissible (tool, grasp, wall):</text><text x="206" y="90" fill="var(--fg)">• imagine the state after pick-up</text><text x="206" y="112" fill="var(--fg)">• run the controller's own decisions</text><text x="206" y="134" fill="var(--fg)">• roll them out with W32 + release</text><text x="206" y="156" fill="var(--fg)">• score error · spread · slip · pick-up</text>
<rect x="556" y="14" width="270" height="160" rx="10" fill="var(--paper)" stroke="var(--line)"/><text x="691" y="40" text-anchor="middle" fill="var(--fg)" font-weight="700">Executor (same for all)</text>
<text x="572" y="68" fill="var(--fg)">• install the wall (if chosen)</text><text x="572" y="90" fill="var(--fg)">• pick the tool from the nest</text><text x="572" y="112" fill="var(--fg)">• carry it, settle</text><text x="572" y="134" fill="var(--fg)">• Phase 3.3 controller a1</text><text x="572" y="156" fill="var(--fg)">  (unchanged, at most 600 actions)</text>
<rect x="860" y="54" width="114" height="72" rx="8" fill="var(--paper)" stroke="var(--line)"/><text x="917" y="84" text-anchor="middle" fill="var(--fg)" font-weight="600">Outcome</text><text x="917" y="104" text-anchor="middle" fill="var(--mut)">success?</text>
<path d="M154 90 H186 M520 90 H552 M826 90 H856" stroke="var(--fg)" stroke-width="2" marker-end="url(#ar)"/><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="var(--fg)"/></marker></defs></svg>
<figcaption>Selection sits outside a common controller: every selector feeds the same executor, so differences in success come from the chosen resources only.</figcaption></figure>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--status", default="PARTIAL"); ap.add_argument("--sel", default="main"); ap.add_argument("--xfer", default=None); ap.add_argument("--finding", default=""); build(ap.parse_args())
