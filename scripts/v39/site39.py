"""Phase 3.9 page: results/phase_3_9/artifact/page.html (+ files.json) from REPORT_39.md, METHOD_39.md, RESULTS_39.md, the grasp sheets and the
Phase 3.9 videos (mosaic, overview, same-trial comparisons, physics probe). Reuses the Phase 3.4-3.8 page helpers; every table count is read from the
immutable records under results/phase_3_9/eval.
  python scripts/v39/site39.py"""
import json, subprocess, sys, time
from html import escape
from pathlib import Path

sys.path.insert(0, "scripts/v34"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v38")
import site34, site36, site38
from site34 import Page, CSS, JS

D = Path("docs/cross_effector_wm_3_9"); RES = Path("results/phase_3_9"); VD = RES / "videos"; A = RES / "artifact"; A.mkdir(parents=True, exist_ok=True); site34.VD = VD; site36.VD = VD
block, render, vid = site38.block, site38.render, site38.vid
MAN = {t["id"]: t for t in json.loads((D / "MANIFEST_39_full.json").read_text())["trials"]}
CTRL = json.loads((D / "CONTROLLERS_39.json").read_text())

NAMES = {"ours36": ("Reference — frozen Phase 3.6 controller (ours36)", "Observes object, tool and fixture state; predicts tick-level dynamics with the Phase 3.6 world model; samples and ranks short pushes and pivots by imagined goal error; no privileged information."),
         "ours38b_s": ("Baseline — Phase 3.8 hybrid (ours38b)", "The Phase 3.6 local planner as anchor plus closed-loop pivot / seat / poke / slide routes; the macro model shortlists two routes, the tick model imagines them, and a route runs only when it beats the local plan by a margin with low ensemble spread."),
         "hyb39_top99": ("Variant — tick model scores every route candidate (hyb39_top99)", "As ours38b, but the macro-model shortlist is removed: the tick model's closed-loop imagination scores every route candidate; the gate is unchanged."),
         "hyb39_sig10": ("Variant — looser route gate (hyb39_sig10)", "As ours38b, with the gate's ensemble-spread threshold raised from 0.6 to 1.0."),
         "hyb39_gopt": ("Variant — capability-optimized grasp (hyb39_gopt)", "As ours38b, but each tool is held with the grasp that maximized simulated route-pool progress on training-object states, instead of the trial's drawn grasp."),
         "hyb39_m39": ("Variant — models retrained on randomized multi-grasp play (hyb39_m39)", "As ours38b, with the tick and macro models retrained on all earlier play plus the randomized-physics, three-grasps-per-context play P39."),
         "hyb39_t99g": ("Combination — every-candidate route scoring + optimized grasp (hyb39_t99g)", "hyb39_top99 and hyb39_gopt together; everything else as ours38b."),
         "hyb39_go_edge3": ("Sweep — stronger workspace-edge risk (hyb39_go_edge3)", "hyb39_gopt with edge-risk weight 3 instead of 1 for the local planner and the routes."),
         "hyb39_go_re5": ("Sweep — routes considered every 5 ticks (hyb39_go_re5)", "hyb39_gopt with route proposals every 5 instead of 10 ticks."),
         "hyb39_go_ch120": ("Sweep — longer route execution (hyb39_go_ch120)", "hyb39_gopt with the route chunk cap raised from 80 to 120 ticks."),
         "ours39": ("Ours (Phase 3.9) — Phase 3.8 hybrid + capability-optimized grasp (ours39)", "The Phase 3.8 hybrid (Phase 3.6 local planner as anchor plus gated macro-model routes) with each tool held in the grasp that maximized simulated route-pool progress on training-object states; observes object, tool and fixture state, plans with the nominal physics; no privileged information at test time. Frozen from hyb39_gopt before any untouched record was read.")}
for k, v in CTRL.items():
    if k.startswith("ours39") or k == "hyb39_comb":
        NAMES.setdefault(k, (f"Ours (Phase 3.9) — {v.get('short', k)} ({k})", v.get("desc", "")))


def ids_of(st):
    return [l.strip() for l in open(D / {"dev39": "DEV39_ids.txt", "locked39": "LOCKED39_ids.txt", "locked39_s1": "LOCKED39_ids.txt"}[st]) if l.strip()]


def key_table(st, ctrls):
    """Success counts on one FULL39 set straight from the records; a controller is FINAL only with every record of the set."""
    ids = ids_of(st); rows = []
    for c in ctrls:
        R = [json.loads(f.read_text()) for f in (RES / "eval" / st / c / f"{i}.json" for i in ids) if f.exists()]
        if not R:
            continue
        name, desc = NAMES.get(c, (c, "")); n = len(R); s = sum(bool(r["success"]) for r in R)
        cnt = lambda pred: f"{sum(bool(r['success']) for r in R if pred(r))} / {sum(1 for r in R if pred(r))}"
        stt = "FINAL" if n == len(ids) else f"PARTIAL {n} / {len(ids)}"
        rows.append(f"<tr><td><b>{escape(name)}</b><div class=\"muted\">{escape(desc)}</div></td><td>{s} / {n} ({100 * s / n:.1f} %)</td><td>{cnt(lambda r: MAN[r['id']].get('stratum') == 'face')}</td>"
                    f"<td>{cnt(lambda r: MAN[r['id']].get('stratum') == 'yaw')}</td><td>{cnt(lambda r: MAN[r['id']]['family'] == 'reposition')}</td><td>{sum(r.get('reason') == 'cube_lost' for r in R)}</td>"
                    f"<td>{sum(bool(r.get('invalid_start')) for r in R)}</td><td>{stt}</td></tr>")
    return ('<div class="tw"><table><thead><tr><th>controller (one-sentence description)</th><th>success</th><th>face-change tasks</th><th>yaw tasks</th><th>reposition</th><th>object pushed out of reach</th><th>flagged starts (kept with their measured outcome)</th><th>status</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def grasp_gallery(pg):
    """The 20 per-tool grasp sheets (chosen grasp framed) as JPEGs at native resolution."""
    out = []
    for f in sorted((RES / "figures" / "grasps").glob("sheet_*.jpg")):
        pg.files[f"assets/{f.name}"] = str(f); tool = f.stem[6:]
        out.append(f'<figure class="grid"><a href="assets/{f.name}" target="_blank"><img src="assets/{f.name}" alt="grasp bank of {escape(tool)}" loading="lazy"></a><figcaption>{escape(tool)}</figcaption></figure>')
    return '<div class="gallery">' + "".join(out) + "</div>" if out else '<p class="muted">Grasp sheets: not rendered.</p>'


def build():
    pg = Page(); RP = (D / "REPORT_39.md").read_text() if (D / "REPORT_39.md").exists() else ""; RM = (D / "RESULTS_39.md").read_text(); MM = (D / "METHOD_39.md").read_text()
    ours = next((k for k in CTRL if k.startswith("ours39")), None); final3 = [c for c in (ours, "ours38b_s", "ours36") if c]
    body = []; add = body.append
    add("<title>Randomized Hybrid Tuning</title><meta name=\"claude:viewport-fit-sides\" content=\"cover\">"); add(f"<style>{CSS} .gallery{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:18px}} figure.grid img{{width:100%;height:auto;border:1px solid var(--line)}} ol{{max-width:78ch}} h4{{font-size:1rem;margin:20px 0 6px}}</style><div class=\"wrap\">")
    add("<h1>Tuning a world-model hybrid for tool-mounted non-prehensile manipulation under randomized physics and many grasps</h1>")
    add('<p class="lede">Phase 3.9 of the opportunistic-manipulation project. An xArm7 holds a rigidly mounted everyday tool and must push, pivot or re-pose a free object on a table with no fixture or one fixture no taller than 10 mm. Every trial now draws its object mass, size and friction, the table, tool and fixture friction, and one of 233 grasps of the 20 tools. Starting from the Phase 3.8 hybrid (a local world-model planner plus gated contact routes), this phase changed one mechanism at a time on 180 development trials — route ranking, route gate, grasp choice, retrained models, three planner parameters — froze the best combination, and tested it on 341 untouched trials with two evaluation seeds (the second pre-registered as a replication).</p>')
    st = "final" if RP and "Status: closed" in RP[:1500] else "PARTIAL — runs are still in progress; rows marked PARTIAL carry their record count"
    add(f'<p class="pill">Status: {escape(st)}</p><p class="muted">Built {time.strftime("%Y-%m-%d %H:%M CET")} from immutable records (results/phase_3_9). Authoritative documents: docs/cross_effector_wm_3_9/REPORT_39.md and RESULTS_39.md. Every count carries its denominator.</p>')
    add("<h2>Main result on the untouched trials (LOCKED39, 341; two evaluation seeds)</h2>")
    add(block(RP, "0.", 3, own=True) if RP else "")
    add("<h3>Seed 0 (the pre-registered H4 test)</h3>" + key_table("locked39", final3) + ("<h3>Seed 1 (pre-registered replication; same trials, new controller and simulator random streams)</h3>" + key_table("locked39_s1", final3) if (RES / "eval" / "locked39_s1").exists() else "") + '<p class="muted">Face-change tasks require the object to end on a different support face; yaw tasks an in-plane rotation (possibly with position); reposition tasks a planar position. Flagged starts (pre-registered validity rule: the object does not settle, drifts before first contact, or settles within 1.5 tolerances of the goal) keep their measured outcome in every count; paired results restricted to starts valid under both controllers are in RESULTS_39. Paired differences and p-values: RESULTS_39 §6.</p>')
    if ours:
        add("<h2>Overall qualitative results</h2>")
        add(pg.video("mos39", f"3 × 3 mosaic of {escape(NAMES[ours][0])}. Panels 1–6: training-split object and tool; panels 7–9: test-split object or tool (assets used in earlier phases; starts, goals, physics and most grasps new). Per panel two thirds successes, then one third failures, distinct real counted episodes dealt round robin over fixture height, object and tool. Curated qualitative evidence, never a rate."))
        add(site36.cvideo(pg, "ov39", "One reorientation, one reposition and one repose trial per slot. Top row clean; bottom row the same episode with the simulated tool–object (orange) and fixture–object (green) contact forces in newtons. Per column four successes, then two failures in a frozen hash order dealt over fixture types; curated, never a rate."))
        add("<h2>Same trials: Phase 3.6, Phase 3.8 and Phase 3.9</h2>")
        add(site36.cvideo(pg, "cmp39_final", "The same untouched trial per row under the frozen Phase 3.6 controller (left), the Phase 3.8 hybrid (middle) and the frozen Phase 3.9 controller (right), same start, goal, physics and grasp (except where the Phase 3.9 controller chooses its own grasp). Rows where Phase 3.9 succeeds and Phase 3.8 fails come first, then the reverse, then the rest; curated order, never a rate."))
    for pre in ("1.", "2."):
        add(block(RP, pre, 2, own=True) if RP else "")
    add("<h2>Method as implemented</h2>" + "".join(block(MM, p, 3, own=True) for p in ("1.", "2.", "3.", "4.", "5.", "6.")))
    add("<h2>Benchmark and domain randomization</h2>" + block(RM, "1.", 3, own=True))
    add(site36.cvideo(pg, "probe39", "Physics probe (diagnosis): each row is one development trial (same start, goal, grasp and object scale) under light / slippery, nominal (Phase 3.8 values) and heavy / grippy physics. The planner's random stream also differs between columns (it is keyed by trial id). All probe trials are shown."))
    add("<h2>Grasp bank and grasp optimization</h2>" + block(RM, "2.", 3, own=True) + block(RM, "2b.", 3, own=True))
    add('<p>Each sheet shows every bank grasp of one tool rendered in the gripper; the chosen grasp (highest repertoire capability) is framed.</p>' + grasp_gallery(pg))
    add("<h2>Randomized multi-grasp play and retrained models</h2>" + block(RM, "3.", 3, own=True) + block(RM, "4.", 3, own=True))
    add("<h2>Development ablations (DEV39, 180 trials, one change at a time)</h2>")
    dev_ctrls = ["ours36", "ours38b_s", "hyb39_top99", "hyb39_sig10", "hyb39_gopt", "hyb39_m39", "hyb39_t99g", "hyb39_go_edge3", "hyb39_go_re5", "hyb39_go_ch120"]
    add(key_table("dev39", dev_ctrls) + '<p class="muted">Not in this table: the privileged oracle-ranking diagnostic (hyb39_gopt_orc, run on the 56 face-change trials only; §5.7) and the sweeps first based on hyb39_t99g (superseded by PLAN §5e; hyb39_tg_edge3 stopped after 55 records that were never read, the other two never ran).</p>')
    for pre in ("5.0", "5.1", "5.2", "5.3", "5.4", "5.5", "5.6", "5.7"):
        add(block(RM, pre, 3))
        if pre == "5.1":
            add(site36.cvideo(pg, "cmp39_top99", "The same development trial per row under the Phase 3.8 hybrid (left) and the variant whose tick model scores every route candidate (right): first all 12 trials where only the variant succeeds, then all 5 where only the baseline succeeds. Curated order, never a rate."))
        if pre == "5.2":
            add(site36.cvideo(pg, "cmp39_gopt", "The same development trial per row under the Phase 3.8 hybrid holding the trial's drawn grasp (left) and the same controller holding its tool's capability-optimized grasp (right): first the 23 trials where only the optimized grasp succeeds, then the 8 where only the drawn grasp succeeds, then the rest in hash order (32 rows of 178 common valid trials). Curated order, never a rate."))
        if pre == "5.7":
            add(site36.cvideo(pg, "cmp39_d3", "Learned vs simulated route ranking (D3, diagnosis). The same development face-change trial per row with the frozen configuration's learned route ranking (left) and with every route candidate executed in the simulator and ranked by its measured outcome (right, PRIVILEGED, not deployable). First all 8 trials where only the oracle succeeds, then the 1 where only the learned ranking succeeds, then 3 where both fail."))
    add(block(RM, "6.", 2, own=True))
    add(block(RM, "6a.", 3, own=True))
    if (RES / "eval" / "locked39_s1").exists():
        add("<h3>Seed-1 replication on LOCKED39 (PLAN §5h, written before any seed-1 job)</h3>" + (block(RM, "6b.", 3, own=True) if "## 6b." in RM else '<p class="muted">Running; counts are partial and marked so.</p>'))
    if RP:
        for pre in ("3.", "4.", "5."):
            add(block(RP, pre, 2, own=True))
            if pre == "3.":
                add(site36.cvideo(pg, "fail39", "How ours39 fails on the untouched trials, one failure class per column, different trials in every cell: object pushed out of reach (left), face-change goal not reached in 600 ticks (middle), yaw or position goal not reached in 600 ticks (right); the first four of each class in a frozen hash order. Counts per class are in RESULTS §6."))
    add("<h2>Reproduction</h2><p>Every evaluation record, model checkpoint and play shard is under results/phase_3_9 (records are immutable once written). Resume commands: docs/cross_effector_wm_3_9/HANDOFF_39.md; ledger with commands, budgets and timestamps: RUN_LOG_39.md; controller definitions: CONTROLLERS_39.json; plan and freeze rules (written before the results they govern): PLAN_39.md §5b–§5h. Resume any evaluation from disk: python scripts/v39/jobs39.py --set &lt;dev39|locked39&gt; --ctrls &lt;ctrl&gt; [--seed 1] &gt; jobs/x.txt, then scripts/guard/queue.py jobs/x.txt (records that exist are skipped). Paired comparisons: scripts/v39/cmp39.sh &lt;set&gt; &lt;A&gt; &lt;B&gt;.</p>")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    add(f'<footer>Branch nov_5_contact_graph_2_13 · commit {commit} · records results/phase_3_9 · benchmark MANIFEST_39_full.json (DEV39 180 / LOCKED39 341) · grasp bank CATALOG_39.json · seed 0 (seed-1 replication of LOCKED39 in its own section)</footer></div><script>{JS}</script>')
    (A / "page.html").write_text("\n".join(body)); json.dump(pg.files, open(A / "files.json", "w"), indent=1); tot = sum(Path(v).stat().st_size for v in pg.files.values())
    print("page", (A / "page.html").stat().st_size, "bytes,", len(pg.files), "files,", round(tot / 1e6, 1), "MB of assets")


if __name__ == "__main__":
    build()
