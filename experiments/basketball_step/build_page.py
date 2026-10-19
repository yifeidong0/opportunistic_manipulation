"""Build the results page (results/page/index.html + media) from results/page_data.json and the rendered media.

Visuals and data only: goal and takeaways first, the task shown visually, then each experiment with its own clips.
"""
import html
import json
import shutil
from pathlib import Path

EXP = Path(__file__).resolve().parent
R = EXP / "results"
OUT = R / "page"
D = json.loads((R / "page_data.json").read_text())
H = 0.24
COND = {"skillet": "EXP-1 · 027 skillet", "spatula": "EXP-2 · 033 spatula", "plate": "EXP-3 · 029 plate", "bare_gripper": "EXP-4 · bare gripper"}
SER = {"skillet": "--s1", "spatula": "--s2", "plate": "--s3", "bare_gripper": "--s4"}
MEDIA = []


def media(src: Path, name: str):
    MEDIA.append((src, name))
    return f"media/{name}"


def poster(src: Path, name: str):
    import imageio.v2 as imageio
    out = OUT / "media" / name
    if not out.exists():
        fr = [f for f in imageio.get_reader(str(src))]
        imageio.imwrite(out, fr[int(len(fr) * 0.62)], quality=80)
    return f"media/{name}"


def video(src, name, caption):
    if not Path(src).exists():
        return ""
    pst = poster(Path(src), name.replace(".mp4", "_poster.jpg"))
    return (f'<figure class="clip"><video src="{media(Path(src), name)}" poster="{pst}" controls muted loop playsinline preload="none"></video>'
            f"<figcaption>{caption}</figcaption></figure>")


def image(src, name, caption, cls="still"):
    if not Path(src).exists():
        return ""
    return f'<figure class="{cls}"><img src="{media(Path(src), name)}" alt="{html.escape(caption)}" loading="lazy"><figcaption>{caption}</figcaption></figure>'


def esc(s):
    return html.escape(str(s))


