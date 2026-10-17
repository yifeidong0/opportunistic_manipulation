"""Build the Borrowed-Dexterity results page (static HTML + copied media).

  python scripts/build_page.py   -> results/site/index.html, results/site/media/*
"""

from __future__ import annotations

import datetime as dt
import html
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "results" / "bdex_site"
MEDIA = SITE / "media"
BENCH = REPO / "results" / "bench_v0"

TOOLS = [
    ("hook_thin_long", "thin long hook", "20 cm shaft, 6 mm thick, 16 mm down-tip"),
    ("hook_thick", "thick hook", "16 mm shaft + 20 mm tip (too thick for the trench gap)"),
    ("hook_short", "short hook", "8 cm shaft (reach-limited)"),
    ("rod_thin", "thin rod", "22 cm, 8 mm square, no tip"),
    ("spatula_wide", "wide spatula", "7 cm blade, cranked 2.5 cm down"),
    ("spatula_narrow", "narrow blade", "2 cm blade, cranked"),
    ("wedge_thin", "thin wedge", "4 cm blade, 4 mm, pitched 8°"),
    ("paddle_thick", "thick paddle", "5 cm × 12 mm bar"),
    ("offset_pick", "offset pick", "1 cm × 5 mm blade, cranked 2.8 cm"),
]
TOOL_NAME = {k: v for k, v, _ in TOOLS}


def rows(task):
    f = BENCH / task / "rows.jsonl"
    out = []
    if f.exists():
        for l in f.read_text().splitlines():
            try:
                r = json.loads(l)
            except json.JSONDecodeError:
                continue
            if r.get("cid") != "__screen__":
                out.append(r)
    return out


def find(rs, video_suffix):
    for r in rs:
        if r.get("video") and r["video"].endswith(video_suffix):
            return r
    return None


def copy(src: Path, name: str) -> str:
    name = name.replace("+", "p")
    MEDIA.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, MEDIA / name)
    return f"media/{name}"


def fmt_eval(r):
    e = r["eval"]
    bits = []
    if "yaw_err_deg" in e:
        bits.append(f"yaw error {e['yaw_err_deg']:.1f}°")
    if "dock_err_y" in e and r["stage"] == 2:
        bits.append(f"{max(0, e['dock_err_y']) * 1000:.0f} mm short of dock")
    if "slide_err" in e and r["stage"] == 2:
        bits.append(f"{e['slide_err'] * 1000:.0f} mm short of guide end")
    bits.append(f"peak tool–B force {r['max_f_tool_B']:.0f} N")
    if r["max_f_tool_fixture"] > 5:
        bits.append(f"tool–fixture force {r['max_f_tool_fixture']:.0f} N")
    if r["grasp_rot_drift_deg"] > 3:
        bits.append(f"tool rotated {r['grasp_rot_drift_deg']:.0f}° in the grasp")
    return " · ".join(bits)


def grasp_label(r):
    g = r["grasp"]
    mode = "top grasp" if g.startswith("top") else "pencil grasp"
    s = g.replace("top", "").replace("pencil", "")
    pos = {"-34mm": "rear of handle", "+0mm": "middle of handle", "+34mm": "front of handle"}.get(s, s)
    return f"{mode}, {pos}" + (", flipped" if r["flip"] else "")


def clip(task, suffix, title, note=""):
    rs = rows(task)
    r = find(rs, suffix)
    if r is None:
        return ""
    src = REPO / r["video"]
    url = copy(src, f"{task}_{Path(r['video']).name}")
    ok = r["stage_success"]
    mode = {"slot": "seated in the groove", "face": "face push", "under": "lift from below"}[r["mode"]]
    return f"""<figure class="clip">
  <video src="{url}" controls muted loop playsinline preload="metadata"></video>
  <figcaption><span class="tag {'ok' if ok else 'bad'}">{'stage succeeded' if ok else 'stage failed'}</span>
  <b>{html.escape(title)}</b><br><span class="meta">{TOOL_NAME.get(r['tool'], r['tool'])} · {grasp_label(r)} · {mode}</span><br>
  <span class="meta">{fmt_eval(r)}</span>{('<br>' + html.escape(note)) if note else ''}</figcaption>
</figure>"""


def clip_file(path: Path, name: str, title: str, ok: bool, meta: str):
    if not path.exists():
        return ""
    url = copy(path, name)
    return f"""<figure class="clip">
  <video src="{url}" controls muted loop playsinline preload="metadata"></video>
  <figcaption><span class="tag {'ok' if ok else 'bad'}">{'task succeeded' if ok else 'failed'}</span>
  <b>{html.escape(title)}</b><br><span class="meta">{html.escape(meta)}</span></figcaption>
</figure>"""


