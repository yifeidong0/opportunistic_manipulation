"""Phase 3.3 artifact page: results/phase_3_3/artifact/page.html + files.json from docs/cross_effector_wm_3_3/REPORT_33.md (authoritative text),
RESULTS_33.md (tables auto-built by scripts/v33/page33.py) and the videos in results/phase_3_3/videos at native resolution (long videos as
stream-copied parts <= 15 MB; helpers shared with scripts/v32/site32.py).
  python scripts/v33/site33.py "<status line>" """
import json, os, re, subprocess, sys, time
from pathlib import Path

sys.argv = sys.argv[:2]; HERE = Path(__file__).resolve()
import importlib.util
spec = importlib.util.spec_from_file_location("site32", HERE.parents[1] / "v32" / "site32.py"); S32 = importlib.util.module_from_spec(spec); spec.loader.exec_module(S32)
D = Path("docs/cross_effector_wm_3_3"); VD = Path("results/phase_3_3/videos"); ART = Path("results/phase_3_3/artifact"); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET")
COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
CAP = {
    "mosaic": "Overall rollouts of the Phase 3.3 method (a1) on the Phase 3.2 benchmark, physical grasp, original speed (1.0×). 3×3 without blank panels (CLAUDE.md 2026-11-09): panels 1-6 (top two rows) seen grasps, panels 7-9 (bottom row) held-out grasp families; task types mixed inside every panel, tools dealt round robin; first two thirds of every panel successes, last third failures (curated qualitative evidence, never a rate). 26 synchronised slots (an episode that ends early holds its last frame), 0.4 s white separators, 234 distinct trials. Sidebar: goal and current orientation, task, object, tool, grasp, constraint, simulated finger–tool force and in-hand slip.",
    "compare": "Same benchmark trials, left the Phase 3.2 method, right the Phase 3.3 method (same scene, grasp and saved-state procedure). First the trials only the Phase 3.3 method solves, then the trials only the Phase 3.2 method solves (regressions shown honestly). 1.0×, synchronised slots.",
    "arcfix_dev": "Development trials (not the benchmark), left the Phase 3.2 method with the TCP-rotated arc, right the same controller with the contact-point arc fix (a1), same trial. Three trials where the fix changed the outcome or the motion, and one face-change trial that both fail (a flat board that side pushes only slide).",
    "fixture_attempts_dev": "Development trials (not the benchmark): the fixture-exploiting combination F1 (arc fix + servo + follow-through + fixture affordance proposals + depth-2 lookahead + face subgoal), not adopted. Left: channel fixture, 17 fixture moves, no face change within 60 s; right: rail fixture, 13 fixture moves, ends in a tool drop. Fixture pushes load the grip and the drive-then-tip sequence rarely completes.",
    "wm_tool_object_prediction": "World model W32 (unchanged in Phase 3.3) free-running against the simulator on validation play windows (from Phase 3.2).",
}
PLACE = {"## 3. Key result": ["compare"], "## 2. Method": ["arcfix_dev"], "## 4. What else was tried": ["fixture_attempts_dev", "wm_tool_object_prediction"]}
OPEN = ["mosaic", "compare"]


