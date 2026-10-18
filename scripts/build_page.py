"""Build the Borrowed-Dexterity results page (static HTML + copied media).

  python scripts/build_page.py   -> results/site/index.html, results/site/media/*
"""

from __future__ import annotations

import datetime as dt
import html
import json
import shutil

import numpy as np
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SITE = REPO / "results" / "bdex_site"
MEDIA = SITE / "media"
BENCH = REPO / "results" / "bench_v1"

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
TOOL_NAME["bare_gripper"] = "bare gripper"
sys.path.insert(0, str(REPO / "src"))
from bdex.assets.tools import heldout_inventory  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # noqa: E402
from bdex.envs.tasks import ONE_PASS  # noqa: E402
TOOLS_ALL = dict(TOOL_NAME, **{t.tool_id: f"{t.tool_id.replace('_', ' ')} (unseen)" for t in heldout_inventory()})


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
    mode = {"slot": "seated in the groove", "face": "face push", "under": "lift from below", "press": "press-and-drag"}.get(r["mode"], r["mode"])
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


FAIL_TEXT = {"tool_slipped_in_grasp": "the tool turned/slipped in the fingers",
             "tool_jammed_on_fixture": "the tool jammed on a fixture",
             "never_touched_B": "the tool never loaded B",
             "path_not_executed(IK/tracking)": "the arm could not follow the planned path",
             "B_moved_wrong(rotation/jam)": "B moved but rotated or jammed"}


def failure_mode(r):
    if not r.get("path_executed"):
        return "path_not_executed(IK/tracking)"
    if r.get("grasp_rot_drift_deg", 0) > 5 or r.get("grasp_drift_m", 0) > 0.01:
        return "tool_slipped_in_grasp"
    if r.get("max_f_tool_B", 0) < 0.5 and r.get("max_f_robot_B", 0) < 0.5:
        return "never_touched_B"
    if r.get("max_f_tool_fixture", 0) > 30:
        return "tool_jammed_on_fixture"
    return "B_moved_wrong(rotation/jam)"


def auto_clips(task, stage, n_fail=3, seeds=(0, 1, 2)):
    """One success (most common succeeding tool) + failures from other tools / grasps with distinct failure modes."""
    rs = [r for r in rows(task) if r.get("video") and r["seed"] in seeds and r["stage"] == stage and (REPO / r["video"]).exists()]
    k = stage if task not in ONE_PASS else 2
    succ = [r for r in rs if r["eval"].get(f"stage{k}")]
    fail = [r for r in rs if not r["eval"].get(f"stage{k}")]
    out = []
    if succ:
        tools = defaultdict(int)
        for r in succ:
            tools[r["tool"]] += 1
        best = max(tools, key=tools.get)
        out.append(min([r for r in succ if r["tool"] == best], key=lambda r: abs(r["grasp_s"])))
    seen = set()
    fam = lambda r: r["family"] if "family" in r else r["tool"]
    chosen_fams = set()
    for r in sorted(fail, key=lambda r: (r["tool"] in {o["tool"] for o in out}, abs(r["grasp_s"]), r["seed"])):
        if fam(r) in chosen_fams and len({fam(x) for x in fail}) > n_fail:
            continue
        chosen_fams.add(fam(r))
        key = r["tool"]
        if key in seen or len(out) >= 1 + n_fail:
            continue
        seen.add(key)
        out.append(r)
    return out


def clip_row(task, r):
    url = copy(REPO / r["video"], f"{task}_{Path(r['video']).name}")
    stage = r["stage"]
    k = stage if task not in ONE_PASS else 2
    okk = bool(r["eval"].get(f"stage{k}"))
    mode = {"slot": "seated in the groove", "face": "face push", "under": "lift from below", "press": "press-and-drag"}.get(r["mode"], r["mode"])
    why = "" if okk else f"<br><span class=why>{FAIL_TEXT[failure_mode(r)]}</span>"
    if task in ONE_PASS:
        ck = (r["eval"].get("checkpoint") or {}).get("tilt_deg")
        ttl = f"Seed {r['seed']}: lift (tilt at checkpoint {ck:.0f}°) and seat (final tilt {r['eval']['tilt_deg']:.0f}°)" if ck is not None else f"Seed {r['seed']}"
    else:
        ttl = f"Seed {r['seed']}, stage {stage}"
    return f"""<figure class="clip">
  <video src="{url}" controls muted loop playsinline preload="metadata"></video>
  <figcaption><span class="tag {'ok' if okk else 'bad'}">{'succeeded' if okk else 'failed'}</span>
  <b>{TOOL_NAME.get(r['tool'], r['tool'])}</b> · {grasp_label(r)} · {mode}<br><span class="meta">{html.escape(ttl)} · {fmt_eval(r)}</span>{why}</figcaption>
</figure>"""


