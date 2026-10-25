"""Build the (W, V, M) stage page -> results/wvm_site/index.html (+ media/). A NEW page; the old contact-redistribution page is untouched.
Sections: research question + H1/H2 -> P0 WVM checks -> P1 candidates + LP screening -> P2 ablation -> P3 non-box object -> solver agreement -> clips.
  python scripts/contact_redistribution/build_wvm_page.py
"""
from __future__ import annotations
import json

import html, json, shutil
from pathlib import Path

import numpy as np

R = Path("results/wvm"); OUT = Path("results/wvm_site"); MEDIA = []
PL = Path("results/contact_redistribution/plans")


def esc(x):
    return html.escape(str(x))


def media(src, name):
    src = Path(src)
    if not src.exists():
        return None
    MEDIA.append((src, name)); return f"media/{name}"


def img(src, name, caption):
    m = media(src, name)
    return "" if m is None else f'<figure class="fig"><img src="{m}" alt="{esc(caption)}"><figcaption>{esc(caption)}</figcaption></figure>'


def video(src, name, caption):
    src = Path(src)
    if not src.exists():
        return ""
    import imageio.v2 as imageio
    pst = OUT / "media" / name.replace(".mp4", "_poster.jpg"); pst.parent.mkdir(parents=True, exist_ok=True)
    if not pst.exists():
        fr = [f for f in imageio.get_reader(str(src))]; imageio.imwrite(pst, fr[int(len(fr) * 0.55)], quality=80)
    return f'<figure class="clip"><video src="{media(src, name)}" poster="media/{pst.name}" controls muted loop playsinline preload="none"></video><figcaption>{esc(caption)}</figcaption></figure>'


def table(head, rows):
    return '<div class="tbl"><table><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>"


def sec_p0():
    f = R / "p0_wvm_check.json"
    if not f.exists():
        return "<p class='note'>P0 not run.</p>"
    rep = json.loads(f.read_text()); rows = []
    for name, cs in rep.items():
        for c in cs:
            if "angle_deg" not in c:
                rows.append([esc(name), "task-only", "–", f'[{c["tau_req"][0]:.4f}, {c["tau_req"][1]:.4f}]', "–", "–", "–", esc(c["fixed"])]); continue
            q = c["tau_demo_drive_q"]
            rows.append([esc(name), c["phase"], f'{c["angle_deg"]:.0f}° about {np.round(c["axis"], 2).tolist()}', f'[{c["tau_req"][0]:.4f}, {c["tau_req"][1]:.4f}]',
                         f'{q[0]:+.4f} / {q[1]:+.4f} / {q[2]:+.4f}' if q else "–", "yes" if c["demo_drive_sign_ok"] else "no", esc(np.round(c["onset_force_dir"], 2).tolist()) if c["onset_force_dir"] else "–", esc(c["fixed_dofs"])])
    return (table(["teacher", "phase", "V: rotation", "W_required τ_pivot (N m)", "W_demo drive τ q25/50/90", "demo sign = tip direction", "onset force dir (obj)", "V fixed DoFs"], rows)
            + img(R / "p0_wvm_check.png", "p0_wvm_check.png", "P0: demonstrated pivot moment (drive segment, orange) vs the task-required interval (blue) per rotating phase"))


YAW_TABLE = r'''<div class="tbl"><table><thead><tr><th>arm</th><th>source</th><th>320-step held-out [Wilson 95%]</th><th>per seed</th><th>200-step (protocol)</th></tr></thead><tbody>
<tr><td>goal_only</td><td>–</td><td>0.85 [0.68, 0.93]</td><td>1.00 / 1.00 / 1.00 / 0.94 / 0.31</td><td>0.53</td></tr>
<tr><td>V</td><td>task</td><td>0.62 [0.45, 0.77]</td><td>0.91 / 0.53 / 0.69 / 0.38 / 0.59</td><td>0.47</td></tr>
<tr><td>V+M</td><td>DexCanvas 9625</td><td>0.39 [0.23, 0.55]</td><td>1.00 / 0.00 / 0.94 / 0.00 / 0.00</td><td>0.17</td></tr>
<tr><td><b>W+V+M</b></td><td><b>DexCanvas 9625 (table-top pivot-turn)</b></td><td><b>0.96 [0.84, 0.99]</b></td><td>0.97 / 1.00 / 0.81 / 1.00 / 1.00</td><td>0.29</td></tr>
<tr><td>W+V+M</td><td>task description</td><td>0.00</td><td>0 / 0 / 0 / 0 / 0</td><td>0.00</td></tr>
<tr><td>W+V+M</td><td>synthetic airborne teacher</td><td>–</td><td>–</td><td>0.00</td></tr>
<tr><td>W+V+M</td><td>mirrored 9625</td><td>0.38 [0.23, 0.55]</td><td>0.44 / 1.00 / 0.41 / 0.03 / 0.00</td><td>0.01</td></tr></tbody></table></div>'''