def table(summary, task):
    T = summary.get(task)
    if not T:
        return "<p class=note>Not swept yet.</p>"
    seeds = len(T["seeds"])
    tools = sorted({t for k in ("1", "2") for t, v in T["by_tool"][k].items() if v["n_options"]})
    head = "".join(f"<th>{TOOL_NAME.get(t, t)}</th>" for t in tools)
    body = ""
    for k, lab in (("1", "Stage 1"), ("2", "Stage 2")):
        cells = ""
        for t in tools:
            v = T["by_tool"][k].get(t, {})
            if not v or not v["n_options"]:
                cells += "<td class=na>screened out</td>"
                continue
            p = v["option_success"]
            cells += (f"<td style='--p:{p:.2f}'><span class=big>{v['seeds_solved']}/{seeds}</span>"
                      f"<span class=small>{p * 100:.0f}% of {v['n_options']} options</span></td>")
        body += f"<tr><th>{lab}</th>{cells}</tr>"
    fm = T.get("failure_modes", {})
    tot = sum(fm.values()) or 1
    bars = "".join(f"<div class=fm><span>{html.escape(k.replace('_', ' '))}</span><span class=bar><i style='width:{v / tot * 100:.0f}%'></i></span><span>{v}</span></div>"
                   for k, v in sorted(fm.items(), key=lambda x: -x[1]))
    return f"""<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>
<p class=note>Cell: scene seeds where at least one grasp of that tool completed the stage / share of all executed (tool, grasp) options that completed it. Tools absent from a row never passed the geometric screen. Stage 2 starts from the state left by a successful stage 1 of the same seed.</p>
<div class=gates><div><b>{T['seeds_solvable']}/{seeds}</b> seeds solvable</div><div><b>{T['seeds_single_tool_ok']}</b> solvable by one tool (best grasp)</div><div><b>{T['seeds_needing_switch']}</b> need a tool switch</div></div>
<h4>Why executed options failed</h4><div class=fms>{bars}</div>"""


def main():
    SITE.mkdir(parents=True, exist_ok=True)
    if MEDIA.exists():
        shutil.rmtree(MEDIA)
    summary = json.loads((BENCH / "summary.json").read_text()) if (BENCH / "summary.json").exists() else {}
    img = {t: copy(REPO / f"results/smoke/{t}_2.png", f"scene_{t}.png")
           for t in ("slot_extract_align", "edge_lift_seat", "recessed_dial_slide") if (REPO / f"results/smoke/{t}_2.png").exists()}
    T1, T3 = "slot_extract_align", "recessed_dial_slide"
    t1 = "".join([
        clip(T1, "s0_st1_hook_thin_long_top+0mm_face.mp4", "Stage 1: the thin hook travels over B under the roof, drops behind it and pulls it out"),
        clip(T1, "s0_st2_spatula_wide_top+0mm_face.mp4", "Stage 2: the wide spatula slides B under the shelf into the dock"),
        clip(T1, "s0_st2_spatula_narrow_top+0mm_face.mp4", "Stage 2: a 2 cm blade at the same contact lets B spin"),
        clip(T1, "s0_st2_hook_thin_long_top+0mm_face.mp4", "Stage 2: the hook tip (12 mm contact) also spins B"),
        clip(T1, "s0_st2_paddle_thick_top+34mm_face.mp4", "Stage 2: thick paddle held at the front jams on the shelf"),
    ])
    t3 = "".join([
        clip(T3, "s0_st1_spatula_narrow_pencil+0mm_slot.mp4", "Stage 1: a blade seated in the groove turns B like a screwdriver"),
        clip(T3, "s0_st1_rod_thin_pencil+0mm_slot.mp4", "Stage 1: an 8 mm rod in the same groove cannot transmit the moment"),
        clip(T3, "s0_st1_spatula_narrow_pencil+34mm_slot.mp4", "Stage 1: same blade, grasped at the front of the handle: the tool twists in the fingers"),
        clip(T3, "s0_st2_rod_thin_pencil+0mm_face.mp4", "Stage 2: the rod pushes B along the guide into the end pocket"),
        clip(T3, "s0_st2_wedge_thin_pencil+0mm_face.mp4", "Stage 2: the wedge stalls 6 cm short"),
    ])
    t2 = "".join([
        clip_file(REPO / "results/smoke/t2_s2.mp4", "t2_success.mp4", "Offset pick slides under the overhang, lifts, and walks B up onto the leaning support",
                  True, "seed 2 · tilt 23.7° at the stage-1 checkpoint, 107.7° seated at the end"),
        clip_file(REPO / "results/smoke/t2_s1.mp4", "t2_fail.mp4", "Same plan on seed 1: the blade passes under B but B does not lift", False,
                  "seed 1 · tilt 0° (lift failure under investigation)"),
    ])
    full = "".join([
        clip_file(REPO / "results/smoke/t3_blade.mp4", "t3_full.mp4", "RecessedDialAndSlide, both stages, one tool (narrow blade)", True,
                  "stage 1 in the groove (yaw error 1.1°), stage 2 face push (4 mm from the end)"),
    ])
    page = TEMPLATE.format(generated=dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                           img1=img.get(T1, ""), img2=img.get("edge_lift_seat", ""), img3=img.get(T3, ""),
                           t1=t1, t2=t2, t3=t3, full=full,
                           tab1=table(summary, T1), tab3=table(summary, T3),
                           tools="".join(f"<tr><td>{n}</td><td>{d}</td></tr>" for _, n, d in TOOLS))
    (SITE / "index.html").write_text(page)
    print("wrote", SITE / "index.html", len(list(MEDIA.iterdir())), "media files")