def policy_table(pol):
    if not pol:
        return "<p class=note>Policy evaluation pending.</p>"
    names = dict(random="Random feasible option", semantic="Semantic: tool by name, generic grasp",
                 geometry_generic_grasp="Geometry only, generic grasp", physical="Physical: joint tool + face + grasp (rule)",
                 learned_seed="Learned scorer (unseen scenes)", learned_tool="Learned scorer (unseen tool)",
                 single_best_tool="Single best tool for both stages", bare_gripper="Bare gripper (no tool)",
                 oracle="Oracle (any executed option)")
    out = ""
    for task, T in pol.items():
        P = T["policies"]
        head = "".join(f"<th>{c}</th>" for c in ("Stage 1", "Stage 2", "Full task", "Full task, 3 tries"))
        body = ""
        for k, lab in names.items():
            if k not in P:
                continue
            v = P[k]
            cells = ""
            for c in ("stage1@1", "stage2@1", "full@1", "full@3"):
                x = v.get(c)
                cells += f"<td style='--p:{x if x is not None else 0:.2f}'>{'—' if x is None else f'{x:.2f}'}</td>"
            body += f"<tr><th class=rowh>{lab}</th>{cells}</tr>"
        out += (f"<h3>{TASK_TITLE[task]} <span class=meta>({len(T['seeds'])} seeds)</span></h3>"
                f"<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>")
    return out


def boot(x, n=2000):
    x = np.asarray(x, float)
    if len(x) == 0:
        return (float("nan"),) * 3
    rng = np.random.default_rng(0)
    m = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)]
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def online_section(root="results/online_v1", note_seeds="100–105", with_videos=True):
    f = REPO / root / "summary.json"
    if not f.exists():
        return "<p class=note>Online episodes pending.</p>"
    S = json.loads(f.read_text())
    names = dict(physics="Physics-aware (grasp transmission + push stability)", physical="Hand-written physical rule",
                 physics_grasp_only="Physics, grasp side only", learned="Learned scorer",
                 learned_lcb="Learned, risk-aware (ensemble lower bound)", random="Random feasible option",
                 semantic="Semantic: tool by name, generic grasp")
    head = "".join(f"<th>{TASK_TITLE[t]}</th>" for t in S)
    body = ""
    for pol, lab in names.items():
        cells = ""
        for t in S:
            e = S[t].get(pol)
            if not e:
                cells += "<td>—</td>"
                continue
            eps = [json.loads(l) for l in (REPO / root / t / "episodes.jsonl").read_text().splitlines()
                   if l.strip() and json.loads(l)["policy"] == pol]
            m, lo, hi = boot([float(x["success"]) for x in eps])
            cells += f"<td style='--p:{m:.2f}'><span class=big>{sum(x['success'] for x in eps)}/{len(eps)}</span><span class=small>95% CI {lo:.2f}–{hi:.2f}</span></td>"
        body += f"<tr><th class=rowh>{lab}</th>{cells}</tr>"
    vids = []
    for t, pol, cap, ok in ([] if not with_videos else (("slot_extract_align", "physical", "Physical rule: middle grasps, hook then wide spatula", True),
                            ("slot_extract_align", "learned", "Learned scorer: prefers end-of-handle / flipped grasps, the tool twists in the fingers", False))):
        for l in (REPO / f"results/online_v1/{t}/episodes.jsonl").read_text().splitlines():
            e = json.loads(l)
            if e["policy"] == pol and e.get("video") and bool(e["success"]) == ok and (REPO / e["video"]).exists():
                vids.append(clip_file(REPO / e["video"], f"online_{t}_{pol}_{e['seed']}.mp4", cap, ok,
                                      f"new scene seed {e['seed']} · " + " → ".join(f"{s.get('tool')} ({s.get('grasp')})" for s in e["stages"])))
                break
    return (f"<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>"
            f"<p class=note>Six new scene seeds per task ({note_seeds}, never used for training), one execution per stage, stage 2 starts from whatever stage 1 actually left. "
            f"Intervals: bootstrap over seeds.</p><div class=grid2>{''.join(vids)}</div>")


