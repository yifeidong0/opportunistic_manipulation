"""Dev-suite job files (training objects only, sealed objects never): python scripts/p28_dev.py <name> <policy> '<planner json>' [--checkpoint X] [--library Y] [--starts 0 1] [--objects ...] [--tools ...] [--mem 3G] [--video 0]"""
import argparse, json
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--goals", nargs="+", default=None); ap.add_argument("policy"); ap.add_argument("planner", nargs="?", default="{}"); ap.add_argument("--checkpoint"); ap.add_argument("--library"); ap.add_argument("--pom"); ap.add_argument("--starts", nargs="+", default=["0", "1"]); ap.add_argument("--objects", nargs="*"); ap.add_argument("--tools", nargs="*"); ap.add_argument("--mem", default="3G"); ap.add_argument("--video", type=int, default=0)
a = ap.parse_args(); S = json.load(open("docs/cross_object_2_8/SPLIT.json"))
DEV_O = ["010_potted_meat_can", "006_mustard_bottle", "036_wood_block", "065-j_cups", "073-e_lego_duplo", "044_flat_screwdriver"]; DEV_T = ["ycb:013_apple", "ycb:030_fork", "ycb:040_large_marker", "ycb:050_medium_clamp"]
O = a.objects or DEV_O; T = a.tools or DEV_T; assert not set(O) & set(S["test"]), "sealed object in dev suite"
L = [f"# dev {a.name}: {a.policy} {a.planner}"]
for o in O:
    for t in T:
        e = t.split(":")[1]; c = f"python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {a.policy} --starts {' '.join(a.starts)}{' --goals ' + ' '.join(a.goals) if a.goals else ''} --planner-json '{a.planner}' --out results/oplay28/dev/{a.name}/{o}/{e} --video-every {a.video}"
        c += f" --checkpoint {a.checkpoint}" if a.checkpoint else ""; c += f" --library {a.library}" if a.library else ""; c += f" --pom {a.pom}" if a.pom else ""
        L.append(f"p28_dv_{a.name}_{o}_{e} {a.mem} -- {c}")
open(f"jobs/p28_dev_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(L) - 1, "cells")
