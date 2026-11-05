"""Phase 2.12 page and Markdown report (H1 failure diagnosis), both from the same blocks so they cannot disagree.
Numbers only from results/phase_2_12/{e1_summary,e2_summary,verdict}.json and the video selection files; videos only if their files exist in the
artifact's assets/; pending parts are labelled pending.
  python scripts/v212/page212.py "<status>"   -> artifacts/phase-2-12-h1-diagnosis/index.html + docs/cross_effector_wm_2_12/RESULTS_212.md"""
import html, json, os, re, sys, time
from pathlib import Path

OUT = Path("artifacts/phase-2-12-h1-diagnosis"); R = Path("results/phase_2_12"); MD = Path("docs/cross_effector_wm_2_12/RESULTS_212.md"); esc = html.escape
J = lambda p: json.loads(Path(p).read_text()) if Path(p).exists() else None
D = json.load(open(R / "DESIGN_212.json"))
ARM = {"A": "A — uniform feasible contacts", "D": "D — Phase 2.10 cross-tool library", "E": "E — geometry-aware contact atlas (H1)", "F": "F — atlas with shuffled labels (control)", "Ez": "E, atlas frozen (no online update; diagnostic)", "Fz": "F, atlas frozen (no online update; diagnostic)"}
ACOL = {"A": "#1f5fa8", "D": "#b35a12", "E": "#2f7d4f", "F": "#8a6db1", "Ez": "#7fbf95", "Fz": "#c3b3dc"}
CSS = """:root{--ink:#1d2329;--mut:#5b6670;--line:#dde2e6;--bg:#fbfbfa}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1180px;margin:0 auto;padding:26px 22px 80px}h1{font-size:28px;line-height:1.2;margin:8px 0 6px}h2{font-size:22px;margin:44px 0 10px;padding-top:8px;border-top:1px solid var(--line)}h3{font-size:17px;margin:24px 0 6px}
.sub{color:var(--mut)}.status{display:inline-block;padding:3px 10px;border-radius:12px;background:#fff3d6;color:#6b4b00;font-size:13px;font-weight:600}.box{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0}
table{border-collapse:collapse;width:100%;font-size:14px;background:#fff}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th{background:#f3f5f6}.tw{overflow-x:auto;margin:10px 0}
.cap{color:var(--mut);font-size:14px;margin:4px 0 22px}.pend{color:#9a6a00;font-weight:600}video{width:100%;border-radius:8px;background:#000}code{font-size:13px;background:#f1f3f4;padding:1px 4px;border-radius:4px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:800px){.grid2{grid-template-columns:1fr}}details{margin:8px 0}summary{cursor:pointer;color:#1f5fa8}li{margin:4px 0}"""


def inl(s):
    s = esc(s); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); s = re.sub(r"`(.+?)`", r"<code>\1</code>", s); return re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)


