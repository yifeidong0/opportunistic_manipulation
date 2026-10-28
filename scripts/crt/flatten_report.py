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
PIPE_TXT = ["**Pipeline (figure in the HTML page; as text here):** oracle MANO teacher (scripted contact-mode program, CEM in physics on noisy starts, DexCanvas finger postures) -> contact-state abstraction M_t = (contacts, stick / slide / roll, support / drive / pivot / guide), giving phases, resting subgoals and the object path -> student: (1) transition search over resting states (tip / slide / climb / carry until the goal holds) -> (2) role allocation (wrench LP + geometry: robot = drive; table and fixtures = support / pivot / guide) -> (3) transition check (each mode switch run alone in physics from its resting start) -> (4) refinement (CEM on full rollouts, J = goal + risk, + teacher terms in the teacher arms). The teacher can enter as a ranking prior in (1) (roles, subgoals, constraints), as an LP bias in (2) (constraints) and as soft cost terms in (4) (roles, trajectory, wrench, transitions). Full specification: Appendix A."]
IMG = re.compile(r"!\[(.*?)\]\((results/[^)]+)\)")


def expand(path, depth=0):
    out = []
    for line in (REPO / path).read_text().splitlines():
        m = INC.match(line)
        if m and m.group(1).endswith("pipeline_svg.md"):          # an inline SVG only a browser draws: its content as text
            out += PIPE_TXT
        elif m and depth < 5:
            out += expand(m.group(1), depth + 1) if (REPO / m.group(1)).exists() else ["*(missing: %s)*" % m.group(1)]
        else:
            out.append(line)
    return out


def main():
    dst = REPO / (sys.argv[1] if len(sys.argv) > 1 else "docs/oct28/CRT_method_and_results.md"); dst.parent.mkdir(parents=True, exist_ok=True)
    rel = lambda p: os.path.relpath(REPO / p, dst.parent)
    lines = ["> **Snapshot %s** — the full method and results of the contact-role transfer (CRT) stage in one file, flattened from `docs/crt/REPORT.md` and its includes by `scripts/crt/flatten_report.py`. Method: sections 2, 3.1–3.3, 3.8 (physics-teacher arms), 3.10 (tool changes) and **Appendix A (complete method specification and run inventory)**. Results: sections 1 and 3.4–3.11; recommendations: 4–8. Every number is a measured simulation result unless marked as inference. All main-protocol runs are seed 0; seeds 1–2 were not run, so totals over cells are reported, not significance. Videos and figures are linked by relative path (results/crt/media/, results/crt/fig/); a reader without the repository sees only their captions." % (sys.argv[2] if len(sys.argv) > 2 else "2026-10-28"), ""]
    for l in expand("docs/crt/REPORT.md"):
        m = VID.match(l)
        if m:
            lines.append("**Video:** [%s](%s) — %s" % (Path(m.group(1)).name, rel(m.group(1)), m.group(2)))
            continue
        lines.append(IMG.sub(lambda m: "![%s](%s)" % (m.group(1), rel(m.group(2))), l))
    dst.write_text("\n".join(lines) + "\n"); print("wrote", dst, len(lines), "lines")


if __name__ == "__main__":
    main()
