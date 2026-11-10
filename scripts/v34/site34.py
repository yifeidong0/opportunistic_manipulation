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


def build(a):
    pg = Page(); summ = json.load(open(RES / "summary_34.json")) if (RES / "summary_34.json").exists() else {}; md = (D4 / "RESULTS_34.md").read_text()
    SEL = json.load(open(RES / f"selections_{a.sel}.json")) if (RES / f"selections_{a.sel}.json").exists() else None; Tm = {t["id"]: t for t in tasks()}; Ot = load_outcomes("test"); Od = load_outcomes("dev")
    rep = (D4 / "REPORT_34.md").read_text(); lede = rep.split("## 1.")[0].split("\n\n", 2)[-1].strip() if "## 1." in rep else ""
    tst = summ.get("test", {}); n_t = tst.get("n_tasks", 0); B = []
    B.append(f'<h1>Choosing the tool, the grasp and the fixture with a learned world model</h1><p class="lede">Phase 3.4 of the cross-effector world-model project. A robot arm holds a tool by friction and must turn, move or re-pose an object on a table. The controller from Phase 3.3 stays fixed; the only new decision is which tool, which grasp on it and which wall (or none) to use, chosen once before the episode by imagining the outcome with the learned dynamics model.</p><span class="pill">{escape(a.status)}</span>')
    if a.finding:
        B.append(f'<div class="finding">{inline(escape(a.finding))}</div>')
    # setup
    B.append("<h2>The decision: tool × grasp × fixture</h2><p>Each task is an object, a start pose and a goal (reposition, yaw reorientation, a change of the face it rests on, or a joint pose goal; 30° / 3 cm, held three settled ticks, tool still held). The catalog offers 4 tools × 2 grasps × 3 fixture options = 24 configurations; walls that would overlap the goal or block a position goal's corridor are removed by geometry before anything runs.</p>")
    B.append('<div class="grid2">' + pg.img(FIG / "catalog_grasps.png", "tool and grasp catalog", "The eight tool-grasp choices, each physically re-acquired from the nest and carried to the ready pose. Grasp (a) = handle family, (b) = other family (exposes both ends or the other end). Red frames: grasp families never seen in the world model's training play. The spatula's mid grasp :009 failed acquisition in 6 of 12 earlier trials; both selectors receive that reliability prior.") + pg.img(FIG / "fixture_options.png", "fixture options", "The three fixture options for one development task: none, a wall on the far (+x) side, a wall on the −y side; 1 cm from the object, moved out just enough to clear the goal pose. Installed by the experimenter before the episode (external setup, not a robot action).") + "</div>")
    # method
    B.append("""<h2>Method at a glance</h2><figure><svg viewBox="0 0 980 190" width="100%" style="max-width:980px;font:14px var(--font-body)" role="img" aria-label="method diagram">
<rect x="4" y="54" width="150" height="72" rx="8" fill="var(--paper)" stroke="var(--line)"/><text x="79" y="84" text-anchor="middle" fill="var(--fg)" font-weight="600">Task</text><text x="79" y="104" text-anchor="middle" fill="var(--mut)">object, start, goal</text>
<rect x="190" y="14" width="330" height="160" rx="10" fill="var(--acc-soft)" stroke="var(--acc)"/><text x="355" y="40" text-anchor="middle" fill="var(--fg)" font-weight="700">Selector (once, before acting)</text>
<text x="206" y="68" fill="var(--fg)">for each admissible (tool, grasp, wall):</text><text x="206" y="90" fill="var(--fg)">• imagine the post-pickup state</text><text x="206" y="112" fill="var(--fg)">• run the controller's first decision</text><text x="206" y="134" fill="var(--fg)">• roll it out with W32 + release tail</text><text x="206" y="156" fill="var(--fg)">• score goal error · risk · slip · pickup</text>
<rect x="556" y="14" width="270" height="160" rx="10" fill="var(--paper)" stroke="var(--line)"/><text x="691" y="40" text-anchor="middle" fill="var(--fg)" font-weight="700">Executor (same for all)</text>
<text x="572" y="68" fill="var(--fg)">• install wall (if chosen)</text><text x="572" y="90" fill="var(--fg)">• pick the tool from the nest</text><text x="572" y="112" fill="var(--fg)">• carry it, settle</text><text x="572" y="134" fill="var(--fg)">• Phase 3.3 controller a1</text><text x="572" y="156" fill="var(--fg)">  (unchanged, ≤ 600 actions)</text>
<rect x="860" y="54" width="114" height="72" rx="8" fill="var(--paper)" stroke="var(--line)"/><text x="917" y="84" text-anchor="middle" fill="var(--fg)" font-weight="600">Outcome</text><text x="917" y="104" text-anchor="middle" fill="var(--mut)">success?</text>
<path d="M154 90 H186 M520 90 H552 M826 90 H856" stroke="var(--fg)" stroke-width="2" marker-end="url(#ar)"/><defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="var(--fg)"/></marker></defs></svg>
<figcaption>Selection sits outside a common manipulation controller: every compared selector feeds the same executor, so differences in success come from the chosen resources only.</figcaption></figure>""")
    B.append("<p>Compared selectors (all use the same executor and controller):</p><ul>" + "".join(f"<li><b>{escape(NAMES[k])}</b> — {escape(v)}</li>" for k, v in [
        ("wm_TGF", "imagines every admissible configuration with W32 and picks the lowest predicted normalised goal error after the first primitive and release (plus ensemble spread, predicted tool slip, and the grasp's pickup reliability); no simulator dynamics."),
        ("fixed", "the single configuration with the most successes on the 32 development tasks, used for every task."),
        ("objfix", "per object, the configuration with the most development successes on that object's tasks."),
        ("stratfix", "per task type, the configuration with the most development successes on that type."),
        ("geo", "same candidates, no learned dynamics: how many of the controller's proposals the arm can reach, grasp stability from screening, pickup reliability, and whether a wall lies on the side the object must tip to."),
        ("random", "uniform tool, then grasp, then admissible fixture, seeded by the task."),
        ("seq", "the world model picks the tool first (reference grasp, reference fixture), then the grasp, then the fixture: 9 instead of 24 evaluations.")]) + "</ul>")
    # key result
    if tst:
        order = ["wm_TGF", "geo", "seq", "objfix", "stratfix", "fixed", "random"]; rows = []
        for k in order:
            if k in tst:
                v = tst[k]; lo, hi = wilson(v["k"], v["n"]); rows.append((NAMES[k].replace(" (ours)", "") + (" (ours)" if k == "wm_TGF" else ""), 100 * v["k"] / v["n"], lo, hi, k == "wm_TGF"))
        B.append(f"<h2>Key result: end-to-end success on {n_t} test tasks</h2>" + svg34.bars(rows, f"End-to-end success, same {n_t} test tasks, 95 % Wilson intervals") + "<p class='muted'>End-to-end: pickup and carry failures, drops, lost objects, timeouts and workspace stops all count as failures; denominator = requested eligible test tasks. Paired differences against the universal fixed configuration (task bootstrap and object-clustered bootstrap) are in the table.</p>" + md_table(md, "| selector | end-to-end success"))
        B.append(pg.video("ours", "<b>Overall rollouts of the world-model selector (tool + grasp + fixture) on test tasks.</b> Each panel cycles through tools and task types; the sidebar names the configuration the model chose, the goal and current orientation, simulated finger-tool force, tool slip and the measured outcome. Per panel the first two thirds are successes, the rest failures."))
    # which tool and grasp
    if SEL:
        P = {t: s for t, s in SEL["per_task"].items() if all(exec_id(t, c) in Ot for c in s.values())}
        fr = Counter(BYID[s["wm_TGF"]]["tool"] for s in P.values()); fg = Counter(BYID[s["wm_TGF"]]["grasp_id"] for s in P.values()); ff = Counter(BYID[s["wm_TGF"]]["fixture"] for s in P.values())
        B.append("<h2>Which tool and grasp does the world model pick?</h2><p>Chosen tools: " + ", ".join(f"<b>{TN[t]}</b> {n}" for t, n in fr.most_common()) + "; grasps: " + ", ".join(f"{g.split(':')[0][4:]} :{g.split(':')[1]} {n}" for g, n in fg.most_common()) + "; fixtures: " + ", ".join(f"{FIXN[f]} {n}" for f, n in ff.most_common()) + f". Universal fixed configuration (best on development): <b>{escape(cname(SEL['univ']))}</b>.</p>")
        B.append(best_tool_section(pg, summ, SEL, Ot, Tm))
        B.append("<h3>Every test choice of the world-model selector</h3>" + choice_grid(P, SEL, Ot, Tm) + "<p class='muted'>✓ / ✗ = measured end-to-end outcome of that episode.</p>")
        B.append(pg.video("ranking", "<b>One development task per slot, its configurations in the world model's order.</b> Panel k shows the configuration ranked k-th for that task (frozen score); reading a row left to right, top to bottom shows whether success concentrates at the top of the ranking."))
    B.append(md_table(md, "| configuration | success"))
    # decomposition and specialisation
    if tst:
        B.append("<h2>Which choice matters: the eight-arm decomposition</h2><p>The world model selects inside nested candidate sets around the universal fixed configuration: only the tool (T), only the grasp (G), only the fixture (F), pairs, or all three.</p>" + md_table(md, "| arm | success"))
        B.append("<h2>Same task, different selectors</h2>" + pg.video("compare", "<b>Three test tasks per slot (rows); columns: universal fixed configuration, geometry selector, world-model selector.</b> Tasks where the world model's choice succeeds and the fixed one fails come first, then the reverse, then the rest."))
        B.append("<h3>By task type</h3>" + md_table(md, "| stratum | n |") + "<h3>By object</h3>" + md_table(md, "| object | n |"))
        B.append("<h2>When the world model installs a wall</h2>" + pg.video("fixture", "<b>Episodes in which a world-model arm chose a wall.</b> Simulated tool-object (orange) and fixture-object (green) contact forces are drawn; the fixture is claimed as used only where the record shows fixture-object contact."))
        B.append("<h3>Failure taxonomy per selector</h3>" + md_table(md, "| selector | success | timeout"))
    # dev diagnostics
    B.append("<h2>Development diagnostics: opportunity, ranking, ceiling</h2><p>On the 32 development tasks every admissible configuration was executed once (crossed matrix).</p>" + md_table(md, "| stratum | tasks | oracle") + md_table(md, "| variant | tasks scored"))
    if (FIG / "dev_matrix.svg").exists():
        B.append(f'<figure>{(FIG / "dev_matrix.svg").read_text()}<figcaption class="legend">Development crossed matrix: rows = tasks, columns = configurations.<span style="background:var(--ok)"></span>success<span style="background:var(--bad)"></span>failure<span style="background:var(--na)"></span>wall inadmissible · ● world model\'s first choice (frozen score) · ◆ universal fixed configuration.</figcaption></figure>')
    if a.xfer and "transfer" in summ:
        B.append("<h2>Objects outside the world model's training</h2>" + md_table(md.split("## Transfer comparison")[1] if "## Transfer comparison" in md else "", "| selector | end-to-end success") + pg.video("transfer", "<b>World-model selector on objects never seen in W32 training.</b>"))
    lim = rep.split("## 4.")[1].split("## 5.")[0] if "## 4." in rep else ""; nxt = rep.split("## 5.")[1] if "## 5." in rep else ""
    if lim:
        B.append("<h2>Failures and limits</h2>" + "".join(f"<p>{inline(escape(x.strip()))}</p>" for x in lim.split("\n\n")[1:] if x.strip()))
    if nxt:
        B.append("<h2>Next</h2>" + "".join(f"<p>{inline(escape(x.strip()))}</p>" for x in nxt.split("\n\n")[1:] if x.strip()))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    B.append(f'<h2>Reproduction</h2><p>Records: <code>results/phase_3_4/eval/&lt;set&gt;/physical/&lt;task&gt;__&lt;tool&gt;-&lt;grasp&gt;-&lt;fixture&gt;.json</code> (one per executed episode, shared by every selector that picks it). Scores: <code>results/phase_3_4/scores/r0/</code>. Selections: <code>results/phase_3_4/selections_{a.sel}.json</code>. Tables: <code>python scripts/v34/analyze34.py</code> → <code>docs/cross_effector_wm_3_4/RESULTS_34.md</code>. Report: <code>docs/cross_effector_wm_3_4/REPORT_34.md</code>; resume commands: <code>HANDOFF_34.md</code>. Video copies: <code>interesting_results/304/</code>.</p>')
    B.append(f'<footer>Built {time.strftime("%Y-%m-%d %H:%M CET")} · commit {commit} · Phase 3.4 · W32 world model, controller a1 (Phase 3.3) · simulated (ManiSkill3 / SAPIEN), known geometry, no perception, no real robot.</footer>')
    page = f'<title>Tool, Grasp, Fixture Selection</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>{CSS}</style>\n<div class="wrap">\n' + "\n".join(B) + f'\n</div>\n<script>{JS}</script>\n'
    ART.mkdir(parents=True, exist_ok=True); tmp = ART / "page.tmp.html"; tmp.write_text(page); os.replace(tmp, ART / "page.html"); (ART / "files.json").write_text(json.dumps(pg.files, indent=1))
    print("wrote", ART / "page.html", len(pg.files), "files", f"{sum(os.path.getsize(v) for v in pg.files.values()) / 1e6:.1f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--status", default="PARTIAL"); ap.add_argument("--sel", default="main"); ap.add_argument("--xfer", default=None); ap.add_argument("--finding", default=""); build(ap.parse_args())
