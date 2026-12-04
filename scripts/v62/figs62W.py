"""Panel (c) assets for the Table IV figure (user 12-04 11:4x): every grasp of the three tools whose success depends most on the grasp
(largest spread between grasps in scripts/v62/tab4_insight62.py: mug, mustard bottle, banana), rendered exactly like scripts/v62/figs62U.py
(render-only replay of the seed-0 selection rollouts SEL64_SEL_F62m_s0, same task for every configuration, transparent + white PNGs):
  <tool>/<grasp>_grasp.png    tool in the gripper at tick 0 (crop on gripper + tool)
  <tool>/<grasp>_contact.png  tick of fastest object rotation while the tool touches the object (with arm, figs62L "close" style)
and sheet.png: one row per tool, one column per grasp, labelled with the pooled success k / n (3 selection seeds) of that grasp.
Output ~/Documents/KTH/method_figs_62_table4_tools/grasp_sensitive/ (provenance.jsonl, task.json).
  env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v62/figs62W.py"""
import json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F
import sel64 as S64

OUT = Path.home() / "Documents/KTH/method_figs_62_table4_tools/grasp_sensitive"; TAG = "SEL64_SEL_F62m_s0"; SENS = ["025_mug", "006_mustard_bottle", "011_banana"]
PREF = dict(system="N09", task="reorient", root=980012)                     # the figs62U task, used if every configuration has a log there


def prov(rec):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "provenance.jsonl", "a") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), **rec)) + "\n")


def path_of(t, tool, g):
    tr = S64.trial(t, tool, g, f"s64{t['category']}"); return S64.CK / TAG / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"


def ok(t, cfg):
    for r in cfg:
        p = path_of(t, r["tool"], r["grasp"])
        if not (p.exists() and (p.parent / p.name.replace(".json", "_log.npz")).exists()) or S64.outcome(json.loads(p.read_text())) not in ("ok", "fail"):
            return False
    return True


def main():
    R = json.loads(Path("results/phase_6_2/sel64/insight/insight.json").read_text()); rows = sorted(R["tool_grasp"], key=lambda r: -r["rate"])
    rank = {r["grasp"]: i + 1 for i, r in enumerate(rows)}; cfg = [r for tool in SENS for r in sorted([r for r in rows if r["tool"] == tool], key=lambda r: r["grasp"])]
    S = S64.load(); sel = [t for t in S["tasks"] if t["kind"] == "selection"]
    pref = [t for t in sel if all(t[k] == v for k, v in PREF.items())]
    t = pref[0] if pref and ok(pref[0], cfg) else max((t for t in sel if ok(t, cfg)), key=lambda t: sum(bool(json.loads(path_of(t, r["tool"], r["grasp"]).read_text()).get("success")) for r in cfg))
    print("task", t, flush=True); F.OUT = OUT; done = []
    for r in cfg:
        g = r["grasp"].split(":")[1]; d = OUT / r["tool"]; j = path_of(t, r["tool"], r["grasp"]); rec, L = F.load_eval(str(j)); f1 = d / f"{g}_grasp.png"
        Sc = F.scene_of_eval(rec)
        try:
            if not f1.exists():
                Sc.from_log(L, 0); tl = np.asarray(L["tool_p"][0], float)
                az = Sc.best_az(tl, [30, 70, 110, 150], 25, 0.5, grp="tool"); rgb, Pw, seg, cam = Sc.shoot(tl, az, 25, 0.5)
                F.save(F.finish(rgb, Sc.mask(seg, Pw, ["grip", "tool"]), F.zoom_box(np.isin(seg, list(Sc.I["tool"] | Sc.I["grip"])), 1.25, 700)), f1, white=True)
                prov(dict(image=str(f1.relative_to(OUT)), source=str(j), tick=0, camera=cam, view="tool in gripper", grasp=r["grasp"]))
            Jt = np.asarray(L["agg_J"], float)[:, 0]; w = np.linalg.norm(np.asarray(L["cube_w"], float), axis=1); s = np.where(Jt > 0, w, -1.0)
            i = int(np.argmax(s)) if s.max() > 0 else len(Jt) // 2
            F.render_eval_tick(Sc, rec, L, i, d / f"{g}_contact.png", "close", str(j), dict(part="Table IV grasp-sensitive tools", rate=r["rate"]))
        finally:
            Sc.close()
        done.append(dict(tool=r["tool"], grasp=r["grasp"], family=r["family"], affordance=r["affordance"], k=r["k"], n=r["n"], rank_of_67=rank[r["grasp"]],
                         tip_reach_m=r["tip_reach_m"], rollout_success=bool(rec.get("success")), contact_tick=i)); print(r["grasp"], flush=True)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24); fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    cw, ch, ncol = 420, 315, 5; sheet = Image.new("RGB", (60 + ncol * cw, len(SENS) * (2 * ch + 150)), "white"); dr = ImageDraw.Draw(sheet)
    for ri, tool in enumerate(SENS):
        y0 = ri * (2 * ch + 150); D = [x for x in done if x["tool"] == tool]
        dr.text((10, y0 + 8), tool.split("_", 1)[1].replace("_", " "), fill="black", font=fb)
        for ci, x in enumerate(D):
            g = x["grasp"].split(":")[1]; x0 = 60 + ci * cw
            dr.text((x0 + 10, y0 + 50), f"{g.replace('g61_', 'g')}: {x['k']}/{x['n']} = {100 * x['k'] / x['n']:.1f} %", fill="black", font=font)
            dr.text((x0 + 10, y0 + 80), f"{x['family']}, reach {100 * x['tip_reach_m']:.0f} cm", fill=(90, 90, 90), font=font)
            for q, v in enumerate(("grasp", "contact")):
                p = OUT / tool / f"{g}_{v}_white.png"
                if p.exists():
                    im = Image.open(p).convert("RGB"); im.thumbnail((cw - 10, ch - 10)); sheet.paste(im, (x0 + (cw - im.width) // 2, y0 + 120 + q * ch + (ch - im.height) // 2))
    F.save(sheet.convert("RGBA"), OUT / "sheet.png")
    (OUT / "task.json").write_text(json.dumps(dict(task=t, selection_tag=TAG, configs=done), indent=1))


if __name__ == "__main__":
    main()
