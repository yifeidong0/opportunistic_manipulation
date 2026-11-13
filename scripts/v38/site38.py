"""Phase 3.8 page: results/phase_3_8/artifact/page.html (+ files.json) from REPORT_38.md, METHOD_38.md, RESULTS_38.md, FAILURES_38.md, the
graph-grid figures, the play documentaries, the world-model video and the Gate C comparison videos. Reuses the Phase 3.4-3.7 page helpers.
  python scripts/v38/site38.py"""
import json, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v36")
import site34, site36
from site34 import Page, md_table, CSS, JS
from site35 import section_md, paras

D = Path("docs/cross_effector_wm_3_8"); RES = Path("results/phase_3_8"); VD = RES / "videos"; A = RES / "artifact"; A.mkdir(parents=True, exist_ok=True); site34.VD = VD; site36.VD = VD
tables = site36.tables


def vid(pg, path, key, cap):
    src = Path(path)
    if not src.exists():
        return f'<p class="muted">Video {escape(key)}: not rendered.</p>'
    parts = pg.S32.web_parts(src); pj = pg.S32.poster(src); pg.files[f"assets/{key}.jpg"] = str(pj)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip() or 0)
    for q in parts:
        pg.files[f"assets/{key}_{q.name}"] = str(q)
    srcs = ",".join(f"assets/{key}_{q.name}" for q in parts)
    return (f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{key}.jpg" data-parts="{srcs}" src="assets/{key}_{parts[0].name}"></video>'
            f'<div class="muted plabel">part 1 / {len(parts)} (plays on)</div><figcaption>{cap} <span class="muted">({dur / 60:.1f} min at 1.0×.)</span></figcaption></figure>')


def grid_gallery(pg):
    """Native-resolution (5,286 x 4,076) JPEG copies (quality 84) of the PNG grid figures for the page size budget; the PNG originals are in interesting_results/308/graph_grids."""
    from PIL import Image
    out = []; G = sorted((RES / "figures" / "grid_full").glob("E_*.png")); J = A / "grid_jpg"; J.mkdir(parents=True, exist_ok=True)
    for f in G:
        m = json.loads(f.with_suffix(".json").read_text()); jp = J / (f.stem + ".jpg")
        if not jp.exists() or jp.stat().st_mtime < f.stat().st_mtime:
            Image.open(f).convert("RGB").save(jp, quality=84, optimize=True)
        pg.files[f"assets/grid_{f.stem}.jpg"] = str(jp)
        out.append(f'<figure class="grid"><a href="assets/grid_{f.stem}.jpg" target="_blank"><img src="assets/grid_{f.stem}.jpg" alt="graph grid {escape(m["ctx"])}" loading="lazy"></a><figcaption>{escape(m["tool"][4:])} · {escape(m["asset"][:34])} · fixture {escape(m["fixture"])} — {m["n_selected"]} of {m["n_entries"]} archived states, {m["edges_direct"]} direct + {m["edges_twohop"]} two-hop edges shown.</figcaption></figure>')
    return '<div class="gallery">' + "".join(out) + "</div>" if out else '<p class="muted">Grid figures: not rendered.</p>'


