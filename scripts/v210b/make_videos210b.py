"""Video specifications for the Phase 2.10b page from counted records by fixed rules (declared 2026-11-04 19:00, before the official run), and
the render job list (one job per synchronised slot, then one concat job per video). Display cap 200 control ticks (33 s at 0.6x): a success is
eligible for a curated reel only if it finished by tick 200; a failure shows its first 200 ticks with its measured outcome. Curated reels are
qualitative evidence, never a success rate.
  mosaic_<ctrl>   3 x 3 on the official matrix: rows reorientation / reposition / repose; columns in-domain (training object and tool, no or in-domain
                  fixture) / one held-out axis (object, tool or OOD fixture) / all three held out (held-out object and tool, OOD fixture); per panel 6
                  successes (finished by tick 400) then 2 failures (first 200 ticks), by trial id (revised 2026-11-05: no blank panels).
  overview_2x3    one official trial per family: the first (by id) success of the frozen controller by tick 200 with a fixture in a held-out cell,
                  else any; top clean, bottom contact-annotated (same rollout).
  pairs_<family>  "Ours and the baseline on the same trials": official trials both ran, by id: 3 only ours solved, 2 only the baseline solved,
                  1 both; left ours, right baseline, both with the full sidebar.
  fixture_pairs   development trials with and without their fixture (frozen-era controller ours210): 3 helped, 3 hindered, by id.
  h1_pairs        B panel: transfer arm E40 vs uniform A40 on the same trials: 3 only E, 3 only A.
  python scripts/v210b/make_videos210b.py --ours <frozen ctrl> --base ours210 --snap <tag>  -> results/oplay210b/videos/*.json + jobs/p210b_vid.txt"""
import argparse, json
from pathlib import Path

E = Path("results/oplay210b/eval"); D = Path("docs/cross_effector_wm_2_11"); O = Path("results/oplay210b/videos"); CAP = 200
FAM = ("reorientation", "reposition", "repose")


def recs(ctrl, sub):
    man = sub.split("_t")[0]; vf = D / f"VALIDITY_210B_{man}.json"; V = json.loads(vf.read_text())["trials"] if vf.exists() else {}; out = {}
    for f in sorted((E / ctrl / sub).glob("*.json")):
        r = json.loads(f.read_text())
        if V.get(r["id"], {}).get("valid", True):
            out[r["id"]] = dict(path=str(f), ok=bool(r["success"]), t=r["t_success"], fam=r["family"], cell=r["id"].rsplit("_", 1)[0])
    return out


def good(r):
    return r["ok"] and r["t"] is not None and r["t"] <= CAP


def col_of(cell):
    o = cell.split("_")[1]; fx = cell.split("_")[2]
    if o == "trtr" and fx in ("none", "id"):
        return 0
    if o == "tete" and fx == "ood":
        return 2
    held = (o[:2] == "te") + (o[2:] == "te") + (fx == "ood"); return 1 if held == 1 else None


