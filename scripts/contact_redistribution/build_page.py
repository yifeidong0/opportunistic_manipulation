"""Build the results page results/contact_redistribution/page/index.html (+ media/) from summary.json and the
rendered media. Visuals and data only: goal and takeaways first, the task shown visually, then each experiment with
its own clips right after its numbers. Charts are inline SVG drawn to scale (one axis each)."""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

import numpy as np

R = Path("results/contact_redistribution")
OUT = R / "page"
MEDIA = []
S = json.loads((R / "summary.json").read_text())
CFG = __import__("yaml").safe_load(open("configs/contact_redistribution/cube_v0.yaml"))
METHODS = ["functional", "goal_only", "trajectory_only", "direct_contact"]
MLABEL = dict(functional="Functional redistribution", goal_only="Goal-only", trajectory_only="Trajectory-only", direct_contact="Direct contact retargeting")
SER = dict(functional="--s1", goal_only="--s2", trajectory_only="--s3", direct_contact="--s4")
VAR = dict(A="A · PPO from scratch", B="B · BC → PPO", C="C · BC → PPO + uniform reset bank", D="D · BC → PPO + success-guided bank", F="F · dense shaping")


def media(src, name):
    if not Path(src).exists():
        return None
    MEDIA.append((Path(src), name))
    return f"media/{name}"


def poster(src: Path, name: str):
    import imageio.v2 as imageio
    out = OUT / "media" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        fr = [f for f in imageio.get_reader(str(src))]
        imageio.imwrite(out, fr[int(len(fr) * 0.55)], quality=80)
    return f"media/{name}"


def video(src, name, caption):
    src = Path(src)
    if not src.exists():
        return ""
    pst = poster(src, name.replace(".mp4", "_poster.jpg"))
    return (f'<figure class="clip"><video src="{media(src, name)}" poster="{pst}" controls muted loop playsinline preload="none"></video>'
            f"<figcaption>{html.escape(caption)}</figcaption></figure>")


def img(src, name, caption, cls="fig"):
    m = media(src, name)
    return "" if m is None else f'<figure class="{cls}"><img src="{m}" alt="{html.escape(caption)}"><figcaption>{html.escape(caption)}</figcaption></figure>'


def esc(x):
    return html.escape(str(x))


def fmt(x, d=2):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


# ------------------------------------------------------------------------------------------------ SVG charts

def bar_chart(rows, title, ymax=1.0, ylabel="success rate", w=560, h=260, ci=True, fmt_v=lambda v: f"{v:.2f}"):
    """rows: list of (label, value, (lo, hi) | None, series-token)."""
    n = len(rows)
    if n == 0:
        return ""
    pl, pr, pt, pb = 46, 12, 30, 58
    cw = (w - pl - pr) / n
    bw = min(44, cw * 0.6)
    ys = lambda v: pt + (h - pt - pb) * (1 - v / ymax)
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">', f'<text class="ct" x="{pl}" y="18">{esc(title)}</text>']
    for g in np.linspace(0, ymax, 5):
        out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{ys(g):.1f}" y2="{ys(g):.1f}"/><text class="tick" x="{pl-6}" y="{ys(g)+4:.1f}" text-anchor="end">{g:.2g}</text>')
    for i, (lab, v, c, tok) in enumerate(rows):
        x = pl + cw * i + (cw - bw) / 2
        if v is not None:
            out.append(f'<rect class="bar" x="{x:.1f}" y="{ys(v):.1f}" width="{bw:.1f}" height="{max(0, ys(0)-ys(v)):.1f}" rx="4" style="fill:var({tok})"><title>{esc(lab)}: {fmt_v(v)}</title></rect>')
            out.append(f'<text class="val" x="{x+bw/2:.1f}" y="{ys(v)-5:.1f}" text-anchor="middle">{fmt_v(v)}</text>')
            if ci and c:
                out.append(f'<line class="ci" x1="{x+bw/2:.1f}" x2="{x+bw/2:.1f}" y1="{ys(c[1]):.1f}" y2="{ys(c[0]):.1f}"/>')
        words = lab.split(" ")
        out.append(f'<text class="tick" x="{x+bw/2:.1f}" y="{h-pb+16}" text-anchor="middle">{esc(words[0])}</text>')
        if len(words) > 1:
            out.append(f'<text class="tick" x="{x+bw/2:.1f}" y="{h-pb+30}" text-anchor="middle">{esc(" ".join(words[1:]))}</text>')
    out.append(f'<text class="tick" x="{pl}" y="{h-6}">{esc(ylabel)}</text></svg>')
    return "".join(out)


