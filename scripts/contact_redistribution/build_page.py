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
TAGS = dict(_K1="one phase (K=1)", _enum="enumerator proposer", _goal2x="goal-only 2× budget", _180="180° goal, K=3", _real1="real teacher video_01", _real2="real teacher video_02")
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
        t_, tl_ = run_tag(k)
        tag = "no wall" if d["wall"] == "none" else ("corner" if d["wall"] == "corner" else (tl_ if t_ in ("_K1", "_enum", "_goal2x") else None))
        if tag is None:
            continue
        tag = f'{tag} · {d["pipeline_id"]}' 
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
        parts.append(f'<h3>synthetic teacher · {esc(cub)} (right: the video importer exercised on a synthetic stand-in clip, {esc(vid)}_standin)</h3>'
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
        tg, tl_ = run_tag(k)
        if d["wall"] != "wall" or tg in ("_K1", "_enum", "_goal2x"):
            continue
        ms = {m: r["heldout_success"] for m, r in d["methods"].items()}
        best = max(ms, key=ms.get)
        tl = "" if d.get("teacher_source", "synthetic") != "human_video" else f" (real {d['teacher'].split('/')[-1]})"
        t.append(f"<li><b>{esc(d['cuboid'])} / {esc(d['effector'])} / {d['goal_yaw_deg']:.0f}°{tl} · {d['pipeline_id']}</b>: " + ", ".join(f"{MLABEL[m]} {v:.2f}" for m, v in ms.items()) + f". Best: {MLABEL[best]} (graph {esc(d['methods'][best]['best_graph'])}).</li>")
    RL = S.get("rl") or {}
    if RL:
        fin = {}
        for r in RL.values():
            fin.setdefault(r["variant"], []).append(r["final"])
        t.append("<li><b>Learning</b>: " + ", ".join(f"{VAR.get(v, v)} {np.mean([x for x in xs if x is not None]):.2f}" for v, xs in sorted(fin.items()) if any(x is not None for x in xs)) + " held-out success after PPO.</li>")
    return "".join(t)


# ------------------------------------------------------------------------------------------------ method figures

def run_tag(k):
    for t, lab in TAGS.items():
        if k.replace("@v1", "").endswith(t):
            return t, lab
    return "", ""


def _wrap(text, n):
    words, lines, cur = text.split(" "), [], ""
    for w_ in words:
        if len(cur) + len(w_) + 1 > n and cur:
            lines.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    return lines


def pipeline_svg():
    """Flow of the method: boxes with arrows (inline SVG, theme tokens)."""
    steps = [("teacher record", "video tracking or synthetic: object pose + hand contacts, forces mostly unknown"),
             ("functional phases", "support · drive rotation · resist translation · maintain pivot · release"),
             ("required functions R", "teacher-independent names with confidence"),
             ("sources & graphs", "jaw or tool (active) + table, wall (passive); every function assigned"),
             ("push-phase plans Θ", "face, s, h, δ, d, ψ per phase; recomputed from the measured pose"),
             ("CEM with physics", "64 × 6 rollouts per graph; cost = goal + unrealised functions"),
             ("held-out check", "32 unseen starts; success is measured, never assumed")]
    bw, bh, gap = 138, 92, 12
    w = 8 + len(steps) * (bw + gap)
    out = [f'<svg class="chart diagram" viewBox="0 0 {w} 140" role="img" aria-label="method pipeline">']
    for i, (a, b) in enumerate(steps):
        x = 8 + i * (bw + gap)
        out.append(f'<rect x="{x}" y="14" width="{bw}" height="{bh}" rx="8" class="box"/>')
        out.append(f'<text class="bt" x="{x + bw/2}" y="34" text-anchor="middle">{esc(a)}</text>')
        for j, ln in enumerate(_wrap(b, 24)[:4]):
            out.append(f'<text class="bs" x="{x + bw/2}" y="{50 + 13 * j}" text-anchor="middle">{esc(ln)}</text>')
        if i < len(steps) - 1:
            out.append(f'<path class="arrow" d="M{x + bw + 2},60 L{x + bw + gap - 2},60"/>')
    out.append(f'<text class="bs" x="8" y="128">teacher side: what the hand did and why  →  student side: which resource can do the same function here, verified by physics</text></svg>')
    return "".join(out)


def push_geometry_svg():
    """Top view of one push phase: cuboid, chosen face, contact point c, push direction u (angle δ to the inward
    normal), lateral offset s, effector lead ℓ. Formulas are listed below the drawing."""
    import math
    w, h = 560, 400
    cx, cy = 200, 100
    L, W = 150, 110
    out = [f'<svg class="chart diagram" viewBox="0 0 {w} {h}" role="img" aria-label="push phase geometry">']
    out.append(f'<rect x="{cx-L/2}" y="{cy-W/2}" width="{L}" height="{W}" class="cubebox"/>')
    out.append(f'<text class="bs" x="{cx}" y="{cy+4}" text-anchor="middle">object B (top view)</text>')
    out.append(f'<text class="bs" x="{cx+L/2+6}" y="{cy+4}">face 0 (+x)</text><text class="bs" x="{cx-L/2-70}" y="{cy+4}">face 2 (−x)</text>')
    out.append(f'<text class="bs" x="{cx}" y="{cy-W/2-6}" text-anchor="middle">face 1 (+y)</text>')
    px, py = cx + 0.4 * L / 2, cy + W / 2
    out.append(f'<circle cx="{px}" cy="{py}" r="5" class="pt"/><text class="bs" x="{px+9}" y="{py+4}">c (face 3, offset s)</text>')
    out.append(f'<path class="dim" d="M{cx},{py+14} L{px},{py+14}"/><text class="bs" x="{(cx+px)/2}" y="{py+27}" text-anchor="middle">s·b</text>')
    out.append(f'<path class="normal" d="M{px},{py+70} L{px},{py+8}"/><text class="bs" x="{px+5}" y="{py+68}">−n (inward normal)</text>')
    dlt = math.radians(-32)
    ux, uy = math.sin(dlt), -math.cos(dlt)
    out.append(f'<path class="push" d="M{px-ux*70},{py-uy*70} L{px-ux*7},{py-uy*7}"/><text class="bs" x="{px-ux*78-70}" y="{py-uy*78+12}">u = R_z(δ)(−n)</text>')
    out.append(f'<path class="dim" d="M{px},{py+42} A42,42 0 0 1 {px-ux*42},{py-uy*42}"/><text class="bs" x="{px-14}" y="{py+56}">δ</text>')
    ex, ey = px - ux * 62, py - uy * 62
    out.append(f'<g transform="translate({ex},{ey}) rotate({-32})"><rect x="-30" y="-10" width="60" height="20" rx="4" class="eff"/><text class="bs" x="0" y="4" text-anchor="middle">effector</text></g>')
    out.append(f'<text class="bs" x="{ex+40}" y="{ey+4}">ℓ = lead beyond the functional point</text>')
    y0 = 262
    out.append(f'<line class="grid" x1="12" x2="{w-12}" y1="{y0-14}" y2="{y0-14}"/>')
    for j, ln in enumerate(["c = p_B + R_B( n·a + t·s·b + e_z(h − ½)H )        u = R_z(δ)(−R_B n),  u_z = 0",
                            "γ_tcp = atan2(u_x, −u_y) + ψ        p_tcp = c − x_tcp f_x − y_tcp f_y",
                            "z_tcp = max(h·H + z_off, z_tip + 8 mm)        jaw: ℓ = leading finger face",
                            "tool: ℓ(ψ) = max (v_xy − f_xy)·u_tcp over tool vertices v inside the height band",
                            "waypoints: transit at z_clear → c − u(ℓ+3 cm) → push to c + u(d−ℓ) at 6 cm/s → retreat",
                            "per phase: face ∈ {0..3}, s ∈ [−.9,.9], h ∈ [.15,.9], δ ∈ [−1,1] rad, d ≤ 16 cm, ψ (tools)",
                            "closed loop: the phase is recomputed from the measured pose when it starts"]):
        out.append(f'<text class="bs" x="12" y="{y0 + 17 * j}">{esc(ln)}</text>')
    out.append("</svg>")
    return "".join(out)


def mapping_table(d):
    """Function → teacher contact (evidence) → student source for the selected functional graph of a run."""
    req = d.get("required_functions") or {}
    fm = d["methods"].get("functional")
    if not fm:
        return ""
    gid = fm["best_graph"]
    assign = {}
    run = Path(d["run_dir"])
    pf = run / f"functional_{gid.replace('+', '_')}.json"
    if pf.exists():
        assign = json.loads(pf.read_text())["graph"].get("assignment", {})
    rows = "".join(f'<tr><td>{esc(f)}</td><td>{c:.2f}</td><td>{esc(assign.get(f, "—"))}</td></tr>' for f, c in sorted(req.items(), key=lambda kv: -kv[1]))
    return (f'<div class="tbl"><table><thead><tr><th>required function (from the teacher)</th><th>confidence</th><th>student source assigned in graph {esc(gid)}</th></tr></thead><tbody>{rows}</tbody></table></div>')


def teacher_intervals(tdir, crop=None):
    f = Path(tdir) / "teacher_record.json"
    if not f.exists():
        return None
    rec = json.loads(f.read_text())
    ts = np.asarray(rec["t"]); pose = np.asarray(rec["pose"])
    yaw = np.unwrap(np.arctan2(2 * (pose[:, 3] * pose[:, 6] + pose[:, 4] * pose[:, 5]), 1 - 2 * (pose[:, 5] ** 2 + pose[:, 6] ** 2)))
    t0, t1 = (crop["t0"], crop["t1"]) if crop else (ts[0], ts[-1])
    ids = sorted({c["contact_id"] for c in rec["contacts"]})
    act = {i: [] for i in ids}
    for c in rec["contacts"]:
        if t0 - 1e-9 <= c["t"] <= t1 + 1e-9:
            act[c["contact_id"]].append((c["t"], bool(c["active"])))
    inter = {}
    for i in ids:
        a = sorted(act[i]); segs = []; on = None
        for t, ac in a:
            if ac and on is None:
                on = t
            if not ac and on is not None:
                segs.append((on, t)); on = None
        if on is not None:
            segs.append((on, a[-1][0]))
        inter[i] = segs
    m = (ts >= t0 - 1e-9) & (ts <= t1 + 1e-9)
    prog = np.degrees(np.abs(yaw[m] - yaw[m][0]))
    return dict(t0=float(t0), t1=float(t1), ids=ids, intervals=inter, t=(ts[m] - t0).tolist(), yaw_progress=prog.tolist(), source=rec["source"])


def timeline_svg(rows, title, lanes, t_end, yaw_curve, w=560, h=230, goal=90.0, markers=None):
    """Contact timeline: one lane per source (shaded while in contact) and the yaw progress curve (0..goal deg)."""
    pl, pr, pt, pb = 70, 12, 26, 30
    lh = 18
    yl0 = pt + 8
    X = lambda t: pl + (w - pl - pr) * t / max(t_end, 1e-6)
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">', f'<text class="ct" x="{pl}" y="17">{esc(title)}</text>']
    for j, (name, segs, tok) in enumerate(lanes):
        y = yl0 + j * lh
        out.append(f'<text class="tick" x="{pl-6}" y="{y+12}" text-anchor="end">{esc(name)}</text><line class="grid" x1="{pl}" x2="{w-pr}" y1="{y+lh-2}" y2="{y+lh-2}"/>')
        for a, b in segs:
            out.append(f'<rect x="{X(a):.1f}" y="{y+2}" width="{max(1.5, X(b)-X(a)):.1f}" height="{lh-6}" rx="2" style="fill:var({tok});opacity:.75"><title>{esc(name)}: {a:.2f}–{b:.2f} s</title></rect>')
    y0 = yl0 + len(lanes) * lh + 10
    hh = h - pb - y0
    Y = lambda v: y0 + hh * (1 - min(max(v, 0), goal) / goal)
    out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{Y(goal):.1f}" y2="{Y(goal):.1f}"/><text class="tick" x="{pl-6}" y="{Y(goal)+4:.1f}" text-anchor="end">{goal:.0f}°</text>')
    out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{Y(0):.1f}" y2="{Y(0):.1f}"/><text class="tick" x="{pl-6}" y="{Y(0)+4:.1f}" text-anchor="end">0°</text>')
    if yaw_curve:
        pts = " ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v in yaw_curve)
        out.append(f'<polyline class="line" points="{pts}" style="stroke:var(--fg)"><title>yaw progress</title></polyline>')
    for m in (markers or []):
        out.append(f'<line class="thr" x1="{X(m[0]):.1f}" x2="{X(m[0]):.1f}" y1="{yl0}" y2="{h-pb}"/><text class="tick" x="{X(m[0])+3:.1f}" y="{h-pb-4}">{esc(m[1])}</text>')
    for g in np.linspace(0, t_end, 5)[:-1]:
        out.append(f'<text class="tick" x="{X(g):.1f}" y="{h-8}" text-anchor="middle">{g:.1f}</text>')
    out.append(f'<text class="tick" x="{w-pr}" y="{h-8}" text-anchor="end">{t_end:.1f} s</text><text class="tick" x="{pl+6}" y="{y0+14}">yaw progress toward the goal</text></svg>')
    return "".join(out)


def student_timeline(trace_path, label_, goal, effector):
    tr = json.loads(Path(trace_path).read_text())
    rows = tr["rows"]
    def segs(key, thr=0.5):
        s, on = [], None
        for r in rows:
            v = r[key] > thr
            if v and on is None:
                on = r["t"]
            if not v and on is not None:
                s.append((on, r["t"])); on = None
        if on is not None:
            s.append((on, rows[-1]["t"]))
        return s
    lanes = [("jaw" if effector == "jaw" else effector.split(":")[1].split("_", 1)[-1], segs("f_robot"), "--s1"), ("wall", segs("f_wall"), "--s2"), ("table", [(0, rows[-1]["t"])], "--s3")]
    yaw0 = abs(goal) - rows[0]["yaw_err"]
    curve = [(r["t"], abs(goal) - r["yaw_err"]) for r in rows]
    markers = []
    last = -1
    for r in rows:
        if r["phase"] != last and r["phase"] > 0:
            markers.append((r["t"], f"push {r['phase']}")); last = r["phase"]
    f = tr["final"]
    tl = f"{label_} · CPU replay: " + ("success" if f["success"] else f"{'fail' if f['fail'] else 'no success'}, {f['yaw_err']:.0f}° left")
    return timeline_svg(rows, tl, lanes, rows[-1]["t"], curve, goal=abs(goal), markers=markers)


def teacher_timeline(tdir, crop, goal):
    ti = teacher_intervals(tdir, crop)
    if ti is None:
        return ""
    toks = {"palm": "--s5", "thumb": "--s2", "index": "--s1", "middle": "--s3", "ring": "--s4", "pinky": "--s6"}
    lanes = [(i, [(a - ti["t0"], b - ti["t0"]) for a, b in ti["intervals"][i]], toks.get(i, "--s6")) for i in ti["ids"]]
    curve = list(zip(ti["t"], ti["yaw_progress"]))
    return timeline_svg(None, f"teacher ({ti['source']}): hand contacts and yaw", lanes, ti["t"][-1] if ti["t"] else 1, curve, goal=abs(goal))


def sec_method():
    P = S["plans"]
    example = next((d for k, d in P.items() if d["pipeline_id"] == "v2" and "functional" in d["methods"]), None) or next((d for d in P.values() if "functional" in d["methods"]), None)
    mt = mapping_table(example) if example else ""
    ex_lab = f'{example["cuboid"]} · {example["effector"]} · {example["pipeline"].split(" · ")[0]}' if example else ""
    return f"""
<p>The pipeline transfers <b>what the hand's contacts did</b>, not where the fingers were. Each box below is one module in <code>src/bdex/contact_redistribution/</code>; the full derivation is in <code>docs/contact_redistribution/METHOD.md</code>.</p>
{pipeline_svg()}
<div class="row"><div>
<h3>1 · From a demonstration to functions</h3>
<p>A teacher record is a time series of the object pose and of hand contacts (point and normal in the object frame, force if known). Phases are cut where the active contact set changes or the object starts/stops rotating. In each phase every contact gets functions from explainable rules with logged evidence, e.g.</p>
<div class="eq">drive_rotation ⇐ sign(τ<sub>i,z</sub>) = sign(Δψ),  τ<sub>i,z</sub> = p<sub>i,x</sub> f<sub>i,y</sub> − p<sub>i,y</sub> f<sub>i,x</sub><br>
resist_translation ⇐ f<sub>i</sub> opposes the other contacts' net force while ‖Δp<sub>xy</sub>‖ &lt; 1 cm<br>
maintain_pivot ⇐ world position of contact i fixed within 5 mm during the rotation</div>
<p>Only the <b>set of functions</b> R of the rotating phases is passed on (with its confidence). For video the forces are unknown, so drive/resist get low confidence and the rules fall back to motion evidence.</p>
<h3>2 · Who can provide each function here</h3>
<p>Sources: jaw pad or a grasped tool (active), table and wall (passive, unilateral). A contact graph is a subset of sources plus an assignment a: R → sources with f ∈ F(a(f)). The enumerator lists every passive subset; the rule-based agent adds a rationale (teacher fingertip that resisted translation → wall). The graph is a <i>candidate</i>: physics picks the one whose optimised plan has the lowest cost.</p>
{mt}
<p class="note">{esc(ex_lab)}: the assignment physics selected.</p>
</div><div>
<h3>3 · A plan is K push phases, instantiated from the measured state</h3>
{push_geometry_svg()}
<h3>4 · Optimisation with the simulator as forward model</h3>
<div class="eq">C = |Δψ<sub>err</sub>|/90° + 3‖Δp<sub>xy</sub>‖ + 2·tilt/45° + 5·fail + 0.5·(1 − success)  (all methods)<br>
functional: + w<sub>f</sub> · [ (1 − wall contact in the phase with the largest rotation) if a function is assigned to the wall  +  (1 − robot contact in that phase) ]<br>
trajectory-only: + w<sub>t</sub> · mean<sub>t</sub> | |ψ<sub>err</sub>(t)| − ψ̂<sub>err</sub>(t) | / Δψ*   ·   direct contact: first (face, s, h) fixed at the teacher's torque-producing fingertip</div>
<p>Cross-entropy method: 64 plans per iteration from a categorical (face) × Gaussian (s, h, δ, d, ψ) distribution, each rolled out in physics on its own start; the 8 best update the distribution (μ ← 0.3μ + 0.7·mean, σ ← 0.3σ + 0.7·std, floor σ<sub>min</sub>), 6 iterations, incumbent kept. The only functional prior is geometric: when the graph relies on the wall, the first push's face distribution tilts toward faces whose outward normal points away from the wall.</p>
<p>Before any phase runs, a <b>geometric screen</b> rejects TCP poses that would put the tool or gripper inside the wall or beyond the measured 0.70 m reach; for tools the yaw ψ is projected onto the nearest feasible of 12 candidates. Nothing counts as success unless the held-out physics rollouts say so.</p>
</div></div>"""


def sec_results_v2():
    """Result blocks for every run, grouped by pipeline; each run: table row, bars, strips, CEM curve, timelines, clips."""
    P = S["plans"]
    parts = []
    for pipe in ("v2", "v1"):
        keys = [k for k in P if P[k]["pipeline_id"] == pipe]
        if not keys:
            continue
        parts.append(f'<h3 class="pipe">{esc(P[keys[0]]["pipeline"])}</h3>')
        rows = []
        for k in keys:
            d = P[k]
            tag, tlab = run_tag(k)
            for m in METHODS:
                if m in d["methods"]:
                    r = d["methods"][m]
                    tlabel = "synthetic" if d.get("teacher_source", "synthetic") != "human_video" else "real " + d["teacher"].split("/")[-1]
                    rows.append(f'<tr><td>{esc(d["cuboid"])}</td><td>{esc(d["effector"])}</td><td>{esc(d["wall"])}</td><td>{d["goal_yaw_deg"]:.0f}°</td><td>{esc(tlab or "—")}</td><td>{esc(tlabel)}</td><td>{MLABEL[m]}</td><td>{esc(r["best_graph"])}</td>'
                                f'<td><b>{r["heldout_success"]:.2f}</b> [{r["heldout_ci"][0]:.2f}, {r["heldout_ci"][1]:.2f}]</td><td>{r["strict"]:.2f}</td><td>{r["yaw_err_median"]:.1f}</td><td>{r["d_xy"]*100:.1f}</td>'
                                f'<td>{r["wall_used"]:.2f}</td><td>{r["max_f_robot"]:.0f}</td><td>{r["fail"]:.2f}</td><td>{d["budget"]["pop"]}×{d["budget"]["iters"]}×{len(r["per_graph"])}</td></tr>')
        parts.append('<div class="tbl"><table><thead><tr><th>cuboid</th><th>effector</th><th>wall</th><th>goal</th><th>variant</th><th>teacher</th><th>method</th><th>graph selected by physics</th>'
                     '<th>held-out success (32 starts, Wilson 95%)</th><th>≤5°</th><th>median yaw err (°)</th><th>xy drift (cm)</th><th>wall used</th><th>max robot force (N)</th><th>fail</th><th>rollouts (pop×iters×graphs)</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")
        for k in keys:
            d = P[k]
            tag, tlab = run_tag(k)
            goal = d["goal_yaw_deg"]
            bars = [(MLABEL[m], d["methods"][m]["heldout_success"], d["methods"][m]["heldout_ci"], SER[m]) for m in METHODS if m in d["methods"]]
            strip = [(m.replace("_", " "), d["methods"][m].get("per_env_yaw"), SER[m]) for m in METHODS if m in d["methods"]]
            cem = [(MLABEL[m], [(l["iter"], l["best_cost"]) for l in d["methods"][m]["cem_log"]], SER[m], False) for m in METHODS if m in d["methods"] and "cem_log" in d["methods"][m]]
            clips = "".join(video(d["methods"][m]["video"]["path"], f"plan_{k.replace('@','_')}_{m}.mp4", f"{MLABEL[m]} · {d['cuboid']} · {d['effector']} · graph {d['methods'][m]['best_graph']} · held-out start · CPU replay: "
                                  + ("success" if d["methods"][m]["video"]["success"] else f"fail, yaw err {d['methods'][m]['video']['yaw_err_deg']:.1f}°"))
                            for m in METHODS if m in d["methods"] and d["methods"][m].get("video"))
            phases = "".join(f'<li><b>{MLABEL[m]}</b>: ' + "; ".join(f'push {i+1}: face {int(p[0])} s={p[1]:+.2f} h={p[2]:.2f} δ={np.degrees(p[3]):+.0f}° d={p[4]*100:.0f} cm' + (f' ψ={np.degrees(p[6]):+.0f}°' if len(p) > 6 and d["effector"] != "jaw" else "") for i, p in enumerate(d["methods"][m]["P"])) + "</li>"
                             for m in METHODS if m in d["methods"])
            tlabel = "synthetic teacher" if d.get("teacher_source", "synthetic") != "human_video" else "real teacher " + d["teacher"].split("/")[-1]
            tls = "".join(student_timeline(d["methods"][m]["trace"], MLABEL[m], goal, d["effector"]) for m in METHODS if m in d["methods"] and d["methods"][m].get("trace"))
            tt = teacher_timeline(d["teacher"], d.get("teacher_crop"), goal) if d.get("teacher") else ""
            parts.append(f'<h3>{esc(d["cuboid"])} · {esc(d["effector"])} · {esc(d["wall"])} · {goal:.0f}° · {esc(tlabel)}{(" · " + esc(tlab)) if tlab else ""} · graphs tried: {esc(", ".join(d["graphs"]))}</h3>'
                         f'<div class="row">{bar_chart(bars, "Held-out success by method (32 starts)")}{dots(strip, "Final yaw error per held-out start")}</div>'
                         f'<div class="row">{line_chart(cem, "CEM best cost per iteration (same budget per method and graph)", "iteration", "best cost", xmax=max(5, d["budget"]["iters"] - 1))}'
                         f'<div class="note"><b>Selected plans</b><ul>{phases}</ul></div></div>{legend([(MLABEL[m], SER[m]) for m in METHODS])}'
                         + (f'<p class="note"><b>Redistribution, visually.</b> Left: which hand contacts were active in the teacher while the object turned. Right: which student sources carried force while the student turned it (CPU replay of the selected plan). The function moves; the contact does not.</p><div class="grid2">{tt}{tls}</div>' if (tt or tls) else "")
                         + f'<div class="clips">{clips}</div>')
    return "".join(parts)


def sec_complexity():
    """Functional vs goal-only across tasks of increasing difficulty (v2 pipeline), budget-matched where available."""
    P = S["plans"]
    rows = []
    for k, d in P.items():
        if d["wall"] != "wall":
            continue
        tag, tlab = run_tag(k)
        if tag in ("_K1", "_enum", "_real1", "_real2", "_goal2x"):
            continue
        if d["pipeline_id"] == "v1" and k.replace("@v1", "") in P:      # superseded by a v2 run of the same setting
            continue
        f = d["methods"].get("functional"); g = d["methods"].get("goal_only")
        g2 = P.get(k.replace("@v1", "") + "_goal2x", {}).get("methods", {}).get("goal_only") if tag == "" else None
        eff = "jaw" if d["effector"] == "jaw" else d["effector"].split(":")[1].split("_", 1)[-1]
        name = f'{d["cuboid"].replace("cuboid_", "c")} {eff} {d["goal_yaw_deg"]:.0f}°' + (" (v1)" if d["pipeline_id"] == "v1" else "")
        rows.append((name, f["heldout_success"] if f else None, g["heldout_success"] if g else None, g2["heldout_success"] if g2 else None,
                     (len(f["per_graph"]) if f else 0), d["budget"]["K"]))
    if not rows:
        return "<p class='note'>No runs finished yet.</p>"
    rows.sort(key=lambda r: (r[5], r[0]))
    w, h = 1000, 280
    pl, pr, pt, pb = 46, 12, 30, 58
    n = len(rows); cw = (w - pl - pr) / n; bw = min(26, cw / 4)
    ys = lambda v: pt + (h - pt - pb) * (1 - v)
    out = [f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="functional vs goal-only across tasks">', f'<text class="ct" x="{pl}" y="18">Does teacher contact information help more as the task gets harder? (held-out success, 32 starts)</text>']
    for g in np.linspace(0, 1, 5):
        out.append(f'<line class="grid" x1="{pl}" x2="{w-pr}" y1="{ys(g):.1f}" y2="{ys(g):.1f}"/><text class="tick" x="{pl-6}" y="{ys(g)+4:.1f}" text-anchor="end">{g:.2g}</text>')
    for i, (name, f, g, g2, ng, K) in enumerate(rows):
        x0 = pl + cw * i + cw / 2
        for j, (v, tok, lab) in enumerate(((f, "--s1", "functional"), (g, "--s2", "goal-only"), (g2, "--s4", "goal-only 2× budget"))):
            if v is None:
                continue
            x = x0 + (j - 1) * (bw + 2)
            out.append(f'<rect x="{x - bw/2:.1f}" y="{ys(v):.1f}" width="{bw}" height="{max(0, ys(0)-ys(v)):.1f}" rx="4" style="fill:var({tok})"><title>{esc(name)} · {lab}: {v:.2f}</title></rect>')
            out.append(f'<text class="val" x="{x:.1f}" y="{ys(v)-4:.1f}" text-anchor="middle">{v:.2f}</text>')
        out.append(f'<text class="tick" x="{x0:.1f}" y="{h-pb+16}" text-anchor="middle">{esc(name)}</text><text class="tick" x="{x0:.1f}" y="{h-pb+30}" text-anchor="middle">K={K}, {ng} graph{"s" if ng != 1 else ""}</text>')
    out.append("</svg>")
    return "".join(out) + legend([("functional (contact functions + graphs)", "--s1"), ("goal-only (same primitives, no teacher)", "--s2"), ("goal-only with 2× iterations", "--s4")])


def sec_selfeval():
    return """
<p><b>The honest question.</b> On the 90° turn of cuboid 01 the goal-only planner, which never sees the demonstration, is as good as or better than functional redistribution. Everything the teacher contributes there is a prior over a search space the optimiser can cover alone in 384 rollouts. If that were the whole story this pipeline would not be justified; a planner with primitives and physics would be the simpler, correct method.</p>
<p><b>Where the demonstration has shown value so far.</b> On cuboid 02 the plan needs the wall as a passive resisting contact; the functional method found the wall graph (0.62) while goal-only did not (0.22) at equal rollouts per graph, but the functional method searched two graphs, so it had twice the budget. The budget-matched run (goal-only, 2× iterations) is the test that decides whether this is information or compute. Direct contact retargeting, i.e. copying the fingertip location, fails everywhere (0.00), which supports transferring <i>functions</i> rather than <i>positions</i>, but is a weak baseline.</p>
<p><b>What would make the research question worth asking.</b> The claim has to be: contact-function structure from a demonstration reduces the search a planner must do, and the reduction grows with the number of contact transitions the task needs. That is testable, and it predicts a widening gap between functional and goal-only as tasks get harder at fixed budget. The 180° task (three pushes, two wall engagements) and the tool tasks (one more free parameter, a thin feasible set) are the first two steps on that axis; the chart above fills in as they finish. If the gap does not widen, the right conclusion is that the demonstration is not needed for this family of tasks and the contribution reduces to the planner, which should then be reported as such.</p>
<p><b>Tasks that would motivate it better than reorientation</b> (not implemented yet): a flat object stood on its side (support changes from table to wall edge, a pivot must be maintained while the push height rises), an object retrieved from a corner (the first contact has to free a face before any rotation is possible, i.e. the order of functions matters), and a tall object that tips unless the resisting contact is placed low. In each the goal-only search space is the same primitives, but the sequence of passive-contact engagements is what the demonstration encodes.</p>
<p><b>What this page does not show.</b> Real hardware, perception from the robot's camera, and any learning result: BC could not replay the planner and BC→PPO stayed at 0.00, so the learning stage is gated off until the planner has a margin to transfer.</p>"""


def sec_status():
    P = S["plans"]
    n2 = sum(1 for d in P.values() if d["pipeline_id"] == "v2")
    q = Path("results/logs/cr_queue.log")
    last = q.read_text().strip().splitlines()[-1] if q.exists() else "no queue log"
    return (f'<p class="note">Compute: the cluster GPUs (GH200, aarch64) cannot run SAPIEN and the login-node GPU is in prohibited compute mode, so v2 runs use a pool of 16 CPU PhysX processes on the x86 login node (one 200-step rollout ≈ 1 s). '
            f'{n2} v2 run(s) finished; queue state: <code>{esc(last)}</code>. v1 numbers (GPU workstation) are kept for reference; they used the tool executor before the fix and no geometric screen.</p>')


def tool_diag():
    imgs = "".join(img(R / "diag" / f, f"diag_{f}", cap, cls="fig") for f, cap in (
        ("spat_top_t62.jpg", "spatula, top view: tool yaw ψ projected to a feasible value, blade approaching the cuboid corner"),
        ("spat_top_t98.jpg", "same push 1.8 s later: the cuboid has turned 27° (CPU replay of a sampled plan, not the optimum)"),
        ("spat_side_t80.jpg", "side view: blade in the cuboid's height band; the transit height now clears the 10 cm wall")))
    return imgs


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
.grid2 {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(420px, 1fr)); gap:16px; margin:.6rem 0; }}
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
.eq {{ font:13px/1.6 var(--ff-m); background:var(--card); border:1px solid var(--line); border-radius:6px; padding:.6rem .8rem; margin:.5rem 0; overflow-x:auto; max-width:none; }}
.diagram .box {{ fill:var(--card); stroke:var(--accent); stroke-width:1.2; }} .diagram .bt {{ font:600 11px var(--ff-b); fill:var(--fg); }} .diagram .bs {{ font:10px var(--ff-m); fill:var(--fg2); }}
.diagram .arrow {{ stroke:var(--fg2); stroke-width:1.5; marker-end:none; }} .diagram .cubebox {{ fill:var(--cube); stroke:var(--fg); opacity:.8; }} .diagram .pt {{ fill:var(--s2); }}
.diagram .normal {{ stroke:var(--fg2); stroke-width:1.5; stroke-dasharray:4 3; }} .diagram .push {{ stroke:var(--s1); stroke-width:3; }} .diagram .dim {{ stroke:var(--fg2); fill:none; stroke-width:1; }} .diagram .eff {{ fill:var(--wall); }}
h3.pipe {{ color:var(--accent); font-family:var(--ff-d); font-size:1.15rem; margin-top:2rem; }}
.phases {{ font:12px var(--ff-m); background:var(--card); border:1px solid var(--line); padding:.7rem; overflow-x:auto; }}
</style>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
<main>
<div class="eyebrow">Borrowed dexterity · functional contact redistribution · xArm7 + UFACTORY jaw gripper · ManiSkill 3.0.1 · {esc(S["plans"][next(iter(S["plans"]))]["git"] if S["plans"] else "")}</div>
<h1>Turning an ungraspable cuboid with a jaw, a tool and a wall</h1>
<p class="lead">A human turns a small box in the hand with four fingers. The robot has two jaw pads, a table and a wall, or a spatula it can hold. Can the <i>functions</i> of the hand's contacts (support, drive the rotation, resist translation, keep a pivot) be reassigned to those resources and executed in physics? And is that reassignment worth more than a planner that never sees the demonstration? Every number is measured in simulation on held-out starts; nothing is teleported.</p>
<div class="take"><b>Takeaways</b><ul>{takeaways()}</ul>{sec_status()}</div>

<h2>1 · Task</h2>
<div class="row">{scene_map()}<div>
{img(R / "gate1" / "oracle_push_frame.png", "scene.png", "The scene: xArm7 with the closed jaw as a pushing pad, cuboid 01 with its yaw marker, the wall.")}
<p class="note">Success: |yaw error| ≤ 10°, xy within 8 cm of the start, tilt ≤ 5°, still, no robot contact, held 0.5 s. Diagnostics: ≤ 5°, yaw progress, forces, contact transitions. Gates: explosion speed 2 m/s, any contact force > 80 N, depenetration cap 0.5 m/s, tool slip > 5 cm or 30°.</p>
<p class="note">Gate 1: usable jaw opening {fmt(g1.get("jaw_opening_usable_m", 0.0)*100, 1)} cm &lt; cuboid edges; the grasp attempt presses on the top face with {fmt(abs(ga.get("f_z_on_cube_from_fingers", 0.0)), 0)} N and lifts nothing. An oracle straight push (labelled, not the planner) turns the cuboid {fmt(op.get("yaw_change_deg", 0.0), 1)}° per 6 cm with {fmt(op.get("max_f_robot", 0.0), 1)} N.</p></div></div>
<div class="clips">{video(R / "gate1" / "grasp_attempt.mp4", "gate1_grasp.mp4", "Gate 1 · grasp attempt on cuboid 01: the open jaw lands on the top face, closing lifts nothing")}{video(R / "gate1" / "oracle_push.mp4", "gate1_push.mp4", "Gate 1 · oracle straight push (feasibility only): 10.5° yaw per 6 cm, 1.6 N")}</div>

<h2>2 · Method: redistribute functions, not fingers</h2>
{sec_method()}

<h2>3 · Teacher: real overhead videos, fingertip tracking and functional phases</h2>
<p class="note">Two real clips (palm-up in-hand reorientation). Fingertips: MediaPipe hand landmarker; object top face: colour segmentation (power bank) or a manually anchored box tracked by CSRT + texture rotation (adapter). Contact = fingertip inside the top-face footprint; whether it touches the top or the underside is not observable from above. Forces are unknown throughout. The real objects (≈ 6–11 cm) are smaller than the simulated cuboids; the transfer is task-level (yaw goal and contact functions), not object-scale.</p>
{sec_real_videos()}
<h3>Synthetic multifinger teacher (LP contact forces; the only teacher with known forces)</h3>
{sec_teacher()}

<h2>4 · Results: 2 cuboids × effectors × 4 methods, same budget</h2>
<p class="note">Same primitives (state-conditioned push phases), same CEM budget per method and graph (64 rollouts × 6 iterations unless stated), same environment. Candidate contact graphs are enumerated from the sources; physics selects the graph. Held-out: 32 unseen start poses (seeds 100000+) with the held-out friction set, executed closed loop at phase boundaries. Two pipelines are shown separately and are not mixed in one chart.</p>
{sec_results_v2()}

<h2>5 · Does the demonstration earn its place? Functional vs goal-only as tasks get harder</h2>
{sec_complexity()}
{sec_selfeval()}

<h2>6 · Tool mode: YCB proposals, physics validation, and what broke</h2>
<p class="note">First tool runs (v1) rotated nothing. Single-env traces found two geometric causes: the tool was always held with its handle perpendicular to the push, putting the TCP 27 cm sideways from the contact (often out of reach), and the second phase lowered the spatula onto the 10 cm wall, levering it out of the grasp (slip 7° → 29°). The blade's leading edge was also above the cuboid for part of the push. v2 adds the tool yaw ψ, a height-aware lead, a wall-clearing transit height and the geometric screen.</p>
<div class="clips">{tool_diag()}</div>
{sec_tools()}

<h2>7 · Ablations</h2>
{sec_ablations()}

<h2>8 · Learning: ≤ 12 planner demonstrations → BC → PPO (gated; paused)</h2>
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
