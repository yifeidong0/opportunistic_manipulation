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
METHODS = ["functional", "functional_wrench", "task_informed", "wrench_informed", "goal_only", "trajectory_only", "direct_contact"]
MLABEL = dict(functional="Functional redistribution", functional_wrench="Functional + teacher wrench", task_informed="Task-informed (no teacher)",
              wrench_informed="Wrench screen prior (no teacher)", goal_only="Goal-only", trajectory_only="Trajectory-only", direct_contact="Direct contact retargeting")
SER = dict(functional="--s1", functional_wrench="--s5", task_informed="--s6", wrench_informed="--s7", goal_only="--s2", trajectory_only="--s3", direct_contact="--s4")
GOALS = dict(yaw="turn +90° (yaw)")
TAGS = dict(_K1="one push (K=1)", _enum="enumerator proposer", _goal2x="goal-only 2× budget", _180="180° goal, K=3", _real1="real teacher video_01", _real2="real teacher video_02", _K3d08="K=3, push ≤ 8 cm", _K3="K=3", _d08="push ≤ 8 cm", _s4goal2x="4 starts/plan, 2× iterations", _s4="4 starts/plan", _K1c="one push (K=1)", _c="")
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
        tag = "no wall" if d["wall"] == "none" else ("corner" if d["wall"] == "corner" else (tl_ if t_ in ("_K1", "_enum", "_goal2x", "_K3", "_d08", "_K3d08", "_s4", "_s4goal2x") else None))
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
                     f'<div><details><summary>Tracking details</summary><div class="tbl"><table><tbody>'
                     f'<tr><th>frames / fps</th><td>{d["n_frames"]} / {d["fps"]:.0f}</td></tr>'
                     f'<tr><th>hand detected</th><td>{d["hand_detected_frac"]*100:.0f}% of frames</td></tr>'
                     f'<tr><th>object tracking</th><td>{esc(d["yaw_source"])}</td></tr>'
                     f'<tr><th>scale</th><td>~{d["px_per_m_hand_model"]:.0f} px/m from the hand model, ±{d["px_per_m_sigma_rel"]*100:.0f}% (no ruler in the clip)</td></tr>'
                     f'<tr><th>top face L × W</th><td>{dims[0]*100:.1f} × {dims[1]*100:.1f} cm (± {sig[0]*100:.1f} / {sig[1]*100:.1f}); height not observable</td></tr>'
                     f'<tr><th>box size jitter</th><td>{d["rect_size_std_px"][0]:.0f} / {d["rect_size_std_px"][1]:.0f} px</td></tr>'
                     f'<tr><th>total yaw change</th><td>{d["yaw_total_change_deg"]:+.0f}° over the clip (max {d["max_yaw_jump_deg_per_frame"]:.1f}°/frame)</td></tr>'
                     f'<tr><th>unknown</th><td>{esc(", ".join(d["unknown"]))}</td></tr></tbody></table></div></details>'
                     f'<div class="tbl"><table><thead><tr><th>rotation phase (s)</th><th>Δyaw (°)</th><th>inferred functions (forces unknown)</th></tr></thead><tbody>{rot}</tbody></table></div></div></div>')
        if (R / "teacher" / v / "anchor_frame.jpg").exists() and v == "video_01":
            pass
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
        parts.append(f'<div class="clips">{v0}{v1}</div>'
                     f'<details><summary>Importer sensitivity ({esc(cub)})</summary><div class="row"><div class="tbl"><table><thead><tr><th>keyframe jitter (px)</th><th>phases</th><th>rotation phases</th><th>rotation Δyaw (°)</th><th>reprojection face dist (mm)</th></tr></thead><tbody>{sens}</tbody></table></div>'
                     f'<div class="note">dims true {[round(x,3) for x in d["dims_true"]]} m, annotated {d["dims_annotated"]} m (height not observable from the top view, σ = 2 cm)</div></div></details>')
    pt = (R / "teacher" / "synthetic_cuboid_01" / "phases.txt")
    if pt.exists():
        parts.append(f'<details><summary>Inferred phases (synthetic cuboid_01)</summary><pre class="phases">{esc(pt.read_text())}</pre></details>')
    return "".join(parts)