def line_chart(series, title, xlabel, ylabel, w=560, h=260, ymax=None, xmax=None, bands=None):
    """series: list of (label, [(x, y)], token, dashed)."""
    pl, pr, pt, pb = 46, 12, 30, 44
    xs_all = [x for _, pts, _, _ in series for x, _ in pts]
    ys_all = [y for _, pts, _, _ in series for _, y in pts if y is not None]
    if not xs_all:
        return ""
    xmax = xmax or max(xs_all) or 1
    ymax = ymax or (max(ys_all) * 1.1 if ys_all else 1)
    X = lambda x: pl + (w - pl - pr) * x / xmax
    Y = lambda y: pt + (h - pt - pb) * (1 - y / ymax)
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">', f'<text class="ct" x="{pl}" y="18">{esc(title)}</text>']
    for g in np.linspace(0, ymax, 5):
        out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{Y(g):.1f}" y2="{Y(g):.1f}"/><text class="tick" x="{pl-6}" y="{Y(g)+4:.1f}" text-anchor="end">{g:.2g}</text>')
    for g in np.linspace(0, xmax, 5):
        out.append(f'<text class="tick" x="{X(g):.1f}" y="{h-pb+16}" text-anchor="middle">{g/1e6:.2g}M' if xmax > 1e5 else f'<text class="tick" x="{X(g):.1f}" y="{h-pb+16}" text-anchor="middle">{g:.3g}')
        out.append("</text>")
    if bands:
        for (lab, pts, tok) in bands:
            path = " ".join(f"{X(x):.1f},{Y(lo):.1f}" for x, lo, hi in pts) + " " + " ".join(f"{X(x):.1f},{Y(hi):.1f}" for x, lo, hi in reversed(pts))
            out.append(f'<polygon points="{path}" style="fill:var({tok});opacity:.15"/>')
    for lab, pts, tok, dashed in series:
        pts = [(x, y) for x, y in pts if y is not None]
        if not pts:
            continue
        d = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)
        dash = 'stroke-dasharray="6 4"' if dashed else ""
        out.append(f'<polyline class="line" points="{d}" style="stroke:var({tok})" {dash}><title>{esc(lab)}</title></polyline>')
        x, y = pts[-1]
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4" style="fill:var({tok})"/>')
    out.append(f'<text class="tick" x="{w-pr}" y="{h-6}" text-anchor="end">{esc(xlabel)}</text><text class="tick" x="{pl}" y="{h-6}">{esc(ylabel)}</text>')
    out.append("</svg>")
    return "".join(out)


def legend(items):
    return '<div class="legend">' + "".join(f'<span><i style="background:var({tok})"></i>{esc(lab)}</span>' for lab, tok in items) + "</div>"


def dots(groups, title, ylabel="final yaw error (deg)", w=560, h=240, ymax=None):
    """groups: list of (label, values, token) strip plots."""
    pl, pr, pt, pb = 46, 12, 30, 44
    vals = [v for _, vs, _ in groups for v in (vs or [])]
    if not vals:
        return ""
    ymax = ymax or max(vals) * 1.1
    n = len(groups)
    cw = (w - pl - pr) / n
    Y = lambda y: pt + (h - pt - pb) * (1 - min(y, ymax) / ymax)
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">', f'<text class="ct" x="{pl}" y="18">{esc(title)}</text>']
    for g in np.linspace(0, ymax, 5):
        out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{Y(g):.1f}" y2="{Y(g):.1f}"/><text class="tick" x="{pl-6}" y="{Y(g)+4:.1f}" text-anchor="end">{g:.3g}</text>')
    out.append(f'<line class="thr" x1="{pl}" x2="{w-pr}" y1="{Y(10):.1f}" y2="{Y(10):.1f}"/><text class="tick" x="{w-pr-2}" y="{Y(10)-3:.1f}" text-anchor="end">10° tolerance</text>')
    rng = np.random.default_rng(0)
    for i, (lab, vs, tok) in enumerate(groups):
        xc = pl + cw * (i + 0.5)
        for v in (vs or []):
            out.append(f'<circle cx="{xc + rng.uniform(-cw*0.25, cw*0.25):.1f}" cy="{Y(v):.1f}" r="4" style="fill:var({tok});opacity:.7"><title>{esc(lab)}: {v:.1f}°</title></circle>')
        if vs:
            out.append(f'<line class="med" x1="{xc-cw*0.3:.1f}" x2="{xc+cw*0.3:.1f}" y1="{Y(float(np.median(vs))):.1f}" y2="{Y(float(np.median(vs))):.1f}"/>')
        out.append(f'<text class="tick" x="{xc:.1f}" y="{h-pb+16}" text-anchor="middle">{esc(lab)}</text>')
    out.append(f'<text class="tick" x="{pl}" y="{h-6}">{esc(ylabel)}</text></svg>')
    return "".join(out)