def build():
    pg = Page(); RP = (D / "REPORT_38.md").read_text(); RM = (D / "RESULTS_38.md").read_text(); MM = (D / "METHOD_38.md").read_text(); FM = (D / "FAILURES_38.md").read_text() if (D / "FAILURES_38.md").exists() else ""
    body = []; add = body.append
    add("<title>Contact Graph Play</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">"); add(f"<style>{CSS} .gallery{{display:grid;grid-template-columns:1fr;gap:18px}} figure.grid img{{width:100%;height:auto;border:1px solid #ccc}}</style><div class=\"wrap\">")
    add("<h1>Diverse contact play, two linked graphs and a geometry-conditioned two-level dynamics model for tool-mounted non-prehensile manipulation over low fixtures</h1>")
    add('<p class="lede">Phase 3.8 of the opportunistic-manipulation project. An xArm7 holds a rigidly mounted everyday tool and must push, pivot or re-pose a free object on a table with no fixture or one fixture no taller than 10 mm. This phase repairs the Phase 3.7 stack — closed-loop pivot primitives, play from diverse validated roots guided by a fine state graph and a contact-primitive graph, a geometry-conditioned tick model and macro model trained on the same executor, and a hierarchical planner — and measures each component against matched controls on a fresh benchmark.</p>')
    st = "PARTIAL — the phase is running" if "IN PROGRESS" in RP[:600] else "final"
    add(f'<p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_8). Status: {st}. Authoritative report: docs/cross_effector_wm_3_8/REPORT_38.md. Every count is given with its denominator; PARTIAL rows carry their pending count.</p>')
    add("<h2>Question and setting</h2>" + paras(section_md(RP, "0.")))
    add("<h2>Answers</h2>" + paras(section_md(RP, "1.")))
    add("<h2>Closure, limitations, next steps</h2>" + paras(section_md(RP, "3.")))
    add("<h2>How play explores: five chronological documentaries (1.0×)</h2><p>Each clip replays the recorded play of one tool–object–fixture context from the collector's own branch shards: the percentage of the charged budget played, every reset as a labelled pause naming the reset target and the reason (new root family, local continuation, global archive reset, model-error bucket), the growing contact graph in the inset, and the last eight distinct visited object configurations as thin wireframes. No frame is staged; branches without a stored shard appear as labelled time jumps.</p>")
    docs_all = sorted((VD / "play").glob("E_*.mp4")); docs_pub = [f for f in docs_all if f.stem in ("E_T2-O10-step-g0", "E_T4-O2-block-g0")]
    for f in docs_pub:
        m = json.loads(f.with_suffix(".json").read_text()); add(vid(pg, f, f"play_{f.stem}", f"{escape(m['tool'][4:])} · {escape(m['asset'][:30])} · fixture {escape(m['fixture'])}: {m['played_ticks']:,} of {m['total_ticks']:,} charged ticks shown, {m['counts']['face']} settled face changes, {m['counts']['resets']} resets, {m['counts']['roots']} roots."))
    add(f'<p class="muted">Two of the five documentaries are published here because of the page size limit (256 MB per version); the other three ({", ".join(escape(f.stem[2:]) for f in docs_all if f not in docs_pub)}) and the full-resolution copies of all five are in interesting_results/308/videos/play/.</p>')
    add("<h2>What the graphs contain: 100 representative configurations per context</h2><p>For each of 20 contexts, 100 archived simulator states chosen as k-means medoids of a state descriptor (roots forced in), laid out so that similar configurations are neighbours; red frames mark roots and reset targets, dashed lines the executed primitive edges between shown states. Every tile is a restored recorded state.</p>" + grid_gallery(pg))
    add("<h2>Collection: five collector arms at matched budget</h2>" + paras(section_md(RM, "3b.")) + tables(section_md(RM, "3b.")) + paras(section_md(RM, "3c.")) + tables(section_md(RM, "3c.")))
    add("<h2>Primitive repeatability (Gate A)</h2>" + paras(section_md(RM, "2.")) + tables(section_md(RM, "2.")))
    add("<h2>Prediction (Gate B): macro model vs the tick model's closed-loop imagination</h2>")
    for h in ("4.", "4.1", "4.2", "4.3", "4.4", "4.4.1", "4.6", "4.7"):
        sec = section_md(RM, h)
        if sec.strip():
            add(paras(sec) + tables(sec))
    wmv = VD / "wm38_final" / "wm38.mp4"
    if wmv.exists():
        add(vid(pg, wmv, "wm38", "Held-out play segments: the simulator's recorded rollout (left), the tick model driving the executor on its own predictions (middle; members as blue wireframes; the arm is not predicted), and the macro model's endpoint keyframe (right; the interval is unmodelled). Sidebar: measured and predicted settled rotation, errors, durations, endpoint types."))
    add("<h2>Control (Gate C): matched planners on the development third</h2>")
    for h in ("5.", "5.0", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6", "5.7", "5.8", "5.9", "6."):
        sec = section_md(RM, h)
        if sec.strip():
            add(paras(sec) + tables(sec))
    for name, cap in (("cmp38r5", "Same development trial under the frozen Phase 3.6 controller, the matched flat v38 planner and the hierarchical planner (round-5 models). Rows where the hierarchy succeeds and the reference fails first, then the reverse, then the rest. Curated order, never a rate."),):
        add(site36.cvideo(pg, name, cap))
    add("<h2>Method as implemented</h2>" + paras(section_md(MM, "1.")) + paras(section_md(MM, "2.")) + paras(section_md(MM, "4.")) + paras(section_md(MM, "5.")))
    if FM:
        add("<h2>Failure taxonomy (generated)</h2>" + md_table(FM, "| controller"))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · records results/phase_3_8 · controllers docs/cross_effector_wm_3_8/CONTROLLERS_38.json · plan PLAN_38.md (frozen 2026-11-12 21:24 CET) · ledger RUN_LOG_38.md</footer></div><script>{JS}</script>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files")


if __name__ == "__main__":
    build()
