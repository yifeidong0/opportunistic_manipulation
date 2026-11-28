"""Phase 5.2 three-route reel (CLAUDE_INSTRUCTIONS_52 §11.3): for each pivot route (table / fixture / edge) the first --n complete chains (sha256
order, from the replay52 plan when given, else from the registry: chains ending in a stable face change produced by that route, walked back to
a snapshot root) replayed kinematically from the recorded shards at 1.0× simulation speed (10 ticks per 0.1 s of simulated time = 100 ticks/s
→ 30 fps playback shows every 3.33rd tick) with force arrows, stage / family / support / contact overlays and a 0.4 s white separator between
chains; a route title card (0.8 s) before each route.
  P39_CTX=p52 ... PYTHONPATH=src python scripts/v52/reel52.py --run results/phase_5_2/runs/confirm/Ours52_s0 --n 3 --out results/phase_5_2/videos/routes_Ours52_s0.mp4"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "src")
import render52 as R52
import replay52 as RP

SB = 300; TITLE = dict(table="Route 1 — table pivot: tilt the box about a bottom edge on the table (control: inward poke)", fixture="Route 2 — fixture pivot: seat the box against the step, then pivot over the step edge", edge="Route 3 — edge flip: transport the box over the table edge, then flip it down")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--n", type=int, default=3); ap.add_argument("--plan", default=None); ap.add_argument("--out", required=True); ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--require-contact", action="store_true"); a = ap.parse_args(); RP.REQUIRE_CONTACT = bool(a.require_contact)
    r = R52.Run(a.run); Tall = r.reg.load("transition"); S = list(r.S.values()); ch = RP.chains_of(S, Tall, r.A); sel = {k: [] for k in ("table", "fixture", "edge")}
    if a.plan:
        plan = json.loads(Path(a.plan).read_text()); tid = {t["transition_id"]: t for t in Tall}
        for p in plan:
            if p["category"].endswith("_pivot"):
                sel[p["category"][:-6]].append((p["root"], [tid[x] for x in p["transitions"]]))
    else:
        for root, chain in sorted(ch, key=lambda x: hashlib.sha256(("replay52|" + x[1][-1]["transition_id"]).encode()).hexdigest()):
            c = RP.category(chain, r.S, r.A)
            if c and c.endswith("_pivot") and len(sel[c[:-6]]) < a.n:
                sel[c[:-6]].append((root, chain))
    sc = R52.Scene(); W, H = R52.VW + SB, R52.VH; f1, f2, f3 = R52.font(16), R52.font(13), R52.font(12); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp.mp4"); proc = R52.ffmpeg(tmp, W, H); nf = 0; man = dict(chains=[], speed=a.speed); white = np.full((H, W, 3), 255, np.uint8).tobytes(); step = 10.0 * a.speed / R52.FPS
    try:
        for route in ("table", "fixture", "edge"):
            card = Image.new("RGB", (W, H), (255, 255, 255)); ImageDraw.Draw(card).text((24, H // 2 - 30), TITLE[route] + f"\n{len(sel[route])} chain(s) from {R52.LABEL.get(r.arm, r.arm)} seed {r.seed}", font=f1, fill=(20, 20, 20))
            for _ in range(int(0.8 * R52.FPS)):
                proc.stdin.write(np.asarray(card, np.uint8).tobytes()); nf += 1
            for ci, (root, chain) in enumerate(sel[route]):
                man["chains"].append(dict(route=route, root=root, transitions=[t["transition_id"] for t in chain], video_s=round(nf / R52.FPS, 1))); src0 = r.S[root]["phi_raw"]
                for si, t in enumerate(chain):
                    tr = r.traj(t); an = r.A.get(t["transition_id"], {}); dst = r.S[t["destination_state_id"]]["phi_raw"]; src = r.S[t["source_state_id"]]["phi_raw"]; pos = 0.0; n = len(tr["q"])
                    while pos < n:
                        k = int(pos); im = sc.frame(tr["qpos"][k], tr["p"][k], tr["q"][k], tr["tp"][k], tr["tq"][k]); im = sc.forces(im, tr["p"][k], tr["q"][k], tr["tok"][k], tr["J"][k], f3); pat, mode = R52.contacts(tr["tok"][k]); can = Image.new("RGB", (W, H), (18, 20, 24)); can.paste(im, (0, 0)); d = ImageDraw.Draw(can); x0 = R52.VW + 10; y = 10
                        for s_, ft, col in [(f"{route} route · chain {ci + 1}/{len(sel[route])}", f1, (255, 200, 90)), (f"{R52.LABEL.get(r.arm, r.arm)} · seed {r.seed}", f3, (200, 200, 200)), (f"root: {r.S[root]['origin']} · support {src0.get('support_red')}", f3, (200, 200, 200)), ("", f3, None), (f"step {si + 1}/{len(chain)} · stage {an.get('stage') or '–'}", f1, (230, 230, 230)), (f"{R52.FAM.get(t['primitive_family'], t['primitive_family'])}" + (" (control)" if an.get("control") else ""), f2, (255, 225, 130)), (f"tick {k}/{n - 1} · {a.speed:g}× · executor {tr['phase'][k]}", f3, (200, 200, 200)), ("", f3, None), (f"support {src.get('support_red')} → {dst.get('support_red')}", f2, (120, 220, 150)), (f"contacts {pat} · tool mode {mode}", f2, (120, 220, 150)), (f"axis {an.get('axis_class', '–')} · moment arm {100 * an['moment_arm_m']:.1f} cm" if an.get("moment_arm_m") else f"axis {an.get('axis_class', '–')}", f2, (120, 220, 150)), (f"rotation {an.get('rotation_deg', 0):.0f}° · impulse {an.get('impulse_Ns', 0):.2f} N·s (whole step)", f3, (200, 200, 200)), ("", f3, None), (f"outcome {t['termination_reason']}", f2, (205, 205, 205)), (("FACE CHANGE · " if t.get("face_change") else "") + ("stable" if an.get("stable_after_release") else "unsettled"), f2, (90, 220, 120) if t.get("face_change") else (205, 205, 205)), ("", f3, None), ("orange = tool ↔ box force, green = step ↔ box force (simulated)", f3, (130, 130, 130))]:
                            if s_:
                                d.text((x0, y), s_, font=ft, fill=col)
                            y += 22 if ft is f1 else 17
                        proc.stdin.write(np.asarray(can, np.uint8).tobytes()); nf += 1; pos += step
                    if si < len(chain) - 1:
                        for _ in range(int(0.15 * R52.FPS)):
                            proc.stdin.write(np.asarray(can, np.uint8).tobytes()); nf += 1
                for _ in range(int(0.4 * R52.FPS)):
                    proc.stdin.write(white); nf += 1
    finally:
        sc.close()
    proc.stdin.close(); proc.wait(); tmp.replace(out); man.update(frames=nf, seconds=nf / R52.FPS); out.with_suffix(".json").write_text(json.dumps(man, indent=1)); print("done", out, f"{nf / R52.FPS:.0f} s", {k: len(v) for k, v in sel.items()})


if __name__ == "__main__":
    main()