def scene_map():
    """Top-down map of the scene from the config (to scale)."""
    w_ = CFG["wall"]; t = CFG["task"]; c = CFG["cuboids"][t["cuboid"]]; c2 = CFG["cuboids"]["cuboid_02"]
    sc = 700
    X = lambda x: 60 + (x + 0.65) * sc
    Y = lambda y: 300 - (y + 0.15) * sc
    out = [f'<svg class="map" viewBox="0 0 700 330" role="img" aria-label="scene map">']
    out.append(f'<rect x="{X(-0.65)}" y="{Y(0.3)}" width="{sc*0.95}" height="{sc*0.45}" class="table"/>')
    out.append(f'<rect x="{X(w_["x_center"]-w_["length"]/2)}" y="{Y(w_["y_wall"]+w_["thickness"])}" width="{sc*w_["length"]}" height="{sc*w_["thickness"]}" class="wall"/>')
    out.append(f'<text class="lbl" x="{X(w_["x_center"])}" y="{Y(w_["y_wall"]+w_["thickness"])-6}" text-anchor="middle">wall (y = {w_["y_wall"]} m, h {w_["height"]} m)</text>')
    out.append(f'<rect x="{X(w_["corner_x"])}" y="{Y(w_["y_wall"])}" width="{sc*w_["thickness"]}" height="{sc*0.5}" class="wall" style="opacity:.35"/><text class="lbl" x="{X(w_["corner_x"])+8}" y="{Y(-0.05)}">corner variant</text>')
    cx, cy = t["start_xy"]
    out.append(f'<rect x="{X(cx-c["L"]/2)}" y="{Y(cy+c["W"]/2)}" width="{sc*c["L"]}" height="{sc*c["W"]}" class="cube"/>')
    out.append(f'<rect x="{X(cx-c["W"]/2)}" y="{Y(cy+c["L"]/2)}" width="{sc*c["W"]}" height="{sc*c["L"]}" class="cube goal"/>')
    out.append(f'<circle cx="{X(cx)}" cy="{Y(cy)}" r="{sc*t["goal_region_radius"]}" class="region"/>')
    out.append(f'<text class="lbl" x="{X(cx)}" y="{Y(cy-0.11)}" text-anchor="middle">start (solid) → goal +90° (dashed), xy within {t["goal_region_radius"]*100:.0f} cm</text>')
    out.append(f'<text class="lbl" x="{X(cx)}" y="{Y(cy-0.13)}" text-anchor="middle">cuboid 01: {c["L"]*100:.0f}×{c["W"]*100:.0f}×{c["H"]*100:.0f} cm · cuboid 02: {c2["L"]*100:.0f}×{c2["W"]*100:.1f}×{c2["H"]*100:.1f} cm · jaw opening 8.9 cm</text>')
    rb = CFG["robot"]["base_pos"]
    out.append(f'<circle cx="{X(rb[0])}" cy="{Y(rb[1])}" r="18" class="robot"/><text class="lbl" x="{X(rb[0])}" y="{Y(rb[1])+32}" text-anchor="middle">xArm7 base</text>')
    out.append(f'<line class="axis" x1="{X(-0.62)}" y1="{Y(-0.12)}" x2="{X(-0.52)}" y2="{Y(-0.12)}"/><text class="lbl" x="{X(-0.5)}" y="{Y(-0.125)}">x (10 cm)</text>')
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------------------------------------ sections

