"""Phase 3.1 artifact page: results/phase_3_1/artifact/page.html + files.json from docs/cross_effector_wm_3_1/RESULTS_31.md (built by page31.py)
and the videos in results/phase_3_1/videos. Web copies (<= 15 MB, 960 px wide, lower bitrate; 640 px for the long mosaics) are made with ffmpeg
when missing or stale; full-resolution files stay in interesting_results/31. Opening section: the two overall mosaics (physical grasp / frozen
tool). Videos are placed in the section they belong to; nothing is fabricated: a missing video is stated as not rendered.
  python scripts/v31/site31.py "<status line>" """
import json, os, re, subprocess, sys, time
from pathlib import Path

D = Path("docs/cross_effector_wm_3_1"); VD = Path("results/phase_3_1/videos"); ART = Path("results/phase_3_1/artifact"); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; NOW = time.strftime("%Y-%m-%d %H:%M CET")
COMMIT = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
CAP = {
    "mosaic_physical_grasps_20min": "Overall rollouts, PHYSICAL grasp (the tool is a free rigid body held only by the gripper's pad friction; it can slip and drop). 3×3: rows reorientation / reposition / repose; columns seen grasp A / seen grasp B / held-out grasp family. Same pair ids, same slot timing as the frozen mosaic below; 0.6× playback; curated selection (both outcomes mixed), never a rate.",
    "mosaic_frozen_grasps_20min": "Overall rollouts, FROZEN tool (ablation: the same tool welded to the gripper at the same post-transport pose; no slip, no drop). Same pair ids and slot timing as the physical mosaic above.",
    "physical_grasp_integrity": "Integrity gate of the physical tool mode (marker, transverse grasp): acquisition from the nest, transport, a 2 N tip load held, a cube pushed 11 cm, release and fall. Physical simulation; no weld or pose-following. Diagnostic smoke run (no task goal, no sidebar), 0.6× playback.",
    "wm_tool_object_prediction": "W31 free-running prediction (outlines) against the simulator (solid) on validation play windows: predicted object (green), predicted tool-in-hand pose (orange) and the constant-relative-pose baseline (blue). Sidebar: per-tick errors.",
    "sametool_probe_base_clean": "Same tool (spoon), same object, same commanded TOOL path (push away from the base), six grasps: transverse / reversed / axial seen, transverse / axial held-out, reversed dev. The TCP target follows from each realized grasp; reachability, table clearance and retention differ. Clean style.",
    "sametool_probe_base_contacts": "Same trials as above with simulated finger-tool force (N) and tool slip (mm) in the sidebar and force arrows at the contacts.",
    "sametool_probe_side_clean": "Same probe, push direction across the base direction (the handle stays beside the object). Clean style.",
    "sametool_probe_side_contacts": "Same trials as above, contact-annotated.",
    "sametool_mpc_clean": "Same tool, same object, same start and goal, six grasps: the closed-loop controller (W31 + MPC, physical grasp) adapts to each grasp. Clean style.",
    "sametool_mpc_contacts": "Same MPC trials, contact-annotated (finger-tool force, slip).",
}
PLACE = {"## 1.": ["physical_grasp_integrity"], "## 4.": ["wm_tool_object_prediction"], "## 5.": ["sametool_mpc_clean", "sametool_mpc_contacts", "sametool_probe_base_clean", "sametool_probe_base_contacts", "sametool_probe_side_clean", "sametool_probe_side_contacts"]}
OPEN = ["mosaic_physical_grasps_20min", "mosaic_frozen_grasps_20min"]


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
    md = (D / "RESULTS_31.md").read_text(); files = {}; placed = set()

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
    out = ['<h2>Overall rollouts: physical grasp and frozen tool on the same trials</h2>', '<p>Each mosaic shows 20+ minutes of real evaluated rollouts (matched pair ids, identical slot timing). Watch the tool: in the physical condition it can slip in the fingers or drop; in the frozen ablation it cannot.</p>'] + [vid(k) for k in OPEN]; buf = []
    for line in md.splitlines():
        if line.startswith("|"):
            buf.append(line); continue
        if buf:
            out.append(table("\n".join(buf))); buf = []
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            out.append(f"<h2>{line[3:]}</h2>")
            for key, vids in PLACE.items():
                if line.startswith(key) and key not in placed:
                    placed.add(key); out += [vid(v) for v in vids]
            if line.startswith("## 2.") and "atlas" not in placed:
                placed.add("atlas"); out.append(fig("grasp_atlas", "Grasp atlas: every bank grasp (seen / held-out / dev) rendered at its realized post-lift pose, per tool."))
        elif line.startswith("### "):
            out.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("- "):
            out.append(f"<p class='li'>{line[2:]}</p>")
        elif line.startswith("Updated "):
            out.append(f'<p class="muted">{line}</p>')
        elif line.strip():
            out.append(f"<p>{line}</p>")
    if buf:
        out.append(table("\n".join(buf)))
    body = "\n".join(out); parts = re.split(r"(<[^>]+>)", body)
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`([^`]+?)`", r"<code>\1</code>", t); parts[j] = re.sub(r"(?<![\w/.])_([^_\n<>]{3,}?)_(?![\w])", r"<i>\1</i>", t)
    body = "".join(parts); css = Path("results/phase_2_15b/artifact/page.html").read_text().split("<style>")[1].split("</style>")[0]
    page = f"""<title>Physically Grasped Tools</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}
.li{{margin:.25rem 0 .25rem 1rem}}</style>
<div class="wrap">
<h1>Physically grasped tools for play, world models and closed-loop manipulation</h1>
<p class="lede">Earlier phases welded the held tool to the gripper. Here the tool is a free rigid body acquired from a nest by the gripper's own pad friction: it can slip, rotate in the fingers and drop. A category-conditioned grasp synthesizer (labelled as such) proposes grasps per tool; a physical screen certifies hold, transport and load; whole grasp families are held out. Goal-free play with physically held tools trains a world model that predicts the object and the tool-in-hand pose; the same goal-conditioned MPC then runs the same trials twice from one saved post-transport state, with the physical grasp and with the tool frozen to the gripper (ablation). Simulation only (ManiSkill 3, xArm7 + UFACTORY gripper); every number maps to records on disk with counts and intervals.</p>
<span class="pill">{STATUS}</span>
{body}
<footer>Built {NOW} · commit {COMMIT} · Phase 3.1 (branch nov_5_contact_graph_2_13) · full-resolution videos and mosaic panels: interesting_results/31</footer>
</div>
<script>
document.querySelectorAll('video.playlist').forEach(function(v){{var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){{if(i+1<parts.length){{i+=1;v.src=parts[i];lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}}}});}});
</script>"""
    ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); tot = sum(os.path.getsize(v) for v in files.values()); print("wrote", ART / "page.html", len(files), "files", f"{tot / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
