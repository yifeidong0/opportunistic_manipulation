"""Phase 3.2 artifact page: results/phase_3_2/artifact/page.html + files.json from docs/cross_effector_wm_3_2/RESULTS_32.md (scripts/v32/page32.py), the
per-tool grasp-synthesis figures and the videos in results/phase_3_2/videos, all at native resolution (long videos as stream-copied parts <= 15 MB).
  python scripts/v32/site32.py "<status line>" """
import json, os, re, subprocess, sys, time
from pathlib import Path

D = Path("docs/cross_effector_wm_3_2"); VD = Path("results/phase_3_2/videos"); ART = Path("results/phase_3_2/artifact"); FIG = Path("results/phase_3_2/figures"); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET")
COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
CAP = {
    "mosaic_physical": "Overall rollouts, PHYSICAL grasp (the tool is a free rigid body held only by pad friction; it can slip and drop). 3×3: rows reorientation / reposition / repose; columns seen grasps exposing the conventional end / seen grasps exposing the other end or both ends / held-out grasp families. Tools cycle in every panel; same pair ids and slot timing as the frozen mosaic below; original speed (1.0×); curated selection with failures, never a rate.",
    "mosaic_frozen": "Overall rollouts, FROZEN tool (ablation: the same tool locked to the gripper at the same post-transport pose; no slip, no drop). Same trials and timing as the physical mosaic above.",
    "affordance_ends": "Same tool category, two different ends: left = a grasp that exposes the conventional working end (e.g. spoon bowl, screwdriver tip), right = a grasp that exposes the other end (e.g. the spoon used by its handle end). Physical grasp, real evaluation episodes, original speed.",
    "wm_tool_object_prediction": "W32 free-running prediction (outlines) against the simulator (solid) on validation play windows: object (green), tool-in-hand pose (orange), constant-relative baseline (blue).",
}
PLACE = {"## 3. World model": ["wm_tool_object_prediction"], "### By grasp family": ["affordance_ends"]}
OPEN = ["mosaic_physical", "mosaic_frozen"]
EXTERNAL = json.loads(os.environ.get("P32_EXTERNAL", "{}"))


def web(src: Path):
    """Native resolution and quality (CLAUDE.md video-resolution standard, 2026-11-08): the original file itself when it fits the 15 MB limit."""
    return src if src.stat().st_size <= 15e6 else None


def web_lowres_unused(src: Path):
    """Web copy <= 15 MB; returns the path or None."""
    out = src.with_name(src.stem + "_web.mp4")
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out if out.stat().st_size <= 15e6 else None
    for w, crf in ((960, 24), (960, 30), (640, 33), (640, 38)):
        tmp = out.with_suffix(".tmp.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "4", "-i", str(src), "-vf", f"scale={w}:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "veryfast", "-movflags", "+faststart", "-an", str(tmp)], check=True); os.replace(tmp, out)
        if out.stat().st_size <= 15e6:
            return out
    return None


def web_parts(src: Path, seg_s=200):
    """Long video -> sequential parts by stream copy at keyframes (native resolution, original quality), each <= 15 MB (seg_s shrinks if needed)."""
    d = src.with_name(src.stem + "_parts"); done = d / "done.txt"
    if done.exists() and done.stat().st_mtime >= src.stat().st_mtime and "copy" in done.read_text():
        return sorted(d.glob("part_*.mp4"))
    for seg in (seg_s, 150, 100, 60):
        if d.exists():
            for f in d.glob("*"):
                f.unlink()
        d.mkdir(exist_ok=True); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c", "copy", "-an", "-f", "segment", "-segment_time", str(seg), "-reset_timestamps", "1", "-segment_format_options", "movflags=+faststart", str(d / "part_%03d.mp4")], check=True)
        parts = sorted(d.glob("part_*.mp4"))
        if parts and max(f.stat().st_size for f in parts) <= 15e6:
            done.write_text(f"copy seg {seg}\n"); return parts
    return []


def web_parts_lowres_unused(src: Path, seg_s=240):
    """Long video -> sequential parts for the page (each <= 15 MB): 960 px wide, crf 28; re-encoded at crf 32 if a part is too large. Returns the list of parts."""
    d = src.with_name(src.stem + "_parts"); done = d / "done.txt"
    if done.exists() and done.stat().st_mtime >= src.stat().st_mtime:
        return sorted(d.glob("part_*.mp4"))
    for crf in (28, 32, 36):
        if d.exists():
            for f in d.glob("*"):
                f.unlink()
        d.mkdir(exist_ok=True); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", "4", "-i", str(src), "-vf", "scale=960:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "veryfast", "-g", "60", "-an", "-f", "segment", "-segment_time", str(seg_s), "-reset_timestamps", "1", "-movflags", "+faststart", str(d / "part_%03d.mp4")], check=True)
        parts = sorted(d.glob("part_*.mp4"))
        if parts and max(f.stat().st_size for f in parts) <= 15e6:
            done.write_text(f"crf {crf}\n"); return parts
    return []