def build():
    rep = (D / "REPORT_33.md").read_text(); md = (D / "RESULTS_33.md").read_text(); files = {}; placed = set(); out = []

    def vid(key):
        src = VD / f"{key}.mp4"
        if not src.exists():
            return f'<p class="muted">Video {key}: not rendered yet.</p>'
        w = S32.web(src) if key not in OPEN else None
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip() or 0); pj = S32.poster(src); files[f"assets/{key}.jpg"] = str(pj)
        if w is None:
            parts = S32.web_parts(src)
            for q in parts:
                files[f"assets/{key}_{q.name}"] = str(q)
            srcs = ",".join(f"assets/{key}_{q.name}" for q in parts)
            return f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{key}.jpg" data-parts="{srcs}" src="assets/{key}_{parts[0].name}"></video><div class="muted plabel">part 1 / {len(parts)} (plays on; each part is a few minutes of one continuous video)</div><figcaption><b>{key}</b> ({dur / 60:.1f} min, {len(parts)} sequential parts) · {CAP.get(key, "")}</figcaption></figure>'
        files[f"assets/{key}.mp4"] = str(w)
        return f'<figure class="video"><video controls preload="metadata" playsinline poster="assets/{key}.jpg" src="assets/{key}.mp4"></video><figcaption><b>{key}</b> ({dur / 60:.1f} min) · {CAP.get(key, "")}</figcaption></figure>'

    def render(text, skip_status=False):
        buf = []
        for line in text.splitlines():
            line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if line.startswith("|"):
                buf.append(line); continue
            if buf:
                out.append(S32_table("\n".join(buf))); buf = []
            if line.startswith("# "):
                continue
            if line.startswith("## ") or line.startswith("### "):
                lvl = 2 if line.startswith("## ") else 3; t = re.sub(r"^\d+\. ", "", line[lvl + 1:]); out.append(f"<h{lvl}>{t}</h{lvl}>")
                for key, vids in PLACE.items():
                    if line.startswith(key) and key not in placed:
                        placed.add(key); out.extend(vid(v) for v in vids)
            elif line.startswith("- "):
                out.append(f"<p class='li'>• {line[2:]}</p>")
            elif re.match(r"^\d+\. ", line):
                out.append(f"<p class='li'>{line}</p>")
            elif line.startswith("Updated "):
                if not skip_status:
                    out.append(f'<p class="muted">{line}</p>')
            elif line.strip():
                out.append(f"<p>{line}</p>")
        if buf:
            out.append(S32_table("\n".join(buf)))

    def S32_table(block):
        L = [l for l in block.strip().splitlines() if l.startswith("|")]; cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
        h = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cells(L[0])) + "</tr></thead><tbody>"
        for l in L[2:]:
            h += "<tr>" + "".join(f"<td>{c}</td>" for c in cells(l)) + "</tr>"
        return h + "</tbody></table></div>"

    sec = re.split(r"(?m)^(?=## )", rep); head = [x for x in sec if re.match(r"## [123]\.", x)]; tail = [x for x in sec if re.match(r"## [4-9]\.", x)]
    render(rep.split("\n## ")[0]); render("".join(head))
    out.append("<h2>Overall rollouts of the Phase 3.3 method</h2>"); out.append(vid("mosaic"))
    render("".join(tail)); out.append("<h2>Detailed results (auto-built from the trial records)</h2>"); render(md, skip_status=True)
    body = "\n".join(out); parts = re.split(r"(<[^>]+>)", body)
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`]+?)`", r"<code>\1</code>", t); parts[j] = re.sub(r"(?<![\w/.])_([^_\n<>]{3,}?)_(?![\w])", r"<i>\1</i>", t)
    body = "".join(parts); css = Path("results/phase_2_15b/artifact/page.html").read_text().split("<style>")[1].split("</style>")[0]
    page = f"""<title>Held-Tool Exploration Night</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}
.li{{margin:.25rem 0 .25rem 1rem}}</style>
<div class="wrap">
<h1>Pushing physically held tools toward 80 %: one night of exploration, one bug fix, and what did not help</h1>
<p class="lede">Phase 3.3 starts from the Phase 3.2 method (learned world model W32 + goal-conditioned MPC, tools held only by pad friction) and searches for general improvements on a development set disjoint from the benchmark, then tests the best on the full Phase 3.2 benchmark (1,176 trials, physical grasp) paired against the Phase 3.2 records.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · Phase 3.3 (branch nov_5_contact_graph_2_13) · full-resolution videos and panels: interesting_results/303</footer>
</div>
<script>
document.querySelectorAll('video.playlist').forEach(function(v){{var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){{if(i+1<parts.length){{i+=1;v.src=parts[i];lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}}}});}});
</script>"""
    ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); tot = sum(os.path.getsize(v) for v in files.values()); print("wrote", ART / "page.html", len(files), "files", f"{tot / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
