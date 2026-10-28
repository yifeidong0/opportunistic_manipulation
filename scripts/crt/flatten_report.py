"""One self-contained Markdown file from docs/crt/REPORT.md: every @include resolved, @video[path](caption) turned into a link,
image and video paths rewritten relative to the output file.
  python scripts/crt/flatten_report.py docs/oct28/CRT_method_and_results.md
"""
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
INC = re.compile(r"^@include\[(.+?)\]\s*$")
VID = re.compile(r"^@video\[(.+?)\]\((.*)\)\s*$")
IMG = re.compile(r"!\[(.*?)\]\((results/[^)]+)\)")


def expand(path, depth=0):
    out = []
    for line in (REPO / path).read_text().splitlines():
        m = INC.match(line)
        if m and depth < 5:
            out += expand(m.group(1), depth + 1) if (REPO / m.group(1)).exists() else ["*(missing: %s)*" % m.group(1)]
        else:
            out.append(line)
    return out


def main():
    dst = REPO / (sys.argv[1] if len(sys.argv) > 1 else "docs/oct28/CRT_method_and_results.md"); dst.parent.mkdir(parents=True, exist_ok=True)
    rel = lambda p: os.path.relpath(REPO / p, dst.parent)
    lines = []
    for l in expand("docs/crt/REPORT.md"):
        m = VID.match(l)
        if m:
            lines.append("**Video:** [%s](%s) — %s" % (Path(m.group(1)).name, rel(m.group(1)), m.group(2)))
            continue
        lines.append(IMG.sub(lambda m: "![%s](%s)" % (m.group(1), rel(m.group(2))), l))
    dst.write_text("\n".join(lines) + "\n"); print("wrote", dst, len(lines), "lines")


if __name__ == "__main__":
    main()
