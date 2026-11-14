"""Phase 3.8 page: results/phase_3_8/artifact/page.html (+ files.json) from REPORT_38.md, METHOD_38.md, RESULTS_38.md, FAILURES_38.md, the
graph-grid figures, the play documentaries, the world-model video and the Gate C comparison videos. Reuses the Phase 3.4-3.7 page helpers.
  python scripts/v38/site38.py"""
import json, re, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v36")
import site34, site36
from site34 import Page, md_table, CSS, JS, inline, linkify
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


DOC_MAIN = ["E_T6-O12-wall-g0"]; DOC_MEDIA = ["E_T2-O10-step-g0", "E_T3-O15-rail-g0", "E_T4-O2-block-g0"]
URLS = json.loads((D / "ARTIFACT_URLS_38.json").read_text()) if (D / "ARTIFACT_URLS_38.json").exists() else {}


def grid_gallery(pg, limit=None):
    """Native-resolution (5,286 x 4,076) JPEG copies (quality 84) of the PNG grid figures for the page size budget; the PNG originals are in interesting_results/308/graph_grids."""
    from PIL import Image
    out = []; G = sorted((RES / "figures" / "grid_full").glob("E_*.png"))[:limit]; J = RES / "artifact" / "grid_jpg"; J.mkdir(parents=True, exist_ok=True)
    for f in G:
        m = json.loads(f.with_suffix(".json").read_text()); jp = J / (f.stem + ".jpg")
        if not jp.exists() or jp.stat().st_mtime < f.stat().st_mtime:
            Image.open(f).convert("RGB").save(jp, quality=84, optimize=True)
        pg.files[f"assets/grid_{f.stem}.jpg"] = str(jp)
        out.append(f'<figure class="grid"><a href="assets/grid_{f.stem}.jpg" target="_blank"><img src="assets/grid_{f.stem}.jpg" alt="graph grid {escape(m["ctx"])}" loading="lazy"></a><figcaption>{escape(m["tool"][4:])} · {escape(m["asset"][:34])} · fixture {escape(m["fixture"])} — {m["n_selected"]} of {m["n_entries"]} archived states, {m["edges_direct"]} direct + {m["edges_twohop"]} two-hop edges shown.</figcaption></figure>')
    return '<div class="gallery">' + "".join(out) + "</div>" if out else '<p class="muted">Grid figures: not rendered.</p>'


def sect(md, prefix, own=False):
    """(heading text, body) of the first heading whose text starts with prefix; the body runs to the next heading of the same or a higher level,
    so subsections are included once, with their own headings."""
    lines = md.splitlines(); out = []; on = False; lvl = None; title = None
    for l in lines:
        if l.startswith("#"):
            h = l.lstrip("#"); n = len(l) - len(h)
            if on and (own or n <= lvl):
                break
            if not on and h.strip().startswith(prefix):
                on = True; lvl = n; title = h.strip(); continue
        if on:
            out.append(l)
    return title, "\n".join(out)


def split_head(t):
    """Short heading + provenance: a trailing parenthetical that names files, status or run ids is moved to a muted line under the heading."""
    t = t.strip()
    if t.endswith(")"):
        d = 0
        for k in range(len(t) - 1, -1, -1):
            d += {")": 1, "(": -1}.get(t[k], 0)
            if d == 0:
                g = t[k + 1:-1]
                if any(x in g for x in ("results/", ".json", "FINAL", "PARTIAL", "PENDING", "docs/", "found ", ".txt")):
                    return t[:k].rstrip(" ;,"), g
                break
    return t, ""


def hhtml(t, lv):
    a, b = split_head(t); return f"<h{lv}>{inline(escape(a))}</h{lv}>" + (f'<p class="muted prov">{inline(linkify(escape(b)))}</p>' if b else "")


