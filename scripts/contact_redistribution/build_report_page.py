"""Generate the web page from the authoritative Markdown report (docs/contact_redistribution/REPORT.md).
Supported Markdown: # / ## / ### headings, paragraphs, - and 1. lists, pipe tables, ![](path) images, @video[path](caption) clips,
::: details Title ... ::: expandable blocks, inline **bold**, *italic*, `code`, [text](url). Left table of contents from ## headings.
  python scripts/contact_redistribution/build_report_page.py   ->  results/wvm_site/index.html (+ media/)
  python scripts/contact_redistribution/build_report_page.py <report.md> <out_dir> "<page title>" "<description>"   (other reports)
@include[path.md] inserts another Markdown file (e.g. generated result tables) before conversion; lines between <svg and </svg> pass through as raw SVG,
lines between <!--raw--> and <!--/raw--> as raw HTML.
"""
import html, re, shutil, sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/contact_redistribution/REPORT.md"); OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "results/wvm_site"); MEDIA = []
TITLE = sys.argv[3] if len(sys.argv) > 3 else "Borrowed Dexterity"
DESC = sys.argv[4] if len(sys.argv) > 4 else "Research report: functional contact redistribution from dexterous demonstrations to a simple gripper"


def esc(s):
    return html.escape(s, quote=False)


def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*]+)\*(?![\w*])", r"<i>\1</i>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
    return s


def media(src):
    src = Path(src)
    if not src.exists():
        return None
    name = src.name if src.parent.name in ("wvm", "media") else src.parent.name + "_" + src.name
    MEDIA.append((src, name)); return "media/" + name


def video_html(path, caption):
    m = media(path)
    if m is None:
        return ""
    import imageio.v2 as imageio
    pst = OUT / "media" / Path(m).name.replace(".mp4", "_poster.jpg"); pst.parent.mkdir(parents=True, exist_ok=True)
    src_poster = Path(path).with_name(Path(path).stem + "_poster.jpg")
    if src_poster.exists():
        shutil.copy(src_poster, pst)
    elif not pst.exists():
        import subprocess                      # seek to 55 % with ffmpeg (decoding every frame of a long grid video needs GBs)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout or 0)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % (0.55 * d), "-i", str(path), "-frames:v", "1", "-q:v", "4", str(pst)], check=False)
        if not pst.exists():
            r = imageio.get_reader(path); imageio.imwrite(pst, r.get_data(0), quality=80)
    return f'<figure class="clip"><video src="{m}" poster="media/{pst.name}" controls muted loop playsinline preload="none"></video><figcaption>{inline(caption)}</figcaption></figure>'


def img_html(path, caption=""):
    m = media(path)
    if m is None:
        return ""
    cap = f"<figcaption>{inline(caption)}</figcaption>" if caption else ""
    return f'<figure class="fig"><img src="{m}" alt="{esc(caption or Path(path).stem)}" loading="lazy">{cap}</figure>'