def panel(r, man, label, style="clean"):
    return dict(rec=r["path"], manifest=man, style=style, label=label)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ours", required=True); ap.add_argument("--base", default="ours210"); ap.add_argument("--snap", required=True); ap.add_argument("--ours-name", dest="on", default="Ours (2.10b frozen)"); ap.add_argument("--base-name", dest="bn", default="Baseline: Phase 2.10 controller")
    a = ap.parse_args(); O.mkdir(parents=True, exist_ok=True); specs = {}
    for ctrl, name in ((a.ours, a.on), (a.base, a.bn)):
        R = recs(ctrl, "official_t600"); P = {}
        # Revised 2026-11-05 08:55 on the user's request (no blank panels; shorter; successes first, failures the last quarter): every panel shows
        # N_S successes that finished by tick 400, then N_F failures (first 200 ticks shown), by trial id; N_S = 6 and N_F = 2 are the most that every
        # panel of both controllers can fill (the all-held-out columns hold about 30 trials per family).
        N_S, N_F = 6, 2
        for fi, fam in enumerate(FAM):
            for c in range(3):
                pool = [r for i, r in sorted(R.items()) if r["fam"] == fam and col_of(r["cell"]) == c]
                P[(fi, c)] = [r for r in pool if r["ok"] and r["t"] is not None and r["t"] <= 400][:N_S] + [r for r in pool if not r["ok"]][:N_F]
                assert len(P[(fi, c)]) == N_S + N_F, (ctrl, fam, c, len(P[(fi, c)]))
        slots = [[panel(P[(fi, c)][k], "official", f"{name} · {['in-domain', 'one held-out axis', 'all held out'][c]}") for fi in range(3) for c in range(3)] for k in range(N_S + N_F)]
        specs[f"mosaic_{ctrl}"] = dict(cols=3, cap=400, slot_caps=[400] * N_S + [CAP] * N_F, title=f"{name}: rows reorientation / reposition / repose; columns in-domain / one held-out axis / all held out", slots=slots)
    Ro, Rb = recs(a.ours, "official_t600"), recs(a.base, "official_t600")
    s2 = []
    for fam in FAM:
        c = [r for i, r in sorted(Ro.items()) if r["fam"] == fam and good(r) and col_of(r["cell"]) in (1, 2) and "_none_" not in r["cell"]] or [r for i, r in sorted(Ro.items()) if r["fam"] == fam and good(r)]
        if c:
            s2.append(c[0])
    specs["overview_2x3"] = dict(cols=3, cap=CAP, title="One counted official trial per task family: top clean, bottom with simulated contact forces", slots=[[panel(r, "official", f"{a.on} · clean") for r in s2] + [panel(r, "official", f"{a.on} · forces", "force") for r in s2]])
    for fam in FAM:
        ids = sorted(i for i in Ro if i in Rb and Ro[i]["fam"] == fam); pick = [i for i in ids if good(Ro[i]) and not Rb[i]["ok"]][:3] + [i for i in ids if good(Rb[i]) and not Ro[i]["ok"]][:2] + [i for i in ids if good(Ro[i]) and good(Rb[i])][:1]
        specs[f"pairs_{fam}"] = dict(cols=2, cap=CAP, title=f"Ours and the baseline on the same trials · {fam}", slots=[[panel(Ro[i], "official", a.on), panel(Rb[i], "official", a.bn)] for i in pick])
    W, N = recs("ours210", "dev_t800"), recs("ours210", "devnofix_t600")
    ids = sorted(i for i in W if i + "_nf" in N); help_ = [i for i in ids if good(W[i]) and not N[i + "_nf"]["ok"]][:3]; hind = [i for i in ids if good(N[i + "_nf"]) and not W[i]["ok"]][:3]
    specs["fixture_pairs"] = dict(cols=2, cap=CAP, title="Same start and goal with the fixture (left) and with it removed (right), Phase 2.10 controller, development trials", slots=[[panel(W[i], "dev", "with fixture"), panel(N[i + "_nf"], "devnofix", "fixture removed")] for i in help_ + hind])
    Eb, Ab = recs("h1b_E40", "bpanel_t600"), recs("h1b_A40", "bpanel_t600"); ids = sorted(i for i in Eb if i in Ab)
    pick = [i for i in ids if good(Eb[i]) and not Ab[i]["ok"]][:3] + [i for i in ids if good(Ab[i]) and not Eb[i]["ok"]][:3]
    specs["h1_pairs"] = dict(cols=2, cap=CAP, title="New held tool: world model adapted with transfer-guided play (left) vs uniform play (right), same 40k-tick budget", slots=[[panel(Eb[i], "bpanel", "P4 atlas transfer, 40k"), panel(Ab[i], "bpanel", "P0 uniform, 40k")] for i in pick])
    E_ = f"env PYTHONPATH=results/oplay210b/snap/{a.snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"; L = []; C = []
    for name, sp in specs.items():
        f = O / f"{name}.json"; f.write_text(json.dumps(sp))
        for i in range(len(sp["slots"])):
            L.append(f"p210b_vid_{name}_{i} 4G -- {E_} python scripts/v210b/video210b.py grid --spec {f} --out {O / name}.mp4 --only {i}")
        C.append(f"{E_} python scripts/v210b/video210b.py concat --spec {f} --out {O / name}.mp4")
    Path("jobs/p210b_vid.txt").write_text("".join(x + "\n" for x in L)); Path("jobs/p210b_vid_concat.sh").write_text("set -e\n" + "".join(x + "\n" for x in C))
    print({k: len(v["slots"]) for k, v in specs.items()}, len(L), "slot jobs")


if __name__ == "__main__":
    main()