def render(md, base=3):
    """Markdown body -> HTML in document order: headings (### -> h<base>, #### -> h<base+1>), paragraphs, bullet / numbered lists, every table."""
    h = []; buf = []; lst = []; tab = []; ordered = [False]
    cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    def flush():
        nonlocal buf, lst, tab
        if buf:
            h.append(f"<p>{inline(linkify(escape(' '.join(buf))))}</p>"); buf = []
        if lst:
            tg = "ol" if ordered[0] else "ul"; h.append(f"<{tg}>" + "".join(f"<li>{inline(linkify(escape(x)))}</li>" for x in lst) + f"</{tg}>"); lst = []
        if tab:
            t = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{inline(escape(c))}</th>" for c in cells(tab[0])) + "</tr></thead><tbody>"
            for l in tab[2:]:
                t += "<tr>" + "".join(f"<td>{inline(linkify(escape(c)))}</td>" for c in cells(l)) + "</tr>"
            h.append(t + "</tbody></table></div>"); tab = []
    for l in md.splitlines():
        s_ = l.strip()
        if s_.startswith("|"):
            if buf or lst:
                t_ = tab; tab = []; flush(); tab = t_
            tab.append(s_); continue
        if tab:
            flush()
        if s_.startswith("#"):
            flush(); n = len(s_) - len(s_.lstrip("#")); h.append(hhtml(s_.lstrip('#').strip(), min(6, base + n - 3))); continue
        if not s_ or s_.startswith("```"):
            flush(); continue
        m = re.match(r"^(\d+)\. (.*)", s_)
        if s_.startswith("- ") or m:
            if buf:
                flush()
            if lst and ordered[0] != bool(m):
                flush()
            ordered[0] = bool(m); lst.append(m.group(2) if m else s_[2:]); continue
        if lst:
            lst[-1] += " " + s_; continue
        buf.append(s_)
    flush(); return "".join(h)


def block(md, prefix, level=2, own=False):
    t, b = sect(md, prefix, own)
    if t is None:
        return ""
    return hhtml(t, level) + render(b, base=level + 1)


CTRL_NAMES = [("ours36", "Reference — frozen Phase 3.6 controller (W36-G world model + MPC36)", "Observes object, tool and fixture state; predicts tick-level dynamics with the Phase 3.6 world model; samples and ranks short pushes and pivots by imagined goal error; no privileged information."),
              ("hyb38", "Ours (Phase 3.8, promoted) — Phase 3.6 local MPC anchor + uncertainty-gated macro-model contact routes (hyb38)", "Runs the Phase 3.6 local planner with the Phase 3.8 tick model; every 10 ticks it also asks the macro model for the best closed-loop pivot / seat / poke route and executes it only when its imagined goal error beats the local plan by a margin and the ensemble spread is low."),
              ("hyb38_w36", "Control — the same hybrid with the exact Phase 3.6 world model as anchor (hyb38_w36)", "As above, but the local planner keeps the frozen Phase 3.6 world model; isolates the anchor model's contribution."),
              ("ours38_r5", "Hierarchy — macro-model depth-2 search + tick-model refinement (ours38_r5)", "Plans two closed-loop primitives ahead with the macro model, refines the first with the tick model's imagination; the pre-registered Phase 3.8 method."),
              ("flat38_r5", "Matched flat — closed-loop primitives ranked by tick-model imagination (flat38_r5)", "Same proposal pool and executor as the hierarchy, one primitive ahead, ranked by the tick model alone."),
              ("ours38b_s", "Ours38b — the promoted hybrid with wm38b, models trained on fixture-leaning play only (ours38b_s)", "User amendment: same gate and planner as hyb38, tick and macro models trained on the fixture-leaning play round F."),
              ("ours38b_all_s", "Ours38b-all — the promoted hybrid with wm38b-all, all play plus fixture-leaning play (ours38b_all_s)", "Same gate and planner as hyb38, models trained on all previous play plus round F.")]


