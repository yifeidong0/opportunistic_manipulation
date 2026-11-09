"""Phase 3.3 round 2 artifact page (separate page: two 20-min mosaics exceed one page's 256 MB): results/phase_3_3/artifact_r2/page.html + files.json
from docs/cross_effector_wm_3_3/REPORT_33_R2.md (text) and RESULTS_33.md section 0 (round-2 tables), videos in results/phase_3_3/videos_r2.
  python scripts/v33/site33r2.py "<status>" "<round-1 page url>" """
import json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve(); STATUS = sys.argv[1] if len(sys.argv) > 1 else "PARTIAL"; R1 = sys.argv[2] if len(sys.argv) > 2 else ""; sys.argv = sys.argv[:1]
import importlib.util
spec = importlib.util.spec_from_file_location("site33", HERE.parent / "site33.py"); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
S.VD = Path("results/phase_3_3/videos_r2"); ART = Path("results/phase_3_3/artifact_r2"); D = Path("docs/cross_effector_wm_3_3")
S.CAP.update({"mosaic": "Round 2 overall rollouts: the round-2 method (a1c = arc fix + world model retrained on cleaned data) on BENCH01 (environments with 0 or 1 fixture, no thin-box-upright goals), physical grasp, 1.0×. 3×3: rows reorientation / reposition / repose; columns seen grasps exposing the conventional end / seen grasps exposing the other end or both / held-out grasp families. First two thirds of every panel successes, last third failures (curated, never a rate); synchronised slots, 0.4 s white separators.",
              "compare": "Same BENCH01 trials, left the Phase 3.2 method, right the round-2 method: first trials only the round-2 method solves, then trials only the Phase 3.2 method solves. 1.0×."})
S.PLACE = {"## 3. Result": ["compare"]}


def build():
    rep = (D / "REPORT_33_R2.md").read_text(); res = (D / "RESULTS_33.md").read_text(); sec0 = res.split("## 0. ", 1)[1].split("\n## ", 1)[0] if "## 0. " in res else ""
    files = {}; out = []; S_files = {}
    orig_vid = None
    # reuse site33's renderer pieces by building a tiny document
    md = rep + ("\n\n## Detailed round-2 tables (auto-built from the trial records)\n### " + sec0 if sec0 else "")
    body_parts = []
    S.D = D
    tmp = D / "_r2_tmp.md"; tmp.write_text("")
    # inline minimal render (same rules as site33)
    def vid(key):
        src = S.VD / f"{key}.mp4"
        if not src.exists():
            return f'<p class="muted">Video {key}: not rendered yet.</p>'
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip() or 0); pj = S.S32.poster(src); files[f"assets/{key}.jpg"] = str(pj)
        w = S.S32.web(src) if key != "mosaic" else None
        if w is None:
            parts = S.S32.web_parts(src)
            for q in parts:
                files[f"assets/{key}_{q.name}"] = str(q)
            srcs = ",".join(f"assets/{key}_{q.name}" for q in parts)
            return f'<figure class="video"><video class="playlist" controls preload="metadata" playsinline poster="assets/{key}.jpg" data-parts="{srcs}" src="assets/{key}_{parts[0].name}"></video><div class="muted plabel">part 1 / {len(parts)} (plays on)</div><figcaption><b>{key}</b> ({dur / 60:.1f} min, {len(parts)} parts) · {S.CAP.get(key, "")}</figcaption></figure>'
        files[f"assets/{key}.mp4"] = str(w)
        return f'<figure class="video"><video controls preload="metadata" playsinline poster="assets/{key}.jpg" src="assets/{key}.mp4"></video><figcaption><b>{key}</b> ({dur / 60:.1f} min) · {S.CAP.get(key, "")}</figcaption></figure>'
    def table(block):
        L = [l for l in block.strip().splitlines() if l.startswith("|")]; cells = lambda l: [c.strip() for c in l.strip("|").split("|")]
        h = '<div class="tw"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cells(L[0])) + "</tr></thead><tbody>"
        for l in L[2:]:
            h += "<tr>" + "".join(f"<td>{c}</td>" for c in cells(l)) + "</tr>"
        return h + "</tbody></table></div>"
    buf = []; placed = set()
    for line in md.splitlines():
        line = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        if line.startswith("|"):
            buf.append(line); continue
        if buf:
            out.append(table("\n".join(buf))); buf = []
        if line.startswith("# "):
            continue
        if line.startswith("## ") or line.startswith("### "):
            lvl = 2 if line.startswith("## ") else 3; t = re.sub(r"^\d+\. ", "", line[lvl + 1:]); out.append(f"<h{lvl}>{t}</h{lvl}>")
            for key, vids in S.PLACE.items():
                if line.startswith(key) and key not in placed:
                    placed.add(key); out.extend(vid(v) for v in vids)
            if line.startswith("## 3. Result") and "mosaic" not in placed:
                placed.add("mosaic"); out.append(vid("mosaic"))
        elif line.startswith("- "):
            out.append(f"<p class='li'>• {line[2:]}</p>")
        elif line.startswith("Updated "):
            out.append(f'<p class="muted">{line}</p>')
        elif line.strip():
            out.append(f"<p>{line}</p>")
    if buf:
        out.append(table("\n".join(buf)))
    tmp.unlink(missing_ok=True)
    body = "\n".join(out); parts = re.split(r"(<[^>]+>)", body)
    for j, t in enumerate(parts):
        if j % 2 == 0 and t:
            t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); parts[j] = re.sub(r"`([^`]+?)`", r"<code>\1</code>", t)
    body = "".join(parts); css = Path("results/phase_2_15b/artifact/page.html").read_text().split("<style>")[1].split("</style>")[0]
    link = f'<p class="lede">Round 1 (arc geometry fix on the full benchmark, development screening, 21-min mosaic): <a href="{R1}">{R1}</a></p>' if R1 else ""
    page = f"""<title>Held-Tool Round Two</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{css}
.li{{margin:.25rem 0 .25rem 1rem}}</style>
<div class="wrap">
<h1>Round 2: one fixture at most, cleaned world-model data, re-run</h1>
{link}
<span class="pill">{STATUS}</span>
{body}
<footer>Built {time.strftime('%Y-%m-%d %H:%M CET')} · commit {subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()} · Phase 3.3 round 2 · videos: interesting_results/303/round2</footer>
</div>
<script>
document.querySelectorAll('video.playlist').forEach(function(v){{var parts=v.dataset.parts.split(','),i=0,lab=v.parentElement.querySelector('.plabel');
v.addEventListener('ended',function(){{if(i+1<parts.length){{i+=1;v.src=parts[i];lab.textContent='part '+(i+1)+' / '+parts.length;v.play();}}}});}});
</script>"""
    ART.mkdir(parents=True, exist_ok=True); (ART / "page.html").write_text(page); (ART / "files.json").write_text(json.dumps(files, indent=1)); print("wrote", ART / "page.html", len(files), "files", f"{sum(os.path.getsize(v) for v in files.values()) / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