def sec_plans():
    P = S["plans"]
    parts = []
    # 2x2 matrix
    keys = [k for k in P if not any(k.endswith(s) for s in ("_K1", "_enum")) and P[k]["wall"] == "wall"]
    rows = []
    for k in keys:
        d = P[k]
        for m in METHODS:
            if m in d["methods"]:
                r = d["methods"][m]
                tlabel = "synthetic" if d.get("teacher_source", "synthetic") != "human_video" else "real " + d["teacher"].split("/")[-1]
                rows.append(f'<tr><td>{esc(d["cuboid"])}</td><td>{esc(d["effector"])}</td><td>{esc(tlabel)}</td><td>{MLABEL[m]}</td><td>{esc(r["best_graph"])}</td>'
                            f'<td>{"yes" if r["planning_success"] else "no"}</td><td><b>{r["heldout_success"]:.2f}</b> [{r["heldout_ci"][0]:.2f}, {r["heldout_ci"][1]:.2f}]</td>'
                            f'<td>{r["strict"]:.2f}</td><td>{r["yaw_err_median"]:.1f}</td><td>{r["d_xy"]*100:.1f}</td><td>{r["wall_used"]:.2f}</td><td>{r["transitions"]:.0f}</td>'
                            f'<td>{r["max_f_robot"]:.1f}</td><td>{r["fail"]:.2f}</td><td>{r["time_s"]/60:.0f}</td></tr>')
    parts.append('<div class="tbl"><table><thead><tr><th>cuboid</th><th>effector</th><th>teacher</th><th>method</th><th>graph selected by physics</th><th>plan rollout success</th>'
                 '<th>held-out success (32 starts, Wilson 95%)</th><th>≤5° rate</th><th>median yaw err (°)</th><th>xy drift (cm)</th><th>wall used</th><th>contact transitions</th>'
                 '<th>max robot force (N)</th><th>fail rate</th><th>planner min</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")
    for k in keys:
        d = P[k]
        bars = [(MLABEL[m].replace(" ", " ") if len(MLABEL[m]) < 12 else MLABEL[m], d["methods"][m]["heldout_success"], d["methods"][m]["heldout_ci"], SER[m]) for m in METHODS if m in d["methods"]]
        strip = [(m.replace("_", " "), d["methods"][m].get("per_env_yaw"), SER[m]) for m in METHODS if m in d["methods"]]
        cem = [(MLABEL[m], [(l["iter"], l["best_cost"]) for l in d["methods"][m]["cem_log"]], SER[m], False) for m in METHODS if m in d["methods"] and "cem_log" in d["methods"][m]]
        clips = "".join(video(d["methods"][m]["video"]["path"], f"plan_{k}_{m}.mp4", f"{MLABEL[m]} · {d['cuboid']} · {d['effector']} · graph {d['methods'][m]['best_graph']} · held-out start 100000 · CPU replay: "
                              + ("success" if d["methods"][m]["video"]["success"] else f"fail, yaw err {d['methods'][m]['video']['yaw_err_deg']:.1f}°"))
                        for m in METHODS if m in d["methods"] and d["methods"][m].get("video"))
        phases = "".join(f'<li>{MLABEL[m]}: ' + "; ".join(f'push {i+1}: face {int(p[0])} s={p[1]:+.2f} h={p[2]:.2f} δ={np.degrees(p[3]):+.0f}° d={p[4]*100:.0f} cm' for i, p in enumerate(d["methods"][m]["P"])) + "</li>"
                         for m in METHODS if m in d["methods"])
        tlabel = "synthetic teacher" if d.get("teacher_source", "synthetic") != "human_video" else "real teacher " + d["teacher"].split("/")[-1]
        parts.append(f'<h3>{esc(d["cuboid"])} · {esc(d["effector"])} · wall · {esc(tlabel)} · graphs tried: {esc(", ".join(d["graphs"]))}</h3>'
                     f'<div class="row">{bar_chart(bars, "Held-out success by method (32 starts)")}{dots(strip, "Final yaw error per held-out start")}</div>'
                     f'<div class="row">{line_chart(cem, "CEM best cost per iteration (same budget: 64 × 6 rollouts)", "iteration", "best cost", xmax=5)}'
                     f'<div class="note"><b>Selected plans</b><ul>{phases}</ul></div></div>{legend([(MLABEL[m], SER[m]) for m in METHODS])}'
                     f'<div class="clips">{clips}</div>')
    return "".join(parts)


def sec_ablations():
    P = S["plans"]
    rows = []
    for k, d in P.items():
        tag = "no wall" if d["wall"] == "none" else ("corner" if d["wall"] == "corner" else ("one phase (K=1)" if k.endswith("_K1") else ("enumerator proposer" if k.endswith("_enum") else None)))
        if tag is None:
            continue
        for m, r in d["methods"].items():
            rows.append(f'<tr><td>{esc(tag)}</td><td>{esc(d["cuboid"])} / {esc(d["effector"])}</td><td>{MLABEL[m]}</td><td>{esc(r["best_graph"])}</td><td><b>{r["heldout_success"]:.2f}</b> [{r["heldout_ci"][0]:.2f}, {r["heldout_ci"][1]:.2f}]</td>'
                        f'<td>{r["yaw_err_median"]:.1f}</td><td>{r["wall_used"]:.2f}</td><td>{r["fail"]:.2f}</td></tr>')
    if not rows:
        return "<p class='note'>Ablation runs not finished.</p>"
    return ('<div class="tbl"><table><thead><tr><th>ablation</th><th>setting</th><th>method</th><th>graph</th><th>held-out success</th><th>median yaw err (°)</th><th>wall used</th><th>fail</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def sec_real_videos():
    V = S.get("videos") or {}
    if not V:
        return "<p class='note'>No real videos processed.</p>"
    parts = []
    names = dict(video_01="video 01 · white travel adapter (reorient_1.mp4)", video_02="video 02 · black power bank (reorient_2.mp4)")
    for v, d in V.items():
        rot = "".join(f'<tr><td>{p["t"][0]:.2f}–{p["t"][1]:.2f}</td><td>{p["dyaw_deg"]:+.0f}</td><td>{esc(", ".join(p["functions"]))}</td></tr>' for p in d["rotation_phases"])
        dims = d["dims_m"]; sig = d["dims_sigma_m"]
        parts.append(f'<h3>{esc(names.get(v, v))}</h3><div class="row">'
                     f'{video(R / "teacher" / v / "overlay.mp4", f"real_{v}.mp4", f"{v}: tracked top-face box (black), object axes, fingertip contacts and 0.5 s contact-flow trails; filled = side-face contact, hollow = inside the footprint (top or under), small = off")}'
                     f'<div><div class="tbl"><table><tbody>'
                     f'<tr><th>frames / fps</th><td>{d["n_frames"]} / {d["fps"]:.0f}</td></tr>'
                     f'<tr><th>hand detected</th><td>{d["hand_detected_frac"]*100:.0f}% of frames</td></tr>'
                     f'<tr><th>object tracking</th><td>{esc(d["yaw_source"])}</td></tr>'
                     f'<tr><th>scale</th><td>~{d["px_per_m_hand_model"]:.0f} px/m from the hand model, ±{d["px_per_m_sigma_rel"]*100:.0f}% (no ruler in the clip)</td></tr>'
                     f'<tr><th>top face L × W</th><td>{dims[0]*100:.1f} × {dims[1]*100:.1f} cm (± {sig[0]*100:.1f} / {sig[1]*100:.1f}); height not observable</td></tr>'
                     f'<tr><th>box size jitter</th><td>{d["rect_size_std_px"][0]:.0f} / {d["rect_size_std_px"][1]:.0f} px</td></tr>'
                     f'<tr><th>total yaw change</th><td>{d["yaw_total_change_deg"]:+.0f}° over the clip (max {d["max_yaw_jump_deg_per_frame"]:.1f}°/frame)</td></tr>'
                     f'<tr><th>unknown</th><td>{esc(", ".join(d["unknown"]))}</td></tr></tbody></table></div>'
                     f'<div class="tbl"><table><thead><tr><th>rotation phase (s)</th><th>Δyaw (°)</th><th>inferred functions (forces unknown)</th></tr></thead><tbody>{rot}</tbody></table></div></div></div>')
        if (R / "teacher" / v / "anchor_frame.jpg").exists() and v == "video_01":
            parts.append(img(R / "teacher" / v / "anchor_frame.jpg", f"anchor_{v}.jpg", "video 01: manual anchor box at frame 0 (published in annotation.json); colour segmentation of the white adapter leaks into the bright table, so the box is tracked by CSRT position + texture rotation", cls="fig small"))
    crops = [(k, d) for k, d in (S.get("plans") or {}).items() if d.get("teacher_crop")]
    if crops:
        parts.append("<p class='note'>Planner input: each real record is cropped to the contiguous window of phases whose net yaw is closest to the +90° goal: " +
                     "; ".join(f"{esc(d['teacher'].split('/')[-1])} → [{d['teacher_crop']['t0']:.2f}, {d['teacher_crop']['t1']:.2f}] s, net {d['teacher_crop']['net_yaw_deg']:+.0f}°" for k, d in crops) + ".</p>")
    return "".join(parts)


def sec_teacher():
    T = S.get("teacher") or {}
    parts = []
    for vid, d in T.items():
        sens = "".join(f'<tr><td>{s["noise_px"]:.0f}</td><td>{s["n_phases"]}</td><td>{s["n_rotation_phases"]}</td><td>{", ".join(str(x) for x in s["rotation_dyaw_deg"])}</td><td>{s["reproj_mean_m"]*1000:.0f}</td></tr>' for s in d["sensitivity"])
        cub = d["cuboid"]
        v0 = video(R / "teacher" / f"synthetic_{cub}" / "overlay.mp4", f"teacher_{cub}.mp4", f"T0 synthetic multifinger teacher ({cub}): LP contact forces, contact-flow trails")
        v1 = video(R / "teacher" / f"{vid}_standin" / "overlay.mp4", f"standin_{vid}.mp4", f"T1 importer on the synthetic stand-in clip ({vid}): filled = annotated keyframes, hollow = interpolated, forces unknown")
        parts.append(f'<h3>{esc(vid)} (stand-in for the missing real clip) · {esc(cub)}</h3>'
                     f'<div class="clips">{v0}{v1}</div>'
                     f'<div class="row"><div class="tbl"><table><thead><tr><th>keyframe jitter (px)</th><th>phases</th><th>rotation phases</th><th>rotation Δyaw (°)</th><th>reprojection face dist (mm)</th></tr></thead><tbody>{sens}</tbody></table></div>'
                     f'<div class="note">dims true {[round(x,3) for x in d["dims_true"]]} m, annotated {d["dims_annotated"]} m (height not observable from the top view, σ = 2 cm)</div></div>')
    pt = (R / "teacher" / "synthetic_cuboid_01" / "phases.txt")
    if pt.exists():
        parts.append(f'<pre class="phases">{esc(pt.read_text())}</pre>')
    return "".join(parts)


def sec_tools():
    T = S.get("tools")
    if not T:
        return ""
    rows = "".join(f'<tr><td>agent</td><td>{esc(r["id"])}</td><td>{r["score"]}</td><td>{"held" if r["held"] else "rejected by physics"}</td><td>{esc(r["rationale"])}</td></tr>' for r in T["agent"])
    rows += "".join(f'<tr><td>heuristic</td><td>{esc(r["id"])}</td><td>{r["score"]:.1f}</td><td>{"held" if r["held"] else "rejected by physics"}</td><td>elongation</td></tr>' for r in T["heuristic"])
    pf = "".join(f'<tr><td>{esc(k)}</td><td>{v.get("f_left",0):.0f} / {v.get("f_right",0):.0f}</td><td>{v.get("settle_rot_deg",0):.1f}</td><td>{v.get("slip_t_m",0)*1000:.2f}</td><td>{"yes" if v.get("held") else "no"}</td></tr>' for k, v in T["preflight"].items())
    clips = "".join(video(R / "tools" / f"preflight_{k}.mp4", f"preflight_{k}.mp4", f"grasp preflight {k}: close (kinematic hold, preflight only), settle, retention test → {'held' if v.get('held') else 'not held'}") for k, v in T["preflight"].items())
    return (f'<div class="tbl"><table><thead><tr><th>proposer</th><th>YCB item</th><th>score</th><th>preflight</th><th>rationale</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<div class="tbl"><table><thead><tr><th>tool</th><th>pad forces L / R (N)</th><th>settle rotation (°)</th><th>slip in retention test (mm)</th><th>validated</th></tr></thead><tbody>{pf}</tbody></table></div>'
            f'<div class="clips">{clips}</div>')


def sec_rl():
    RL = S.get("rl") or {}
    if not RL:
        return "<p class='note'>Learning stage: not run (gated on planner success).</p>"
    parts = []
    demos = S.get("demos") or {}
    for k, d in demos.items():
        parts.append(f'<p class="note">Demonstrations {esc(k)}: {d["n_success_counted"]} successful planner episodes counted (cap {d["cap"]}, {d["n_tries"]} tries, {d["n_train"]} train / {d["n_val"]} val starts, {d["bank_entries"]} reset-bank snapshots).</p>')
    for k, d in (S.get("bc") or {}).items():
        parts.append(f'<p class="note">BC {esc(k)}: {d["n_train_eps"]} train / {d["n_val_eps"]} val episodes; final actor MSE {d["log"][-1]["actor_mse"]:.4f} (val {d["log"][-1]["val_actor_mse"]:.4f}).</p>')
    by_var = {}
    for name, r in RL.items():
        by_var.setdefault(r["variant"], []).append(r)
    tok = dict(A="--s1", B="--s2", C="--s3", D="--s4", F="--s5")
    series, rows = [], []
    for v, runs in sorted(by_var.items()):
        for r in runs:
            series.append((f"{VAR.get(v, v)} seed {r['seed']}", [(e["step"], e["success"]) for e in r["evals"]], tok.get(v, "--s6"), r["seed"] % 2 == 0))
        finals = [r["final"] for r in runs if r["final"] is not None]
        ev0 = [r["evals"][0]["success"] for r in runs if r["evals"]]
        rows.append(f'<tr><td>{VAR.get(v, v)}</td><td>{len(runs)}</td><td>{fmt(float(np.mean(ev0)) if ev0 else None)}</td><td><b>{fmt(float(np.mean(finals)) if finals else None)}</b> ({", ".join(f"{f:.2f}" for f in finals)})</td>'
                    f'<td>{fmt(float(np.mean([r["sps"] for r in runs if r["sps"]])) if any(r["sps"] for r in runs) else None, 0)}</td><td>{"done" if all(r["done"] for r in runs) else "running"}</td></tr>')
    parts.append(line_chart(series, "Held-out success (50 original starts) vs PPO interaction steps", "env steps", "success", ymax=1.0))
    parts.append(legend([(VAR.get(v, v), tok.get(v, "--s6")) for v in sorted(by_var)]))
    parts.append('<div class="tbl"><table><thead><tr><th>variant</th><th>seeds</th><th>success at step 0 (BC alone)</th><th>final success (per seed)</th><th>env steps / s</th><th>status</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")
    clips = "".join(video(f, f"rl_{Path(f).parents[1].name}_{Path(f).name}", f"{Path(f).parents[1].name} · {Path(f).stem}") for f in sorted(R.glob("rl/*/videos/*.mp4")))
    parts.append(f'<div class="clips">{clips}</div>')
    return "".join(parts)


def takeaways():
    P = S["plans"]
    t = []
    for k, d in P.items():
        if d["wall"] != "wall" or k.endswith("_K1") or k.endswith("_enum"):
            continue
        ms = {m: r["heldout_success"] for m, r in d["methods"].items()}
        best = max(ms, key=ms.get)
        tl = "" if d.get("teacher_source", "synthetic") != "human_video" else f" (real {d['teacher'].split('/')[-1]})"
        t.append(f"<li><b>{esc(d['cuboid'])} / {esc(d['effector'])}{tl}</b>: " + ", ".join(f"{MLABEL[m]} {v:.2f}" for m, v in ms.items()) + f". Best: {MLABEL[best]} (graph {esc(d['methods'][best]['best_graph'])}).</li>")
    RL = S.get("rl") or {}
    if RL:
        fin = {}
        for r in RL.values():
            fin.setdefault(r["variant"], []).append(r["final"])
        t.append("<li><b>Learning</b>: " + ", ".join(f"{VAR.get(v, v)} {np.mean([x for x in xs if x is not None]):.2f}" for v, xs in sorted(fin.items()) if any(x is not None for x in xs)) + " held-out success after PPO.</li>")
    return "".join(t)


def main():
    (OUT / "media").mkdir(parents=True, exist_ok=True)
    g1 = S.get("gate1") or {}
    ga, op = g1.get("grasp_attempt", {}), g1.get("oracle_push", {})
    page = f"""<title>Borrowed Dexterity Cuboid Turn</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* layout: single reading column (72ch) with full-width rows for charts and clips; charts are inline SVG to scale */
:root {{ --bg:#f7f6f2; --fg:#1d1c19; --fg2:#5a5852; --line:#dcd9d0; --card:#ffffff; --accent:#9a4a1f; --table:#e8e4d8; --wall:#8b8f96; --cube:#d9a04a;
  --s1:#2a78d6; --s2:#eb6834; --s3:#1baf7a; --s4:#eda100; --s5:#e87ba4; --s6:#6250d6; --good:#008300; --bad:#e34948; --ff-d:"Source Serif 4", Georgia, serif; --ff-b:"IBM Plex Sans", system-ui, sans-serif; --ff-m:"IBM Plex Mono", ui-monospace, monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#e09a6a; --table:#2b2c2a; --wall:#6d7178; --cube:#c08c3c;
  --s1:#3987e5; --s2:#d95926; --s3:#199e70; --s4:#c98500; --s5:#d55181; --s6:#9085e9; color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#e09a6a; --table:#2b2c2a; --wall:#6d7178; --cube:#c08c3c;
  --s1:#3987e5; --s2:#d95926; --s3:#199e70; --s4:#c98500; --s5:#d55181; --s6:#9085e9; color-scheme: dark; }}
body {{ background:var(--bg); color:var(--fg); font-family:var(--ff-b); line-height:1.5; margin:0; padding-block:24px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); }}
main {{ max-width:1100px; margin:0 auto; }}
h1 {{ font-family:var(--ff-d); font-weight:600; font-size:2rem; line-height:1.15; margin:0 0 .25rem; text-wrap:balance; }}
h2 {{ font-family:var(--ff-d); font-weight:600; font-size:1.45rem; margin:2.5rem 0 .6rem; border-bottom:1px solid var(--line); padding-bottom:.3rem; }}
h3 {{ font-size:1.05rem; margin:1.6rem 0 .5rem; color:var(--fg); }}
p, li {{ max-width:72ch; }}
.eyebrow {{ font-family:var(--ff-m); font-size:.75rem; letter-spacing:.08em; text-transform:uppercase; color:var(--fg2); }}
.lead {{ font-size:1.05rem; color:var(--fg2); }}
.take {{ background:var(--card); border:1px solid var(--line); border-left:4px solid var(--accent); padding:.8rem 1rem; }}
.take li {{ margin:.3rem 0; }}
.row {{ display:flex; flex-wrap:wrap; gap:16px; align-items:flex-start; margin:.6rem 0; }}
.row > * {{ flex:1 1 420px; min-width:0; }}
.chart {{ width:100%; height:auto; background:var(--card); border:1px solid var(--line); border-radius:6px; }}
.chart .ct {{ font: 600 13px var(--ff-b); fill:var(--fg); }}
.chart .tick {{ font: 11px var(--ff-m); fill:var(--fg2); }}
.chart .val {{ font: 11px var(--ff-m); fill:var(--fg); }}
.chart .grid {{ stroke:var(--line); stroke-width:1; }}
.chart .ci {{ stroke:var(--fg2); stroke-width:1.5; }}
.chart .line {{ fill:none; stroke-width:2; }}
.chart .thr {{ stroke:var(--bad); stroke-dasharray:4 4; }}
.chart .med {{ stroke:var(--fg); stroke-width:2; }}
.map {{ width:100%; height:auto; background:var(--card); border:1px solid var(--line); border-radius:6px; }}
.map .table {{ fill:var(--table); }} .map .wall {{ fill:var(--wall); }} .map .cube {{ fill:var(--cube); stroke:var(--fg); stroke-width:1; }} .map .goal {{ fill:none; stroke-dasharray:5 4; }}
.map .region {{ fill:none; stroke:var(--fg2); stroke-dasharray:2 3; }} .map .robot {{ fill:var(--fg2); }} .map .lbl {{ font:11px var(--ff-m); fill:var(--fg); }} .map .axis {{ stroke:var(--fg); stroke-width:2; }}
.legend {{ display:flex; flex-wrap:wrap; gap:12px; font-size:.85rem; color:var(--fg2); margin:.3rem 0 .8rem; }}
.legend i {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:6px; vertical-align:-1px; }}
.tbl {{ overflow-x:auto; margin:.6rem 0; }}
table {{ border-collapse:collapse; font-size:.84rem; font-variant-numeric:tabular-nums; min-width:100%; }}
th, td {{ text-align:left; padding:.35rem .55rem; border-bottom:1px solid var(--line); vertical-align:top; }}
th {{ font-weight:600; color:var(--fg2); font-size:.78rem; }}
.clips {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); gap:14px; margin:.8rem 0; }}
.clip video, .fig img {{ width:100%; max-width:100%; border-radius:6px; background:#000; display:block; }}
.fig img {{ background:transparent; }} .fig.small {{ max-width:360px; }}
figure {{ margin:0; }} figcaption {{ font-size:.8rem; color:var(--fg2); margin-top:.3rem; }}
.note {{ font-size:.9rem; color:var(--fg2); }}
.phases {{ font:12px var(--ff-m); background:var(--card); border:1px solid var(--line); padding:.7rem; overflow-x:auto; }}
</style>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
<main>
<div class="eyebrow">Borrowed dexterity · functional contact redistribution · xArm7 + UFACTORY jaw gripper · ManiSkill 3.0.1 · {esc(S["plans"][next(iter(S["plans"]))]["git"] if S["plans"] else "")}</div>
<h1>Turning an ungraspable cuboid by 90° with a jaw, a tool and a wall</h1>
<p class="lead">Can the physical functions of a multifinger demonstration (support, drive the rotation, resist translation, stabilize) be redistributed to a simple gripper, a grasped YCB tool and the environment, and executed in physics? One scene, two cuboids, two effectors, four planning methods with the same budget, then a gated BC → PPO stage. All numbers are measured in simulation; nothing is teleported during an episode.</p>
<div class="take"><b>Takeaways</b><ul>{takeaways()}</ul>
<p class="note">The teacher is a labelled <b>synthetic</b> multifinger record (no real overhead cuboid videos were available); the human-video importer runs on a synthetic stand-in clip. Everything is reproducible from <code>scripts/contact_redistribution/</code>.</p></div>

<h2>1 · Task</h2>
<div class="row">{scene_map()}<div>
{img(R / "gate1" / "oracle_push_frame.png", "scene.png", "The scene: xArm7 with the closed jaw as a pushing pad, cuboid 01 with its yaw marker, the wall.")}
<p class="note">Success: |yaw error| ≤ 10°, xy within 8 cm of the start, tilt ≤ 5°, still, no robot contact, held 0.5 s. Diagnostics: ≤ 5°, yaw progress, forces, contact transitions. Gates: explosion speed 2 m/s, any contact force > 80 N, depenetration cap 0.5 m/s.</p>
<p class="note">Gate 1: usable jaw opening {fmt(g1.get("jaw_opening_usable_m", 0.0)*100, 1)} cm &lt; cuboid edges; the grasp attempt presses on the top face with {fmt(abs(ga.get("f_z_on_cube_from_fingers", 0.0)), 0)} N and lifts nothing. An oracle straight push (labelled, not the planner) turns the cuboid {fmt(op.get("yaw_change_deg", 0.0), 1)}° per 6 cm with {fmt(op.get("max_f_robot", 0.0), 1)} N.</p></div></div>
<div class="clips">{video(R / "gate1" / "grasp_attempt.mp4", "gate1_grasp.mp4", "Gate 1 · grasp attempt on cuboid 01: the open jaw lands on the top face, closing lifts nothing")}{video(R / "gate1" / "oracle_push.mp4", "gate1_push.mp4", "Gate 1 · oracle straight push (feasibility only): 10.5° yaw per 6 cm, 1.6 N")}</div>

<h2>2 · Teacher: real overhead videos, fingertip tracking and functional phases</h2>
<p class="note">Two real clips (palm-up in-hand reorientation). Fingertips: MediaPipe hand landmarker; object top face: colour segmentation (power bank) or a manually anchored box tracked by CSRT + texture rotation (adapter). Contact = fingertip inside the top-face footprint; whether it touches the top or the underside is not observable from above. Forces are unknown throughout. The real objects (≈ 6–11 cm) are smaller than the simulated cuboids; the transfer is task-level (yaw goal and contact functions), not object-scale.</p>
{sec_real_videos()}
<h3>Synthetic stand-in teacher (used before the clips were available; kept for the LP-force phase inference)</h3>
{sec_teacher()}

<h2>3 · Student plans: 2 cuboids × 2 effectors × 4 methods</h2>
<p class="note">Same primitives (two state-conditioned push phases), same CEM budget (64 rollouts × 6 iterations, GPU PhysX), same environment. Candidate contact graphs are enumerated from the sources; physics selects the graph. Held-out: 32 unseen start poses (seeds 100000+) with the held-out friction set, executed closed loop at phase boundaries.</p>
{sec_plans()}

<h2>4 · Ablations</h2>
{sec_ablations()}

<h2>5 · Tool mode: YCB proposals and physics validation</h2>
{sec_tools()}

<h2>6 · Learning: ≤ 12 planner demonstrations → BC → PPO</h2>
{sec_rl()}
</main>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        dst = OUT / "media" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
    print("wrote", OUT / "index.html", "media", len(MEDIA))


if __name__ == "__main__":
    main()
