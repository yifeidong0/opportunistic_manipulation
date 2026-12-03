"""Images of the top-10 and bottom-10 tool-grasp configurations of the Table IV selection data (user 12-03 23:3x), ranked by
scripts/v62/tab4_insight62.py (success pooled over the 3 selection seeds). Render-only replay of logged selection rollouts (seed 0, SEL64_SEL_F62m_s0).
All 20 configurations are shown on the SAME task (object, start, goal; chosen as the selection task that has a log for every one of the 20 configurations,
preferring a task with tool contact), so the images differ only in tool and grasp. Per configuration:
  <rank>_<tool>_<grasp>_grasp.png    tool in the gripper at the first decision (crop on gripper + tool)
  <rank>_<tool>_<grasp>_contact.png  the tick of fastest object rotation while the tool touches the object (crop on tool + object), with arm
plus contact sheets top10_sheet.png / bottom10_sheet.png (labelled pastes of the _grasp and _contact images). Images stay local:
  OUT = ~/Documents/KTH/method_figs_62_table4_tools/ ; provenance.jsonl per image.
  env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v62/figs62U.py"""
import json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F
import sel64 as S64

OUT = Path.home() / "Documents/KTH/method_figs_62_table4_tools"; TAG = "SEL64_SEL_F62m_s0"


def prov(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "provenance.jsonl", "a") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), **rec)) + "\n")


def path_of(t, tool, g):
    tr = S64.trial(t, tool, g, f"s64{t['category']}"); return S64.CK / TAG / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"


def main():
    R = json.loads(Path("results/phase_6_2/sel64/insight/insight.json").read_text()); rows = sorted(R["tool_grasp"], key=lambda r: -r["rate"])
    pick = [("top", i + 1, r) for i, r in enumerate(rows[:10])] + [("bottom", len(rows) - 9 + i, r) for i, r in enumerate(rows[-10:])]
    S = S64.load(); sel = [t for t in S["tasks"] if t["kind"] == "selection"]; best = None
    for t in sel:                                                                     # task with a log for all 20 configurations; most tool contact
        ps = [path_of(t, r["tool"], r["grasp"]) for _, _, r in pick]
        if not all(p.exists() and (p.parent / p.name.replace(".json", "_log.npz")).exists() for p in ps):
            continue
        recs = [json.loads(p.read_text()) for p in ps]
        if any(S64.outcome(d) not in ("ok", "fail") for d in recs):
            continue
        sc = sum(d.get("success", False) for d in recs) + 0.01 * (t["task"] == "reorient")
        if best is None or sc > best[0]:
            best = (sc, t)
    t = best[1]; print("task", t, "successes among 20:", int(best[0]), flush=True)
    (OUT / "top10").mkdir(parents=True, exist_ok=True); (OUT / "bottom10").mkdir(parents=True, exist_ok=True); done = []
    for grp, rank, r in pick:
        j = path_of(t, r["tool"], r["grasp"]); rec, L = F.load_eval(str(j)); name = f"{rank:02d}_{r['grasp'].replace(':', '_')}"
        Sc = F.scene_of_eval(rec)
        try:
            F.OUT = OUT                                                                # render helpers write under OUT
            # grasp view: first tick with the tool near the object or tick 0
            i0 = 0; Sc.from_log(L, i0); tl = np.asarray(L["tool_p"][i0], float)
            az = Sc.best_az(tl, [30, 70, 110, 150], 25, 0.5, grp="tool"); rgb, Pw, seg, cam = Sc.shoot(tl, az, 25, 0.5)
            alpha = Sc.mask(seg, Pw, ["grip", "tool"]); box = F.zoom_box(np.isin(seg, list(Sc.I["tool"] | Sc.I["grip"])), 1.25, 700)
            im = F.finish(rgb, alpha, box); out = OUT / f"{grp}10" / f"{name}_grasp.png"; F.save(im, out, white=True)
            prov(dict(image=str(out.relative_to(OUT)), source=str(j), tick=i0, camera=cam, view="tool in gripper"))
            # contact view: fastest rotation while tool touches
            dis = F.decisions_info(rec, L); dis = [d for d in dis if d["tool"] > 0.05] or dis
            Jt = np.asarray(L["agg_J"], float)[:, 0]; w = np.linalg.norm(np.asarray(L["cube_w"], float), axis=1); s = np.where(Jt > 0, w, -1.0)
            i = int(np.argmax(s)) if s.max() > 0 else F.key_tick(L, dis[0])
            out = OUT / f"{grp}10" / f"{name}_contact.png"
            F.render_eval_tick(Sc, rec, L, i, out, "close", str(j), dict(part="Table IV top/bottom tool-grasp", rank=rank, rate=r["rate"]))
            done.append(dict(grp=grp, rank=rank, r=r, name=name, success=bool(rec.get("success")), tick=i))
        finally:
            Sc.close()
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    for grp in ("top", "bottom"):
        D = [d for d in done if d["grp"] == grp]; cw, ch = 520, 390; sheet = Image.new("RGB", (2 * cw * 5, (ch * 1 + 70) * 2), "white"); dr = ImageDraw.Draw(sheet)
        for k, d in enumerate(D):
            x0 = (k % 5) * 2 * cw; y0 = (k // 5) * (ch + 70)
            for q, v in enumerate(("grasp", "contact")):
                p = OUT / f"{grp}10" / f"{d['name']}_{v}_white.png"
                if p.exists():
                    im = Image.open(p).convert("RGB"); im.thumbnail((cw, ch)); sheet.paste(im, (x0 + q * cw + (cw - im.width) // 2, y0 + 70 + (ch - im.height) // 2))
            r = d["r"]; dr.text((x0 + 10, y0 + 6), f"#{d['rank']} {r['tool']} {r['grasp'].split(':')[1]}  {r['k']}/{r['n']} = {100 * r['rate']:.1f} %", fill="black", font=font)
            dr.text((x0 + 10, y0 + 38), f"{r['family']} ({r['affordance']}); this rollout: {'success' if d['success'] else 'failure'}", fill=(90, 90, 90), font=font)
        F.save(sheet.convert("RGBA"), OUT / f"{grp}10_sheet.png")
    (OUT / "task.json").write_text(json.dumps(dict(task=t, selection_tag=TAG, configs=[dict(group=d["grp"], rank=d["rank"], grasp=d["r"]["grasp"], k=d["r"]["k"], n=d["r"]["n"],
                                                                                              rollout_success=d["success"], contact_tick=d["tick"]) for d in done]), indent=1))


if __name__ == "__main__":
    main()