def v2_section():
    sys.path.insert(0, str(REPO / "src"))
    from bdex.assets.everyday import all_everyday, silicone_spatula
    objs = all_everyday() + [silicone_spatula()]
    rows_ = ""
    for t in objs:
        lo, hi = t.shape.aabb()
        dims = " × ".join(f"{v * 100:.1f}" for v in sorted(hi - lo, reverse=True))
        rows_ += f"<tr><td>{t.params.get('room', '').replace('_', ' ')}</td><td>{t.display_name}</td><td>{dims} cm</td><td>{t.mass * 1000:.0f} g</td><td>{t.friction:.1f}</td></tr>"
    obj_tab = (f"<div class=tablebox><table><thead><tr><th>Room</th><th>Object</th><th>Bounding box</th><th>Mass</th><th>Friction</th></tr></thead>"
               f"<tbody>{rows_}</tbody></table></div>")
    img_c = copy(REPO / "results/smoke/couch_phone_0.png", "scene_couch.png") if (REPO / "results/smoke/couch_phone_0.png").exists() else ""
    cf = REPO / "results/bench_v2/couch_phone/rows.jsonl"
    couch = ""
    if cf.exists():
        R = [json.loads(l) for l in cf.read_text().splitlines() if l.strip()]
        scr = [r for r in R if r.get("cid") == "__screen__"]
        ex = [r for r in R if r.get("cid") != "__screen__"]
        ok = sum(bool(r["eval"].get("stage1")) for r in ex)
        press = [r for r in ex if r["mode"] == "press"]
        fmax = np.median([r["max_f_tool_B"] for r in press]) if press else 0
        clips = "".join(clip_row("couch_phone", r) for r in [r for r in ex if r.get("video") and (REPO / r["video"]).exists()][:3])
        couch = (f"<p>{len(scr)} scenes; geometric screen: {sum(1 for r in scr if r['screen']['feasible'] > 0)} scenes with at least one executable option. "
                 f"{len(ex)} executed options, {ok} succeeded. Press-and-drag with steel / wood / plastic objects pressed the phone with a median "
                 f"{fmax:.0f} N and never moved it: the friction condition μ(object, phone) &gt; μ(phone, floor) fails for these materials "
                 f"(the planner's physics model flags them, see below). The grippy silicone spatula and the hook ends rarely fit the low "
                 f"clearance with the robot's wrist geometry.</p><div class=grid2>{clips}</div>")
    prop = clip_file(REPO / "results/smoke/prop_s0.mp4", "prop_s0.mp4", "PropAndStand: the butter knife lifts the board to 22°, then is released as a prop",
                     False, "the knife topples and the board falls back flat (negative result, see note)")
    return f"""<p>Everyday effectors with real dimensions (kitchen, office, living room), modelled as rigid compound boxes; the planner sees only their geometry and friction.</p>
{obj_tab}
<h3>CouchPhoneRetrieve: a phone under the sofa (parameterised crossover scene)</h3>
<div class=scene><img src="{img_c}" alt="Phone under a sofa"><div class=stages>
<div class=stg><b>What varies</b>Sofa clearance 2.2–4 cm (what fits), how deep the phone lies 3–11 cm (what reaches), floor friction 0.25 / 0.45 / 0.7 (whether friction press-and-drag can work). Goal: 3 cm of the phone sticks out past the sofa front.</div>
<div class=stg><b>Candidate effectors</b>Hook-like ends behind the far edge (coat hanger, bent fork tines, a tilted ruler whose tip drops behind the phone), or press-and-drag on the top face with a grippy object (silicone spatula).</div></div></div>
{couch}
<h3>PropAndStand: leave the wedge as a prop (designed, negative so far)</h3>
<div class=grid2>{prop}</div>
<p class=note>A prop lying flat must be thicker than the 11–14 mm gap it slid through, so a released flat wedge cannot hold the board; a working prop needs an object inserted thin and turned on edge (a credit card twisted upright) or an environment ledge.</p>"""


def physics_section():
    pe = REPO / "results/bench_v1/physics_eval.json"
    xo = REPO / "results/crossover/summary.json"
    out = """<p>For each candidate the planner now computes how much contact force (or groove torque) the grasp can pass to B before the tool slips, twists or tilts between the pads (soft-finger limits, pad and tool friction, 70 N per finger), from the moment arm between grasp and contact; and the margin to what moving B needs (B's mass and friction). Failures in the benchmark are dominated by jams and impacts rather than steady friction, so the transmissible force itself is also used as a robustness score.</p>"""
    if pe.exists():
        E = json.loads(pe.read_text())
        pr = ""
        fmt = lambda x: "—" if x is None else f"{x:.2f}"
        for t, v in E["prediction"].items():
            pr += (f"<tr><td>{TASK_TITLE.get(t, t)}</td><td>{v['n']}</td><td>{v['grasp_fail_rate'] * 100:.0f}%</td>"
                   f"<td>{fmt(v['auc_cap_vs_no_grasp_failure'])}</td><td>{fmt(v['auc_cap_vs_success'])}</td></tr>")
        out += (f"<h3>Does the transmissible force predict what happens?</h3><div class=tablebox><table><thead><tr><th>Task</th><th>Executed options</th>"
                f"<th>Grasp failures</th><th>AUC: capacity vs no grasp failure</th><th>AUC: capacity vs stage success</th></tr></thead><tbody>{pr}</tbody></table></div>")
        sel = E["selection"]
        names = dict(geometry="Geometry only", rule="Hand-written physical rule", physics="Physics-aware (margin, alignment, transmissible force)",
                     learned="Learned (geometry features)", **{"learned+phys": "Learned + physics features"}, random="Random option", oracle="Oracle")
        head = "".join(f"<th>{TASK_TITLE.get(t, t)} <span class=meta>({E['n_groups'][t]} groups)</span></th>" for t in sel)
        body = ""
        for k, lab in names.items():
            cells = "".join(f"<td style='--p:{sel[t][k][0]:.2f}'><span class=big>{sel[t][k][0]:.2f}</span><span class=small>{sel[t][k][1]:.2f}–{sel[t][k][2]:.2f}</span></td>"
                            if k in sel[t] else "<td>—</td>" for t in sel)
            body += f"<tr><th class=rowh>{lab}</th>{cells}</tr>"
        dif = "".join(f"<li>{TASK_TITLE.get(t, t)}: " + "; ".join(f"{k} {v[0]:+.2f} [{v[1]:+.2f}, {v[2]:+.2f}]" for k, v in d.items()) + "</li>"
                      for t, d in E["paired_diff"].items())
        out += (f"<h3>One try per stage: which option to execute (paired groups, 95% bootstrap CI)</h3>"
                f"<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>"
                f"<p class=note>Groups: one (scene, stage[, physical variant]) start state; every screened-in option was executed from it. Paired differences:</p><ul class=note>{dif}</ul>")
    out += ablation_table()
    if xo.exists():
        X = json.loads(xo.read_text())
        out += crossover_chart(X)
    return out