def table_html(rows):
    head = rows[0]; body = rows[2:] if len(rows) > 1 and set(rows[1].replace("|", "").strip()) <= set("-: ") else rows[1:]
    cells = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
    out = "<div class='tbl'><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(head)) + "</tr></thead><tbody>"
    for r in body:
        out += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(r)) + "</tr>"
    return out + "</tbody></table></div>"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def convert(md):
    lines = md.splitlines(); i = 0; out = []; toc = []; title = ""; para = []; list_type = None; items = []
    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>"); para = []
    def flush_list():
        nonlocal items, list_type
        if items:                                       # items: [text, sub-items, sub-list type]; one level of nesting
            li = lambda x: f"<li>{inline(x[0])}" + (("<ol>" if x[2] == "ol" else "<ul>") + "".join(f"<li>{inline(c)}</li>" for c in x[1]) + ("</ol>" if x[2] == "ol" else "</ul>") if x[1] else "") + "</li>"
            out.append(("<ol>" if list_type == "ol" else "<ul>") + "".join(li(x) for x in items) + ("</ol>" if list_type == "ol" else "</ul>")); items = []; list_type = None
    while i < len(lines):
        ln = lines[i]
        if ln.lstrip().startswith("<svg"):
            flush_para(); flush_list(); raw = []
            while i < len(lines):
                raw.append(lines[i]); i += 1
                if "</svg>" in raw[-1]:
                    break
            out.append('<figure class="svg">' + "\n".join(raw) + "</figure>"); continue
        if ln.strip() == "<!--flat-->":                 # Markdown twin of a raw block, for flat text snapshots only
            while i < len(lines) and lines[i].strip() != "<!--/flat-->":
                i += 1
            i += 1; continue
        if ln.strip() == "<!--raw-->":                  # raw HTML block (e.g. generated heat tables) up to <!--/raw-->
            flush_para(); flush_list(); raw = []; i += 1
            while i < len(lines) and lines[i].strip() != "<!--/raw-->":
                raw.append(lines[i]); i += 1
            out.append("\n".join(raw)); i += 1; continue
        if ln.startswith("# ") and not title:
            title = ln[2:].strip(); i += 1; continue
        if ln.startswith("## "):
            flush_para(); flush_list(); h = ln[3:].strip(); sid = slug(h); toc.append((sid, h, 2)); out.append(f'<h2 id="{sid}">{inline(h)}</h2>'); i += 1; continue
        if ln.startswith("### "):
            flush_para(); flush_list(); h = ln[4:].strip(); sid = slug(h); toc.append((sid, h, 3)); out.append(f'<h3 id="{sid}">{inline(h)}</h3>'); i += 1; continue
        if ln.startswith("::: details"):
            flush_para(); flush_list(); out.append(f"<details><summary>{inline(ln[len('::: details'):].strip())}</summary>"); i += 1; continue
        if ln.strip() == ":::":
            flush_para(); flush_list(); out.append("</details>"); i += 1; continue
        m = re.match(r"@video\[([^\]]+)\]\((.*)\)\s*$", ln)
        if m:
            flush_para(); flush_list(); out.append(video_html(m.group(1), m.group(2))); i += 1; continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)\s*$", ln)
        if m:
            flush_para(); flush_list(); out.append(img_html(m.group(2), m.group(1))); i += 1; continue
        if ln.startswith("|"):
            flush_para(); flush_list(); rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            out.append(table_html(rows)); continue
        if list_type and items and ln.startswith("  ") and ln.strip():     # inside a list: a sub-item or a continuation line
            ms = re.match(r"^\s+(?:([-*])|(\d+)\.)\s+(.*)", ln)
            if ms:
                items[-1][1].append(ms.group(3)); items[-1][2] = "ol" if ms.group(2) else "ul"
            elif items[-1][1]:
                items[-1][1][-1] += " " + ln.strip()
            else:
                items[-1][0] += " " + ln.strip()
            i += 1; continue
        m = re.match(r"^(\d+)\.\s+(.*)", ln)
        if m or ln.startswith("- "):
            flush_para(); t = "ol" if m else "ul"
            if list_type and list_type != t:
                flush_list()
            list_type = t; items.append([m.group(2) if m else ln[2:], [], "ul"]); i += 1; continue
        if ln.strip() == "":
            j = i + 1                                   # a blank line inside a list item (the next text is indented) keeps the list
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            if list_type and j < len(lines) and lines[j].startswith("  "):
                i = j; continue
            flush_para(); flush_list(); i += 1; continue
        if ln.startswith("*") and ln.endswith("*") and not ln.startswith("**"):
            flush_para(); flush_list(); out.append(f'<p class="status">{inline(ln.strip("*"))}</p>'); i += 1; continue
        para.append(ln.strip()); i += 1
    flush_para(); flush_list()
    return title, toc, "\n".join(out)