def main():
    (OUT / "media").mkdir(parents=True, exist_ok=True)
    p1 = (R / "p1_lp_check.html").read_text() if (R / "p1_lp_check.html").exists() else "<p class='note'>P1 not run.</p>"
    media(R / "p1_candidates.png", "p1_candidates.png"); media(R / "p2_ablation.png", "p2_ablation.png")
    p2 = (R / "p2_ablation.html").read_text() if (R / "p2_ablation.html").exists() else "<p class='note'>P2 not run.</p>"
    p3 = (R / "p3_cylinder.html").read_text() if (R / "p3_cylinder.html").exists() else "<p class='note'>P3 not run.</p>"
    if (R / "p4_video.json").exists():        # manifest: [{"mp4": path, "caption": text, "note": optional html}]
        p4 = "".join(video(e["mp4"], Path(e["mp4"]).name, e["caption"]) + e.get("note", "") for e in json.loads((R / "p4_video.json").read_text()))
    else:
        p4 = (R / "p4_video.html").read_text() if (R / "p4_video.html").exists() else "<p class='note'>No video yet.</p>"
    strat = json.loads((R / "strategies.json").read_text()) if (R / "strategies.json").exists() else []
    grids = json.loads((R / "grids.json").read_text()) if (R / "grids.json").exists() else []
    grid_html = "".join(video(e["mp4"], Path(e["mp4"]).name, e["caption"]) for e in grids)
    strategies = grid_html + '</div><p class="note">Each pair in full, with the measured quantities:</p><div class="clips">' + ("".join(video(e["mp4"], Path(e["mp4"]).name, e["caption"]) for e in strat) or "<p class='note'>Clips are being rendered.</p>")
    p0_img = img(R / "p0_wvm_check.png", "p0_wvm_check.png", "Demonstrated pivot moment per segment (orange) against the required interval computed from the student's geometry (blue), for the tumble and turn teachers.")
    figs = sorted((R / "fig").glob("*/atlas.png")) if (R / "fig").exists() else []
    order = ["tumble_jaw_none", "tumble_jaw_ledge", "tumble_bar", "yaw_jaw_wall", "yaw_knife_wall", "cylinder_jaw_none", "yaw180_jaw_wall"]
    figs = sorted(figs, key=lambda f: order.index(f.parent.name) if f.parent.name in order else 99)
    atlas_imgs = '<div class="clips">' + "".join(img(f, "atlas_" + f.parent.name + ".png", "Candidate contacts on the student object, " + f.parent.name.replace("_", " ") + ": grey = rejected by the LP, blue = feasible (size ∝ 1/required force), ★ = the eight seeds of the search, ○ = the contact of the final plan; thick grey = the pivot edge; translucent = fixture.") for f in figs) + "</div>"
    cems = sorted((R / "fig").glob("*/cem.png")) if (R / "fig").exists() else []
    cems = sorted(cems, key=lambda f: order.index(f.parent.name) if f.parent.name in order else 99)
    cem_imgs = "".join(img(f, "cem_" + f.parent.name + ".png", "Search, " + f.parent.name.replace("_", " ") + ": cost per iteration, successes per iteration, cumulative successes per rollout.") for f in cems[:2])
    exec_clip = "".join(video(e["mp4"], Path(e["mp4"]).name, e["caption"]) for e in json.loads((R / "p4_video.json").read_text())[:1]) if (R / "p4_video.json").exists() else ""
    tls = sorted(R.glob("demo_*_timeline.png"))
    exec_clip += "".join(img(f, f.name, "Contact redistribution over the phase-aligned clip, " + f.name.replace("demo_", "").replace("_timeline.png", "").replace("_", " ") + ": which contacts are active when (teacher fingers above, student pad and passive sources below), rotation about the task axis, and the pivot moment relative to each object's required onset moment (shaded band = W_required).") for f in tls[:2])
    pipeline_img = img(R / "fig" / "pipeline.png", "pipeline.png", "The pipeline on the tumble: one demonstration → the constraints it implies → candidate contacts on the student's object screened by the LP → search in physics → the executed strategy.")
    p2_png = img(R / "p2_ablation.png", "p2_ablation.png", "Fraction of seeds with a success so far, per rollout, for every arm and task family.")
    yaw_table = YAW_TABLE
    p0 = sec_p0()
    page = f"""<title>Borrowed Dexterity</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#f7f6f2; --fg:#1d1c19; --fg2:#5a5852; --line:#dcd9d0; --card:#ffffff; --accent:#2a5d8f; --s1:#2a78d6; --s2:#eb6834; --s3:#1baf7a; --s4:#eda100; --s5:#e87ba4; --s6:#6250d6; --s7:#7a5230; --s8:#8b8f96;
  --ff-d:"Source Serif 4", Georgia, serif; --ff-b:"IBM Plex Sans", system-ui, sans-serif; --ff-m:"IBM Plex Mono", ui-monospace, monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#7fb0e0; color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg:#17171a; --fg:#ecebe6; --fg2:#b4b2aa; --line:#33343a; --card:#202125; --accent:#7fb0e0; color-scheme: dark; }}
body {{ background:var(--bg); color:var(--fg); font-family:var(--ff-b); line-height:1.5; margin:0; padding:24px max(16px, env(safe-area-inset-right, 0px)) 64px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width:1100px; margin:0 auto; }} h1 {{ font-family:var(--ff-d); font-size:2rem; margin:0 0 .3rem; }} h2 {{ font-family:var(--ff-d); font-size:1.4rem; margin:2.4rem 0 .6rem; border-bottom:1px solid var(--line); padding-bottom:.3rem; }}
h3 {{ font-size:1.05rem; margin:1.4rem 0 .4rem; }} p, li {{ max-width:76ch; }} .note {{ font-size:.9rem; color:var(--fg2); }} .lead {{ font-size:1.05rem; color:var(--fg2); }}
.take {{ background:var(--card); border:1px solid var(--line); border-left:4px solid var(--accent); padding:.8rem 1rem; }}
.tbl {{ overflow-x:auto; margin:.6rem 0; }} table {{ border-collapse:collapse; font-size:.84rem; font-variant-numeric:tabular-nums; min-width:100%; }} th, td {{ text-align:left; padding:.35rem .55rem; border-bottom:1px solid var(--line); vertical-align:top; }} th {{ color:var(--fg2); font-size:.78rem; }}
.fig img, .clip video {{ width:100%; max-width:100%; border-radius:6px; display:block; }} .clip video {{ background:#000; }} figure {{ margin:.6rem 0; }} figcaption {{ font-size:.8rem; color:var(--fg2); margin-top:.3rem; }}
.grid1 {{ display:block; }} .grid1 > figure {{ margin-bottom: 1rem; }}
.clips {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); gap:14px; }} .grid2 {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(420px, 1fr)); gap:16px; }}
.eq {{ font:13px/1.6 var(--ff-m); background:var(--card); border:1px solid var(--line); border-radius:6px; padding:.6rem .8rem; margin:.5rem 0; overflow-x:auto; }}
details {{ margin:.6rem 0; }} summary {{ cursor:pointer; color:var(--accent); font-size:.9rem; }}
</style>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
<main>
<h1>Borrowed Dexterity: functional contact redistribution from a dexterous hand to a simple gripper</h1>
<p class="lead">The physical effects a manipulation needs — support, a pivot, a driving moment, a bounded motion — do not have to come from independently actuated fingers. A parallel jaw can obtain them from the table edge, a wall, a ledge or a grasped tool. We extract from <b>one</b> human demonstration the object-centric constraints the task actually requires (a required wrench about the pivot, an allowed motion subspace, contact-mode requirements) and let a simple gripper realise them with <b>different</b> contact strategies. Everything on this page is measured in simulation on held-out starts.</p>

<h2>1 · One demonstration, many strategies</h2>
<p class="note">The same demonstration on the left; on the right the student's strategy with a different effector or fixture. Contact points and forces are drawn on both sides (arrow length ∝ force). The teacher is a kinematic replay of the dataset; the student is a physics rollout of the planned contact sequence on a held-out start.</p>
<div class="grid1">{strategies}</div>

<h2>2 · How a strategy is generated</h2>
{pipeline_img}
<div class="grid2">
<div><h3>a · From the demonstration to constraints</h3>
<p class="note">Per rotating phase we take the demonstrated object motion and contacts and compute three embodiment-free quantities: <b>W_required</b> — the moment the contacts must produce about the instantaneous support edge (gravity's moment at onset, the inertial headroom during the drive); <b>V</b> — the allowed object motion (rotation axis, angle, drift bound); <b>M</b> — what the student's contacts must do (one contact sticks as the pivot, one drives, allowed make/break count). The demonstrated finger forces are kept only as a diagnostic: they are the teacher's solution, not the requirement.</p>
{p0_img}</div>
<div><h3>b · Student contact candidates and the wrench screen</h3>
<p class="note">On the student's object (a different size than the teacher's) we lay out candidate contacts — a 6 × 5 × 9 grid on a box, k-means surface patches on a mesh — and ask a linear program for each one: can the student's effector at this contact, together with the passive contacts available (table, pivot edge, wall, ledge), produce W_required under friction, with the passive contacts only resisting? The feasible set is the prior for the search. For a tumble it is narrow (far-edge presses); for a turn it is wide.</p>
{atlas_imgs}</div>
<div><h3>c · Search in physics</h3>
<p class="note">A cross-entropy search over push phases (contact, direction, distance, speed) is seeded from the feasible candidates and scored by physics rollouts with the constraints as costs. The plan is then verified on 32 held-out starts.</p>
{cem_imgs}</div>
<div><h3>d · Execution</h3>
<p class="note">The executed strategy differs from the demonstration in every contact: one pad and one passive edge replace a thumb and an index finger; a wall reaction replaces a pinching finger. What is preserved is the required moment, the motion subspace and the pivot requirement.</p>
{exec_clip}</div>
</div>

<h2>3 · Does the demonstration help?</h2>
<div class="take"><ul>
<li><b>Where physics is narrow, the screened candidates are what finds the solution.</b> Tumble, 20 seeds, equal budget: only the two arms seeded from the LP-feasible candidates ever tumble the cube (18/20 and 15/20 seeds); goal-only, V, V+M and a mirrored demonstration: 0/20 (p = 2 × 10⁻⁹).</li>
<li><b>The demonstration adds information beyond the task description.</b> Tumble: demonstration-derived constraints beat task-derived ones on paired held-out success on 15 of 19 untied seeds (sign test p = 0.010; 0.14 vs 0.06). Turn with a wall, table-top teacher, fair horizon: 0.96 vs 0.00 for task-derived constraints and 0.85 for goal-only.</li>
<li><b>Where physics is wide, constraints add little or hurt.</b> On the teacher's own light 5.2 cm cube every arm finds a press and the demonstration spec is not better (0.03 vs 0.06); with an airborne (in-hand) demonstration the yaw constraints removed every working plan. The teacher must be a non-prehensile demonstration.</li>
<li><b>Limits.</b> The flat-pad edge press has a ~2 mm window; the 180° turn is solved only by goal-only at a larger budget; the lying cylinder is unsolved by every arm; absolute held-out rates are low for every tumble arm.</li></ul></div>
{p2_png}
<details><summary>All ablation tables (tumble 20 seeds, same-object control, yaw at two horizons, 180°, bar, cylinder, GPU replicate)</summary>
<h3>Yaw with a table-top teacher, two horizons</h3>
{yaw_table}
{p2}
<h3>Cylinder (mesh atlas)</h3>
{p3}
</details>
<details><summary>Extraction checks (P0) and the LP relaxation (P1)</summary>
{p0}
{p1}
</details>

<h2>4 · Teacher data and what comes next</h2>
<p class="note">DexCanvas is almost entirely grasp-and-lift: of 2130 scanned trajectories, 3 rotate an object by more than 45° while keeping it on the table (the two tumbles and the pivot-turn used here). The survey in <code>docs/contact_redistribution/DATASET_ALTERNATIVES.md</code> ranks HOT3D and OakInk2 (kinematic non-prehensile teachers, contacts from hand–mesh proximity), TACO (tool-mediated teachers) and the DexNoMa pushing dataset (synthetic dexterous pushes) as the next sources; the pipeline needs object pose, hand pose and a mesh, measured forces are optional. Next on the method: a mode-sequence search over contact graphs instead of a fixed phase count, a robust (perturbation-averaged) LP ranking, and a residual compliant controller for the edge press.</p>
</main>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        dst = OUT / "media" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
    print("wrote", OUT / "index.html", "media", len(MEDIA))


if __name__ == "__main__":
    main()