# ----------------------------------------------------------------------------- charts (inline SVG)
def svg_lines(series, xlab, ylab, w=640, h=260, ymin=None, ymax=None, xfmt=lambda v: f"{v/1e6:.1f}M", yfmt=lambda v: f"{v:.0f}"):
    """series: list of (label, token, [(x, y), ...])"""
    pts = [p for _, _, s in series for p in s if p[1] is not None]
    if not pts:
        return ""
    x0, x1 = 0, max(p[0] for p in pts)
    y0 = min(p[1] for p in pts) if ymin is None else ymin
    y1 = max(p[1] for p in pts) if ymax is None else ymax
    if y1 == y0:
        y1 = y0 + 1
    L, Rm, T, B = 52, 120, 14, 40
    X = lambda v: L + (v - x0) / (x1 - x0 or 1) * (w - L - Rm)
    Y = lambda v: T + (1 - (v - y0) / (y1 - y0)) * (h - T - B)
    g = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{esc(ylab)} vs {esc(xlab)}">']
    for k in range(5):
        yv = y0 + (y1 - y0) * k / 4
        g.append(f'<line x1="{L}" x2="{w-Rm}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" class="grid"/>'
                 f'<text x="{L-6}" y="{Y(yv)+4:.1f}" class="tick" text-anchor="end">{yfmt(yv)}</text>')
    for k in range(5):
        xv = x0 + (x1 - x0) * k / 4
        g.append(f'<text x="{X(xv):.1f}" y="{h-B+16}" class="tick" text-anchor="middle">{xfmt(xv)}</text>')
    g.append(f'<text x="{(L + w - Rm)/2:.0f}" y="{h-6}" class="axlab" text-anchor="middle">{esc(xlab)}</text>')
    g.append(f'<text x="12" y="{T+4}" class="axlab">{esc(ylab)}</text>')
    ends = sorted([(Y([p for p in s if p[1] is not None][-1][1]), i) for i, (_, _, s) in enumerate(series) if any(p[1] is not None for p in s)])
    placed = {}
    for y, i in ends:
        y = max(y, max(placed.values()) + 13) if placed else y
        placed[i] = y
    for i, (lab, tok, s) in enumerate(series):
        s = [p for p in s if p[1] is not None]
        if not s:
            continue
        d = " ".join(f"{'M' if j == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for j, (x, y) in enumerate(s))
        g.append(f'<path d="{d}" fill="none" stroke="var({tok})" stroke-width="2"/>')
        for x, y in s[::max(1, len(s) // 12)] + [s[-1]]:
            g.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="5" fill="var(--surface)" stroke="var({tok})" stroke-width="2">'
                     f"<title>{esc(lab)}: {yfmt(y)} at {xfmt(x)}</title></circle>")
        g.append(f'<text x="{w-Rm+8}" y="{placed[i] + 4:.1f}" class="dlab">{esc(lab)}</text>')
    g.append("</svg>")
    return "".join(g)


def svg_bars(items, xmax, unit, w=640, bar=22, fmt=lambda v: f"{v:.0%}", ref=None, ref_label=""):
    """items: list of (label, value, token, note)"""
    L, Rm = 250, 70
    h = 16 + len(items) * (bar + 10) + 22
    X = lambda v: L + v / xmax * (w - L - Rm)
    g = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{esc(unit)}">']
    for k in range(5):
        xv = xmax * k / 4
        g.append(f'<line x1="{X(xv):.1f}" x2="{X(xv):.1f}" y1="10" y2="{h-22}" class="grid"/>'
                 f'<text x="{X(xv):.1f}" y="{h-6}" class="tick" text-anchor="middle">{fmt(xv)}</text>')
    if ref is not None:
        g.append(f'<line x1="{X(ref):.1f}" x2="{X(ref):.1f}" y1="6" y2="{h-22}" class="ref"/>'
                 f'<text x="{X(ref)-4:.1f}" y="9" class="tick" text-anchor="end">{esc(ref_label)}</text>')
    for i, (lab, v, tok, note) in enumerate(items):
        y = 14 + i * (bar + 10)
        g.append(f'<text x="{L-10}" y="{y + bar/2 + 4:.1f}" class="blab" text-anchor="end">{esc(lab)}</text>')
        wv = max(0.0, X(v) - L)
        if wv > 0:
            g.append(f'<rect x="{L}" y="{y}" width="{wv:.1f}" height="{bar}" rx="4" fill="var({tok})"><title>{esc(lab)}: {fmt(v)} {esc(note)}</title></rect>')
        else:
            g.append(f'<rect x="{L}" y="{y}" width="2" height="{bar}" fill="var(--muted)"><title>{esc(lab)}: {fmt(v)} {esc(note)}</title></rect>')
        g.append(f'<text x="{L + wv + 6:.1f}" y="{y + bar/2 + 4:.1f}" class="vlab">{fmt(v)}</text>')
    g.append("</svg>")
    return "".join(g)


def svg_grasp(cands, title, w=300, h=230):
    L, Rm, T, B = 40, 10, 22, 34
    xs = [r["slip_max_cm"] for r in cands if "slip_max_cm" in r]
    ys = [r["slip_max_deg"] for r in cands if "slip_max_deg" in r]
    xmax = max([1.2] + xs) * 1.05
    ymax = max([6.0] + ys) * 1.05
    X = lambda v: L + v / xmax * (w - L - Rm)
    Y = lambda v: T + (1 - v / ymax) * (h - T - B)
    g = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" aria-label="{esc(title)} grasp candidates">',
         f'<text x="{L}" y="14" class="ctitle">{esc(title)}</text>',
         f'<rect x="{L}" y="{Y(5):.1f}" width="{X(1)-L:.1f}" height="{Y(0)-Y(5):.1f}" class="passbox"><title>pass region: ≤ 1 cm and ≤ 5°</title></rect>']
    for k in range(4):
        xv, yv = xmax * k / 3, ymax * k / 3
        g.append(f'<text x="{X(xv):.1f}" y="{h-B+14}" class="tick" text-anchor="middle">{xv:.1f}</text>'
                 f'<text x="{L-4}" y="{Y(yv)+4:.1f}" class="tick" text-anchor="end">{yv:.0f}</text>')
    g.append(f'<text x="{(L+w-Rm)/2:.0f}" y="{h-4}" class="axlab" text-anchor="middle">max slip (cm)</text>')
    g.append(f'<text x="{L-4}" y="{T-2}" class="axlab" text-anchor="end">°</text>')
    for r in cands:
        if "slip_max_cm" not in r:
            continue
        ok = r["status"] == "pass"
        g.append(f'<circle cx="{X(r["slip_max_cm"]):.1f}" cy="{Y(r["slip_max_deg"]):.1f}" r="5" '
                 f'fill="{"var(--mark)" if ok else "var(--surface)"}" stroke="var(--mark)" stroke-width="2">'
                 f'<title>{esc(r["name"])}: {r["slip_max_cm"]} cm, {r["slip_max_deg"]}° ({r["status"]})</title></circle>')
    rej = sum(r["status"] == "rejected" for r in cands)
    if rej:
        g.append(f'<text x="{w-Rm}" y="14" class="tick" text-anchor="end">+{rej} rejected before test</text>')
    g.append("</svg>")
    return "".join(g)


def rows_for(cond=None, method=None, backend=None):
    return [r for r in D["rows"] if (cond is None or r["condition"] == cond) and (method is None or r["method"] == method)
            and (backend is None or r["backend"] == backend)]


def pct(r):
    return f"{r['success']:.0%} <span class=ci>[{r['ci_lo']:.0%}–{r['ci_hi']:.0%}]</span>"


def outcome_chips(oc):
    return " ".join(f'<span class="chip {"ok" if k == "success" else ""}">{esc(k.replace("_", " "))} {v}</span>' for k, v in sorted(oc.items(), key=lambda kv: -kv[1]))


# ----------------------------------------------------------------------------- page
def build():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "media").mkdir(exist_ok=True)
    F = R / "figures"
    V = R / "videos"
    S = []

    ppo = {c: rows_for(c, "ppo") for c in COND}
    abl = {c: rows_for(c, "ppo_wcontact0") for c in COND}
    bcppo = rows_for("bare_gripper", "bc_ppo")
    sc_cpu = rows_for("bare_gripper", "scripted", "cpu")
    sc_gpu = rows_for("bare_gripper", "scripted", "gpu")
    bc_cpu = rows_for("bare_gripper", "bc", "cpu")
    bc_gpu0 = [c for k, c in D["curves"].items() if k.startswith("bare_gripper/bc_ppo")]
    n_ppo = sum(len(v) for v in ppo.values())
    best_bcppo = max(bcppo, key=lambda r: r["success"]) if bcppo else None

    # --- header
    take = [
        f"PPO from scratch (2M transitions, {n_ppo} runs over 4 conditions, w_contact = 5) produced <b>no stable landing and no ball lift</b> "
        "in any condition; tool policies mainly learned to stop dropping the tool.",
        "The skillet condition fails before learning: the YCB scan has its lid on (no concave interior), and no handle pinch "
        "passes the retention test with the xArm gripper (pan rotates out of the jaws).",
        f"A transparent scripted plan solves the task with the <b>bare gripper</b> by using the open jaws as a two-rail fork against the riser: "
        f"{sc_cpu[0]['success']:.0%} of 100 held-out seeds on CPU PhysX" + (f", {sc_gpu[0]['success']:.0%} on GPU PhysX" if sc_gpu else "") + ".",
        (f"Behavior cloning with DART noise reproduces it ({bc_cpu[0]['success']:.0%} held-out, CPU PhysX); "
         if bc_cpu else "") + (f"BC → PPO in GPU PhysX reaches {min(r['success'] for r in bcppo):.0%}–{max(r['success'] for r in bcppo):.0%} held-out success over {len(bcppo)} seeds (BC alone: 0% on that backend)." if best_bcppo else "BC → PPO in GPU PhysX: see the fallback section."),
        "No scripted plan with the frozen tool grasps succeeded: the spatula blade cannot be aimed at the riser from its crosswise grasp, "
        "the plate pivots in its rim pinch when pressed to the floor, the skillet slips.",
    ]
    S.append(f"""
<header class="hero">
  <p class="eyebrow">Mini test · ManiSkill 3 · xArm7 + UFACTORY jaw gripper · 18–19 Oct 2026</p>
  <h1>Basketball onto a 24 cm step</h1>
  <p class="lede">Can an xArm7 with its stock parallel-jaw gripper move a 24 cm, 0.6 kg basketball from the floor onto a vertical step
  as tall as the ball, using a YCB skillet, spatula or plate, or no tool? Four equal-status conditions, the same success predicate,
  PPO from scratch first, then the demonstration fallback.</p>
  <ul class="take">{''.join(f'<li>{t}</li>' for t in take)}</ul>
  <nav class="toc"><a href="#task">Task</a><a href="#gates">Preflight gates</a><a href="#ppo">PPO from scratch</a><a href="#ablation">w_contact = 0</a>
  <a href="#fallback-a">Fallback A: scripted</a><a href="#fallback-b">Fallback B: BC, BC → PPO</a><a href="#table">All numbers</a></nav>
</header>""")

    # --- task
    starts = "".join(image(F / f"start_{c}.png", f"start_{c}.png", f"{COND[c]}: reset state (frozen grasp)") for c in COND)
    S.append(f"""
<section id="task"><h2>The task</h2>
<div class="two">
  {image(F / "layout_topdown.png", "layout_topdown.png", "Top-down layout. Riser face at x = 0, platform top at z = 0.24 m; ball center starts 3 cm from the face (±1.5 cm).", "still wide")}
  <div class="prose">
    <h3>Success (identical for all conditions, held 0.5 s)</h3>
    <ul class="defs">
      <li>ball center x ≥ x<sub>edge</sub> + R + 0.02 m</li>
      <li>ball bottom within 0.02 m of the platform top</li>
      <li>‖v‖ &lt; 0.10 m/s and ‖ω‖ &lt; 1.0 rad/s</li>
      <li>step pushes up with ≥ 0.5 m g (real support)</li>
      <li>tool and gripper each push the ball with &lt; 0.2 m g</li>
    </ul>
    <h3>Shared setup</h3>
    <ul class="defs">
      <li>500 Hz PhysX, 20 Hz policy, 300 steps (15 s)</li>
      <li>action: EE delta pose (±2 cm, ±0.08 rad per step) + jaw</li>
      <li>112-D privileged state; 100 held-out scene seeds</li>
      <li>URDF arm torque limits; ~70 N per finger</li>
    </ul>
  </div>
</div>
<div class="grid4">{starts}</div>
</section>""")

    # --- gates
    gc = D["grasp"]
    grasp_svgs = "".join(svg_grasp(gc.get(c, []), COND[c]) for c in ("skillet", "spatula", "plate"))
    rg = D["gates"]["reward_gate"]["trajectories"]
    names = {"landing": "stable landing", "riser_jam": "ball jammed at riser", "tool_only_lift": "lifted, held above floor",
             "over_edge_then_fall": "over the edge, then falls", "on_platform_held_by_tool": "on platform, tool still carrying", "idle": "idle"}
    bars = [(names[k], v["discounted_return"], "--mark" if k == "landing" else "--neutral", "") for k, v in rg.items() if "__" not in k]
    vmax = max(b[1] for b in bars)
    eg = D["gates"]["env_gate"]
    reach_ok = sum(x["reachable"] for v in D["reach"].values() for x in v.values())
    reach_n = sum(len(v) for v in D["reach"].values())
    sel = D["selected"]
    S.append(f"""
<section id="gates"><h2>Preflight gates</h2>
<p class="note">Grasp gate: each candidate closes on the tool, settles, then survives ±10 cm fast moves, ±19° wrist rotations and a 2 s
ball-weight load at the functional region's center and edge. Axes: max translation slip (cm) and rotation slip (°). Pass = ≤ 1 cm and ≤ 5° (shaded box). Filled = pass.</p>
<div class="grid3">{grasp_svgs}</div>
<div class="kv">
  <div><span class="k">skillet</span><span class="v bad">grasp infeasible</span><span class="s">0 / 22 candidates pass; best 1.66 cm, 8.7°; trained anyway, labelled</span></div>
  <div><span class="k">spatula</span><span class="v">{esc(sel['spatula']['name'])}</span><span class="s">14 / 16 pass; 0.16 cm, 0.13°</span></div>
  <div><span class="k">plate</span><span class="v">{esc(sel['plate']['name'])}</span><span class="s">1 / 8 pass (marginal); 0.73 cm, 3.6°; 31 N per finger on a 2.7 mm rim</span></div>
  <div><span class="k">reachability</span><span class="v">{reach_ok} / {reach_n} key poses</span><span class="s">collision-free IK; robot base placed by an IK-coverage sweep (99% of the task region)</span></div>
  <div><span class="k">environment</span><span class="v">{'all pass' if all(v['ok'] for v in eg.values()) else 'FAIL'}</span><span class="s">drop settles at z = R; riser stops a 1 m/s roll; platform carries m g and fires success after 0.5 s; contact-force sign checked</span></div>
  <div><span class="k">physics integrity</span><span class="v">fixed before training</span><span class="s">a ball pinched against the riser was ejected at ~2 m/s by PhysX depenetration; capped at 0.5 m/s, and faster balls end the episode as a failure</span></div>
</div>
<h3>Reward gate: discounted return (γ = 0.99) of diagnostic trajectories</h3>
{svg_bars(bars, vmax * 1.1, "discounted return", fmt=lambda v: f"{v:.1f}")}
</section>""")

    # --- PPO
    lines_ret, lines_drop = [], []
    for c in COND:
        k = f"{c}/ppo/seed1"
        if k in D["curves"]:
            tr = D["curves"][k]["train"]
            lines_ret.append((COND[c].split("· ")[1], SER[c], [(p["step"], p["ret"]) for p in tr]))
            if c != "bare_gripper":
                lines_drop.append((COND[c].split("· ")[1], SER[c], [(p["step"], p["drop"]) for p in tr]))
    ppo_rows = "".join(
        f"<tr><td>{COND[c]}</td><td>{r['seed']}</td><td>{pct(r)}</td><td>{r['crossing']:.0%}</td><td>{r['peak_h_max']:.3f} m</td>"
        f"<td>{r['ep_len_mean']:.0f}</td><td>{outcome_chips(r['outcomes'])}</td><td class=num>{(r.get('wall_min') or 0):.0f} min · {(r.get('sps') or 0):.0f} sps</td></tr>"
        for c in COND for r in ppo[c])
    clips = []
    for c in COND:
        vd = R / c / "seed1" / "videos"
        for f in sorted(vd.glob("typical_*.mp4"))[:1]:
            clips.append(video(f, f"ppo_{c}_{f.name}", f"{COND[c]} · PPO 2M · typical held-out episode ({f.stem.split('_')[1]})"))
    sbs = video(R / "side_by_side_ppo.mp4", "side_by_side_ppo.mp4", "Matched held-out seed 100003, all four PPO policies (2 × 2)")
    S.append(f"""
<section id="ppo"><h2>PPO from scratch</h2>
<p class="note">Official ManiSkill state-PPO, adapted: 512 GPU envs × 32 steps, 2M transitions per run, held-out evaluation (100 seeds, deterministic)
at 0, 0.25M, 0.5M, 1M and 2M. Same reward weights in every condition; only the tool and its frozen grasp differ.</p>
<div class="tablewrap"><table><thead><tr><th>condition</th><th>seed</th><th>stable landing (95% CI)</th><th>crossed edge</th><th>max ball-bottom height</th>
<th>mean length</th><th>outcomes</th><th>compute</th></tr></thead><tbody>{ppo_rows}</tbody></table></div>
<div class="two">
  <figure class="plot"><figcaption>Training episode return (finished episodes)</figcaption>{svg_lines(lines_ret, "environment steps", "return", yfmt=lambda v: f"{v:.0f}")}</figure>
  <figure class="plot"><figcaption>Fraction of finished training episodes that ended with the tool dropped</figcaption>{svg_lines(lines_drop, "environment steps", "dropped", ymin=0, ymax=1, yfmt=lambda v: f"{v:.0%}")}</figure>
</div>
<div class="clips">{''.join(clips)}{sbs}</div>
</section>""")

    # --- ablation
    arows = "".join(
        f"<tr><td>{COND[c]}</td><td>{pct(r)}</td><td>{r['peak_h_max']:.3f} m</td><td>{outcome_chips(r['outcomes'])}</td></tr>"
        for c in COND for r in abl[c])
    S.append(f"""
<section id="ablation"><h2>Ablation: no affordance shaping (w_contact = 0)</h2>
<p class="note">Same goal, height and success terms; the supported-lift term through the tool's functional region is switched off.</p>
{'<div class="tablewrap"><table><thead><tr><th>condition</th><th>stable landing</th><th>max ball-bottom height</th><th>outcomes</th></tr></thead><tbody>' + arows + '</tbody></table></div>' if arows else '<p class="pending">Still running when this page was built.</p>'}
</section>""")

    # --- fallback A
    ss = D.get("scripted_search", {})
    items = []
    if sc_cpu:
        items.append(("bare gripper · CPU PhysX", sc_cpu[0]["success"], "--s4", "100 held-out seeds"))
    if sc_gpu:
        items.append(("bare gripper · GPU PhysX", sc_gpu[0]["success"], "--s4", "100 held-out seeds"))
    for c in ("skillet", "spatula", "plate"):
        items.append((f"{c} · best of {ss.get(c, {}).get('n', 0)} plans", 0.0, SER[c], "training seeds"))
    peaks = [(f"{c.replace('_', ' ')}", (ss.get(c, {}).get("best_peak") or 0.0), SER[c], "") for c in ("skillet", "spatula", "plate")]
    if sc_cpu:
        peaks.append(("bare gripper", sc_cpu[0]["peak_h_max"], "--s4", ""))
    S.append(f"""
<section id="fallback-a"><h2>Fallback A: handcrafted closed-loop plans</h2>
<p class="note">Same environment, action space and success test. The plan re-targets every step from the measured ball pose and contact
force: approach behind the ball, slide a thin edge under it while the riser stops it, lift, push it over the riser corner, withdraw.
For the bare gripper the wrist is rolled 90° and the jaws opened, so the two fingers form rails 8.8 cm apart.</p>
<div class="two">
  <figure class="plot"><figcaption>Stable landing rate</figcaption>{svg_bars(items, 1.0, "success")}</figure>
  <figure class="plot"><figcaption>Highest ball-bottom height reached (m); step top = 0.24 m</figcaption>{svg_bars(peaks, 0.26, "m", fmt=lambda v: f"{v:.2f}", ref=H, ref_label="step top")}</figure>
</div>
<div class="kv">
  <div><span class="k">spatula</span><span class="v bad">blocked</span><span class="s">the crosswise neck grasp points the blade along +y; aiming it at the riser turns the gripper back toward the base and the arm stalls 15 cm above the floor</span></div>
  <div><span class="k">plate</span><span class="v bad">blocked</span><span class="s">pressing the rim to the floor rotates the plate inside the 31 N rim pinch, so the edge stays ~5 cm up and meets the ball's side</span></div>
  <div><span class="k">skillet</span><span class="v bad">blocked</span><span class="s">grasp infeasible; best attempt lifts the ball 11.5 cm</span></div>
  <div><span class="k">bare gripper</span><span class="v">solved on CPU PhysX</span><span class="s">on GPU PhysX the same plan mostly fails: the ball rolls sideways along the riser and falls off the side of the platform</span></div>
</div>
<div class="clips">
{video(V / "scripted_bare_cpu_seed100003.mp4", "scripted_bare_cpu.mp4", "Bare gripper · scripted plan · CPU PhysX · held-out seed 100003 · success")}
{video(V / "scripted_bare_gpu_seed100003.mp4", "scripted_bare_gpu.mp4", "Same plan and seed on GPU PhysX · ball drifts along the riser")}
{video(V / "scripted_spatula_cpu_seed100003.mp4", "scripted_spatula.mp4", "Spatula · best scripted attempt · fails")}
{video(V / "scripted_plate_cpu_seed100003.mp4", "scripted_plate.mp4", "Plate · best scripted attempt · fails")}
{video(V / "scripted_skillet_cpu_seed100003.mp4", "scripted_skillet.mp4", "Skillet · best scripted attempt · fails")}
</div>
</section>""")

    # --- fallback B
    bitems = []
    if bc_cpu:
        bitems.append(("BC (DART) · CPU PhysX", bc_cpu[0]["success"], "--s4", ""))
    nod = rows_for("bare_gripper", "bc_nodart", "cpu")
    if nod:
        bitems.insert(0, ("BC (clean demos only) · CPU", nod[0]["success"], "--neutral", ""))
    curve = []
    if bc_gpu0:
        ev = bc_gpu0[0]["eval"]
        if ev:
            bitems.append(("BC (DART) · GPU PhysX (BC → PPO at step 0)", ev[0]["success"], "--s4", ""))
        toks = ["--s1", "--s3", "--s4"]
        curve = [(f"seed {k.split('seed')[1]}", toks[i % 3], [(p["step"], p["success"]) for p in c["eval"]])
                 for i, (k, c) in enumerate(sorted((k, c) for k, c in D["curves"].items() if k.startswith("bare_gripper/bc_ppo")))]
    for r in bcppo:
        bitems.append((f"BC → PPO · GPU PhysX · seed {r['seed']}", r["success"], "--mark", ""))
    for r in ppo["bare_gripper"]:
        bitems.append((f"PPO from scratch · GPU · seed {r['seed']}", r["success"], "--neutral", ""))
    def cap(f):
        info = json.loads(f.with_suffix(".json").read_text()) if f.with_suffix(".json").exists() else {}
        kind = {"best": "best-ranked", "typical": "median", "lowest": "lowest-ranked", "matched": "matched seed"}.get(f.stem.split("_")[0], "")
        return f"Bare gripper · BC → PPO 2M · GPU PhysX · {kind} held-out episode (seed {info.get('seed')}) · {info.get('outcome', '').lower()} in {info.get('steps', 0)/20:.1f} s"
    order = {"matched": 0, "best": 1, "typical": 2, "lowest": 3}
    bcppo_clips = "".join(video(f, f"bcppo_{f.name}", cap(f)) for f in sorted((R / "bare_gripper_bcppo" / "seed1" / "videos").glob("*.mp4"),
                                                                           key=lambda p: order.get(p.stem.split("_")[0], 9)))
    S.append(f"""
<section id="fallback-b"><h2>Fallback B: behavior cloning and BC → PPO (bare gripper)</h2>
<p class="note">Demonstrations: the frozen scripted plan on training seeds 0–979 (CPU PhysX), 400 clean episodes plus 960 with DART noise
(executed actions perturbed, clean expert labels kept). BC uses the PPO network; BC → PPO starts PPO from it (lr 1e-4) with the
unchanged reward and success test, on GPU PhysX. Held-out seeds are never in the demos.</p>
<div class="two">
  <figure class="plot"><figcaption>Stable landing on 100 held-out seeds</figcaption>{svg_bars(bitems, 1.0, "success")}</figure>
  <figure class="plot"><figcaption>BC → PPO: held-out stable-landing rate during fine-tuning, per seed</figcaption>{svg_lines(curve, "environment steps", "rate", ymin=0, ymax=1, yfmt=lambda v: f"{v:.0%}") if curve else '<p class="pending">Running.</p>'}</figure>
</div>
<div class="clips">
{video(V / "bc_bare_cpu_seed100003.mp4", "bc_bare_cpu.mp4", "BC (DART) · CPU PhysX · held-out seed 100003 · success")}
{video(V / "bc_bare_gpu_seed100003.mp4", "bc_bare_gpu.mp4", "BC (DART) · GPU PhysX · same seed · lifts, then loses the ball")}
{bcppo_clips}
</div>
</section>""")

    # --- table
    trs = "".join(
        f"<tr><td>{COND[r['condition']]}</td><td>{esc(r['method'])}</td><td>{r['seed']}</td><td>{r['backend'].upper()}</td><td>{pct(r)}</td>"
        f"<td>{'n/a' if r['crossing'] is None else format(r['crossing'], '.0%')}</td><td>{r['peak_h_max']:.3f} ({r['peak_rel_step_top']:+.3f})</td><td>{r['ep_len_mean']:.0f}</td>"
        f"<td>{outcome_chips(r['outcomes'])}</td></tr>" for r in D["rows"])
    S.append(f"""
<section id="table"><h2>All numbers</h2>
<p class="note">One row per evaluation (100 held-out seeds unless stated). Heights are the ball bottom above the floor, in m (relative to the step top).
Source: <code>experiments/basketball_step/results/comparison.csv</code>.</p>
<div class="tablewrap"><table><thead><tr><th>condition</th><th>method</th><th>seed</th><th>physics</th><th>stable landing</th><th>crossed</th>
<th>max height (rel.)</th><th>mean len</th><th>outcomes</th></tr></thead><tbody>{trs}</tbody></table></div>
<p class="note">What this does and does not show: the tools, grasps and shaping were chosen by the agent, so a tool beating the bare gripper
would only support the value of a new contact geometry. Here the bare gripper is the only condition that reached the goal at all, and only
with demonstrations.</p>
</section>""")

    css = (EXP / "page_style.css").read_text()
    page = f"""<title>Basketball Step Test</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=Source+Sans+3:wght@400;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>{css}</style>
<main>{''.join(S)}</main>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        shutil.copy(src, OUT / "media" / name)
    print("page with", len(MEDIA), "media files")


if __name__ == "__main__":
    build()