def ablation_table():
    rows_ = ""
    labs = dict(geometry="Geometry only", rule="Hand rule", physics="Physics (both sides)", grasp_only="Grasp side only",
                push_only="Push stability on B only", oracle="Oracle")
    sets = [("v1", "results/summaries/ablation_v1.json"), ("crossover", "results/summaries/ablation_crossover.json"),
            ("unseen tools", "results/summaries/ablation_heldout.json"),
            ("procedural seeds 20–39 pooled, after D-21", "results/summaries/ablation_proc_pooled_d21.json")]
    cols = []
    for name, f in sets:
        if not (REPO / f).exists():
            continue
        E = json.loads((REPO / f).read_text())
        for t, d in E["selection"].items():
            if t == "edge_lift_seat" and name != "v1":
                continue
            cols.append((f"{TASK_TITLE.get(t, t)} · {name} <span class=meta>({E['n_groups'][t]})</span>", d))
    head = "".join(f"<th>{c}</th>" for c, _ in cols)
    for k, lab in labs.items():
        cells = "".join(f"<td style='--p:{d[k][0]:.2f}'><span class=big>{d[k][0]:.2f}</span><span class=small>{d[k][1]:.2f}–{d[k][2]:.2f}</span></td>"
                        if k in d else "<td>—</td>" for _, d in cols)
        rows_ += f"<tr><th class=rowh>{lab}</th>{cells}</tr>"
    return (f"<h3>Which half of the physics matters? (one try per stage, paired groups, 95% CI)</h3>"
            f"<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{rows_}</tbody></table></div>"
            f"<p class=note>For pushes (SlotExtract dock) the gain comes from push stability on B's side (contact width vs. a 5 mm misalignment of the push line); "
            f"the grasp-side transmission alone is worse than geometry there but decides lifting (EdgeLift). Neither models turning a groove with a pencil-held "
            f"blade (RecessedDial), where most options fail by the tool twisting between the pads.</p>")


def generalization_section():
    f = REPO / "results/bench_proc_summary.json"
    if not f.exists():
        return "<p class=note>Pending.</p>"
    R = json.loads(f.read_text())
    labs = dict(physics="Physics-aware ranking", geometry="Geometry only", learned="Learned (geometry features)",
                **{"learned+phys": "Learned + physics features"}, random="Random option", oracle="Oracle")
    cols = list(R.items())
    head = "".join(f"<th>{TASK_TITLE.get(k.split('|')[0], k)}<br><span class=meta>{k.split('|')[1].replace('train_', 'train ').replace('->test_', ' → test ')} ({v['n_groups']})</span></th>" for k, v in cols)
    body = ""
    for k, lab in labs.items():
        cells = "".join(f"<td style='--p:{v[k][0]:.2f}'><span class=big>{v[k][0]:.2f}</span><span class=small>{v[k][1]:.2f}–{v[k][2]:.2f}</span></td>" for _, v in cols)
        body += f"<tr><th class=rowh>{lab}</th>{cells}</tr>"
    return (f"<p>Procedural tool families (hooks, pushers, rods) sampled per scene; the key shape parameter (hook/rod thickness, blade width) is split into a "
            f"thin/narrow region (low) and a thick/wide region (high). Learned scorers train on one region and are tested on the other; rule-based rankings need no training. "
            f"These sweeps were generated before the push-stability term existed, so they are an independent test of it.</p>"
            f"<div class=tablebox><table class=heat><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table></div>"
            f"<p class=note>One try per (scene, stage); 95% bootstrap CIs. On RecessedDial the physics ranking picks the right effector and mode (a blade seated in the groove) "
            f"but loses on grasp position: mid-handle pencil grasps twist more often than rear ones, an effect the grasp model does not capture.</p>")


def crossover_chart(X):
    """Inline SVG: success of rear / middle / front grasps vs B mass, one panel per (task family, friction)."""
    html_ = "<h3>Crossover sweep: B's mass and friction vs which grasp still works</h3><div class=grid2>"
    colors = {"rear": "var(--c1)", "middle": "var(--c2)", "front": "var(--c3)"}
    for fam, entries in X.items():
        for mu in sorted({e["mu"] for e in entries}):
            E = [e for e in entries if e["mu"] == mu]
            ms = [e["mass"] for e in E]
            W, H, L, B = 420, 220, 44, 36
            xs = lambda m: L + (m - min(ms)) / max(1e-9, max(ms) - min(ms)) * (W - L - 16) if len(ms) > 1 else W / 2
            ys = lambda v: H - B - v * (H - B - 14)
            svg = f"<svg viewBox='0 0 {W} {H}' width='100%' role='img' aria-label='success vs mass'>"
            for v in (0, 0.5, 1):
                svg += f"<line x1='{L}' x2='{W - 10}' y1='{ys(v)}' y2='{ys(v)}' stroke='var(--line)'/><text x='{L - 6}' y='{ys(v) + 4}' text-anchor='end' font-size='11' fill='var(--muted)'>{v:.1f}</text>"
            for m in ms:
                svg += f"<text x='{xs(m)}' y='{H - B + 16}' text-anchor='middle' font-size='11' fill='var(--muted)'>{m:g} kg</text>"
            for g, col in colors.items():
                pts = [(xs(e["mass"]), ys(e["by_grasp"].get(g, 0))) for e in E if g in e["by_grasp"]]
                if pts:
                    svg += f"<polyline fill='none' stroke='{col}' stroke-width='2.5' points='{' '.join(f'{a:.1f},{b:.1f}' for a, b in pts)}'/>"
                    svg += "".join(f"<circle cx='{a:.1f}' cy='{b:.1f}' r='3.5' fill='{col}'/>" for a, b in pts)
            gf = [(xs(e["mass"]), ys(e["grasp_failure_rate"])) for e in E]
            svg += f"<polyline fill='none' stroke='var(--bad)' stroke-dasharray='4 3' stroke-width='1.5' points='{' '.join(f'{a:.1f},{b:.1f}' for a, b in gf)}'/>"
            svg += "</svg>"
            title = {"slot": "SlotExtractAlign dock (stage 2)", "dial": "RecessedDialAndSlide turn (stage 1)"}.get(fam, fam)
            best = ", ".join(f"{e['mass']:g} kg: {e['best'].replace('|', ' ')}" for e in E)
            html_ += (f"<figure class=clip><div style='padding:10px'>{svg}</div><figcaption><b>{title}, μ_B = {mu}</b><br>"
                      f"<span class=meta>share of executed options that succeed, by grasp position on the handle: "
                      f"<span style='color:var(--c1)'>rear</span> · <span style='color:var(--c2)'>middle</span> · <span style='color:var(--c3)'>front</span>; "
                      f"dashed red: grasp failures</span><br><span class=meta>best option: {best}</span></figcaption></figure>")
    return html_ + "</div>"