TEMPLATE = """<title>Borrowed Dexterity</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root {{
  --bg:#f5f4f0; --surface:#fffefb; --fg:#1d1f22; --muted:#5d6168; --line:#dedbd2; --chip:#ece9e1;
  --accent:#b3541e; --ok:#2f7d4a; --bad:#b33a3a; --heat:179,84,30;
  --f-body:"IBM Plex Sans", system-ui, sans-serif; --f-mono:"IBM Plex Mono", ui-monospace, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg:#141517; --surface:#1b1d20; --fg:#e8e6e1; --muted:#a3a39d; --line:#2e3135; --chip:#25282c;
  --accent:#e08a4f; --ok:#66c08a; --bad:#ec7a7a; --heat:224,138,79; color-scheme:dark; }} }}
:root[data-theme="dark"] {{ --bg:#141517; --surface:#1b1d20; --fg:#e8e6e1; --muted:#a3a39d; --line:#2e3135; --chip:#25282c;
  --accent:#e08a4f; --ok:#66c08a; --bad:#ec7a7a; --heat:224,138,79; color-scheme:dark; }}
body {{ background:var(--bg); color:var(--fg); font-family:var(--f-body); font-size:15px; line-height:1.55; }}
.wrap {{ max-width:1080px; margin:0 auto; padding-left:max(16px, env(safe-area-inset-left,0px)); padding-right:max(16px, env(safe-area-inset-right,0px)); padding-block:28px 64px; display:grid; gap:44px; }}
h1,h2,h3,h4 {{ margin:0; text-wrap:balance; font-weight:600; }}
h1 {{ font-size:clamp(28px,4.4vw,42px); line-height:1.08; }} h2 {{ font-size:24px; }} h3 {{ font-size:18px; }} h4 {{ font-size:14px; margin-top:6px; }}
p {{ margin:0; max-width:72ch; }}
.eyebrow {{ font-family:var(--f-mono); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }}
section {{ display:grid; gap:16px; }}
.rule {{ border-top:2px solid var(--fg); padding-top:12px; display:grid; gap:6px; }}
.note {{ font-size:13px; color:var(--muted); max-width:86ch; }}
.take {{ display:grid; gap:10px; padding:0; margin:0; list-style:none; counter-reset:k; }}
.take li {{ display:grid; grid-template-columns:26px minmax(0,1fr); gap:8px; max-width:88ch; }}
.take li::before {{ counter-increment:k; content:counter(k); font-family:var(--f-mono); color:var(--accent); font-weight:500; }}
.grid2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr)); gap:16px; }}
.clip {{ margin:0; background:var(--surface); border:1px solid var(--line); border-radius:8px; overflow:hidden; display:grid; min-width:0; }}
.clip video {{ width:100%; aspect-ratio:16/5; background:#000; display:block; }}
.clip figcaption {{ padding:10px 12px; font-size:13.5px; }}
.meta {{ color:var(--muted); font-size:12.5px; font-family:var(--f-mono); }}
.tag {{ font-family:var(--f-mono); font-size:11px; padding:1px 7px; border-radius:999px; margin-right:6px; border:1px solid currentColor; }}
.tag.ok {{ color:var(--ok); }} .tag.bad {{ color:var(--bad); }}
.scene {{ display:grid; grid-template-columns:minmax(0,1.25fr) minmax(0,1fr); gap:16px; align-items:start; }}
@media (max-width:760px) {{ .scene {{ grid-template-columns:1fr; }} }}
.scene img {{ width:100%; border-radius:8px; border:1px solid var(--line); background:var(--surface); }}
.stages {{ display:grid; gap:8px; }}
.stg {{ background:var(--surface); border:1px solid var(--line); border-left:3px solid var(--accent); border-radius:6px; padding:10px 12px; font-size:14px; }}
.stg b {{ font-family:var(--f-mono); font-size:12px; color:var(--accent); display:block; letter-spacing:.04em; text-transform:uppercase; }}
.tablebox {{ overflow-x:auto; background:var(--surface); border:1px solid var(--line); border-radius:8px; }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }}
th,td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }}
th {{ font-family:var(--f-mono); font-size:11px; letter-spacing:.04em; text-transform:uppercase; color:var(--muted); font-weight:500; }}
table.heat td {{ background:rgba(var(--heat), calc(var(--p,0) * .55)); min-width:84px; }}
table.heat td.na {{ color:var(--muted); font-size:11.5px; background:transparent; }}
.big {{ display:block; font-family:var(--f-mono); font-size:16px; font-weight:500; }} .small {{ display:block; font-size:11px; color:var(--muted); }}
.gates {{ display:flex; flex-wrap:wrap; gap:10px; }} .gates div {{ background:var(--chip); border-radius:6px; padding:8px 12px; font-size:13px; }}
.gates b {{ font-family:var(--f-mono); font-size:18px; margin-right:6px; }}
.fms {{ display:grid; gap:6px; max-width:640px; }}
.fm {{ display:grid; grid-template-columns:minmax(0,230px) minmax(0,1fr) 40px; gap:10px; align-items:center; font-size:13px; }}
.bar {{ height:10px; background:var(--chip); border-radius:3px; overflow:hidden; }} .bar i {{ display:block; height:100%; background:var(--accent); }}
.pipe {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; counter-reset:p; }}
.pipe div {{ background:var(--surface); border:1px solid var(--line); border-radius:6px; padding:10px; font-size:13px; }}
.pipe div::before {{ counter-increment:p; content:counter(p); font-family:var(--f-mono); color:var(--accent); display:block; }}
.status td:first-child {{ white-space:nowrap; font-family:var(--f-mono); font-size:12px; }}
.pill {{ font-family:var(--f-mono); font-size:11px; padding:1px 7px; border-radius:999px; background:var(--chip); }}
</style>
<div class=wrap>
<header style="display:grid;gap:12px">
  <div class=eyebrow>Borrowed dexterity · sequential object-as-effector manipulation · simulation · updated {generated}</div>
  <h1>Borrowed Dexterity</h1>
  <p>Can a robot with a plain parallel-jaw gripper reason from the effect a target object B needs, stage by stage, to which everyday object to pick up as a temporary end-effector, which surface of it to use, and how to grasp it so that surface stays useful? This page shows the first deliverable of the plan: a three-task ManiSkill benchmark where the stages genuinely need different contact capabilities, executed on the lab robot model (xArm7 + UFACTORY gripper) with every candidate tested in physics.</p>
</header>

<section><div class=rule><div class=eyebrow>Takeaways so far</div></div>
<ol class=take>
<li><span>Three two-stage tasks run in physics with no shortcuts: B moves only by contact; success is read from B's measured pose. All three have successful oracle executions; the plate task (stage 2) is new and has been run on 3 seeds only.</span></li>
<li><span>The choice of contact geometry decides the outcome, as designed: only a thin long hook extracts B from the roofed trench; in the dial task only a blade seated in the groove turns B (rod in the same groove: 0/10 seeds); broad faces dock B square while narrow contacts spin it (≈ 82–89° yaw error).</span></li>
<li><span>The grasp is part of the affordance: the same blade grasped at the front of its handle twists in the fingers (57°) and fails; a thick paddle held at the front jams on the shelf at ≈ 300 N, held at the rear it docks B.</span></li>
<li><span>Not yet: tool switching is rarely <i>required</i> (the best single tool solves most seeds when its best grasp is known), but tools differ strongly in <i>reliability</i> (dock: wide spatula 92% of options vs hook 30%). The dock is being tightened so stage 2 discriminates more.</span></li>
</ol></section>

<section><div class=rule><div class=eyebrow>Setup</div><h2>Robot, tool pool, and the selection chain</h2></div>
<p>xArm7 with the UFACTORY xArm Gripper (85 mm stroke), PhysX CPU at 500 Hz. Tools are procedural rigid bodies (boxes) with a 2 cm graspable handle; the selector never reads their names. Tool acquisition is abstracted by a tool changer between stages (tool placed between the open jaws, jaws close, grasp settles physically); the grasp offset along the handle and the grasp mode (top / pencil) are chosen per candidate.</p>
<div class=tablebox><table><thead><tr><th>Tool</th><th>Geometry</th></tr></thead><tbody>{tools}</tbody></table></div>
<div class=pipe>
<div>Stage requirement on B: required B motion (SE(2) / SE(3) waypoints) from the measured pose</div>
<div>Contacts on B: faces whose push direction matches the motion; grooves (two-sided) for rotations; undersides for lifts</div>
<div>Tool × functional face × grasp (offset, top/pencil, flip) × yaw</div>
<div>Geometric screen: engagement, oriented-box collisions of tool + gripper with fixtures/B/table along approach corridors and swept push paths, IK reach</div>
<div>Execute in physics; verify stage from B's measured state; re-plan from the new state (budget 3)</div>
</div>
</section>

<section><div class=rule><div class=eyebrow>Task 1</div><h2>SlotExtractAlign: pull out of a roofed trench, then dock under a shelf</h2></div>
<div class=scene><img src="{img1}" alt="SlotExtractAlign scene: roofed trench and shelf dock">
<div class=stages>
<div class=stg><b>Stage 1 · extract</b>B sits deep in a trench with a roof; the gap above B is 3–4 cm and the only usable face is B's back face. The tool must travel over B under the roof, drop into the 2.6–3.4 cm gap behind it and pull. Bare fingers and thick tools cannot enter.</div>
<div class=stg><b>Stage 2 · align and dock</b>Push B sideways through a funnel into a pocket under a 2.6–3.2 cm shelf, within a few mm and 5° of yaw.</div>
</div></div>
<div class=grid2>{t1}</div>
<h3>Benchmark sweep (10 seeds, every screened-in tool × grasp executed)</h3>
{tab1}
</section>

<section><div class=rule><div class=eyebrow>Task 3</div><h2>RecessedDialAndSlide: turn a slotted puck in a deep recess, then slide it out along a guide</h2></div>
<div class=scene><img src="{img3}" alt="RecessedDialAndSlide scene: deep circular recess with exit guide">
<div class=stages>
<div class=stg><b>Stage 1 · rotate</b>B (11 × 8.5 cm) sits misaligned by 35–80° in a 7–9 cm deep recess with 1.5 mm clearance. It can only leave when aligned with the guide (±3°). A screw-head groove on top is the place to apply a moment.</div>
<div class=stg><b>Stage 2 · slide</b>Push B along the guide into the end pocket.</div>
</div></div>
<div class=grid2>{t3}{full}</div>
<h3>Benchmark sweep (10 seeds)</h3>
{tab3}
</section>

<section><div class=rule><div class=eyebrow>Task 2</div><h2>EdgeLiftAndSeat: lift a flush plate by its edge, then stand it on a leaning support</h2></div>
<div class=scene><img src="{img2}" alt="EdgeLiftAndSeat scene: flush plate in tray with leaning back support">
<div class=stages>
<div class=stg><b>Stage 1 · lift</b>The plate is flush with the tray rim (cannot be pinched). Its near edge overhangs a 1.6–3 cm channel open at both ends; a thin cranked blade must slide in under the edge and lift it (≥ 20°).</div>
<div class=stg><b>Stage 2 · seat</b>Keep lifting through vertical until B rests on the support that leans 15–25° away. A plate lifted below vertical falls back when released, so this task forces one continuous contact: stage 1 is measured mid-motion.</div>
</div></div>
<div class=grid2>{t2}</div>
<p class=note>Benchmark sweep for this task is running next.</p>
</section>

<section><div class=rule><div class=eyebrow>Status</div><h2>Where the plan stands</h2></div>
<div class=tablebox><table class=status><tbody>
<tr><td>Stage 0</td><td>Orphan branch, xArm7 + UFACTORY gripper agent, procedural tools, IK executor with tool changer, contact telemetry, videos <span class=pill>done</span></td></tr>
<tr><td>Stage 1</td><td>Three tasks with oracle executions; sweeps for Tasks 1 and 3; Task 2 sweep and tightened Task 1 dock next <span class=pill>in progress</span></td></tr>
<tr><td>Stage 2</td><td>Geometry-derived candidate patches, slot detection, exposure tests <span class=pill>partial</span>; YCB / curated meshes <span class=pill>not started</span></td></tr>
<tr><td>Stage 3–5</td><td>StageSpec schema and oracle specs, baselines (bare gripper, semantic name, geometry-only, generic grasp, single tool), learned scorer on held-out tools <span class=pill>next</span></td></tr>
</tbody></table></div>
</section>
</div>
"""

if __name__ == "__main__":
    main()