CSS = """
:root { --bg:#fbfaf7; --fg:#1d1c19; --fg2:#5a5852; --line:#dcd9d0; --card:#ffffff; --accent:#2a5d8f; --ff-b:"IBM Plex Sans", system-ui, sans-serif; --ff-m:"IBM Plex Mono", ui-monospace, monospace; --ff-d:"Source Serif 4", Georgia, serif; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#7fb0e0; color-scheme: dark; } }
:root[data-theme="dark"] { --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#7fb0e0; color-scheme: dark; }
* { box-sizing: border-box; } body { margin:0; background:var(--bg); color:var(--fg); font:16px/1.55 var(--ff-b); }
a { color:var(--accent); } code { font:0.9em var(--ff-m); background:var(--card); border:1px solid var(--line); border-radius:4px; padding:0 .3em; }
.wrap { display:grid; grid-template-columns: 260px minmax(0, 1fr); gap:0; max-width:1380px; margin:0 auto; }
nav.toc { position:sticky; top:0; height:100vh; overflow:auto; padding:1.4rem 1rem 1rem 1.2rem; border-right:1px solid var(--line); font-size:.86rem; }
nav.toc .t { font-weight:600; margin-bottom:.6rem; color:var(--fg2); font-size:.78rem; letter-spacing:.04em; text-transform:uppercase; }
nav.toc a { display:block; color:var(--fg); text-decoration:none; padding:.22rem 0; border-left:2px solid transparent; padding-left:.5rem; }
nav.toc a.l3 { padding-left:1.3rem; color:var(--fg2); font-size:.82rem; } nav.toc a:hover { border-left-color:var(--accent); }
main { padding: 1.6rem 2rem 4rem 2.2rem; max-width: 980px; }
h1 { font: 600 1.7rem/1.25 var(--ff-d); margin:.2rem 0 .6rem; } h2 { font: 600 1.3rem/1.3 var(--ff-d); margin:2.2rem 0 .7rem; padding-top:.6rem; border-top:1px solid var(--line); }
h3 { font: 600 1.05rem/1.3 var(--ff-b); margin:1.5rem 0 .5rem; } p { margin:.5rem 0 .8rem; } p.status { color:var(--fg2); font-size:.9rem; }
ul, ol { padding-left:1.3rem; } li { margin:.25rem 0; }
.tbl { overflow-x:auto; margin:.6rem 0 1rem; } table { border-collapse:collapse; font-size:.86rem; min-width:100%; } th, td { text-align:left; padding:.4rem .55rem; border-bottom:1px solid var(--line); vertical-align:top; } th { color:var(--fg2); font-size:.78rem; }
figure { margin:.8rem 0 1.1rem; } .fig img, .clip video { width:100%; max-width:100%; border-radius:6px; display:block; border:1px solid var(--line); } .clip video { background:#000; }
figcaption { font-size:.84rem; color:var(--fg2); margin-top:.35rem; }
details { margin:.8rem 0 1.2rem; border:1px solid var(--line); border-radius:6px; padding:.4rem .9rem; background:var(--card); } summary { cursor:pointer; color:var(--accent); font-size:.92rem; padding:.2rem 0; }
figure.svg svg { width:100%; height:auto; display:block; } figure.svg { overflow-x:auto; }
.heat td.v { text-align:center; min-width:3.2rem; color:var(--fg); } .heat td.v.dk { color:#ffffff; } .heat td.v.f { color:#14202c; } .heat th, .heat td.k { white-space:nowrap; }
.heat caption { caption-side:bottom; text-align:left; font-size:.82rem; color:var(--fg2); padding-top:.35rem; }
.exec { border:1px solid var(--line); background:var(--card); border-radius:8px; padding:.7rem 1rem; margin:.6rem 0 1.2rem; }
@media (max-width: 900px) { .wrap { grid-template-columns: 1fr; } nav.toc { position:static; height:auto; border-right:0; border-bottom:1px solid var(--line); } main { padding:1rem 16px 3rem; } }
"""


def main():
    (OUT / "media").mkdir(parents=True, exist_ok=True)
    md = re.sub(r"^@include\[([^\]]+)\]\s*$", lambda m: Path(m.group(1)).read_text() if Path(m.group(1)).exists() else "", SRC.read_text(), flags=re.M)
    title, toc, body = convert(md)
    nav = '<div class="t">Contents</div>' + "".join(f'<a class="l{lvl}" href="#{sid}">{inline(h)}</a>' for sid, h, lvl in toc)
    if len(sys.argv) > 5 and sys.argv[5] == "fragment":       # artifact page contract: no document skeleton, safe-area gutters
        page = f"""<title>{TITLE}</title><meta name="claude:viewport-fit-sides" content="cover"><meta name="description" content="{DESC}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap"><style>{CSS}
main {{ padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); padding-block:1.6rem 4rem; }}
nav.toc {{ padding-left:max(16px, env(safe-area-inset-left, 0px)); top:env(safe-area-inset-top, 0px); }}
h1, h2, h3 {{ text-wrap:balance; }} td {{ font-variant-numeric:tabular-nums; }}</style>
<div class="wrap"><nav class="toc">{nav}</nav><main><h1>{inline(title)}</h1>{body}</main></div>"""
    else:
        page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{TITLE}</title>
<meta name="description" content="{DESC}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap"><style>{CSS}</style></head>
<body><div class="wrap"><nav class="toc">{nav}</nav><main><h1>{inline(title)}</h1>{body}</main></div></body></html>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        dst = OUT / "media" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
    print("wrote", OUT / "index.html", "sections", len(toc), "media", len(MEDIA))


if __name__ == "__main__":
    main()
