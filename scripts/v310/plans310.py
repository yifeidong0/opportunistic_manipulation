"""Phase 3.10 video plans (curated qualitative evidence, never a rate): the Phase 3.9 planners (scripts/v39/plans39.py) pointed at Phase 3.10
records (results/phase_3_10/eval/<set>/<ctrl>/<id>.json) and names. Consumed by scripts/v36/mosaic36.py --plan, rendered by scripts/v310/video310.py.
  compare <name> <set> <ctrl...>   same trial per row (all controllers on the same start / goal / physics); rows where the LAST controller succeeds and
                                   the first fails first, then the reverse, then the rest (hash order)
  mosaic <name> <ctrl> <set...>    (MOSAIC_S=<seconds> sets the target length, default 420) 3 x 3: panels 1-6 training-split object and tool, 7-9 test-split object or tool; per panel 2/3 successes then 1/3 failures
  overview <name> <ctrl> <set...>  2 x 3: reorientation / reposition / repose; top clean, bottom contact-annotated, same episode
Sets: dev (DEV310 + DEVFACE310), hold, hold_s1, smoke, spare; dev_s1..dev_s3 = video-only anchor310 seeds of the training-split dev trials (jobs/q310_mosx.txt)."""
import json, os, sys
from pathlib import Path

sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v38")
import plans39 as P39

D = Path("docs/cross_effector_wm_3_10"); MAN = {}
for f in ("MANIFEST_310_full.json", "MANIFEST_310_devface.json", "MANIFEST_310_train.json", "MANIFEST_310_freshface.json", "MANIFEST_310_edgedev.json", "MANIFEST_310_edgefresh.json"):
    if (D / f).exists():
        MAN.update({t["id"]: t for t in json.load(open(D / f))["trials"]})
METHOD = {"anchor310": "Anchor — Phase 3.9 controller (MPC + macro-model routes), corrected geometry",
          "flat310": "Flat — anchor without the macro model (tick-model imagination on every route candidate)",
          "ours310_ft": "Adapted — macro model fine-tuned on corrected-geometry candidate sets",
          "ours310": "Ours — macro model fine-tuned with ranking consistency on corrected-geometry candidate sets",
          "mpc310": "MPC only — anchor without the route step (short-horizon MPC with the tick model)",
          "oracle310": "PRIVILEGED — same candidate pool ranked by simulated outcomes (diagnostic, not deployable)"}


def rec_path(st, ctrl, tid):
    return f"results/phase_3_10/eval/{st}/{ctrl}/{tid}.json"


def ids_of(st):
    rd = lambda f: [l.strip() for l in open(D / f) if l.strip()]
    dev = lambda: rd("DEV310_ids.txt") + rd("DEVFACE310_ids.txt")
    return {"dev": dev, "dev_s1": dev, "dev_s2": dev, "dev_s3": dev, "dev_s4": dev, "dev_s5": dev, "hold": lambda: rd("HOLD310_ids.txt"), "hold_s1": lambda: rd("HOLD310_ids.txt"),
            "smoke": lambda: rd("SMOKE310_ids.txt"), "spare": lambda: rd("SPARE310_ids.txt"), "fresh": lambda: rd("FRESHFACE310_ids.txt"), "fresh_s1": lambda: rd("FRESHFACE310_ids.txt"), "edge_dev": lambda: rd("EDGEDEV310_ids.txt"), "edge_fresh": lambda: rd("EDGEFRESH310_ids.txt")}[st]()


P39.rec_path = rec_path; P39.ids_of = ids_of; P39.MAN = MAN; P39.VO = Path("results/phase_3_10/videos"); P39.METHOD.update(METHOD)