TAKEAWAYS = "".join(f"<li><span>{t}</span></li>" for t in [
    "Sprint 3 (new, top section): two everyday tasks with counterintuitive solutions run end to end in physics. A flush twist-lock is turned with a coin and slid out by friction — best done with the robot's own rubber pads (22/22), not with any held object. A tablet lying snug in a shelf has no reachable edge: it must first be dragged out by pressing on its top (only grippy objects on non-grippy shelves), which creates the overhang the second stage needs (0 → 96–113 feasible stage-2 contacts).",
    "The 'obvious' thin tool fails for a precise reason: a butter knife's tip lands 0.5–5.6 mm off target because it is 10–17 cm from the fingers, while the 3 mm slot leaves 0.4–0.7 mm. Insertion precision now enters the physics model (D-23).",
    "RL on the bottleneck (how to turn, not what to turn with): 320 episodes of policy search lift single-shot success on new scenes from 0.00 to 0.50 (coin lock) and 0.47 to 0.69 (slotted dial). The decisive learned trick for the coin is counterintuitive — let it turn 8 % less than the lid so it wedges in the slot.",
    "A free local language model (Qwen2.5-7B, no API key) writes valid JSON StageSpecs but mostly the wrong physics (e.g. lifting a block straight up through a roof): the oracle-to-agent drop is large.",
    "Sprint 2 (physics-aware grounding): scoring each candidate by what physically transmits — the force the grasp can pass before the tool slips/twists, and whether the contact on B can push it without spinning it — picks better than geometry or a learned scorer on unseen tool shapes: 0.80 and 0.90 vs 0.60 / 0.65 learned and 0.53 / 0.40 geometry (SlotExtract, train thin → test thick and the reverse; physics − learned +0.25 [0.10, 0.45]).",
    "Ablation: for pushes the decisive physics is on B's side (contact width vs push-line misalignment); grasp-side transmission decides lifting but not docking. Not yet better than a carefully hand-tuned physical rule (equal on SlotExtract, worse on groove turning, where the learned scorer is the best online selector, 3/6).",
    "Online tests on fresh scenes found two real bugs, now fixed for all methods: grasps where the held tool passes through the gripper's own palm (the 'twisting' front pencil grasps), and a wrist configuration after flipped grasps that swung the next tool in the jaws. After the fixes the physics ranking completes SlotExtract 6/6 on new seeds (learned 4/6, random 3/6).",
    "Three two-stage tasks run in physics with no shortcuts (B moves only by contact, success read from B's measured pose); each has physically valid successful executions on the xArm7 model, and every screened-in tool × grasp option was executed: 1,074 options over 12 seeds per task.",
    "Contact geometry decides the outcome as designed: only thin long hooks can extract B from the roofed trench (bare fingers and thick tools never pass the screen); only a blade seated in the groove turns the puck (rod in the same groove: 1/12 seeds); broad faces dock B square while 1–2 cm contacts spin it 80–89°; only thin cranked picks lift the flush plate, and the narrow spatula only where the channel is wide enough.",
    "The grasp is part of the affordance: the same blade grasped at the front of the handle twists 57° in the fingers and fails; the thick paddle grasped at the front jams on the shelf at ≈ 300 N, grasped at the rear it docks B. 'Tool turned in the grasp' is the second most common failure (226 of 600 failed options).",
    "Choosing by geometry beats choosing by name or using one tool everywhere: on SlotExtractAlign geometry-aware selection completes 12/12 scenes with one try per stage, name-based choice 0/12 (it ranks the thick hook as high as the thin one), the single best tool 0/12, random 45 %. On unseen tool shapes the learned scorer keeps 6/6, the hand-written physical rule drops to 2/6.",
    "Not solved: RecessedDialAndSlide is solvable in only 7/12 scenes by any option and selectors reach 2–3 of them; tool switching is strictly required in 3/12 SlotExtract scenes (elsewhere tools differ in reliability, e.g. dock 86 % vs 19 % of options). EdgeLift forbids switching (B falls back when released).",
])
TASK_TITLE = {"slot_extract_align": "SlotExtractAlign", "recessed_dial_slide": "RecessedDialAndSlide", "edge_lift_seat": "EdgeLiftAndSeat",
              "couch_phone": "CouchPhoneRetrieve", "prop_and_stand": "PropAndStand", "coin_lock": "CoinTwistLock",
              "shelf_tablet": "ShelfTabletStand"}