class Doc:
    def __init__(self):
        self.h, self.m = [], []

    def h2(self, t, anchor=""):
        self.h.append(f"<h2 id='{anchor}'>{esc(t)}</h2>"); self.m.append(f"\n## {t}\n")

    def h3(self, t):
        self.h.append(f"<h3>{esc(t)}</h3>"); self.m.append(f"\n### {t}\n")

    def p(self, t, cls=""):
        self.h.append(f"<p class='{cls}'>{inl(t)}</p>"); self.m.append(t + "\n\n")

    def ul(self, items):
        self.h.append("<ul>" + "".join(f"<li>{inl(x)}</li>" for x in items) + "</ul>"); self.m.append("".join(f"- {x}\n" for x in items))

    def box(self, items):
        self.h.append("<div class='box'>" + "".join(f"<p>{inl(x)}</p>" for x in items) + "</div>"); self.m.append("".join(f"> {x}\n>\n" for x in items))

    def table(self, head, rows, cap=""):
        self.h.append("<div class='tw'><table><tr>" + "".join(f"<th>{inl(str(x))}</th>" for x in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{inl(str(c))}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>")
        self.m.append("\n| " + " | ".join(str(x) for x in head) + " |\n|" + "---|" * len(head) + "\n" + "".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |\n" for r in rows))
        if cap:
            self.h.append(f"<p class='cap'>{inl(cap)}</p>"); self.m.append(f"\n*{cap}*\n")

    def video(self, name, cap):
        self.h.append(f"<figure style='margin:0'><video controls preload='none' poster='assets/{name}.jpg' src='assets/{name}.mp4'></video><figcaption class='cap'>{inl(cap)}</figcaption></figure>"); self.m.append(f"- video `assets/{name}.mp4` (copy in `interesting_results/212/`): {cap}\n")

    def raw(self, h, md=""):
        self.h.append(h); self.m.append(md)


def ci(x, pct=True):
    if not x:
        return "–"
    f = (lambda v: f"{100 * v:.0f} %") if pct else (lambda v: f"{v:.2f}"); return f"{f(x[0])} [{f(x[1])}, {f(x[2])}] (n={x[3]})"


def dci(x):
    return "–" if not x else f"{x[0]:+.2f} [{x[1]:+.2f}, {x[2]:+.2f}] (n={x[3]})"


def pc(k, n):
    return f"{k}/{n} ({100 * k / n:.0f} %)" if n else f"{k}/0"


def curves_svg(E2):
    """Unique (mode x contact face x approach) bins against charged ticks, one line per session, colour = arm."""
    W, H, l, b, t, r = 700, 280, 46, 36, 12, 150; ymax = max([max([y for _, y in v["curve"]] or [1]) for v in E2["sessions"].values()] + [1]) + 2
    X = lambda x: l + (W - l - r) * x / 4000; Y = lambda y: H - b - (H - b - t) * y / ymax
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Discovery curves">']
    for yv in range(0, int(ymax) + 1, 5):
        s.append(f'<line x1="{l}" x2="{W - r}" y1="{Y(yv)}" y2="{Y(yv)}" stroke="#e7eaec"/><text x="{l - 8}" y="{Y(yv) + 4}" font-size="11" text-anchor="end" fill="#5b6670">{yv}</text>')
    for xv in (0, 1000, 2000, 3000, 4000):
        s.append(f'<text x="{X(xv)}" y="{H - b + 16}" font-size="11" text-anchor="middle" fill="#5b6670">{xv}</text>')
    s.append(f'<text x="{(W - r + l) / 2}" y="{H - 4}" font-size="12" text-anchor="middle" fill="#5b6670">charged simulator ticks (10 per simulated second)</text>')
    for k, v in E2["sessions"].items():
        a = k.split("|")[0]
        if a not in "ADEF":
            continue
        pts = " ".join(f"{X(x)},{Y(y)}" for x, y in [(0, 0)] + [tuple(c) for c in v["curve"]]); s.append(f'<polyline points="{pts}" fill="none" stroke="{ACOL[a]}" stroke-width="1.6" opacity="0.75"><title>{esc(k)}</title></polyline>')
    for i, a in enumerate("ADEF"):
        s.append(f'<line x1="{W - r + 12}" x2="{W - r + 32}" y1="{t + 14 + 22 * i}" y2="{t + 14 + 22 * i}" stroke="{ACOL[a]}" stroke-width="3"/><text x="{W - r + 38}" y="{t + 18 + 22 * i}" font-size="12" fill="#1d2329">{esc(ARM[a].split(" — ")[0] + " " + ARM[a].split(" — ")[1][:16])}</text>')
    s.append("</svg>"); return "".join(s)


def main():
    status = sys.argv[1] if len(sys.argv) > 1 else "Running"; E1 = J(R / "e1_summary.json"); E2 = J(R / "e2_summary.json"); V = J(R / "verdict.json") or {}; A = OUT / "assets"; now = time.strftime("%Y-%m-%d %H:%M")
    d = Doc()
    d.raw(f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Why did transfer-guided play not beat uniform play? (Phase 2.12)</title><style>{CSS}</style></head><body><main>"
          f"<span class='status'>{esc(status)}</span><h1>Why did transfer-guided play not beat uniform play for a new held tool?</h1>",
          f"# Phase 2.12 results: why transfer-guided play did not beat uniform play\n\nUpdated {now} CET. Status: {status}. Page: https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (built by `python scripts/v212/page212.py`; this file is written by the same script).\n")
    d.p(f"A diagnostic study in simulation (ManiSkill 3, xArm7 holding an everyday object as a tool, pushing a box or block on a table, sometimes next to a wall). In Phase 2.10b, play guided by a geometry-aware contact atlas built from other tools (arm E) did not give a better world model or planner for a new tool than uniform play (arm A). Here we follow each candidate contact from what the atlas proposes, through what the new tool can execute, to what physically happens, and we compare the four play strategies on identical scenes. We are not trying to make H1 look better. Page built {now} CET from result files.", "sub")

    d.h2("Answer so far", "verdict")
    if V.get("statements"):
        d.box(V["statements"]); d.p(V.get("confidence", "")); d.p(V.get("unknown", ""))
    else:
        d.box(["**Pending.** Statements appear here only with their evidence."])

    d.h2("Videos", "videos")
    d.p("Every video is an exact replay of logged simulator states (joint positions and object pose set tick by tick and rendered; nothing re-simulated). Clips were chosen by rules frozen before any outcome (`DESIGN_212.json`, video_rules). Orange arrow: simulated force of the held tool on the object; green: of the wall on the object, in newtons. The right sidebar gives tool, object, fixture, record id, seed, original tick, the candidate contact, the atlas's most likely mode and its tip probability, and the realised mode (NO CONTACT is stated): in the E1 clips it appears when the branch ends, in the accelerated E2 clips it is named from the start of each branch. Every panel's last frame is held for 1.5 s. Play has no goal, so no goal marker is drawn.")
    vids2 = [(f"e2_{t.split('_')[1]}_{sc}_s1", t, sc) for t in ("ycb:011_banana", "ycb:026_sponge") for sc in ("flat_nofix", "pivot_wall")]
    have2 = [(n, t, sc) for n, t, sc in vids2 if (A / f"{n}.mp4").exists()]
    d.h3("Full play: the four strategies on identical scenes (E2)")
    if have2:
        for n, t, sc in have2:
            ss = {a: (E2 or {}).get("sessions", {}).get(f"{a}|{t}|{sc}|1") for a in "ADEF"}
            cnt = "; ".join(f"{a}: {x['modes'].get('tip', 0)} tips, {x['modes'].get('fixture', 0)} fixture contacts, {x['n']} branches" for a, x in ss.items() if x)
            d.video(n, f"New tool {t.split('_')[1]}, {'flat wide box (Wrigley), no fixture' if sc == 'flat_nofix' else 'wood block next to one wall'}, seed 1. 2 × 2: A uniform (top left), D old library, E atlas (H1), F shuffled atlas. Each panel replays every labelled branch in the order it was charged, counterfactual branches included, so all four use the same 4,000 simulator ticks; uncut, 4× real time, original tick shown. The bar under each panel is the realised mode of every branch (red tip, green fixture, purple pivot, blue slide, grey none, white no contact). Counted in this session: {cnt}.")
    else:
        d.p("Rendering.", "pend")
    d.h3("Same state, same candidate contact, two tools (E1)")
    sel = {s["sid"]: J(R / "videos" / f"e1_{s['sid']}.mp4.json") for s in D["states"]}; have1 = [s for s in D["states"] if (A / f"e1_{s['sid']}.mp4").exists() and sel.get(s["sid"])]
    if have1:
        d.p(f"{len(have1)} of 24 frozen states rendered. Each is a 2 × 3 at 0.6× real time: a card with the state and its whole pool's outcomes; the source tool's branch with the highest settled tilt; the **same candidate executed with the new tool**; the new tool's atlas top-1 for tip among executed candidates (slide where the atlas gives tip no mass); a seeded random executed candidate; and the new tool's best outcome in the pool (privileged oracle). Shorter panels hold their last frame.")
        grp = None
        for s in have1:
            g = (s["asset"], s["tool_b"])
            if g != grp:
                if grp is not None:
                    d.raw("</details>", "")
                n_g = sum(1 for z in have1 if (z["asset"], z["tool_b"]) == g); lab = f"{'Flat box (Wrigley)' if s['asset'].startswith('Wrigley') else 'Wood block (036)'}, {s['tool_b'].split('_')[1]} as the new tool: {n_g} states"
                d.raw(f"<details{' open' if grp is None else ''}><summary>{esc(lab)}</summary>", f"\n**{lab}**\n\n"); grp = g
            x = sel[s["sid"]]; m = x.get("modes", {}); tag = lambda k: m.get(k, "not executable")
            d.video(f"e1_{s['sid']}", f"{s['sid']}: {s['asset'].split('_')[0]}, pose {s['pose']}, {'one wall' if s['boxes'] else 'no fixture'}, new tool {s['tool_b'].split('_')[1]} vs source {s['tool_s'].split('_', 1)[1]}. Realised: source best {tag('source')}; same candidate with the new tool {tag('mapped') if x.get('mapped') is not None else 'not executable by the new tool'}; atlas top {x.get('target')} pick {tag('atlas_top')}; random {tag('random')}; oracle {tag('oracle')}.")
        d.raw("</details>", "")
    else:
        d.p("Rendering starts when both tools' branches of a state are complete.", "pend")

    d.h2("Starting point: the Phase 2.10b H1 result", "prior")
    d.table(["arm (new tools banana + sponge, 40k play ticks)", "world-model error at 30 ticks (lower is better)", "downstream MPC success"],
            [[ARM["A"], "**1.238**", "60/96 (62.5 %)"], [ARM["D"], "1.293", "**62/96 (64.6 %)**"], [ARM["E"], "1.299", "60/96 (62.5 %)"], [ARM["F"], "1.327", "41/69 (59.4 %, incomplete panel)"]],
            "Uniform play had the lowest world-model error, the old library the highest complete-panel success, and the shuffled control is on an incomplete panel, so no arm wins every metric. The 2.10b validation set contained no tipped rollout at 30 ticks, so rare tipping was never measured.")

    d.h2("How the diagnosis works", "method")
    d.ul(["**E1, paired contact transfer.** 24 frozen states: the flat wide box (Wrigley) and the edge-pivot wood block (036); banana and sponge as the new tool B; no fixture or one wall; the 3 most probable resting poses. Per state, one pool of 150 candidate contacts (object-frame contact point, approach, push; the same sampler arm E uses) is scored before anything runs by the atlas (E), the shuffled atlas (F), the Phase 2.10 library (D) and a seeded random order. Every candidate is then run from the identical saved state with B and, separately, with a source training tool of similar shape S (large marker for banana, sugar box for sponge), under the unchanged Phase 2.10b play rules.",
          "Each candidate is followed through **proposed → instantiated (tool-specific waypoints exist) → IK-feasible = executed → contacted → realised mode → settled effect**. Modes (Phase 2.10b `mode_of`, first match wins): **tip** (the object's support face changed: settled tilt ≥ 25°), **fixture** (object touched the wall), **pivot**, **slide**, **none** (touched, barely moved), **no contact**. The best executed outcome in a pool is the **simulator oracle**: privileged, diagnostic only.",
          "**E2, full play.** The four strategies on identical scenes (scene seeds independent of the arm), 2 tools × 2 scenes × seeds 1–2 (extended to 1–6), 4,000 charged simulator ticks each, with every proposal, IK check, selection and executed branch logged.",
          "**E3, flipping.** Tip onset (peak tilt ≥ 25°) against settled support-face change, and whether any candidate in the pools achieves it at all (oracle support).",
          "**E4** (small world-model fine-tune) was to run only if E2 showed a difference in rare-event coverage that a model could learn from; see the decision section."])

    if E1 and E1.get("n_states_B"):
        F = E1["funnel"]; fr = lambda r, k: F.get(r, {}).get(k, 0)
        d.h2("E1: does source knowledge rank contacts that work for the new tool?", "e1")
        d.p(f"{E1['n_states_B']} of 24 states complete for the new tool B, {E1['n_states_pair']} with the source tool S too.")
        d.table(["tool", "proposed", "instantiated", "IK-feasible = executed", "contacted", "tip", "fixture", "pivot", "slide", "none", "no contact"],
                [[f"{'B (new tool)' if r == 'B' else 'S (source tool)'}", fr(r, "proposed"), pc(fr(r, "instantiated"), fr(r, "proposed")), pc(fr(r, "feasible"), fr(r, "proposed")), fr(r, "contacted"), fr(r, "mode_tip"), fr(r, "mode_fixture"), fr(r, "mode_pivot"), fr(r, "mode_slide"), fr(r, "mode_none"), fr(r, "mode_no contact")] for r in ("B", "S") if F.get(r)],
                "The funnel over all states. Mode columns count executed candidates. S rows cover only the states where S is complete.")
        rk = E1["ranking"]; rows = []
        for m in ("tip", "fixture", "pivot", "slide"):
            for r in ("atlas", "shuffled", "library", "random"):
                x = rk[m][r]; rows.append([m, {"atlas": "atlas (E)", "shuffled": "shuffled atlas (F)", "library": "library (D)", "random": "random"}[r], ci(x["p1"]), ci(x["p2"]), ci(x["e2e2"]), ci(x["auc"], False)])
        d.h3("Ranking the new tool's executed candidates")
        d.table(["target mode", "ranker", "top-1 realises the mode", "top-2 precision", "top-2 of all 150 proposals, end to end", "AUC (states with both outcomes)"], rows,
                f"Mean over states, cluster-bootstrap 95 % interval, n = states where defined. The first three columns are among the B candidates that executed (same feasible set for every ranker); the end-to-end column applies each ranker to all 150 proposals, and a pick the new tool cannot instantiate or reach counts as a miss. Base rates among executed candidates: tip {ci(E1['base_rate'].get('tip'))}, fixture {ci(E1['base_rate'].get('fixture'))}.")
        rs = E1.get("ranking_supported")
        if rs:
            d.table(["target mode", "ranker", "top-1 realises the mode", "top-2 precision", "top-2 of all 150, end to end"], [[m, r, ci(rs[m][r]["p1"]), ci(rs[m][r]["p2"]), ci(rs[m][r]["e2e2"])] for m in ("tip", "fixture") for r in ("atlas", "shuffled", "library", "random")],
                    "The same ranking restricted to states whose pool contains at least one executed new-tool candidate realising the mode (the simulator oracle says the mode is possible there).")
        ee = E1.get("tip_top2_end_to_end", {}); ft = E1.get("tip_top2_realised", {})
        d.h3("Where the top tip picks are lost")
        keys = ["instantiate", "ik", "tip", "fixture", "pivot", "slide", "none", "no contact"]
        d.table(["ranker", "top-2 tip picks of all 150 proposals (2 per state)"] + ["no waypoints for B" if k == "instantiate" else ("IK infeasible" if k == "ik" else f"executed: {k}") for k in keys],
                [[r, sum(ee.get(r, {}).values())] + [ee.get(r, {}).get(k, 0) for k in keys] for r in ("atlas", "shuffled", "library", "random")],
                "Instantiation fails when the held tool's geometry admits no collision-free approach and push for that object-frame contact (tool-specific waypoints). Among executed candidates only, the atlas top-2 tip picks realised: " + ", ".join(f"{k} {v}" for k, v in sorted(ft.get("atlas", {}).items(), key=lambda z: -z[1])) + " (random top-2: " + ", ".join(f"{k} {v}" for k, v in sorted(ft.get("random", {}).items(), key=lambda z: -z[1])) + ").")
        cal = E1.get("tip_calibration", {}).get("atlas")
        if cal:
            d.h3("Is the atlas's tip probability calibrated across states?")
            d.table(["atlas p(tip) range (quintile of executed B candidates)", "executed", "realised tip"], [[f"{c['p_lo']:.3f}–{c['p_hi']:.3f}", c["n"], pc(c["tip"], c["n"])] for c in cal],
                    "Pooled over states, so most of this separation is between states (which poses can tip at all), not between contacts within a state; the per-state ranking table above is the within-state test.")
        if E1.get("faces"):
            d.h3("Where on the object the contact was aimed")
            d.table(["object face of the intended contact (body frame)", "executed", "mean atlas p(tip)", "tip", "fixture", "slide", "none", "no contact"], [[f, c["n"], f"{c['p_tip']:.3f}", c["tip"], c["fixture"], c["slide"], c["none"], c["no_contact"]] for f, c in E1["faces"].items()],
                    "Contact-location table for the new tool's executed candidates, all states pooled: the atlas's predicted tip score and the true outcomes by face.")
        co = E1.get("contact_offset_m") or {}
        if co.get("B"):
            d.p(f"**Intended versus realised contact.** The atlas scores the sampled contact point, but the tool first touches the object elsewhere: median distance from the sampled point to the first tool–object contact (force > 0.5 N), in the object frame, {100 * co['B']['median']:.1f} cm for B (n={co['B']['n']}) and {100 * co['S']['median']:.1f} cm for S (n={co['S']['n']})" + (f"; between S's and B's first contact for the same candidate {100 * co['SB']['median']:.1f} cm (n={co['SB']['n']})" if co.get("SB") else "") + ". Objects are 5–23 cm across.")
        if E1.get("agreement", {}).get("n"):
            d.h3("Does the same contact do the same thing with the other tool?")
            ms = ["tip", "fixture", "pivot", "slide", "none", "no contact"]; C = E1["confusion_S_by_B"]
            d.table(["source tool S realised ↓ / new tool B realised →"] + ms, [[a] + [C.get(f"{a}|{b}", 0) for b in ms] for a in ms],
                    f"Candidates executed with both tools. Same mode: {pc(E1['agreement']['k'], E1['agreement']['n'])}. Given S tipped, B tipped {pc(E1['transfer_given_S']['tip']['k'], E1['transfer_given_S']['tip']['n'])}; given S used the wall, B did {pc(E1['transfer_given_S']['fixture']['k'], E1['transfer_given_S']['fixture']['n'])}.")
        d.h3("Per state: what the whole pool can do (oracle support)")
        d.table(["state", "B executed", "B modes", "S executed", "S modes"], [[s["sid"], s.get("B_executed", "–"), ", ".join(f"{k} {v}" for k, v in sorted(s.get("B_modes", {}).items(), key=lambda z: -z[1])), s.get("S_executed", "pending"), ", ".join(f"{k} {v}" for k, v in sorted(s.get("S_modes", {}).items(), key=lambda z: -z[1])) or "–"] for s in E1["states"]],
                f"States with at least one executed B candidate realising the mode (oracle coverage over the 150-candidate pool): tip {ci(E1['oracle_coverage'].get('tip'))}, fixture {ci(E1['oracle_coverage'].get('fixture'))}, pivot {ci(E1['oracle_coverage'].get('pivot'))}.")
    else:
        d.h2("E1: does source knowledge rank contacts that work for the new tool?", "e1"); d.p("Running.", "pend")

    if E2 and E2.get("n_sessions"):
        d.h2("E2: what each play strategy actually does", "e2")
        ext = J(R / "DESIGN_212_ext1.json"); ntot = len(D["sessions"]) + (len(ext["sessions"]) if ext else 0)
        d.p(f"{E2['n_sessions']} of {ntot} sessions complete (seeds 1–2 as designed, seeds 3–6 added at 16:25 before any of their outcomes; 4,000 charged ticks each; every labelled branch counts, counterfactual branches included).")
        d.table(["arm", "sessions", "branches", "unique (mode × contact face × approach) per 1k ticks", "no contact", "same bin as previous branch", "ticks above 45 N per 1k", "tip onsets", "settled face changes", "realised modes"],
                [[ARM[a], x["sessions"], x["branches"], x["unique_per_1k"], f"{100 * x['no_contact']:.0f} %", f"{100 * x['repeat']:.0f} %", x["hf_per_1k"], x["onset"], x["settled"], ", ".join(f"{k} {100 * v:.0f} %" for k, v in sorted(x["mode_share"].items(), key=lambda z: -z[1]))] for a, x in E2["arms"].items()])
        P = E2["paired"]
        d.table(["contrast (same tool, scene, seed)", "Δ settled face changes per session", "Δ tips per session", "Δ unique bins per 1k ticks", "sessions better / equal / worse (settled)"],
                [[f"{k[0]} − A", dci(v["settled"]), dci(v["tip"]), dci(v["unique_per_1k"]), "/".join(map(str, v["wins_settled"]))] for k, v in P.items() if k.endswith("-A")],
                "Paired by session; mean difference with a bootstrap 95 % interval over the paired sessions.")
        if "E" in E2["arms"] and E2["arms"]["E"].get("atlas_by_mode"):
            d.h3("What happened to the atlas's targeted contacts during play")
            rows = []
            for a in ("E", "F", "Ez", "Fz"):
                for m, x in E2["arms"].get(a, {}).get("atlas_by_mode", {}).items():
                    rows.append([ARM[a], m, x["proposed"], x["feasible"], x["selected"], x["executed"], pc(x["realised"], x["executed"])])
            d.table(["arm", "atlas target mode", "proposed", "IK-feasible", "selected for labelling", "executed within budget", "realised the target"], rows,
                    "Arm E puts the atlas's top-2 contacts per target mode first in each decision's pool; the label set then takes 2 random, 2 by model disagreement, 2 by the atlas transfer score, the rest by novelty, plus a fixture floor.")
            hv = {a: E2["arms"][a].get("atlas_halves") for a in ("E", "F", "Ez", "Fz") if E2["arms"].get(a, {}).get("atlas_halves")}
            if hv:
                d.table(["arm", "atlas target mode", "realised, first 2,000 ticks", "realised, last 2,000 ticks"], [[ARM[a], m, pc(v[0], v[1]), pc(v[2], v[3])] for a, x in hv.items() for m, v in x.items()],
                        "Both play atlases are re-calibrated online on the new tool's own outcomes (each labelled branch is added to a B-local atlas with weight 3), so the shuffled control stops being a no-transfer control as play goes on. Early versus late targeted contacts show how fast that happens.")
            fz = {k: v for k, v in P.items() if "wall targets" in k}
            if fz:
                d.h3("Mechanism test: freeze the atlas during play")
                d.table(["comparison (same tool, scene, seed 1–2)", "sessions", "first arm: wall targets realised", "second arm: wall targets realised", "difference [95 % interval]"],
                        [[k.replace(" wall targets", "").replace("-", " − "), v["n"], pc(*v["a"]), pc(*v["b"]), (f"{100 * v['diff'][0]:+.0f} points [{100 * v['diff'][1]:+.0f}, {100 * v['diff'][2]:+.0f}]" if v.get("diff") else "–")] for k, v in fz.items()],
                        "Ez / Fz: arms E and F rerun with the atlas frozen (no B-local events, no realisation calibration), decided before any outcome (DESIGN_212_ext2.json). Session-cluster bootstrap.")
            ft = {a: x.get("family_tip", {}) for a, x in E2["arms"].items() if a in "ADEF"}
            d.h3("Tips are a property of the state: which decisions offered one")
            d.table(["arm", "decision states with at least one tipping branch"] + ["tip rate of each proposal family in those states (tips / branches)"],
                    [[ARM[a], pc(x["decisions_with_tip"], x["decisions"]), "; ".join(f"{f} {v[0]}/{v[1]}" for f, v in sorted(ft[a].items()) if v[1]) + " · atlas picks made in states where no labelled branch tipped: " + ", ".join(f"{f} {v[2]}" for f, v in sorted(ft[a].items()) if f.startswith("atlas"))] for a, x in E2["arms"].items() if a in ft],
                    "A decision state offers a tip if any of its labelled branches tipped (a lower bound on availability). Proposal families: arc (rotation arcs), geo (geometric), cov (coverage), rise, lib (D library), atlas:<target mode>.")
            if E2.get("decision0_total"):
                t = E2["decision0_total"]
                d.p(f"**Identical start states.** At decision 0 of a scene the state is identical for all four arms (arm-independent scene seeds). Over {t['A'][2]} such states, tips among the labelled branches: " + ", ".join(f"{a} {t[a][0]} (in {t[a][1]} states)" for a in "ADEF") + ".")
            d.h3("Discovery curves")
            d.raw("<figure style='margin:0'>" + curves_svg(E2) + "<figcaption class='cap'>Unique (realised mode × contact face × approach) bins discovered against charged ticks; one line per session, colour = arm.</figcaption></figure>",
                  "\n(Discovery-curve figure on the page; per-session curves in `results/phase_2_12/e2_summary.json`.)\n")
    else:
        d.h2("E2: what each play strategy actually does", "e2"); d.p("Running.", "pend")

    if E1 and E1.get("flipping", {}).get("B"):
        fl = E1["flipping"]
        d.h2("E3: flipping — tip onset versus a settled face change", "e3")
        d.table(["where", "executed branches", "tip onset (peak tilt ≥ 25°)", "settled face change", "onset that fell back"],
                [[f"E1 pools, {'new tool B' if r == 'B' else 'source tool S'}", x.get("executed", 0), x.get("onset", 0), x.get("settled", 0), x.get("onset_not_settled", 0)] for r, x in fl.items() if x]
                + ([[f"E2 play, {ARM[a]}", x["branches"], x["onset"], x["settled"], x["onset"] - x["settled"]] for a, x in E2["arms"].items()] if E2 else []))
        for t in V.get("e3_notes", []):
            d.p(t)

    if V.get("decision"):
        d.h2("Decision and next experiment", "decision"); d.ul(V["decision"])
    if V.get("failures"):
        d.h2("Failures and limitations", "limits"); d.ul(V["failures"])
    d.h2("Reproduction and provenance", "repro")
    d.p("Branch `nov_5_h1_diagnosis_2_12`. Design `results/phase_2_12/DESIGN_212.json` (frozen 15:58 before any outcome; copy in `docs/cross_effector_wm_2_12/`). Code `src/opportunistic_play/diag212/lab.py`, `scripts/v212/` (e1_run212, e2_play212, e1_analyze212, e2_analyze212, video212, page212). Records `results/phase_2_12/e1/<state>/` (pool.json, branches_B/S.json, traj_B/S.npz) and `results/phase_2_12/e2/<arm>/<tool>/<scene>/s<seed>/ds/` (rec, trace, ticks per scene). Summaries `results/phase_2_12/e1_summary.json`, `e2_summary.json`. Decisions, run log, failures and handoff in `docs/cross_effector_wm_2_12/`. Videos copied to `interesting_results/212/`. Simulator: ManiSkill 3 CPU physics; contact forces are simulated impulses converted to newtons.")
    d.raw("</main></body></html>", "")
    OUT.mkdir(parents=True, exist_ok=True); tmp = OUT / "index.html.tmp"; tmp.write_text("".join(d.h)); tmp.replace(OUT / "index.html")
    tmp = Path(str(MD) + ".tmp"); tmp.write_text("".join(d.m)); os.replace(tmp, MD); print(OUT / "index.html", MD)


if __name__ == "__main__":
    main()