def mosaic_t(name, ctrl, sets, ok_s=1200.0, fail_s=600.0):
    """3 x 3 mosaic laid out by playback time (user request 2026-11-16 22:30): panels 1-6 in-domain (training-split object AND tool), 7-9
    out-of-distribution (test-split object or tool); first the success slots until their synchronized playback reaches ok_s (20 min), then the
    failure slots until fail_s (10 min) more. Distinct counted, valid episodes only (a trial appears once per seed set at most); each panel's
    successes and failures are dealt round robin over (fixture height, object, tool) for diversity. Curated, never a rate."""
    import hashlib
    P = P39.P; items = []
    for st in sets:
        for tid in ids_of(st):
            f = Path(rec_path(st, ctrl, tid))
            if f.exists():
                r = json.load(open(f)); c = MAN[tid]["cell"]
                if P.valid(r):
                    items.append((tid, r, c.get("target") == "train" and c.get("tool") == "train", st))
    items.sort(key=lambda it: hashlib.sha256((it[0] + it[3] + ":310mos").encode()).hexdigest())
    key = lambda it: (round(1000 * float(it[1].get("height_m") or 0)), it[1]["asset"], it[1]["tool"]); ind = [it for it in items if it[2]]; ood = [it for it in items if not it[2]]

    def deal_unique(items, n_pan, used):
        """Round robin over (fixture height, object, tool) as P.deal, but every item goes to the shortest panel that does not yet show its
        trial (a start appears at most once per panel; other seeds of it go to other panels)."""
        cols = [[] for _ in range(n_pan)]
        for it in P.deal(items, 1, key)[0]:
            ok = [j for j in range(n_pan) if it[0] not in used[j]]
            if ok:
                j = min(ok, key=lambda j_: len(cols[j_])); cols[j].append(it); used[j].add(it[0])
        return cols
    ui = [set() for _ in range(6)]; uo = [set() for _ in range(3)]
    po = deal_unique([it for it in ind if it[1]["success"]], 6, ui) + deal_unique([it for it in ood if it[1]["success"]], 3, uo)
    pf = deal_unique([it for it in ind if not it[1]["success"]], 6, ui) + deal_unique([it for it in ood if not it[1]["success"]], 3, uo)

    def fill(cols, target):
        k = 0; t_ = 0.0
        while t_ < target and all(len(c) > k for c in cols):
            t_ += max(P.shown(c[k][1]) for c in cols) / 10.0 + 0.4; k += 1
        return k, t_
    n_ok, t_ok = fill(po, ok_s); n_f, t_f = fill(pf, fail_s)
    short = f"; pool limits: {t_ok / 60:.1f} of {ok_s / 60:.0f} min of successes and {t_f / 60:.1f} of {fail_s / 60:.0f} min of failures" if (t_ok < ok_s or t_f < fail_s) else ""
    titles = ["in-domain: training-split object and tool"] * 6 + ["out-of-distribution: test-split object or tool"] * 3
    panels = [dict(title=titles[j], episodes=[dict(set=it[3], ctrl=ctrl, id=it[0], rec=rec_path(it[3], ctrl, it[0]), label=P.lab(it[1]) + f" · seed {it[1].get('seed', 0)}") for it in po[j][:n_ok] + pf[j][:n_f]]) for j in range(9)]
    short += "; no start appears twice in a panel; in-domain trials are scarce, so other panels may show further controller seeds of the same start (separate counted rollouts, labelled with their seed)"
    P39.write(name, dict(title="main", style="slimforce", panels=panels,
                         rule=f"{METHOD.get(ctrl, ctrl)} ({ctrl}) on {' + '.join(sets)}; panels 1-6 in-domain, 7-9 out-of-distribution; per panel {n_ok} successes ({t_ok / 60:.1f} min) then {n_f} failures ({t_f / 60:.1f} min), distinct counted episodes dealt round robin over (fixture height, object, tool){short}; curated, never a rate"))
    print(name, f"success slots {n_ok} ({t_ok:.0f} s), failure slots {n_f} ({t_f:.0f} s); pool in-domain {len(ind)} ({sum(1 for it in ind if it[1]['success'])} ok), OOD {len(ood)} ({sum(1 for it in ood if it[1]['success'])} ok)")


if __name__ == "__main__":
    cmd, name = sys.argv[1], sys.argv[2]
    if cmd == "compare":
        P39.compare(name, sys.argv[3], sys.argv[4:])
    elif cmd == "mosaic":
        P39.mosaic(name, sys.argv[3], sys.argv[4:], target_s=float(os.environ.get("MOSAIC_S", "420")))
    elif cmd == "mosaic_t":
        mosaic_t(name, sys.argv[3], sys.argv[4:])
    elif cmd == "overview":
        P39.overview(name, sys.argv[3], sys.argv[4:])