def poster(src: Path):
    out = src.with_suffix(".jpg")
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "2", "-i", str(src), "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    return out


def build():
    md = (D / "RESULTS_32.md").read_text(); files = {}; placed = set()

    def vid(key):
        src = VD / f"{key}.mp4"
        if not src.exists():
            return f'<p class="muted">Video {key}: not rendered yet.</p>'
        w = web(src) if key not in OPEN else None                                     # originals (native resolution); long videos as stream-copied parts
        if w is None:
            parts = web_parts(src)
            if not parts:
                return f'<p class="muted">{key}.mp4 ({src.stat().st_size / 1e6:.0f} MB) exceeds the page limit even after compression; the file is in interesting_results/31.</p>'
            for q in parts:
                files[f"assets/{key}_{q.name}"] = str(q)
            pj = poster(src); files[f"assets/{pj.name}"] = str(pj); dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip(); srcs = ",".join(f"assets/{key}_{q.name}" for q in parts)
            return f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{pj.name}" data-parts="{srcs}" src="assets/{key}_{parts[0].name}"></video><div class="muted plabel">part 1 / {len(parts)} (plays on; each part is a few minutes of one continuous video)</div><figcaption><b>{key}</b> ({float(dur or 0) / 60:.1f} min, {len(parts)} sequential parts) · {CAP.get(key, "")}</figcaption></figure>'
        files[f"assets/{w.name}"] = str(w); pj = poster(src); files[f"assets/{pj.name}"] = str(pj); dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
        return f'<figure class="video"><video controls preload="metadata" playsinline poster="assets/{pj.name}" src="assets/{w.name}"></video><figcaption><b>{key}</b> ({float(dur or 0) / 60:.1f} min) · {CAP.get(key, "")}</figcaption></figure>'

    def fig(key, cap):
        src = VD / f"{key}.png"
        if not src.exists():
            return f'<p class="muted">Figure {key}: not available.</p>'
        files[f"assets/{src.name}"] = str(src); return f'<figure><img src="assets/{src.name}" alt="{key}"><figcaption>{cap}</figcaption></figure>'

    def table(block):
        L = [l for l in block.strip().splitlines() if l.startswith("|")]; cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
        h = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cells(L[0])) + "</tr></thead><tbody>"
        for l in L[2:]:
            h += "<tr>" + "".join(f"<td>{c}</td>" for c in cells(l)) + "</tr>"
        return h + "</tbody></table></div>"
    def render(text, out, skip_status=False):
        buf = []
        for line in text.splitlines():
            line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            if line.startswith("|"):
                buf.append(line); continue
            if buf:
                out.append(table("\n".join(buf))); buf = []
            if line.startswith("# "):
                continue
            if line.startswith("## "):
                h2 = re.sub(r"^\d+\. ", "", line[3:]); out.append(f"<h2>{h2}</h2>")
                for key, vids in PLACE.items():
                    if line.startswith(key) and key not in placed:
                        placed.add(key); out += [vid(v) for v in vids]
                if line.startswith("## 1. Tool") and "atlas" not in placed:
                    placed.add("atlas"); out.append('<p>One grasp-synthesis figure per included tool category: every bank grasp physically re-acquired from the nest and carried to the ready pose; blue = seen (play), red = held-out family, ★ = in the evaluation matrix; each tile names the family and which end of the tool is exposed to the object.</p><div class="gal">')
                    for fp in sorted(FIG.glob("grasp_synthesis_*.png")):
                        files[f"assets/{fp.name}"] = str(fp); out.append(f'<figure><a href="assets/{fp.name}"><img loading="lazy" src="assets/{fp.name}" alt="{fp.stem}"></a><figcaption>{fp.stem[16:].replace("_", " ")}</figcaption></figure>')
                    out.append("</div>")
            elif line.startswith("### "):
                out.append(f"<h3>{line[4:]}</h3>")
                for key, vids in PLACE.items():
                    if line.startswith(key) and key not in placed:
                        placed.add(key); out += [vid(v) for v in vids]
            elif line.startswith("- "):
                out.append(f"<p class='li'>{line[2:]}</p>")
            elif re.match(r"^\d+\. ", line):
                out.append(f"<p class='li'>{line}</p>")
            elif line.startswith("Updated "):
                if not skip_status:
                    out.append(f'<p class="muted">{line}</p>')
            elif line.strip():
                out.append(f"<p>{line}</p>")
        if buf:
            out.append(table("\n".join(buf)))

    if os.environ.get("P32_COMPANION"):
        main_url = os.environ["P32_COMPANION"]; css = Path("results/phase_2_15b/artifact/page.html").read_text().split("<style>")[1].split("</style>")[0]
        body = vid("mosaic_frozen"); A2 = Path("results/phase_3_2/artifact_frozen"); A2.mkdir(parents=True, exist_ok=True)
        page = f"""<title>Frozen-Tool Mosaic</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}</style>
<div class="wrap">
<h1>Frozen-tool ablation: the same 26 minutes of trials as the physical-grasp mosaic</h1>
<p class="lede">Companion to the Phase 3.2 page <a href="{main_url}">{main_url}</a> (published separately because both mosaics at native resolution exceed one page's 256 MB limit). Same pair ids, same slot timing and the same saved post-transport states as the physical-grasp mosaic there; here the tool is locked to the gripper (no slip, no drop). Real evaluation episodes of W32 + MPC, original speed (1.0×), curated qualitative evidence, never a rate. Final numbers: physical 389/795 = 48.9 % vs frozen 432/799 = 54.1 % on valid trials; paired −4.6 pp [−7.8, −1.5] on 716 pairs.</p>
{body}
<footer>Built {NOW} · commit {COMMIT} · Phase 3.2 · full-quality copy: interesting_results/302/full_quality</footer>
</div>
<script>
document.querySelectorAll('video.playlist').forEach(function(v){{var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){{if(i+1<parts.length){{i+=1;v.src=parts[i];lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}}}});}});
</script>"""
        (A2 / "page.html").write_text(page); (A2 / "files.json").write_text(json.dumps(files, indent=1)); tot = sum(os.path.getsize(v) for v in files.values()); print("wrote", A2 / "page.html", len(files), "files", f"{tot / 1e6:.1f} MB"); return
    rep = (D / "REPORT_32.md").read_text() if (D / "REPORT_32.md").exists() else ""; sec = re.split(r"(?m)^(?=## )", rep); head = [x for x in sec if re.match(r"## [123]\.", x)]; tail = [x for x in sec if re.match(r"## [4-9]\.", x)]
    out = []
    if rep:
        render(rep.split("\n## ")[0], out); render("".join(head), out)
    out += ['<h2>Overall rollouts: physical grasp and frozen tool on the same trials</h2>', '<p>Each mosaic shows 26 minutes of real evaluated rollouts at original speed (1.0×), all 17 tool categories, matched pair ids and identical slot timing. Watch the tool: in the physical condition it can slip in the fingers or drop; in the frozen ablation it cannot. Curated qualitative evidence (successes and failures), never a rate.</p>'] + [vid(k) for k in OPEN if k not in EXTERNAL]
    for k, url in EXTERNAL.items():
        out.append(f'<p><b>{k}</b>: {CAP.get(k, "")} Published on a companion page at native resolution (this page would exceed the 256 MB artifact limit with both mosaics): <a href="{url}">{url}</a>.</p>')
    out.append('<h2>Detailed results (auto-built from the trial records)</h2>'); render(md, out, skip_status=True)
    if rep:
        render("".join(tail), out)
    body = "\n".join(out); parts = re.split(r"(<[^>]+>)", body)
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`]+?)`", r"<code>\1</code>", t); parts[j] = re.sub(r"(?<![\w/.])_([^_\n<>]{3,}?)_(?![\w])", r"<i>\1</i>", t)
    body = "".join(parts); css = Path("results/phase_2_15b/artifact/page.html").read_text().split("<style>")[1].split("</style>")[0]
    page = f"""<title>Tools at Scale</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}
.li{{margin:.25rem 0 .25rem 1rem}} .gal{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:12px}} .gal img{{width:100%;height:auto;border:1px solid var(--line,#ccc)}}</style>
<div class="wrap">
<h1>Physically grasped tools at scale: 17 tool categories, many grasps and affordances, 15 objects, 8 constraint types</h1>
<p class="lede">Phase 3.2 scales the Phase 3.1 physical-grasp study. A category-conditioned synthesizer (labelled as such) proposes grasps in five affordance families, including grasps that hold the working part so that the tool's other end touches the object (a spoon used by its handle, a knife held by the blade tip); a physical screen certifies hold, transport and loads; one whole grasp family per tool is held out. Goal-free play with physically held tools trains W32; the same goal-conditioned MPC then runs every trial twice from one saved post-transport state, with the physical grasp and with the tool frozen to the gripper. Simulation only (ManiSkill 3, xArm7 + UFACTORY gripper); every number maps to records on disk with counts and intervals; videos at native resolution and original speed.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · Phase 3.2 (branch nov_5_contact_graph_2_13) · full-resolution videos and mosaic panels: interesting_results/302</footer>
</div>
<script>
document.querySelectorAll('video.playlist').forEach(function(v){{var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){{if(i+1<parts.length){{i+=1;v.src=parts[i];lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}}}});}});
</script>"""
    ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); tot = sum(os.path.getsize(v) for v in files.values()); print("wrote", ART / "page.html", len(files), "files", f"{tot / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
