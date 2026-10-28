"""Flatten docs/oct29/REPORT.md into one self-contained Markdown file for readers without the web page (e.g. another LLM):
@include expanded, raw-HTML blocks dropped in favour of their <!--flat--> Markdown twins, @video lines turned into text
(path + caption), <svg> blocks dropped.
  python scripts/crt/flatten_oct29.py docs/oct29/oct29_method_and_results.md "<snapshot note>"
"""
import re
import sys
from pathlib import Path


def expand(md, depth=0):
    def inc(m):
        p = Path(m.group(1))
        return expand(p.read_text(), depth + 1) if p.exists() and depth < 5 else "*(missing: %s)*" % m.group(1)
    return re.sub(r"^@include\[([^\]]+)\]\s*$", inc, md, flags=re.M)


md = expand(Path("docs/oct29/REPORT.md").read_text())
md = re.sub(r"^<!--raw-->\n.*?^<!--/raw-->\n?", "", md, flags=re.M | re.S)
md = re.sub(r"^<!--/?flat-->\n?", "", md, flags=re.M)
md = re.sub(r"^<svg.*?</svg>\n?", "*(diagram omitted in the text version)*\n", md, flags=re.M | re.S)
md = re.sub(r"^@video\[([^\]]+)\]\((.*)\)\s*$", r"> Video `\1`: \2", md, flags=re.M)
note = sys.argv[2] if len(sys.argv) > 2 else ""
head = "> **Snapshot %s** — single-file text version of docs/oct29/REPORT.md (the web page has the same claims; videos are referenced by path and caption only).\n\n" % note
Path(sys.argv[1]).write_text(head + md)
print("wrote", sys.argv[1], len(md.splitlines()), "lines")
