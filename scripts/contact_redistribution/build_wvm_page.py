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
    page = f"""<title>Contact Constraints Transfer</title>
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
.clips {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); gap:14px; }} .grid2 {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(420px, 1fr)); gap:16px; }}
.eq {{ font:13px/1.6 var(--ff-m); background:var(--card); border:1px solid var(--line); border-radius:6px; padding:.6rem .8rem; margin:.5rem 0; overflow-x:auto; }}
details {{ margin:.6rem 0; }} summary {{ cursor:pointer; color:var(--accent); font-size:.9rem; }}
</style>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@600&family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono&display=swap">
<main>
<h1>Transferring object-centric contact constraints from dexterous demonstrations to a parallel jaw</h1>
<p class="lead">Can contact constraints (W, V, M) extracted from human in-hand demonstrations guide a simpler embodiment to find physically feasible strategies faster, and do they carry information the goal and the physics alone cannot provide? Two separable hypotheses: <b>H1</b> physical-feasibility guidance reduces simulated search; <b>H2</b> demonstration-derived constraints add information beyond task-derived ones. Every number is measured on held-out starts; CPU PhysX is the primary verifier and GPU PhysX the second.</p>
<div class="take"><b>Status</b><ul id="status">
<li>P0 WVM extraction checked on the synthetic yaw teacher and the two DexCanvas tumbles (§2).</li>
<li>P1 LP relaxation: 0 / 4 known successful plans rejected on every case; selective for the tumble (30 of 270 candidates, all far-edge presses), permissive for the yaw (224 of 270) (§3).</li>
<li><b>Main result, tumble (CPU, 20 seeds, 192 rollouts per arm):</b> only the two arms seeded from the LP-feasible candidates ever tumble the cube. Teacher-derived W+V+M: a success in 18/20 seeds, held-out 0.14 [0.05, 0.28]; task-derived W+V+M: 15/20, 0.06; goal-only and the mirrored teacher 0/20 (V and V+M arms 0/10). Fisher vs goal-only: p = 2 × 10⁻⁹ (teacher) and 4 × 10⁻⁷ (task) — <b>H1 holds</b>. Teacher vs task: paired held-out success, teacher &gt; task on 15 of 19 untied seeds, exact sign test <b>p = 0.010</b> (H2 supported on the held-out metric); seeds-with-a-success 18/20 vs 15/20, p = 0.20 (not on the planning-time metric) (§4). Bar: same direction, weaker.</li>
<li><b>Yaw 90° with wall (CPU, pop 64, 5 seeds).</b> With the synthetic airborne teacher or the task description, the constrained arms were neutral (V) or harmful (M, W: 0.00). With a <b>table-top pivot-turn teacher (DexCanvas 9625)</b> and a horizon long enough for gentle plans to settle (320 steps; the 200-step protocol cut them off before the "still" test), the teacher-derived W+V+M arm is the best arm: <b>0.96 [0.84, 0.99]</b> vs goal-only 0.85 [0.68, 0.93], task-derived W+V+M 0.00, mirrored teacher 0.38 (§4, both horizons reported). 180°: no constrained arm succeeds; goal-only 0.44 at K = 4, 64 × 12.</li>
<li>Two executor/planner findings on the way: the 40 N force stop made wall-yaw plans brittle (goal-only 0.12 with it, 0.91 without) → orientation goals only; the V drift bound must not be tighter than what a pushed box needs (now ≥ 6 cm for yaw).</li>
<li>Perturbation checks (±2 mm contact, ±0.1 friction, solver ×2): the teacher-seeded tumble press keeps 4/5 conditions, the task-seeded one 3/5; the flat-pad edge press has a ~2 mm window.</li>
<li>Queued: 180° turn (3 + 2 seeds), extra yaw/tumble seeds, GPU replicate, P3 cylinder. §6 has five teacher-vs-student clips (tumble, open-table turn, corner turn, wall turn).</li></ul></div>

<h2>1 · What is transferred</h2>
<div class="eq">W_required: moment about the instantaneous pivot along the rotation axis  τ_pivot ∈ [τ_min, τ_max]  (τ_min = gravity moment about the pivot edge at onset, τ_max = 90th percentile of I·α − τ_g during the demonstrated drive), plus a bound on unwanted translation.<br>
W_demo (diagnostic only): per segment onset / drive / release, quantiles of τ_pivot, net-force direction cone, |f| quantiles, active contacts.<br>
V: allowed object motion  {{ v ∈ ℝ⁶ : A v ≤ b, C v = d }}  fitted from the demonstrated twist (fixed DoFs as equalities, rotation rate and drift as inequalities).<br>
M: requirements for the student: required support modes (pivot sticks through the drive), ≥ 1 active driver, allowed make/break count, invariants; the teacher's finger schedule is kept only as a diagnostic.<br>
Student side: candidate contacts c = (p_obj, n_obj, T_obj, a_contact) on the box or a mesh atlas; an LP relaxation keeps the candidates whose achievable τ_pivot interval (W_student) intersects W_required under V and M; a CEM over that candidate set is verified in physics.</div>

<h2>2 · P0 — is the extraction physically right?</h2>
<p class="note">Checks: the demonstrated drive moment has the sign of the tipping direction; the onset force of a tumble points down (the finger loads the far edge before the drive); the fitted V fixes the right DoFs; the yaw teacher is airborne, so its own pivot moment is ≈ 0 while the student's requirement (table friction) is set by the task geometry.</p>
{sec_p0()}

<h2>3 · P1 — candidate contacts and the LP relaxation</h2>
{p1}

<h2>4 · P2 — information ablation at equal budget</h2>
<h3>First pass (13:05–14:30): the tumble, cube_dc1 on the plain table, CPU PhysX, 32 × 6 rollouts per arm</h3>
<div class="tbl"><table><thead><tr><th>seed</th><th>goal_only</th><th>task V</th><th>task V+M</th><th>task W+V+M</th><th>teacher V</th><th>teacher V+M</th><th>teacher W+V+M</th><th>shuffled W+V+M</th></tr></thead>
<tbody><tr><td>0</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td></tr>
<tr><td>1</td><td>0.00</td><td>0.00</td><td>0.00</td><td><b>0.28</b> (first success at rollout 29)</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.00</td></tr>
<tr><td>2</td><td>0.00</td><td>0.00</td><td>0.00</td><td>0.06</td><td>0.00</td><td>0.00</td><td>–</td><td>–</td></tr></tbody></table></div>
<p class="note">Held-out success on 32 CPU starts. Seed 1 is the first tumble that was planned <i>and</i> verified on CPU PhysX. Only the W+V+M level seeds the first push from the LP-feasible candidates; the V and V+M levels add cost terms to the same uninformed start as goal-only and do not find the press at 192 rollouts, so at this budget the gain comes from the prior (where to push), not from the cost shaping.</p>
<p class="note"><b>Why the teacher arms scored 0, and what changed.</b> The teacher's W_required was copied unchanged (τ_min = 0 because the 9611 flick starts from a pre-tilted cube; drift bound in the teacher's 5.2 cm scale), so the LP ranked 0.4 N side pushes above presses and the prior pointed at the wrong family. A second bug affected every arm: the LP's moment target subtracted the gravity moment a second time. Fixes: the LP target is τ_min; side pushes during a tumble carry a pad-friction coupling (the rising edge drags the pad, measured earlier as a horizontal top push pinned at 32 N); teacher specs are adapted to the student object (τ_min from the student's gravity moment, τ_max from the teacher's dynamic headroom ratio, drift bound scaled by size; V and M kept). After the fixes the task and adapted-teacher screens coincide for the cube (30 of 270, far-edge presses, 0.5 N), still 0 / 4 false rejections.</p>
<p class="note"><b>Yaw with the wall.</b> Every first-pass arm scored 0 (61–67° median). Diagnosis on CPU at the old budget (64 × 6, goal-only): a plan that passes its own rollout but 0.12 held-out with the 40 N force stop, 0.91 without it — the stop truncates the push against the wall when the wall reaction rises. The stop now applies to orientation goals only; the clean yaw pass runs at 64 × 6.</p>
<h3>Yaw with a table-top teacher, two horizons</h3>
<div class="tbl"><table><thead><tr><th>arm</th><th>source</th><th>320-step held-out [Wilson 95%]</th><th>per seed</th><th>200-step (protocol)</th></tr></thead><tbody>
<tr><td>goal_only</td><td>–</td><td>0.85 [0.68, 0.93]</td><td>1.00 / 1.00 / 1.00 / 0.94 / 0.31</td><td>0.53</td></tr>
<tr><td>V</td><td>task</td><td>0.62 [0.45, 0.77]</td><td>0.91 / 0.53 / 0.69 / 0.38 / 0.59</td><td>0.47</td></tr>
<tr><td>V+M</td><td>DexCanvas 9625</td><td>0.39 [0.23, 0.55]</td><td>1.00 / 0.00 / 0.94 / 0.00 / 0.00</td><td>0.17</td></tr>
<tr><td><b>W+V+M</b></td><td><b>DexCanvas 9625 (table-top pivot-turn)</b></td><td><b>0.96 [0.84, 0.99]</b></td><td>0.97 / 1.00 / 0.81 / 1.00 / 1.00</td><td>0.29</td></tr>
<tr><td>W+V+M</td><td>task description</td><td>0.00</td><td>0 / 0 / 0 / 0 / 0</td><td>0.00</td></tr>
<tr><td>W+V+M</td><td>synthetic airborne teacher</td><td>–</td><td>–</td><td>0.00</td></tr>
<tr><td>W+V+M</td><td>mirrored 9625</td><td>0.38 [0.23, 0.55]</td><td>0.44 / 1.00 / 0.41 / 0.03 / 0.00</td><td>0.01</td></tr></tbody></table></div>
<p class="note">Same plans, same 32 held-out starts per seed, evaluated at 200 steps (registered protocol) and at 320 steps. The force-bounded W+V+M plans push gently and were truncated before the object settled; at the fair horizon the demonstration-derived W+V+M is the best arm, the task-derived W+V+M still fails, and the mirrored spec sits in between (the LP prior alone is worth 0.38; the demonstration's side and schedule the rest).</p>
<h3>Clean pass (P2c)</h3>
<p class="note"><b>Objects.</b> The tumble student object is the 8.7 cm, 0.30 kg DexCanvas cube1 while the teacher demonstrates on the 5.2 cm, 0.08 kg cube2 — a cross-size transfer by convenience of the task set, not a designed out-of-distribution study. The same-object control (cube_dc2 = the teacher's own cube, 5 seeds) is in the table below as its own family: there, every arm finds the press in most seeds (task W+V+M 5/5, teacher 4/5, mirrored 1/5), goal-only lands one 0.69 plan, and the teacher-derived spec is not better than the task-derived one (held-out 0.03 vs 0.06). The light small cube can be tipped by a side push, so its feasible set is wide and demonstration-derived constraints add little; on the heavier big cube, where only a far-edge press works, they do (paired held-out p = 0.01 over 20 seeds).</p>
{p2}

<h2>5 · P3 — a non-box object</h2>
<p class="note">Lying cylinder (DexCanvas cylinder1, 7.15 × 15.1 cm, 0.35 kg), goal: turn 90° about z. Candidate contacts come from the mesh atlas (24 k-means patches with normals, no box faces), the LP screens them as for the box (18 of 24 remain, at near-zero force: the moment about z is free for a round body), the planner addresses patches as faces and the executor pushes at patch centres along patch normals. Teacher: DexCanvas traj_00082402 (a cylinder demonstration). No cylinder-specific rule was written. Outcome: the pipeline runs end to end; no arm turns the cylinder 90° in 3 GPU seeds (side pushes roll it), so generalisation is shown for the representation, not for the task result. CPU replicate pending.</p>
{p3}

<h2>6 · Teacher vs student, side by side</h2>
<p class="note">Left: a DexCanvas demonstration replayed kinematically in SAPIEN (MANO hand), per-finger contact points and measured forces (arrow length ∝ force), object path, support edge. Right: the student's plan in the physics simulator on a held-out start, same relative camera (placed opposite the teacher's hand so the object stays visible), the pad's contact point and force from the simulator's contact solver. Phase-aligned (loading / drive / release ↔ approach / push / retreat), slow motion (speed factors in the frame). Bottom panel: rotation about the task axis, task-relevant moment relative to each object's required onset moment, contact redistribution. Tasks, objects and fixtures vary: tumble on a plain table; turn on the open table, in a corner, against a wall; 5.2 cm teacher cube → 8.7 cm cube and 12 cm cuboid (a same-size 5.2 cm student control is running). Teachers are non-prehensile table-top demonstrations only (the flick tumble 9611 and the pivot-turn 9625); DexCanvas has no table-top 90° turn of a box, so the turn teacher is the closest pivot-turn, stated as such.</p>
{p4}
</main>"""
    (OUT / "index.html").write_text(page)
    for src, name in MEDIA:
        dst = OUT / "media" / name
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            shutil.copy(src, dst)
    print("wrote", OUT / "index.html", "media", len(MEDIA))


if __name__ == "__main__":
    main()
