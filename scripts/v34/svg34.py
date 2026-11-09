"""Phase 3.4 inline SVG charts (theme-aware through CSS variables of the page): bar chart with interval whiskers, dev crossed-matrix heatmap."""
from html import escape


def bars(rows, title="", unit="%", vmax=100.0, width=760, bar_h=24, gap=8, label_w=330):
    """rows: [(label, value, lo, hi, highlight)]; value / lo / hi in unit; returns an <svg> string."""
    H = 30 + len(rows) * (bar_h + gap) + 26; W = width; x0 = label_w; xw = W - x0 - 70; sx = lambda v: x0 + xw * max(0.0, min(v, vmax)) / vmax
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{escape(title)}" style="max-width:{W}px;font:13px var(--font-body)">']
    if title:
        s.append(f'<text x="0" y="16" fill="var(--fg)" font-weight="600">{escape(title)}</text>')
    for t in range(0, int(vmax) + 1, 20):
        s.append(f'<line x1="{sx(t):.1f}" y1="26" x2="{sx(t):.1f}" y2="{H - 22}" stroke="var(--line)"/><text x="{sx(t):.1f}" y="{H - 6}" text-anchor="middle" fill="var(--mut)">{t}{unit}</text>')
    for i, (lab, v, lo, hi, hl) in enumerate(rows):
        y = 30 + i * (bar_h + gap); col = "var(--acc)" if hl else "var(--bar)"
        s.append(f'<text x="{x0 - 8}" y="{y + bar_h * 0.68:.1f}" text-anchor="end" fill="var(--fg)">{escape(lab)}</text>')
        s.append(f'<rect x="{x0}" y="{y}" width="{max(sx(v) - x0, 0):.1f}" height="{bar_h}" rx="3" fill="{col}"/>')
        if lo is not None and hi is not None:
            s.append(f'<line x1="{sx(lo):.1f}" y1="{y + bar_h / 2}" x2="{sx(hi):.1f}" y2="{y + bar_h / 2}" stroke="var(--fg)" stroke-width="1.6"/><line x1="{sx(lo):.1f}" y1="{y + 5}" x2="{sx(lo):.1f}" y2="{y + bar_h - 5}" stroke="var(--fg)" stroke-width="1.6"/><line x1="{sx(hi):.1f}" y1="{y + 5}" x2="{sx(hi):.1f}" y2="{y + bar_h - 5}" stroke="var(--fg)" stroke-width="1.6"/>')
        s.append(f'<text x="{sx(max(v, hi or v)) + 6:.1f}" y="{y + bar_h * 0.68:.1f}" fill="var(--fg)" font-weight="600">{v:.1f}{unit}</text>')
    s.append("</svg>"); return "".join(s)


def heatmap(row_labels, col_labels, cells, marks=None, col_groups=None, title="", cw=22, ch=18, lw=150, th=170):
    """cells[i][j] in {1 success, 0 failure, None inadmissible}; marks: {(i, j): symbol} drawn on top (e.g. '●' WM choice, '◆' fixed)."""
    W = lw + cw * len(col_labels) + 10; H = th + ch * len(row_labels) + 10; s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{escape(title)}" style="max-width:{W}px;font:11px var(--font-body)">']
    for j, c in enumerate(col_labels):
        x = lw + j * cw + cw / 2; s.append(f'<text transform="translate({x:.1f},{th - 6}) rotate(-62)" fill="var(--fg)">{escape(c)}</text>')
    for i, r in enumerate(row_labels):
        y = th + i * ch; s.append(f'<text x="{lw - 6}" y="{y + ch * 0.72:.1f}" text-anchor="end" fill="var(--fg)">{escape(r)}</text>')
        for j in range(len(col_labels)):
            v = cells[i][j]; col = "var(--ok)" if v == 1 else ("var(--bad)" if v == 0 else "var(--na)")
            s.append(f'<rect x="{lw + j * cw + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="2" fill="{col}"/>')
            m = (marks or {}).get((i, j))
            if m:
                s.append(f'<text x="{lw + j * cw + cw / 2:.1f}" y="{y + ch * 0.74:.1f}" text-anchor="middle" fill="var(--mark)" font-size="12">{escape(m)}</text>')
    s.append("</svg>"); return "".join(s)
