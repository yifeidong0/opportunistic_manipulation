"""Sprint-3 section of the results page: counterintuitive everyday tasks, insertion precision, RL on the groove-turn
bottleneck, and a free local language model for StageSpecs. Called from build_page.py (visuals and data only)."""

from __future__ import annotations

import html
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
OBJ = {"house_key": "house key", "butter_knife": "butter knife", "coin": "2-euro coin", "silicone_spatula": "silicone spatula",
       "bare_gripper": "bare gripper pads", "credit_card": "credit card", "tablespoon": "tablespoon", "chopstick": "chopstick",
       "pencil": "pencil", "eraser": "rubber eraser", "ruler": "ruler", "tv_remote": "TV remote", "spatula_narrow": "narrow blade"}
MODE = {"slot": "in the slot", "face": "push a face", "press": "press-and-drag", "under": "lift from below"}
TT = {"slot_extract_align": "SlotExtract", "recessed_dial_slide": "RecessedDial", "edge_lift_seat": "EdgeLift",
      "couch_phone": "CouchPhone", "coin_lock": "CoinTwistLock", "shelf_tablet": "ShelfTablet"}


def _load(p):
    p = REPO / p
    return json.loads(p.read_text()) if p.exists() else None


def _jsonl(p):
    p = REPO / p
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def strip(video: Path, out: Path, n=4, half=True, lo=0.05, hi=0.97):
    """Frame strip (2 x 2) from a rollout video; the left camera when the video holds two views side by side."""
    import imageio
    if not video.exists():
        return False
    fr = [f for f in imageio.get_reader(video)]
    idx = np.linspace(lo * (len(fr) - 1), hi * (len(fr) - 1), n).astype(int)
    ims = [fr[i][:, : fr[i].shape[1] // 2] if half else fr[i] for i in idx]
    row = lambda a: np.concatenate(a, 1)
    im = np.concatenate([row(ims[: n // 2]), row(ims[n // 2:])], 0)
    out.parent.mkdir(parents=True, exist_ok=True)
    imageio.imwrite(out, im[::2, ::2])
    return True


def hbars(items, xmax=1.0, w=640, fmt=lambda v: f"{v:.2f}", unit="", lw=230, pad=46):
    """items: (label, value, lo|None, hi|None, css color, note). Horizontal bars with optional CI whiskers."""
    lh = 26
    h = lh * len(items) + 24
    x = lambda v: lw + (w - lw - pad) * min(max(v, 0), xmax) / xmax
    s = [f"<svg viewBox='0 0 {w} {h}' class=chart role=img>"]
    for k in range(5):
        xv = xmax * k / 4
        s.append(f"<line x1='{x(xv):.1f}' x2='{x(xv):.1f}' y1='4' y2='{h - 18}' class=grid />"
                 f"<text x='{x(xv):.1f}' y='{h - 4}' class=ax text-anchor=middle>{fmt(xv)}{unit}</text>")
    for i, (lab, v, lo, hi, col, note) in enumerate(items):
        y = 6 + i * lh
        s.append(f"<text x='{lw - 8}' y='{y + 14}' class=lab text-anchor=end>{html.escape(lab)}</text>"
                 f"<rect x='{lw}' y='{y + 3}' width='{max(x(v) - lw, 1.5):.1f}' height='15' rx='2' style='fill:{col}' />")
        if lo is not None:
            s.append(f"<line x1='{x(lo):.1f}' x2='{x(hi):.1f}' y1='{y + 10.5}' y2='{y + 10.5}' class=whisk />"
                     f"<line x1='{x(lo):.1f}' x2='{x(lo):.1f}' y1='{y + 6}' y2='{y + 15}' class=whisk />"
                     f"<line x1='{x(hi):.1f}' x2='{x(hi):.1f}' y1='{y + 6}' y2='{y + 15}' class=whisk />")
        s.append(f"<text x='{max(x(v), x(hi) if hi is not None else 0) + 5:.1f}' y='{y + 15}' class=val>{html.escape(note or fmt(v))}</text>")
    return "".join(s) + "</svg>"


def curves(series, ymax=1.0, w=520, h=220, xlabel="CEM iteration", ylabel="success"):
    """series: (label, [y...], css color). Line chart over iterations."""
    l, b, t, r = 44, 30, 10, 12
    n = max(len(v) for _, v, _ in series)
    X = lambda i: l + (w - l - r) * i / max(n - 1, 1)
    Y = lambda v: t + (h - t - b) * (1 - v / ymax)
    s = [f"<svg viewBox='0 0 {w} {h}' class=chart role=img>"]
    for k in range(5):
        v = ymax * k / 4
        s.append(f"<line x1='{l}' x2='{w - r}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' class=grid /><text x='{l - 6}' y='{Y(v) + 4:.1f}' class=ax text-anchor=end>{v:.2f}</text>")
    for i in range(n):
        s.append(f"<text x='{X(i):.1f}' y='{h - 12}' class=ax text-anchor=middle>{i}</text>")
    s.append(f"<text x='{(l + w) / 2}' y='{h - 0}' class=ax text-anchor=middle>{xlabel}</text>")
    for j, (lab, ys, col) in enumerate(series):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(ys))
        s.append(f"<polyline points='{pts}' fill=none style='stroke:{col}' stroke-width=2.2 />")
        s += [f"<circle cx='{X(i):.1f}' cy='{Y(v):.1f}' r=3 style='fill:{col}' />" for i, v in enumerate(ys)]
        s.append(f"<text x='{l + 8}' y='{t + 14 + 16 * j}' class=lab style='fill:{col}'>{html.escape(lab)}</text>")
    return "".join(s) + "</svg>"


def precision_chart(P):
    """Lateral tip error (log scale) per (object, grasp) vs the half clearance of the slot."""
    groups = defaultdict(list)
    for r in P:
        groups[(r["tool"], r["grasp"])].append(r)
    keys = sorted(groups, key=lambda k: np.median([r["lateral_err_mm"] for r in groups[k]]))
    w, h, l, b = 760, 260, 56, 50
    lo_, hi_ = np.log10(0.005), np.log10(10)
    Y = lambda v: 10 + (h - 10 - b) * (1 - (np.log10(max(v, 0.005)) - lo_) / (hi_ - lo_))
    X = lambda i: l + (w - l - 12) * (i + 0.5) / len(keys)
    hc = [r["half_clearance_mm"] for r in P]
    s = [f"<svg viewBox='0 0 {w} {h}' class=chart role=img>",
         f"<rect x='{l}' y='{Y(max(hc)):.1f}' width='{w - l - 12}' height='{Y(min(hc)) - Y(max(hc)):.1f}' class=band />",
         f"<text x='{l + 6}' y='{Y(max(hc)) - 5:.1f}' class=ax>half the slot clearance ({min(hc):.1f}–{max(hc):.1f} mm): the part must land inside this band</text>"]
    for v in (0.01, 0.1, 1, 10):
        s.append(f"<line x1='{l}' x2='{w - 12}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' class=grid /><text x='{l - 6}' y='{Y(v) + 4:.1f}' class=ax text-anchor=end>{v:g} mm</text>")
    for i, k in enumerate(keys):
        col = "var(--bad)" if k[0] == "butter_knife" else "var(--ok)"
        for j, r in enumerate(groups[k]):
            s.append(f"<circle cx='{X(i) + (j - 1.5) * 5:.1f}' cy='{Y(r['lateral_err_mm']):.1f}' r=4 style='fill:{col}' opacity=.85 />")
        lev = np.median([r["tip_lever_mm"] for r in groups[k]])
        s.append(f"<text x='{X(i):.1f}' y='{h - b + 18}' class=ax text-anchor=middle>{OBJ.get(k[0], k[0]).replace('2-euro ', '')}</text>"
                 f"<text x='{X(i):.1f}' y='{h - b + 32}' class=ax text-anchor=middle>{k[1].replace('pencil', 'grasp ')}</text>")
    return "".join(s) + "</svg>"


def _sweep_bars(R, stage, top=12):
    d = defaultdict(lambda: [0, 0])
    for r in R:
        if r.get("cid") != "__screen__" and r["stage"] == stage:
            k = (r["tool"], r["mode"])
            d[k][0] += bool(r["stage_success"])
            d[k][1] += 1
    items = sorted(d.items(), key=lambda kv: (-kv[1][0] / kv[1][1], -kv[1][1]))[:top]
    return hbars([(f"{OBJ.get(t, t)} · {MODE.get(m, m)}", v[0] / v[1], None, None,
                   "var(--ok)" if v[0] / v[1] >= 0.5 else ("var(--c1)" if v[0] else "var(--line2)"), f"{v[0]}/{v[1]}")
                  for (t, m), v in items], unit="")


def clip(copy, path, name, title, ok, meta):
    p = REPO / path
    if not p.exists():
        return ""
    url = copy(p, name)
    return (f"<figure class=clip><video src='{url}' controls muted loop playsinline preload=metadata></video>"
            f"<figcaption><span class='tag {'ok' if ok else 'bad'}'>{'succeeded' if ok else 'failed'}</span><b>{html.escape(title)}</b>"
            f"<br><span class=meta>{html.escape(meta)}</span></figcaption></figure>")


def image(copy, path, name, alt, cap):
    p = REPO / path
    if not p.exists():
        return ""
    return f"<figure class=clip><img src='{copy(p, name)}' alt='{html.escape(alt)}'><figcaption><span class=meta>{html.escape(cap)}</span></figcaption></figure>"


def section(copy) -> str:
    out = []
    tmp = REPO / "results/page_tmp"
    # ------------------------------------------------------------------ ShelfTabletStand
    strip(REPO / "results/smoke/shelf_s0.mp4", tmp / "shelf_strip.png", lo=0.08, hi=0.95)
    shelf_rows = _jsonl("results/bench_v2/shelf_tablet/rows.jsonl")
    scr = [r for r in shelf_rows if r.get("cid") == "__screen__"]
    st2 = [(r["seed"], r["screen"]["feasible"], r["screen"]["n"]) for r in scr if r["stage"] == 2]
    aff = hbars([("stage 2 before stage 1 (seed 0)", 0, None, None, "var(--bad)", "0 / 792 feasible")]
                + [(f"stage 2 after stage 1, seed {s}", f / n, None, None, "var(--ok)", f"{f} / {n} feasible") for s, f, n in st2[:6]],
                xmax=0.2, fmt=lambda v: f"{v * 100:.0f}%")
    shelf_tab = ""
    ex = [r for r in shelf_rows if r.get("cid") != "__screen__"]
    if ex:
        by_mu = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for r in ex:
            if r["stage"] == 1:
                g = "grippy object (μ ≥ 1)" if r["tool"] in ("silicone_spatula", "eraser") else "steel/plastic/wood (μ 0.5)"
                by_mu[r["params"]["mu_floor"]][g][0] += bool(r["stage_success"])
                by_mu[r["params"]["mu_floor"]][g][1] += 1
        items = []
        for mu in sorted(by_mu):
            for g, v in sorted(by_mu[mu].items()):
                items.append((f"shelf {mu:.2f} · {g}", v[0] / v[1], None, None, "var(--c1)" if "grippy" in g else "var(--c2)", f"{v[0]}/{v[1]}"))
        refs = _jsonl("results/bench_v2/shelf_tablet/refs.jsonl")
        n_seed = len({r["seed"] for r in scr if r["stage"] == 1})
        shelf_tab = (f"<h4>Sweep: {n_seed} scenes, every screened-in option executed once (single shot)</h4>"
                     f"<div class=grid2><div><p class=note>Stage 1 single-shot drags reaching the overhang, by shelf friction and object material</p>{hbars(items, lw=250)}</div>"
                     f"<div><p class=note>Stage 2 (lift and stand) from the start state left by a successful stage 1</p>{_sweep_bars(ex, 2, 8)}</div></div>"
                     + (f"<p class=note>{sum(r['success'] for r in refs)}/{len(refs)} closed-loop stage-1 references (used where no single drag reached the overhang) succeeded within 4 drags.</p>" if refs else ""))
    out.append(f"""<h3>ShelfTabletStand: the second stage's contact does not exist until the first stage makes it</h3>
<div class=scene>{image(copy, 'results/page_tmp/shelf_strip.png', 'shelf_strip.png', 'Spatula drags the tablet out by friction, knife lifts it onto the support',
                        'seed 0: press-and-drag (top), the overhang appears, the knife gets under it, the tablet leans on the support (bottom right)')}
<div class=stages>
<div class=stg><b>Scene</b>A tablet lies flat and snug in a shelf bay: side rails level with its top, its far edge against the back support. No edge can be pushed, pinched or hooked.</div>
<div class=stg><b>Stage 1 · drag it out by friction</b>Press a grippy object on its top and pull: it only moves if μ(object, tablet) &gt; μ(tablet, shelf). Shelf surface varies: slick 0.2, wood 0.35, rubber liner 0.6.</div>
<div class=stg><b>Stage 2 · lift and stand</b>Only now is there an overhang to get under; a thin stiff object lifts the near edge and turns the tablet through vertical onto the support.</div>
</div></div>
<div class=grid2>{clip(copy, 'results/smoke/shelf_s0.mp4', 'shelf_s0.mp4', 'ShelfTabletStand, seed 0, closed loop', True,
                        'silicone spatula: 3 friction drags → 2.5 cm overhang; butter knife under the overhang → 123°, leaning')}
<div><p class=note>Feasible stage-2 contacts found by the planner (share of all screened tool × face × grasp candidates)</p>{aff}</div></div>
{shelf_tab}""")
    # ------------------------------------------------------------------ CoinTwistLock
    coin = _jsonl("results/bench_v2/coin_lock/rows.jsonl")
    nseed = len({r["seed"] for r in coin})
    v = REPO / "results/bench_v2/coin_lock/videos"
    clips = "".join([
        clip(copy, "results/smoke/coin_s1b.mp4", "coin_demo.mp4", "Coin as a screwdriver, then a silicone spatula drags the lid out", True,
             "closed loop, seed 1: lid 70° → 1.6°; press-and-drag 9.5 cm to the end (3 mm)"),
        clip(copy, "results/bench_v2/coin_lock/videos/s1_st2_bare_gripper_bare_press.mp4", "coin_bare_press.mp4",
             "Stage 2 with no object at all: the gripper's own pads press and drag", True, "seed 1 · finger pads μ 2.0 · 22/22 in the sweep"),
        clip(copy, "results/bench_v2/coin_lock/videos/s0_st1_butter_knife_pencil+0mm_slot.mp4", "coin_knife.mp4",
             "The butter knife never enters the 3 mm slot", False, "seed 0 · tip lands on the lid, 85–99 N, the lid does not turn"),
    ])
    out.append(f"""<h3>CoinTwistLock: a coin is the screwdriver, friction is the handle</h3>
<div class=stages style="grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));display:grid">
<div class=stg><b>Scene</b>A small lid (6 × 4.5 cm) sits flush in a round recess (battery cover / cabinet twist lock), turned 40–80° off its exit channel. Its edges cannot be pushed or pinched; on top there is a 2.8–3.4 mm slot.</div>
<div class=stg><b>Stage 1 · turn it through the slot</b>Only thin objects fit: coin, key, butter knife. Pencils, chopsticks and spatulas pushing the recessed edge do nothing.</div>
<div class=stg><b>Stage 2 · slide it out along the flush channel</b>Push the slot's end with a thin object, or press something grippy on the lid and drag.</div></div>
<div class=grid2>{clips}</div>
<h4>Sweep: {nseed} scenes, every screened-in option executed once from the same start</h4>
<div class=grid2><div><p class=note>Stage 1 · turn (single shot, analytical turn parameters)</p>{_sweep_bars(coin, 1)}</div>
<div><p class=note>Stage 2 · slide out</p>{_sweep_bars(coin, 2)}</div></div>
<p class=note>Pushing the slot end works whenever the object reaches it (key 66/66, coin 8/8); friction drags work with the robot's own rubber pads (22/22) and only sometimes with the silicone spatula (11/66): μ(object, lid) must exceed μ(lid, channel) and the pressed area must stay on the 6 cm lid. The coin turns the lid in single shots only after RL (below).</p>""")
    # ------------------------------------------------------------------ insertion precision
    P = _jsonl("results/precision/coin_lock.jsonl")
    ab = _load("results/bench_v2/physics_ablation.json")
    abl = ""
    if ab and "coin_lock" in ab.get("selection", {}):
        S = ab["selection"]["coin_lock"]
        labs = [("physics", "physics ranking with insertion margin (D-23)"), ("physics_noins", "physics ranking before D-23"),
                ("geometry", "geometry only"), ("rule", "hand-written rule"), ("random", "random option"), ("oracle", "oracle")]
        abl = ("<p class=note>CoinTwistLock, one try per (scene, stage), 95% bootstrap CI over the executed sweep</p>"
               + hbars([(lab, S[k][0], S[k][1], S[k][2], "var(--accent)" if k == "physics" else "var(--c1)", None) for k, lab in labs if k in S]))
    out.append(f"""<h3>Why the "obvious" tool fails: insertion precision grows with the lever from the grasp</h3>
<p>In the sweep the planner's first choice was often the butter knife — thin enough, long reach, strong grasp — and it never turned the lid. Measured in free space (no contact with the lid, so independent of task outcomes), the knife's blade tip sits 0.5–5.6 mm from where the planner put it: its tip is 10–17 cm from the fingers and the handle also slips in the jaws. The coin and the key, held a centimetre or two from their working edge, are within 0.01–0.09 mm. The slot leaves 0.4–0.7 mm on each side.</p>
<div class=grid2><div>{precision_chart(P) if P else ''}</div><div>{abl}</div></div>
<p class=note>Added to the physics model: insertion margin = half clearance / (σθ · lever + 0.05 mm), σθ = 0.005 rad (75th percentile of the measured error / lever); options with margin &lt; 1 are ranked down like the other two margins. Wide grooves (RecessedDial, 2.8–6 mm clearance) are barely affected.</p>""")
    # ------------------------------------------------------------------ RL
    rl = []
    series = []
    for task, col in (("coin_lock", "var(--c2)"), ("recessed_dial_slide", "var(--c1)")):
        C = _jsonl(f"results/rl/{task}/cem.jsonl")
        if C:
            series.append((f"{TT[task]} (training scenes)", [c["success"] for c in C], col))
    for task in ("coin_lock", "recessed_dial_slide"):
        A = _load(f"results/rl/{task}/ablation.json")
        if not A:
            continue
        lab = {"default": "analytical parameters", "learned": "CEM-learned parameters"}
        items = []
        for arm, v in A["arms"].items():
            name = lab.get(arm, "learned, but " + arm.replace("learned_but_", "").replace("_default", "") + " reset")
            d = v["vs_default"]
            col = "var(--accent)" if arm == "learned" else ("var(--muted)" if arm == "default" else "var(--c1)")
            items.append((name, v["success"], None, None, col, f"{v['success']:.2f}  Δ {d[0]:+.2f} [{d[1]:+.2f}, {d[2]:+.2f}]"))
        rl.append(f"<div><p class=note>{TT[task]} · {A['n']} held-out scenes, one execution each</p>{hbars(items, w=700, lw=200, pad=190)}</div>")
    vids = ""
    for task, seed in (("coin_lock", 201), ("recessed_dial_slide", 206)):
        for arm in ("default", "learned"):
            meta = _load(f"results/rl/{task}/video_s{seed}_{arm}.json")
            if meta:
                vids += clip(copy, f"results/rl/{task}/video_s{seed}_{arm}.mp4", f"rl_{task}_{arm}.mp4",
                             f"{TT[task]} seed {seed}: {arm} turn parameters", meta["success"],
                             f"{OBJ.get(meta['tool'], meta['tool'])} · final yaw error {meta['yaw_err_deg']:.1f}°")
    ls = {t: _load(f"results/rl/{t}/summary.json") for t in ("coin_lock", "recessed_dial_slide")}
    sk = lambda t: ", ".join(f"{k} {v:.2f}" for k, v in ls[t]["learned_skill"].items()) if ls[t] else ""
    out.append(f"""<h3>RL on the bottleneck: how to turn, not what to turn with</h3>
<p>Groove turning is the weakest stage of both slotted tasks. Cross-entropy policy search tunes five execution parameters of the turn (over-rotation, engagement depth, engagement point along the groove, how much the tool's orientation follows the object, speed); the object and grasp stay the physics-ranked choice; the reward is read only from the object's measured yaw. 320 training episodes per task on 12 scenes; tested on new scenes.</p>
<div class=grid2><div><p class=note>Single-shot success during training</p>{curves(series) if series else ''}</div>
<div class=stages><div class=stg><b>What it learned · CoinTwistLock</b>Let the coin turn 8 % <i>less</i> than the lid (follow 0.92). Over a 60° turn the coin ends up cocked ≈ 5° in the slot; a 2.2 mm coin in a 3 mm slot wedges at ≈ 2°, so it bites both walls instead of rattling through its play. Resetting only this parameter drops success from 0.50 to 0.12. The key prefers the rigid twist (4/5 vs 1/5): the right execution depends on the object.</div>
<div class=stg><b>What it learned · RecessedDial</b>Turn slower (1.8 vs 3 cm/s) and over-rotate 10° to take up the groove play; over-rotation is the parameter that matters.</div></div></div>
<div class=grid2>{''.join(rl)}</div>
<div class=grid2>{vids}</div>
<p class=note>Learned parameters — CoinTwistLock: {sk('coin_lock')}; RecessedDial: {sk('recessed_dial_slide')}. Δ: paired difference to the analytical parameters on the same scenes and options, 95% bootstrap CI.</p>""")
    # ------------------------------------------------------------------ local LLM
    cmp_ = _load("results/agent/compare_Qwen2.5-7B-Instruct.json")
    plan = _load("results/agent/plan_Qwen2.5-7B-Instruct.json")
    if cmp_:
        S = cmp_["summary"]
        rows = "".join(f"<tr><td>{TT.get(t, t)}</td><td>{v['n']}</td><td>{v['parsed']:.0%}</td><td>{v['valid']:.0%}</td><td>{v['same_count']:.0%}</td>"
                       f"<td>{v['goal_type_match']:.0%}</td><td>{v['engagement_match']:.0%}</td><td>{v['normal_err']:.0f}°</td></tr>" for t, v in S.items())
        ptab = ""
        if plan:
            pr = "".join(f"<tr><td>{TT.get(t, t)}</td><td>{v['mappable']:.0%}</td><td>{v['same_option']:.0%}</td><td>{v['oracle_success']:.0%}</td><td>{v['agent_success']:.0%}</td></tr>"
                         for t, v in plan["summary"].items())
            ptab = (f"<h4>What the language model's stage 1 costs downstream (planner + physics ranking + executed sweep outcome)</h4>"
                    f"<div class=tablebox><table><thead><tr><th>Task</th><th>Spec turns into a plannable motion</th><th>Planner picks the oracle's option</th>"
                    f"<th>Stage-1 success, oracle spec</th><th>Stage-1 success, LLM spec</th></tr></thead><tbody>{pr}</tbody></table></div>")
        ex_ = _jsonl("results/agent/local_Qwen2.5-7B-Instruct.jsonl")
        sample = next((r for r in ex_ if r["task"] == "slot_extract_align"), None)
        smp = ""
        if sample and sample["output"]:
            s0 = sample["output"]["stages"][0]
            smp = (f"<p class=note>Example (SlotExtract, seed {sample['seed']}, stage 1): “{html.escape(s0['text'])}” — goal {s0['goal_type']} along "
                   f"{s0['axis']} ({s0['frame']}), engagement {s0['engagement']}. The block sits under a roof; the oracle pulls it out toward the robot through a capture behind its back face.</p>")
        out.append(f"""<h3>A free local language model writes the StageSpecs</h3>
<p>Qwen2.5-7B-Instruct (open weights, 4-bit on the laptop GPU, ≈ 10–45 s per scene, no API key) receives the same name-free scene description and JSON schema as the planned Claude agent and returns stages; outputs are validated, never repaired, and compared with the oracle specs computed from scene geometry.</p>
<div class=tablebox><table><thead><tr><th>Task</th><th>Scenes</th><th>JSON parsed</th><th>Valid StageSpecs</th><th>Same number of stages</th><th>Goal type matches</th><th>Engagement matches</th><th>Contact-normal error (mean)</th></tr></thead><tbody>{rows}</tbody></table></div>
{smp}{ptab}""")
    return "\n".join(out)


CSS = """
svg.chart { width:100%; height:auto; display:block; background:var(--surface); border:1px solid var(--line); border-radius:8px; }
svg.chart .grid { stroke:var(--line); stroke-width:1; }
svg.chart .ax { fill:var(--muted); font:11px var(--f-mono); }
svg.chart .lab { fill:var(--fg); font:12px var(--f-body); }
svg.chart .val { fill:var(--muted); font:11.5px var(--f-mono); }
svg.chart .whisk { stroke:var(--fg); stroke-width:1.3; }
svg.chart .band { fill:var(--ok); opacity:.13; }
:root { --line2:#c9c5ba; } @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --line2:#43474d; } } :root[data-theme="dark"] { --line2:#43474d; }
"""