def heldout_table(summ):
    if not summ:
        return "<p class=note>Held-out tool sweep pending.</p>"
    out = ""
    for task, T in summ.items():
        seeds = len(T["seeds"])
        rows_ = ""
        for k in ("1", "2"):
            for t, v in T["by_tool"][k].items():
                if v["n_options"]:
                    rows_ += (f"<tr><td>{TASK_TITLE[task]}</td><td>stage {k}</td><td>{TOOLS_ALL.get(t, t)}</td>"
                              f"<td>{v['seeds_solved']}/{seeds}</td><td>{v['option_success'] * 100:.0f}% of {v['n_options']}</td></tr>")
        out += rows_
    return (f"<div class=tablebox><table><thead><tr><th>Task</th><th>Stage</th><th>Unseen tool</th><th>Seeds solved</th>"
            f"<th>Options that worked</th></tr></thead><tbody>{out}</tbody></table></div>")


import page_sprint3 as _s3  # noqa: E402


def main():
    SITE.mkdir(parents=True, exist_ok=True)
    if MEDIA.exists():
        shutil.rmtree(MEDIA)
    summary = json.loads((BENCH / "summary.json").read_text()) if (BENCH / "summary.json").exists() else {}
    pol = json.loads((BENCH / "policies.json").read_text()) if (BENCH / "policies.json").exists() else {}
    hsum_p = REPO / "results/bench_heldout/summary.json"
    hsum = json.loads(hsum_p.read_text()) if hsum_p.exists() else {}
    img = {t: copy(REPO / f"results/smoke/{t}_2.png", f"scene_{t}.png")
           for t in ("slot_extract_align", "edge_lift_seat", "recessed_dial_slide") if (REPO / f"results/smoke/{t}_2.png").exists()}
    T1, T2, T3 = "slot_extract_align", "edge_lift_seat", "recessed_dial_slide"
    sec = {}
    for task, stages in ((T1, (1, 2)), (T3, (1, 2)), (T2, (1,))):
        parts = []
        for st in stages:
            cl = auto_clips(task, st)
            if cl:
                lab = "Both stages (one continuous contact)" if task == T2 else f"Stage {st}"
                parts.append(f"<h3>{lab}</h3><div class=grid2>" + "".join(clip_row(task, r) for r in cl) + "</div>")
        sec[task] = "".join(parts)
    full = clip_file(REPO / "results/smoke/t3_blade.mp4", "t3_full.mp4", "RecessedDialAndSlide, both stages in one episode, narrow blade",
                     True, "closed loop: stage 1 in the groove (yaw error 1.1°), stage 2 face push (4 mm from the end)")
    gs = ""
    gm = REPO / "results/gs/slot_s2/metrics.json"
    if gm.exists():
        M = json.loads(gm.read_text())
        orb = clip_file(REPO / "results/gs/slot_s2/orbit.mp4", "gs_orbit.mp4", "Novel-view orbit rendered from the fitted Gaussian splat",
                        True, f"{M['n_gaussians']:,} Gaussians, {M['iters']} iterations")
        hv = sorted((REPO / "results/gs/slot_s2").glob("heldout_*.png"))[:2]
        ims = "".join(f"<figure class=clip><img src='{copy(h, 'gs_' + h.name)}' alt='held-out view: ground truth left, splat render right'>"
                      f"<figcaption><span class=meta>held-out view {h.stem[-3:]}: simulator render (left) vs splat (right)</span></figcaption></figure>" for h in hv)
        gs = (f"<p>Held-out views (1 in 8 never used for fitting): mean PSNR <b>{M['heldout_psnr']:.1f} dB</b> over "
              f"{M['n_test']} views; {M['n_train']} training views.</p><div class=grid2>{orb}{ims}</div>")
    from bdex.envs.tasks import TASKS as _T
    from bdex.stages.oracle import oracle_specs
    ex_spec = oracle_specs(_T[T1][0](2))[0].to_json()
    page = TEMPLATE.format(generated=dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                           img1=img.get(T1, ""), img2=img.get(T2, ""), img3=img.get(T3, ""),
                           t1=sec[T1], t2=sec[T2], t3=sec[T3], full=full,
                           tab1=table(summary, T1), tab2=table(summary, T2), tab3=table(summary, T3),
                           takeaways=TAKEAWAYS, policies=policy_table(pol),
                           online=online_section() + "<h3>Fresh seeds 106–111 (physics term fixed beforehand)</h3>"
                           + online_section("results/online_v2", "106–111", with_videos=False)
                           + "<h3>Fresh seeds 118–123</h3>" + online_section("results/online_v4", "118–123", with_videos=False)
                           + "<h3>Fresh seeds 124–129, after the grasp self-collision and wrist-reset fixes (D-21)</h3>"
                           + online_section("results/online_v5", "124–129", with_videos=False), v2=v2_section(),
                           physics=physics_section(), s3=_s3.section(copy), s3css=_s3.CSS, generalization=generalization_section(), heldout=heldout_table(hsum), gs=gs,
                           stagespec=html.escape(json.dumps(json.loads(ex_spec), indent=1)),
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
  --accent:#b3541e; --ok:#2f7d4a; --bad:#b33a3a; --heat:179,84,30; --c1:#3a6ea5; --c2:#b3541e; --c3:#2f7d4a;
  --f-body:"IBM Plex Sans", system-ui, sans-serif; --f-mono:"IBM Plex Mono", ui-monospace, monospace;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg:#141517; --surface:#1b1d20; --fg:#e8e6e1; --muted:#a3a39d; --line:#2e3135; --chip:#25282c;
  --accent:#e08a4f; --ok:#66c08a; --bad:#ec7a7a; --heat:224,138,79; --c1:#7fa8d9; --c2:#e08a4f; --c3:#66c08a; color-scheme:dark; }} }}
:root[data-theme="dark"] {{ --bg:#141517; --surface:#1b1d20; --fg:#e8e6e1; --muted:#a3a39d; --line:#2e3135; --chip:#25282c;
  --accent:#e08a4f; --ok:#66c08a; --bad:#ec7a7a; --heat:224,138,79; --c1:#7fa8d9; --c2:#e08a4f; --c3:#66c08a; color-scheme:dark; }}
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
.why {{ color:var(--bad); font-size:12.5px; }}
.rowh {{ text-transform:none; letter-spacing:0; font-family:var(--f-body); font-size:13px; color:var(--fg); white-space:normal; }}
pre.code {{ background:var(--surface); border:1px solid var(--line); border-radius:8px; padding:12px; overflow-x:auto; font-family:var(--f-mono); font-size:12px; line-height:1.45; max-height:420px; }}
.clip img {{ width:100%; display:block; }}
{s3css}
</style>
<div class=wrap>
<header style="display:grid;gap:12px">
  <div class=eyebrow>Borrowed dexterity · sequential object-as-effector manipulation · simulation · updated {generated}</div>
  <h1>Borrowed Dexterity</h1>
  <p>Can a robot with a plain parallel-jaw gripper reason from the effect a target object B needs, stage by stage, to which everyday object to pick up as a temporary end-effector, which surface of it to use, and how to grasp it so that surface stays useful? This page reports the first deliverables of the plan on the lab robot model (xArm7 + UFACTORY gripper): a three-task physics benchmark, a geometry-only planner that proposes tool × surface × grasp × contact candidates, sweeps where every candidate is executed in physics, and a comparison of selection methods.</p>
  <p class=note>Contents: takeaways · sprint 3 (new tasks, precision, RL, local language model) · setup · the three tasks (scene, videos of successes and failures, sweep table) · selection methods compared · unseen tools · the stage-requirement format · first step toward video-reconstructed scenes · status.</p>
</header>

<section><div class=rule><div class=eyebrow>Takeaways</div></div>
<ol class=take id=take>{takeaways}</ol></section>

<section><div class=rule><div class=eyebrow>Sprint 3 · new</div><h2>Counterintuitive everyday tasks, a precision limit, RL on the bottleneck, and a free local language model</h2></div>
{s3}
</section>

<section><div class=rule><div class=eyebrow>Setup</div><h2>Robot, tool pool, and the selection chain</h2></div>
<p>xArm7 with the UFACTORY xArm Gripper (85 mm stroke), PhysX CPU at 500 Hz. Tools are procedural rigid bodies with a 2 cm graspable handle; the selector never reads their names. Between stages a tool changer places the next tool between the open jaws at the chosen grasp (offset along the handle, top or pencil grasp, flipped or not); the grasp settles physically before anything touches B, and B moves only by contact.</p>
<div class=tablebox><table><thead><tr><th>Tool</th><th>Geometry</th></tr></thead><tbody>{tools}<tr><td>bare gripper</td><td>closed fingers, 32 × 66 mm</td></tr></tbody></table></div>
<div class=pipe>
<div>Required motion of B for the stage (from its measured pose)</div>
<div>Contacts on B: faces whose push direction fits the motion; grooves (two-sided, for turning); undersides (for lifting)</div>
<div>Tool × functional face × grasp × yaw</div>
<div>Geometric screen: engagement depth, collisions of tool + gripper with fixtures / B / table along approach corridors and swept push paths, IK reach</div>
<div>Execute in physics, verify from B's measured state, re-plan (budget 3)</div>
</div>
</section>

<section><div class=rule><div class=eyebrow>Task 1</div><h2>SlotExtractAlign: pull out of a roofed trench, then dock under a shelf</h2></div>
<div class=scene><img src="{img1}" alt="SlotExtractAlign scene: roofed trench and shelf dock">
<div class=stages>
<div class=stg><b>Stage 1 · extract</b>B sits deep in a trench with a roof; the gap above B is 3.2–4 cm and the only usable face is B's back face. The tool must travel over B under the roof, drop into the 2.6–3.4 cm gap behind it and pull. Fingers and thick tools cannot enter.</div>
<div class=stg><b>Stage 2 · align and dock</b>Push B sideways through a funnel into a pocket under a low shelf, within 2.5–5 mm and 5° of yaw.</div>
</div></div>
{t1}
<h3>Sweep: every screened-in tool × grasp executed</h3>
{tab1}
</section>

<section><div class=rule><div class=eyebrow>Task 3</div><h2>RecessedDialAndSlide: turn a slotted puck in a deep recess, then slide it out along a guide</h2></div>
<div class=scene><img src="{img3}" alt="RecessedDialAndSlide scene: deep circular recess with exit guide">
<div class=stages>
<div class=stg><b>Stage 1 · rotate</b>B (11 × 8.5 cm) is misaligned by 35–80° in a 7–9 cm deep recess with 1.5 mm clearance and can only leave when aligned with the guide (±3°). A screw-head groove on top is where a moment can be applied.</div>
<div class=stg><b>Stage 2 · slide</b>Push B along the guide into the end pocket.</div>
</div></div>
{t3}
<div class=grid2>{full}</div>
<h3>Sweep</h3>
{tab3}
</section>

<section><div class=rule><div class=eyebrow>Task 2</div><h2>EdgeLiftAndSeat: lift a flush plate by its edge, then stand it on a leaning support</h2></div>
<div class=scene><img src="{img2}" alt="EdgeLiftAndSeat scene: flush plate in tray with leaning back support">
<div class=stages>
<div class=stg><b>Stage 1 · lift</b>The plate is flush with the tray rim (cannot be pinched). Its near edge overhangs a 1.6–3 cm channel open at both ends; a thin cranked blade must slide in under the edge and lift it (≥ 20°).</div>
<div class=stg><b>Stage 2 · seat</b>Keep lifting through vertical until B rests on the support that leans 15–25° away. A plate lifted below vertical falls back when released, so a tool switch between the stages is impossible here: one continuous contact, stage 1 measured mid-motion.</div>
</div></div>
{t2}
<h3>Sweep</h3>
{tab2}
</section>

<section><div class=rule><div class=eyebrow>Selection</div><h2>Which candidate to execute? Methods compared on the executed options</h2></div>
<p>Every screened-in option was executed from the same start, so a method's first choice can be scored by lookup. Values are success rates over scene seeds with one attempt per stage ("Full task, 3 tries": up to three ranked options per stage). "Learned" is a small network over the planner's geometric and grasp features plus tool geometry, trained on the other seeds (unseen scenes) or without any data of the tool it scores (unseen tool).</p>
{policies}
</section>

<section><div class=rule><div class=eyebrow>Online check</div><h2>Closed-loop episodes on new scenes</h2></div>
{online}
</section>

<section><div class=rule><div class=eyebrow>Physics-aware grounding</div><h2>How much force can the grasp pass to B?</h2></div>
{physics}
</section>

<section><div class=rule><div class=eyebrow>Benchmark v2</div><h2>Everyday objects as effectors</h2></div>
{v2}
</section>

<section><div class=rule><div class=eyebrow>Held-out geometry</div><h2>Procedural tool families: train on one shape region, test on another</h2></div>
{generalization}
</section>

<section><div class=rule><div class=eyebrow>Generalisation</div><h2>Unseen tool shapes</h2></div>
<p>The same sweep with a different inventory: new proportions of the hook, spatula, rod, paddle and pick families (never used to design the tasks).</p>
{heldout}
</section>

<section><div class=rule><div class=eyebrow>Stage requirements</div><h2>What the planner is told: object-centric, tool-independent</h2></div>
<p>A StageSpec states what must happen to B (transition, contact regions and normals, motion and phases, force direction), with every length computed from the scene and force magnitudes left to simulation. A validator rejects malformed or invented quantities. Example (Task 1, stage 1, seed 2):</p>
<pre class=code>{stagespec}</pre>
</section>

<section><div class=rule><div class=eyebrow>Exploration</div><h2>Toward scenes reconstructed from video: Gaussian-splat toolchain check</h2></div>
<p>First step of the video → reconstructed scene → tool choice → RL direction. A benchmark scene is "captured" from 96 viewpoints in the simulator (a walk-around with known poses), a 3D Gaussian splat is fitted on the laptop GPU, and views never used for fitting are rendered and compared. A real capture would replace the known poses with structure-from-motion; the physics scene would still use fitted collision geometry.</p>
{gs}
</section>

<section><div class=rule><div class=eyebrow>Status</div><h2>Where the plan stands</h2></div>
<div class=tablebox><table class=status><tbody>
<tr><td>Stage 0</td><td>Branch, robot agent, tools, executor, tool changer, telemetry, videos <span class=pill>done</span></td></tr>
<tr><td>Stage 1</td><td>Three tasks with physics-validated executions and full sweeps <span class=pill>done (v1)</span></td></tr>
<tr><td>Stage 2</td><td>Geometry-derived patches, groove detection, exposure tests <span class=pill>done</span>; YCB / scanned meshes <span class=pill>not started</span></td></tr>
<tr><td>Stage 3</td><td>StageSpec schema, validator, oracle specs <span class=pill>done</span>; language-model decomposition <span class=pill>local 7B model tested, large drop</span></td></tr>
<tr><td>Stage 4–5</td><td>Baselines and learned scorer, offline on executed options <span class=pill>first pass</span></td></tr>
<tr><td>Stage 6</td><td>RL on the groove-turn bottleneck <span class=pill>done, held-out gains</span>; video / splat <span class=pill>design + toolchain check</span></td></tr>
<tr><td>Benchmark v2</td><td>CoinTwistLock, ShelfTabletStand <span class=pill>sweeps done / running</span>; insertion-precision margin <span class=pill>added</span></td></tr>
</tbody></table></div>
</section>
</div>
"""

if __name__ == "__main__":
    main()