def sec_dexcanvas():
    """DexCanvas demonstrations: imported trajectories (object-centric records with measured forces), phases, clips."""
    runs = sorted(Path("results/dexcanvas").glob("traj_*/summary.json"))
    if not runs:
        return ""
    rows, clips, tls = [], [], []
    for f in runs:
        s = json.loads(f.read_text()); d = f.parent
        ph = (d / "phases.txt").read_text().splitlines() if (d / "phases.txt").exists() else []
        rot = [l for l in ph if " rotation " in l or " yaw " in l]
        ev = s.get("events", [])
        rows.append(f'<tr><td>{esc(s["trajectory_id"])}</td><td>{esc(s["category"])}</td><td>{esc(str(s["label"]))}</td><td>{s["frames"]} / {s["duration_s"]:.1f} s</td>'
                    f'<td>{" × ".join(f"{x*100:.1f}" for x in s["dims_m"])} cm</td><td>{s["n_phases"]} / {s["n_rotation_phases"]}</td><td>{s["total_rot_deg"]:.0f}°</td>'
                    f'<td>{sum(1 for e in ev if e["event"] == "contact")} / {sum(1 for e in ev if e["event"] == "release")}</td><td>{esc(", ".join(c for c in s["contacts"] if c != "table"))}</td></tr>')
        if True:
            clips.append(video(d / "overlay.mp4", f"dc_{s['trajectory_id']}.mp4", f"{s['trajectory_id']} · {s['category']}: hand skeleton, contact points and force arrows (4 mm/N), top and side view"))
            tls.append(img(d / "timeline.png", f"dc_{s['trajectory_id']}_timeline.png", f"{s['trajectory_id']}: contact lanes (light = sliding), |force| per finger, rotation and height"))
    tbl = ('<div class="tbl"><table><thead><tr><th>trajectory</th><th>object</th><th>label</th><th>frames / duration</th><th>extents</th><th>phases / rotating</th>'
           '<th>total rotation</th><th>contact / release events</th><th>fingers in contact</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")
    note = ('<p class="note">Dex-GEM/DexCanvas (HF): 111,857 right-hand trajectories with MANO hand, object pose and per-frame contacts that carry measured forces '
            '(from the source physics replay). One shard per object class was downloaded (about 100 MB, 128 trajectories each) and scanned for rotation. '
            'The clean table-top demonstrations are two <b>cube tumbles</b> (90° about a horizontal axis, cube2, 5.2 cm): the thumb or index presses <b>down</b> on the far top '
            'edge (force elevation −75° to −89°, contact on the top face), then pushes the tilted edge forward while the table carries the weight. Lifted in-hand rotations '
            '(cube1, power drill, bowl) are multi-finger sequences with 5–15 make/break events each.</p>')
    batch = ""
    if Path("results/dexcanvas/phases_batch.png").exists():
        batch = ('<p class="note"><b>Across the dataset</b> (698 rotating phases from 175 trajectories, 7 object classes, 20–40 trajectories each): a rotating phase '
                 'typically has 3 fingers in contact, one driving finger, half of the contact samples sliding, and the rotation axis is vertical in only 6–29% of phases; '
                 'the bowl and the scissors show the largest forces (median peak 57–89 N) and the most make/break events per phase (3–4).</p>'
                 + img(Path("results/dexcanvas/phases_batch.png"), "dc_phases_batch.png", "DexCanvas rotating phases per object class: fingers in contact, make/break events, sliding fraction, fraction of phases about the vertical (medians / means over phases)")
                 + img(Path("results/dexcanvas/phases_drivers.png"), "dc_phases_drivers.png", "Which finger drives the rotation (fraction of rotating phases in which the finger's torque component along the rotation axis is positive)"))
    return note + tbl + f'<div class="clips">{"".join(clips)}</div><div class="grid2">{"".join(tls)}</div>' + batch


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
        if d["wall"] != "wall" or tg in ("_K1", "_enum", "_goal2x", "_K3", "_d08", "_K3d08", "_s4", "_s4goal2x"):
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

def tlabel_of(d):
    src = d.get("teacher_source", "synthetic")
    name = (d.get("teacher") or "").split("/")[-1]
    return "synthetic" if src == "synthetic" else ("real " + name if src == "human_video" else f"DexCanvas {name.replace('dexcanvas_', 'traj ')}")


def goal_label(d):
    g = d.get("goal")
    if not g:
        return f'turn {d["goal_yaw_deg"]:.0f}°'
    _, ax, deg = g.split(":")
    return f"tumble {abs(float(deg)):.0f}° about {ax}" + (" (toward the ledge)" if float(deg) < 0 else " (toward the robot)")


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
    """Flow of the method: five boxes (inline SVG, theme tokens)."""
    steps = [("demonstration", "object pose + hand contacts (video or synthetic)"),
             ("contact functions", "what each contact did: support, drive, resist, pivot"),
             ("candidate graphs", "who can do each function here: jaw/tool, table, wall"),
             ("push plans", "K pushes optimised in physics (CEM, 64 × 6 rollouts)"),
             ("held-out check", "32 unseen starts; success is measured")]
    bw, bh, gap = 170, 74, 18
    w = 8 + len(steps) * (bw + gap)
    out = [f'<svg class="chart diagram" viewBox="0 0 {w} 100" role="img" aria-label="method pipeline">']
    for i, (a, b) in enumerate(steps):
        x = 8 + i * (bw + gap)
        out.append(f'<rect x="{x}" y="12" width="{bw}" height="{bh}" rx="8" class="box"/>')
        out.append(f'<text class="bt" x="{x + bw/2}" y="32" text-anchor="middle">{esc(a)}</text>')
        for j, ln in enumerate(_wrap(b, 30)[:3]):
            out.append(f'<text class="bs" x="{x + bw/2}" y="{48 + 13 * j}" text-anchor="middle">{esc(ln)}</text>')
        if i < len(steps) - 1:
            out.append(f'<path class="arrow" d="M{x + bw + 3},49 L{x + bw + gap - 3},49"/>')
    out.append("</svg>")
    return "".join(out)


def push_geometry_svg():
    """Top view of one push phase: cuboid, chosen face, contact point c, push direction u (angle δ to the inward
    normal), lateral offset s, effector lead ℓ."""
    import math
    w, h = 560, 230
    cx, cy = 200, 100
    L, W = 150, 110
    out = [f'<svg class="chart diagram" viewBox="0 0 {w} {h}" role="img" aria-label="push phase geometry">']
    out.append(f'<rect x="{cx-L/2}" y="{cy-W/2}" width="{L}" height="{W}" class="cubebox"/>')
    out.append(f'<text class="bs" x="{cx}" y="{cy+4}" text-anchor="middle">object (top view)</text>')
    out.append(f'<text class="bs" x="{cx+L/2+6}" y="{cy+4}">face 0</text><text class="bs" x="{cx-L/2-40}" y="{cy+4}">face 2</text>')
    out.append(f'<text class="bs" x="{cx}" y="{cy-W/2-6}" text-anchor="middle">face 1</text>')
    px, py = cx + 0.4 * L / 2, cy + W / 2
    out.append(f'<circle cx="{px}" cy="{py}" r="5" class="pt"/><text class="bs" x="{px+9}" y="{py+4}">contact point: face 3, offset s, height h</text>')
    out.append(f'<path class="dim" d="M{cx},{py+14} L{px},{py+14}"/><text class="bs" x="{(cx+px)/2}" y="{py+27}" text-anchor="middle">s</text>')
    out.append(f'<path class="normal" d="M{px},{py+70} L{px},{py+8}"/><text class="bs" x="{px+5}" y="{py+68}">face normal</text>')
    dlt = math.radians(-32)
    ux, uy = math.sin(dlt), -math.cos(dlt)
    out.append(f'<path class="push" d="M{px-ux*70},{py-uy*70} L{px-ux*7},{py-uy*7}"/><text class="bs" x="{px-ux*78-90}" y="{py-uy*78+12}">push direction, angle δ, length d</text>')
    out.append(f'<path class="dim" d="M{px},{py+42} A42,42 0 0 1 {px-ux*42},{py-uy*42}"/><text class="bs" x="{px-14}" y="{py+56}">δ</text>')
    ex, ey = px - ux * 62, py - uy * 62
    out.append(f'<g transform="translate({ex},{ey}) rotate({-32})"><rect x="-30" y="-10" width="60" height="20" rx="4" class="eff"/><text class="bs" x="0" y="4" text-anchor="middle">effector</text></g>')
    out.append(f'<text class="bs" x="{ex+40}" y="{ey+4}">jaw pad or tool (tool: yaw ψ)</text>')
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
    from scipy.spatial.transform import Rotation as Rot
    rot = Rot.from_quat(pose[:, [4, 5, 6, 3]])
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
    r0 = rot[int(np.argmax(m))]
    prog = np.degrees((rot[m] * r0.inv()).magnitude())        # rotation angle from the window start (any axis)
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
    ex_lab = f'{example["cuboid"]} · {example["effector"]}' if example else ""
    return f"""
<p>The demonstration is used for <b>what each hand contact did</b> (its function), not where the fingers were. The robot's resources (jaw pad or tool, table, wall) are assigned those functions, and a physics simulator decides which assignment and which pushes work.</p>
{pipeline_svg()}
<div class="tbl"><table><thead><tr><th style="width:14ch">step</th><th>in → out</th><th>how</th></tr></thead><tbody>
<tr><td>1 contact functions</td><td>demonstration → set of functions R</td><td>Cut the demo into phases where the contact set changes. In each rotating phase label every contact by rules: it <i>drives</i> if its torque has the sign of the rotation, <i>resists translation</i> if it opposes the other contacts while the object stays put, <i>keeps a pivot</i> if it does not move in the world. Only the set R (with confidence) is kept.</td></tr>
<tr><td>2 candidate graphs</td><td>R + robot resources → assignments</td><td>Sources: jaw pad or grasped tool (active), table and wall (passive). A graph assigns every function in R to a source that can provide it. All passive subsets are enumerated; the graphs are only <i>candidates</i>.</td></tr>
<tr><td>3 push plans</td><td>graph → K pushes</td><td>A push is one face, a contact point on it (s, h), a direction δ, a distance d and, for tools, the tool yaw ψ (figure below). The push is recomputed from the measured object pose when it starts.</td></tr>
<tr><td>4 physics selects</td><td>plans → best graph and plan</td><td>Cross-entropy search, 64 plans × 6 iterations per graph, every plan rolled out in the simulator. Cost = goal error + a penalty when a source assigned a function carried no force. The graph whose best plan has the lowest cost wins.</td></tr>
<tr><td>5 held-out check</td><td>plan → success rate</td><td>32 unseen starts, closed loop at push boundaries. Success is measured; nothing is assumed from the optimiser.</td></tr>
</tbody></table></div>
<div class="row"><div>{push_geometry_svg()}<p class="note">One push phase. Jaw: pushes with the leading finger face. Tool: ψ projected to the nearest feasible of 12 yaws; the lead comes from the tool vertices inside the object's height band; a geometric screen rejects poses inside the wall or beyond 0.70 m reach.</p></div>
<div>{mt}<p class="note">{esc(ex_lab)}: the assignment physics selected. The baselines share the primitives and the budget: <b>goal-only</b> uses no demonstration; <b>trajectory-only</b> tracks the demo's yaw profile; <b>direct contact</b> copies the demo's fingertip location.</p></div></div>
<details><summary>Formulas</summary>
<div class="eq">functions:  drive_rotation ⇐ sign(τ<sub>i,z</sub>) = sign(Δψ),  τ<sub>i,z</sub> = p<sub>i,x</sub> f<sub>i,y</sub> − p<sub>i,y</sub> f<sub>i,x</sub><br>
resist_translation ⇐ f<sub>i</sub> opposes the other contacts' net force while ‖Δp<sub>xy</sub>‖ &lt; 1 cm<br>
maintain_pivot ⇐ world position of contact i fixed within 5 mm during the rotation<br><br>
push:  c = p<sub>B</sub> + R<sub>B</sub>( n·a + t·s·b + e<sub>z</sub>(h − ½)H ),   u = R<sub>z</sub>(δ)(−R<sub>B</sub> n),  u<sub>z</sub> = 0<br>
γ<sub>tcp</sub> = atan2(u<sub>x</sub>, −u<sub>y</sub>) + ψ,   p<sub>tcp</sub> = c − x<sub>tcp</sub> f<sub>x</sub> − y<sub>tcp</sub> f<sub>y</sub>,   z<sub>tcp</sub> = max(h·H + z<sub>off</sub>, z<sub>tip</sub> + 8 mm)<br>
tool lead ℓ(ψ) = max (v<sub>xy</sub> − f<sub>xy</sub>)·u over tool vertices v inside the height band<br>
waypoints: transit at z<sub>clear</sub> → c − u(ℓ+3 cm) → push to c + u(d−ℓ) at 6 cm/s → retreat<br>
bounds: face ∈ {{0..3}}, s ∈ [−.9,.9], h ∈ [.15,.9], δ ∈ [−1,1] rad, d ≤ 16 cm, ψ ∈ [−π,π]<br><br>
cost (all methods):  C = |Δψ<sub>err</sub>|/90° + 3‖Δp<sub>xy</sub>‖ + 2·tilt/45° + 5·fail + 0.5·(1 − success)<br>
functional: + w<sub>f</sub> [ (1 − wall contact in the phase with the largest rotation) if a function is assigned to the wall + (1 − robot contact in that phase) ]<br>
trajectory-only: + w<sub>t</sub> mean<sub>t</sub> | |ψ<sub>err</sub>(t)| − ψ̂<sub>err</sub>(t) | / Δψ*;   direct contact: first (face, s, h) fixed at the teacher's torque-producing fingertip<br>
CEM: categorical (face) × Gaussian (s, h, δ, d, ψ); 8 elites; μ ← 0.3μ + 0.7·mean, σ ← 0.3σ + 0.7·std (floor σ<sub>min</sub>); incumbent kept. Functional prior: with a wall in the graph, the first push's face distribution tilts toward faces whose outward normal points away from the wall.</div>
<p class="note">Full derivation: <code>docs/contact_redistribution/METHOD.md</code>.</p></details>"""


def sec_results_v2():
    """Result blocks for every run, grouped by pipeline; each run: table row, bars, strips, CEM curve, timelines, clips."""
    P = S["plans"]
    parts = []
    for pipe in ("v3", "v3a", "v2", "v1"):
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
                    tlabel = tlabel_of(d)
                    rows.append(f'<tr><td>{esc(d["cuboid"])}</td><td>{esc(d["effector"])}</td><td>{esc(d["wall"])}</td><td>{esc(goal_label(d))}</td><td>{esc(tlab or "—")}</td><td>{esc(tlabel)}</td><td>{MLABEL[m]}</td><td>{esc(r["best_graph"])}</td>'
                                f'<td><b>{r["heldout_success"]:.2f}</b> [{r["heldout_ci"][0]:.2f}, {r["heldout_ci"][1]:.2f}]' + (f' · CPU {r["cpu_heldout"]["success_rate"]:.2f}' if r.get("cpu_heldout") else "") + f'</td><td>{r["strict"]:.2f}</td><td>{r["yaw_err_median"]:.1f}</td><td>{r["d_xy"]*100:.1f}</td>'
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
            tlabel = tlabel_of(d) + " teacher"
            tls = "".join(student_timeline(d["methods"][m]["trace"], MLABEL[m], goal, d["effector"]) for m in METHODS if m in d["methods"] and d["methods"][m].get("trace"))
            tt = teacher_timeline(d["teacher"], d.get("teacher_crop"), goal) if d.get("teacher") else ""
            parts.append(f'<h3>{esc(d["cuboid"])} · {esc(d["effector"])} · {esc(d["wall"])} · {esc(goal_label(d))}{(" · " + esc(tlab)) if tlab else ""}{" · " + esc(tlabel) if "synthetic" not in tlabel else ""}</h3>'
                         f'<div class="row">{bar_chart(bars, "Held-out success by method (32 starts)")}{dots(strip, "Final yaw error per held-out start")}</div>{legend([(MLABEL[m], SER[m]) for m in METHODS])}'
                         + (f'<p class="note"><b>Contact timelines.</b> Left: hand contacts active in the demonstration while the object turned. Right: sources carrying force while the robot turned it (replay of the selected plan).</p><div class="grid2">{tt}{tls}</div>' if (tt or tls) else "")
                         + f'<div class="clips">{clips}</div>'
                         f'<details><summary>Optimisation curves and selected plan parameters</summary><div class="row">{line_chart(cem, "CEM best cost per iteration (same budget per method and graph)", "iteration", "best cost", xmax=max(5, d["budget"]["iters"] - 1))}'
                         f'<div class="note"><ul>{phases}</ul></div></div></details>')
    return "".join(parts)


def sec_complexity():
    """Functional vs goal-only across tasks of increasing difficulty (v2 pipeline), budget-matched where available."""
    P = S["plans"]
    rows = []
    for k, d in P.items():
        if d["wall"] != "wall":
            continue
        tag, tlab = run_tag(k)
        if tag in ("_K1", "_enum", "_real1", "_real2", "_goal2x", "_K3", "_d08", "_K3d08", "_s4", "_s4goal2x"):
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
<p><b>So far (90° tasks).</b> With matched compute the planner that never sees the demonstration is not worse: cuboid 01 jaw 0.88 vs 0.81, cuboid 02 jaw 0.41 (goal-only, 12 iterations, finds the wall by itself) vs 0.31 (functional, 2 graphs). On cuboid 02 the v2 functional plan also fails half the held-out starts, so the v1 result (0.62) was a favourable seed, not a margin. Tools split: the spoon succeeds only with the functional wall graph (0.31 vs 0.00), the knife only with goal-only (0.47 vs 0.00, the wall prior misleads), the spatula fails for both. Copying fingertip positions (direct contact) fails everywhere. One planner defect is visible in the 2× budget run on cuboid 01 (0.88 → 0.16): every candidate plan is scored on a single start, so a longer search picks plans that fit one start and generalise worse; elites should be scored on several starts.</p>
<p><b>Claim to test.</b> Contact-function structure from a demonstration reduces the planner's search, and the reduction grows with the number of contact transitions the task needs. Prediction: the functional–goal-only gap widens with task difficulty at fixed budget. The 180° turn (three pushes, two wall engagements) and the tool tasks are the first two steps; the chart above fills in as they finish. If the gap does not widen, the contribution is the planner, not the demonstration.</p>
<p><b>Not shown.</b> Real hardware, robot-camera perception, and learning (BC could not replay the planner; BC→PPO stayed at 0.00, so it is gated off until the planner has a margin).</p>"""


def sec_status():
    P = S["plans"]
    n2 = sum(1 for d in P.values() if d["pipeline_id"] == "v2")
    return (f'<p class="note">{n2} v2 run(s) finished (tool executor fixed, geometric screen). v1 rows (before the fix, no screen) are kept for reference. More runs are queued; the charts fill in as they finish.</p>')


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
  --s1:#2a78d6; --s2:#eb6834; --s3:#1baf7a; --s4:#eda100; --s5:#e87ba4; --s6:#6250d6; --s7:#7a5230; --good:#008300; --bad:#e34948; --ff-d:"Source Serif 4", Georgia, serif; --ff-b:"IBM Plex Sans", system-ui, sans-serif; --ff-m:"IBM Plex Mono", ui-monospace, monospace; }}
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
details {{ margin:.6rem 0; }} summary {{ cursor:pointer; color:var(--accent); font-size:.9rem; }} details[open] summary {{ margin-bottom:.4rem; }}
.phases {{ font:12px var(--ff-m); background:var(--card); border:1px solid var(--line); padding:.7rem; overflow-x:auto; }}
</style>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
<main>
<div class="eyebrow">Borrowed dexterity · functional contact redistribution · xArm7 + UFACTORY jaw gripper · ManiSkill 3.0.1 · {esc(S["plans"][next(iter(S["plans"]))]["git"] if S["plans"] else "")}</div>
<h1>Turning an ungraspable cuboid with a jaw, a tool and a wall</h1>
<p class="lead">A human turns a small box in the hand with four fingers. The robot has a jaw it cannot grasp with, a table, a wall, and tools it can hold. Question: can the <i>functions</i> of the hand's contacts (support, drive, resist, pivot) be reassigned to those resources, and is that worth more than a planner that never sees the demonstration? All numbers are measured in simulation on held-out starts.</p>
<div class="take"><b>Takeaways</b><ul>{takeaways()}</ul>{sec_status()}</div>

<h2>1 · Task</h2>
<div class="row">{scene_map()}<div>
{img(R / "gate1" / "oracle_push_frame.png", "scene.png", "xArm7 with the closed jaw as a pushing pad, cuboid 01 with its yaw marker, the wall.")}
<p class="note">Goal: turn the cuboid by +90° (or 180°) without lifting it. Success: |yaw error| ≤ 10°, xy within 8 cm of the start, tilt ≤ 5°, at rest, robot not touching. The jaw opens {fmt(g1.get("jaw_opening_usable_m", 0.0)*100, 1)} cm, less than any cuboid edge, so grasping is impossible; pushing is the only option.</p>
<details><summary>Feasibility clips (gate 1)</summary><div class="clips">{video(R / "gate1" / "grasp_attempt.mp4", "gate1_grasp.mp4", "Grasp attempt on cuboid 01: the open jaw lands on the top face, closing lifts nothing")}{video(R / "gate1" / "oracle_push.mp4", "gate1_push.mp4", f"Oracle straight push (not the planner): {fmt(op.get('yaw_change_deg', 0.0), 1)}° yaw per 6 cm, {fmt(op.get('max_f_robot', 0.0), 1)} N")}</div></details></div></div>

<h2>2 · Method: reassign contact functions, not finger positions</h2>
{sec_method()}

<h2>3 · Demonstrations</h2>
<p class="note">Two real overhead clips of in-hand reorientation (fingertips from MediaPipe, object top face tracked; forces unknown, contacts inferred from motion) and one synthetic multifinger teacher per cuboid (the only one with known contact forces). The real objects are smaller than the simulated cuboids; what transfers is the yaw goal and the contact functions.</p>
{sec_real_videos()}
<h3>Synthetic teacher</h3>
{sec_teacher()}
<h3>DexCanvas demonstrations (measured contact forces)</h3>
{sec_dexcanvas()}

<h2>4 · Results</h2>
<p class="note">All methods: same push primitives, same budget per graph (64 × 6 rollouts unless stated), same simulator. Held-out: 32 unseen starts with held-out friction, closed loop at push boundaries. v2 and v1 runs are listed separately.</p>
{sec_results_v2()}

<h2>5 · Does the demonstration help more as tasks get harder?</h2>
{sec_complexity()}
{sec_selfeval()}

<h2>6 · Orientation goals from DexCanvas: tumble a cube, stand a bar on its side</h2>
<p class="note">New task family (v3): rotate the object by 90° about a horizontal body axis. The DexCanvas tumbles are the demonstration; the student's
parametrisation was generalised to six world-aware faces (top-face pressing with a 3-D push direction, elevation parameter), success excludes
contact forces above 80 N. Two priors are compared with the same functional cost: the <b>teacher's measured drive wrench</b> (contact family + force
direction, mapped relative to the goal's tipping direction) and a <b>wrench screen</b> computed from the box and the goal alone (below). Results for
these runs are in section 4 (pipeline v3); their contact timelines and clips are there too.</p>
<p class="note"><b>What the first runs taught (v3a, all 0.00).</b> An unseeded search never samples the press family. A seeded search samples it, but the arm's default
position controller is stiff (about 40 N per millimetre of commanded penetration), so a vertical press passes the 80 N limit within one control step; a rigid pad
inside the footprint presses the face flat instead of levering the edge; a rising side push leaves the edge within a centimetre. The DexCanvas 95° tumble itself is
a 0.3 s flick whose quasi-static torque has the wrong sign. v3 therefore adds a compliant arm for orientation goals (a slow press holds 7 N) and force-limited
push waypoints (40 N); the clean reruns are listed under v3 as they finish.</p>
<p class="note"><b>Outcome (v3, clean runs).</b> The wrench-screen prior is the only method that tumbles anything: cube with ledge 0.44 / 0.47 (two graphs),
cube on the plain table 0.38, bar on its side 0.16 / 0.72, cube K=2 0.16 / 0.59, cube toward the robot 0.22 / 0.25. The teacher-wrench prior, the function-label
methods, goal-only, trajectory-only and direct contact score 0.00 in every setting. The successful plans never touch the ledge. What the demonstration contributed
is the contact family (press the far top edge); the screen recovers that family and the correct direction without a demonstration, and the human's measured
force direction (toward the centre, nearly vertical, a 0.3 s flick) is wrong for a rigid pad.</p>
<p class="note"><b>Evaluation caveat (important).</b> The tumble numbers above are from the 32-env GPU PhysX batch the planner optimised in. The same plans replayed with
one GPU env, or re-verified on 32 CPU PhysX starts, mostly fail: GPU batch 32 → 8 → 1 env gives 0.72 → 0.63 → 0.25 for the bar plan, and the CPU re-check gives
cube+ledge 0.00, cube plain 0.06, bar 0.00, cube K=2 0.00, and only the toward-the-robot press 0.75 (GPU 0.25). The edge press is marginal and its outcome depends on
the contact solver configuration. The table in section 4 shows the CPU re-check next to the GPU number where it exists; the replay clips are recorded inside the
32-env batch. Until a plan passes both back-ends, the tumble is "found by the physics prior in the planning simulator", not "solved".</p>
{img(Path("results/dexcanvas/wrench_screen.png"), "wrench_screen.png", "Wrench screen: smallest push force that starts the tip about the far bottom edge, per contact family and position, with and without the ledge; the pivot reaction must stay inside its friction cone. On a plain table only a press at the far top edge is feasible (5 N; the DexCanvas fingers used 3–5.5 N); the ledge makes a lifted side push feasible at 1.5 N.")}

<p class="note"><b>Beyond boxes.</b> The categorical "face" of a push generalises to a categorical over surface <b>patches</b>: sample the mesh, cluster points with their normals,
classify each patch by its normal in the resting pose (side-pushable, top-pressable, unusable) and run the same wrench screen per patch with the tipping edge taken
from the support polygon. No simulator yet for these objects; the figure shows the atlas and the screen for four DexCanvas meshes.</p>
{img(Path("results/dexcanvas/contact_atlas.png"), "contact_atlas.png", "Contact atlas and per-patch wrench screen for DexCanvas meshes in their most stable resting pose (banana, power drill, cube2, bowl): blue = side-pushable, purple = top-pressable, grey = unusable; ringed = the patch can start a tumble toward +y; red arrow = cheapest push. The flat banana cannot be tumbled by any single patch within the friction cone; the drill needs an unreasonable 839 N (its centre of mass sits far from the only pressable patch); the cube and the bowl have cheap far-edge presses (0.8 N, 3.8 N).")}

<h2>7 · Tool mode</h2>
<p class="note">The robot can also hold a YCB tool (spatula, spoon, knife) and push with it. v1 tool runs rotated nothing for geometric reasons (tool handle always perpendicular to the push, so the TCP was out of reach; the second phase lowered the tool onto the wall; the blade edge was above the cuboid). v2 fixes these with the tool yaw ψ, a height-aware lead, a wall-clearing transit and the geometric screen. Tool results are in section 4.</p>
<div class="clips">{tool_diag()}</div>
<details><summary>Tool proposals and grasp preflight</summary>{sec_tools()}</details>

<h2>8 · Ablations</h2>
{sec_ablations()}

<h2>9 · Learning (paused)</h2>
<p class="note">Planner demonstrations → behaviour cloning → PPO. Paused: BC cannot replay the planner yet.</p>
<details><summary>Learning curves and clips</summary>{sec_rl()}</details>
</main>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        dst = OUT / "media" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
    print("wrote", OUT / "index.html", "media", len(MEDIA))


if __name__ == "__main__":
    main()