def key_table():
    """Success counts on the development third straight from the immutable records; a controller is listed only with all 360 records (else PARTIAL n / 360).
    The seed-1 column (eval/dev_s1) shows the second evaluation seed where it was run, with its own record count."""
    dev = [l.strip() for l in open(D / "SMOKE38_DEV_ids.txt") if l.strip()]; M = {t["id"]: t for t in json.loads((D / "MANIFEST_38_full.json").read_text())["trials"]}; rows = []
    for c, name, desc in CTRL_NAMES:
        R = [json.loads(f.read_text()) for f in (Path(f"results/phase_3_8/eval/dev/{c}/{i}.json") for i in dev) if f.exists()]
        if not R:
            continue
        n = len(R); s = sum(bool(r["success"]) for r in R); fa = [r for r in R if M[r["id"]].get("stratum") == "face"]; ya = [r for r in R if M[r["id"]].get("stratum") == "yaw"]; po = [r for r in R if M[r["id"]]["family"] == "reposition"]
        st = "FINAL" if n == len(dev) else f"PARTIAL {n} / {len(dev)}"
        R1 = [json.loads(f.read_text()) for f in (Path(f"results/phase_3_8/eval/dev_s1/{c}/{i}.json") for i in dev) if f.exists()]; s1 = sum(bool(r["success"]) for r in R1)
        c1 = "—" if not R1 else f"{s1} / {len(R1)} ({100 * s1 / len(R1):.1f} %)" + ("" if len(R1) == len(dev) else " PARTIAL")
        rows.append(f"<tr><td><b>{escape(name)}</b><div class=\"muted\">{escape(desc)}</div></td><td>{s} / {n} ({100 * s / n:.1f} %)</td><td>{c1}</td><td>{sum(bool(r['success']) for r in fa)} / {len(fa)}</td><td>{sum(bool(r['success']) for r in ya)} / {len(ya)}</td><td>{sum(bool(r['success']) for r in po)} / {len(po)}</td><td>{sum(r.get('reason') == 'cube_lost' for r in R)}</td><td>{st}</td></tr>")
    return ('<div class="tw"><table><thead><tr><th>controller (one-sentence description)</th><th>success, seed 0</th><th>success, seed 1</th><th>face-change tasks (seed 0)</th><th>yaw tasks (seed 0)</th><th>reposition (seed 0)</th><th>object lost (seed 0)</th><th>status (seed 0)</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def build():
    pg = Page(); RP = (D / "REPORT_38.md").read_text(); RM = (D / "RESULTS_38.md").read_text(); MM = (D / "METHOD_38.md").read_text(); FM = (D / "FAILURES_38.md").read_text() if (D / "FAILURES_38.md").exists() else ""
    body = []; add = body.append
    add("<title>Contact Graph Play</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">"); add(f"<style>{CSS} .gallery{{display:grid;grid-template-columns:1fr;gap:18px}} figure.grid img{{width:100%;height:auto;border:1px solid var(--line)}} ol{{max-width:78ch}} h4{{font-size:1rem;margin:20px 0 6px}} p.prov{{margin:-4px 0 10px;font-size:.82rem}}</style><div class=\"wrap\">")
    add("<h1>Diverse contact play, two linked graphs and a two-level dynamics model for tool-mounted non-prehensile manipulation over low fixtures</h1>")
    add('<p class="lede">Phase 3.8 of the opportunistic-manipulation project. An xArm7 holds a rigidly mounted everyday tool and must push, pivot or re-pose a free object on a table with no fixture or one fixture no taller than 10 mm. This phase rebuilt the contact repertoire (closed-loop pivot primitives), collected play from diverse validated root states guided by two linked graphs, trained a tick-level and a primitive-level dynamics model on the same executor, and tested several planners on a fresh benchmark against the strongest earlier controller.</p>')
    st = "PARTIAL — runs are still in progress; rows marked PARTIAL carry their record count" if "IN PROGRESS" in RP[:900] or "running" in RP[:900] else "final"
    add(f'<p class="pill">Status: {escape(st)}</p><p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_8). Authoritative report: docs/cross_effector_wm_3_8/REPORT_38.md. Every count carries its denominator. Development third only (360 trials); the locked two thirds (673) are untouched and no untouched-test claim is made.</p>')
    add("<h2>Main result: the hybrid with fixture-leaning play ties the frozen Phase 3.6 controller; nothing in Phase 3.8 beats it</h2>")
    add('<div class="finding">On the 360 development trials (identical starts and goals for every controller; seed 0 unless stated), the hybrid controller — the Phase 3.6 local planner plus macro-model contact routes that run only when predicted clearly better with low ensemble spread — succeeds on 243 with models trained on fixture-leaning play (ours38b), exactly as many as the frozen Phase 3.6 controller (243; 21 trials each way). With the earlier models it succeeds on 231 (promoted to ours38 because it beats the pre-registered hierarchy, 214, p 0.021). A second evaluation seed confirms the tie: ours36 236, ours38b 243 (p 0.39); pooled over both seeds +1.0 pp, 95 % CI [−1.7, +3.8], face changes 66 vs 66; the hybrid with the earlier models scores 237 on seed 1, so all three are within evaluation noise of each other (pooled differences ≤ 2.5 pp). Face-change tasks stay at 32–34 of 121 for all of them, while a privileged ranking of the same Phase 3.8 action pool solves 12 of 29 prefix face trials against 9 for Phase 3.6. A pre-registered diagnostic confirms where the gap is: with every candidate route ranked by its simulated outcome (privileged, not deployable), the same hybrid solves 48 of 121 face-change trials against 32 for ours38b (p 0.002), mostly through pivots it otherwise does not choose. The learned route ranking, not the repertoire, is the limit.</div>')
    add(key_table() + '<p class="muted">Face-change tasks require the object to end on a different support face; yaw tasks require an in-plane rotation; reposition tasks require a planar position. "Object lost" = the object left the table or the workspace. Seed 1 changes only the simulator reset seed and the planner random streams; a dash means not run on seed 1. Paired differences, strata, p-values and the two-seed analysis: RESULTS §5.9–5.12 below.</p>')
    add("<h2>Overall qualitative results: the promoted hybrid on 81 development trials</h2>")
    add(pg.video("mos38hyb", "3 × 3 mosaic of the promoted hybrid (hyb38). Panels 1–6: training-split object and tool; panels 7–9: test-split object or tool, which were played goal-free during the development rounds and are therefore not unseen. Per panel six successes, then three failures, distinct real counted episodes dealt round robin over fixture height, object and tool. Curated qualitative evidence; the rate is in the table above."))
    add("<h2>Task and style overview: reorientation, reposition, repose</h2>")
    add(site36.cvideo(pg, "ov38hyb", "The promoted hybrid on one reorientation, one reposition and one repose trial per slot. Top row clean; bottom row the same episode with the simulated tool–object (orange) and fixture–object (green) contact forces in newtons. Per column four successes, then two failures, chosen by a frozen hash order dealt over fixture types; curated, never a rate."))
    add("<h2>Same trials, three controllers</h2>")
    add(site36.cvideo(pg, "cmp38hyb", "The same development trial per row under the frozen Phase 3.6 controller (left), the pre-registered hierarchy (middle) and the promoted hybrid (right). Rows where the hybrid succeeds and Phase 3.6 fails come first (16 such trials exist), then the reverse (28 exist), then the rest. Curated order, never a rate. The round-5 comparison with the matched flat planner is in interesting_results/308/videos/cmp38r5."))
    for pre in ("0.", "1."):
        add(block(RP, pre, 2, own=True))
    add("<h2>Method as implemented</h2>" + "".join(block(MM, p, 3, own=True) for p in ("1.", "2.", "3.", "4.", "5.")))
    add("<h2>How play explores: chronological documentaries (1.0×)</h2><p>Each clip replays the recorded play of one tool–object–fixture context from the collector's own branch shards: the share of the charged budget played, every reset as a labelled pause naming the reset target and the reason (new root family, local continuation, global archive reset, model-error bucket), the growing contact graph in the inset, and the last eight distinct visited object configurations as thin wireframes. No frame is staged; branches without a stored shard appear as labelled time jumps.</p>")
    docs_all = sorted((VD / "play").glob("E_*.mp4")); docs_pub = [f for f in docs_all if f.stem in DOC_MAIN]
    for f in docs_pub:
        m = json.loads(f.with_suffix(".json").read_text()); add(vid(pg, f, f"play_{f.stem}", f"{escape(m['tool'][4:])} · {escape(m['asset'][:30])} · fixture {escape(m['fixture'])}: {m['played_ticks']:,} of {m['total_ticks']:,} charged ticks shown, {m['counts']['face']} settled face changes, {m['counts']['resets']} resets, {m['counts']['roots']} roots."))
    mu = URLS.get("media"); ml = f'<a href="{mu}">companion page</a>' if mu else "companion page (link added when published)"
    add(f'<p class="muted">One of the five documentaries is shown here; three more ({", ".join(escape(f.stem[2:]) for f in docs_all if f.stem in DOC_MEDIA)}) and the twenty graph-grid figures are on the {ml}, because one page version is limited to 256 MB. The fifth ({", ".join(escape(f.stem[2:]) for f in docs_all if f.stem not in DOC_MAIN + DOC_MEDIA)}) and full-resolution copies of all five are in interesting_results/308/videos/play/.</p>')
    add(f"<h2>What the graphs contain: 100 representative configurations per context</h2><p>For each of 20 contexts, 100 archived simulator states chosen as k-means medoids of a state descriptor (roots forced in), laid out so that similar configurations are neighbours; red frames mark roots and reset targets, dashed lines the executed primitive edges between shown states. Every tile is a restored recorded state. All twenty figures are on the {ml}; one is shown here.</p>" + grid_gallery(pg, limit=1))
    add("<h2>Collection: collector arms at matched budget</h2>")
    for pre in ("3.", "3b.", "3c."):
        add(block(RM, pre, 3, own=True))
    add(block(RM, "3d", 3))
    add(block(RM, "2.", 2, own=True))
    add("<h2>Prediction (Gate B): macro model vs the tick model's closed-loop imagination</h2>")
    add(block(RM, "4.", 3, own=True))
    for pre in ("4.1", "4.2", "4.3", "4.4", "4.6", "4.7", "4.8", "4.9"):
        add(block(RM, pre, 3))
    wmv = VD / "wm38_final" / "wm38.mp4"
    if wmv.exists():
        add(vid(pg, wmv, "wm38", "Held-out play segments: the simulator's recorded rollout (left), the tick model driving the executor on its own predictions (middle; members as blue wireframes; the arm is not predicted), and the macro model's endpoint keyframe (right; the interval is unmodelled). Sidebar: measured and predicted settled rotation, errors, durations, endpoint types."))
    add("<h2>Control (Gate C): matched planners on the development third</h2>")
    add(block(RM, "5.", 3, own=True))
    for pre in ("5.0", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6", "5.7", "5.8", "5.9", "5.10", "5.10b", "5.10c", "5.11", "5.11b", "5.11c", "5.12", "5.13", "5.14", "5.15"):
        add(block(RM, pre, 3))
    add(site36.cvideo(pg, "cmp38b", "The same 72-trial-prefix trial under the frozen Phase 3.6 controller (left), the promoted hybrid with the earlier models (middle) and the hybrid with the fixture-leaning models wm38b (right). Rows: all five prefix trials where wm38b succeeds and Phase 3.6 fails, then all four of the reverse, then three others in hash order. Curated order, never a rate."))
    add(block(RM, "6.", 2, own=True))
    if FM:
        add("<h2>Failure taxonomy (generated from the records)</h2>" + render(FM.split("\n", 2)[2] if FM.startswith("#") else FM))
    add(block(RP, "3.", 2, own=True))
    add("<h2>Reproduction</h2><p>Every evaluation record, model checkpoint and play shard is under results/phase_3_8 (records are immutable once written). Resume commands for every running job are in docs/cross_effector_wm_3_8/HANDOFF_38.md; the ledger with commands, budgets and timestamps is RUN_LOG_38.md; controller definitions are CONTROLLERS_38.json; the frozen plan is PLAN_38.md.</p>")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · records results/phase_3_8 · controllers docs/cross_effector_wm_3_8/CONTROLLERS_38.json · plan PLAN_38.md (frozen 2026-11-12 21:24 CET) · ledger RUN_LOG_38.md · development third SMOKE38_DEV (360), seed 0; seed 1 for ours36, ours38b_s and hyb38</footer></div><script>{JS}</script>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); tot = sum(Path(v).stat().st_size for v in pg.files.values())
    print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files,", round(tot / 1e6, 1), "MB of assets")


def build_media():
    """Companion page (size limit): the twenty graph-grid figures and three play documentaries, linked from the main page."""
    pg = Page(); M = RES / "artifact_media"; M.mkdir(parents=True, exist_ok=True); body = []; add = body.append; mu = URLS.get("main")
    add("<title>Contact Graph Play Media</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">"); add(f"<style>{CSS} .gallery{{display:grid;grid-template-columns:1fr;gap:18px}} figure.grid img{{width:100%;height:auto;border:1px solid var(--line)}}</style><div class=\"wrap\">")
    add("<h1>Contact graph play: what the collector visited</h1>")
    add(f'<p class="lede">Companion to the Phase 3.8 results page{f" (<a href={chr(34)}{mu}{chr(34)}>main page</a>)" if mu else ""}. An xArm7 with a rigidly mounted tool plays goal-free with an object on a table with no fixture or one low fixture. The coupled two-graph collector chooses where to reset (new root family, local continuation, global archive state, model-error bucket) and which closed-loop primitive to try. These figures and videos show what that collection actually visited.</p>')
    add("<h2>100 representative configurations per context</h2><p>For each of 20 tool–object–fixture contexts: 100 archived simulator states chosen as k-means medoids of a state descriptor (roots forced in), laid out so that similar configurations are neighbours. Red frames mark roots and reset targets; dashed lines are executed primitive edges between shown states. Every tile is a restored recorded state. Click a figure for full resolution (5,286 × 4,076).</p>" + grid_gallery(pg))
    add("<h2>Chronological play documentaries (1.0×)</h2><p>Each clip replays the recorded play of one context from the collector's branch shards: the share of the charged budget played, every reset as a labelled pause naming the target and the reason, the growing contact graph in the inset, and the last eight distinct visited object configurations as thin wireframes. No frame is staged; branches without a stored shard appear as labelled time jumps.</p>")
    for f in sorted((VD / "play").glob("E_*.mp4")):
        if f.stem in DOC_MEDIA:
            m = json.loads(f.with_suffix(".json").read_text()); add(vid(pg, f, f"play_{f.stem}", f"{escape(m['tool'][4:])} · {escape(m['asset'][:30])} · fixture {escape(m['fixture'])}: {m['played_ticks']:,} of {m['total_ticks']:,} charged ticks shown, {m['counts']['face']} settled face changes, {m['counts']['resets']} resets, {m['counts']['roots']} roots."))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · play records results/phase_3_8/play/E · figures scripts/v38/gridfig38.py · documentaries scripts/v38/playvid38.py · full-resolution copies interesting_results/308</footer></div><script>{JS}</script>')
    (M / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(M / "files.json", "w"), indent=1); tot = sum(Path(v).stat().st_size for v in pg.files.values())
    print("media page", (M / "page.html").stat().st_size, "bytes,", len(pg.files), "files,", round(tot / 1e6, 1), "MB of assets")


if __name__ == "__main__":
    build_media() if len(sys.argv) > 1 and sys.argv[1] == "media" else build()
