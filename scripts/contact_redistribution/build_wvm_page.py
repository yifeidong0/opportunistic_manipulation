"""Build the (W, V, M) stage page -> results/wvm_site/index.html (+ media/). A NEW page; the old contact-redistribution page is untouched.
Sections: research question + H1/H2 -> P0 WVM checks -> P1 candidates + LP screening -> P2 ablation -> P3 non-box object -> solver agreement -> clips.
  python scripts/contact_redistribution/build_wvm_page.py
"""
from __future__ import annotations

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
    p2 = (R / "p2_ablation.html").read_text() if (R / "p2_ablation.html").exists() else "<p class='note'>P2 not run.</p>"
    p3 = (R / "p3_cylinder.html").read_text() if (R / "p3_cylinder.html").exists() else "<p class='note'>P3 not run.</p>"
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
<li>P0 WVM extraction checked on the synthetic yaw teacher and the two DexCanvas tumbles (table below).</li>
<li>P1 LP screening, P2 ablation, P3 cylinder, P4 video: see the sections as they fill in.</li></ul></div>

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
{p2}

<h2>5 · P3 — a non-box object</h2>
{p3}

<h2>6 · Teacher vs student, side by side</h2>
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
