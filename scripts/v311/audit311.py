"""Phase 3.11 startup and library audit (CLAUDE_INSTRUCTIONS_311 §2, §5.1). Writes, atomically:
  results/phase_3_11/audit/startup_<stamp>.json  branch/commit, dirty-file inventory, active units, RAM/VRAM/disk, simulator and Python versions;
  docs/cross_effector_wm_3_11/INVENTORY_311.json  the maximum library: every catalogued tool identity (CATALOG_35, 54 entries; 47 loadable with
      >= 1 geometric grasp), its grasps in CATALOG_35 / CATALOG_39, collision/visual mesh files and hashes, YCB collision pieces, coacd cache,
      mass; every target instance (SPLIT_V3 train / test / dev_exposed) with its decomposition record; the fixture height set; and the
      category ontology of ONTOLOGY_311.json. No outcome of any trial is read.
  PYTHONPATH=src python scripts/v311/audit311.py [--startup-only]"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; D = ROOT / "docs/cross_effector_wm_3_11"; OUT = ROOT / "results/phase_3_11/audit"
ROBOT_DIR = ROOT / "assets/robots/xarm7_xarm_gripper"; YCB = Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models"


def atomic_json(obj, p):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(obj, indent=1, default=str)); os.replace(tmp, p)


def sha(p, n=16):
    p = Path(p); return hashlib.sha256(p.read_bytes()).hexdigest()[:n] if p.exists() else None


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=ROOT).stdout.rstrip()


def startup():
    import shutil as S
    mem = {l.split(":")[0]: int(l.split()[1]) // 1024 for l in open("/proc/meminfo") if l.split(":")[0] in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree")}
    du = S.disk_usage(ROOT); vers = {}
    for mod in ("mani_skill", "sapien", "torch", "numpy", "scipy", "trimesh", "coacd"):
        try:
            vers[mod] = getattr(__import__(mod), "__version__", "present")
        except Exception as e:
            vers[mod] = f"missing ({type(e).__name__})"
    porcelain = sh("git status --porcelain").splitlines()
    return dict(time=time.strftime("%Y-%m-%d %H:%M:%S %Z"), branch=sh("git rev-parse --abbrev-ref HEAD"), commit=sh("git rev-parse HEAD"),
                dirty=dict(modified_tracked=[l[3:] for l in porcelain if l[:2].strip() and not l.startswith("??")], n_untracked=sum(l.startswith("??") for l in porcelain)),
                active_units=sh("systemctl --user list-units 'bdex-*' --no-legend --plain").splitlines(), ram_mib=mem, disk_free_gib=round(du.free / 2 ** 30, 2), disk_total_gib=round(du.total / 2 ** 30, 1),
                gpu=sh("nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader"), cpu_count=os.cpu_count(), python=sys.version.split()[0], conda_env=os.environ.get("CONDA_DEFAULT_ENV"), versions=vers,
                env=dict(OPLAY_OBJ_COLLISION=os.environ.get("OPLAY_OBJ_COLLISION"), OMP_NUM_THREADS=os.environ.get("OMP_NUM_THREADS")))


def pieces_of(ply):
    import trimesh
    m = trimesh.load(ply, force="mesh", process=False); parts = m.split(only_watertight=False); return len(parts)


def inventory():
    C35 = json.loads((ROOT / "docs/cross_effector_wm_3_5/CATALOG_35.json").read_text()); C39 = json.loads((ROOT / "docs/cross_effector_wm_3_9/CATALOG_39.json").read_text())
    SP = json.loads((ROOT / "docs/cross_object_2_8b/SPLIT_V3.json").read_text()); S210 = json.loads((ROOT / "docs/cross_effector_wm_2_11/SPLITS_210B.json").read_text()); ONT = json.loads((D / "ONTOLOGY_311.json").read_text())
    g39 = {}
    for gid, g in C39["grasps"].items():
        g39.setdefault(g["tool"], []).append(gid)
    tools = {}
    for tid, T in sorted(C35["tools"].items()):
        a = T["asset"]; d = ROBOT_DIR / f"phys_{a}"; src = YCB / a
        rec = dict(asset=a, status=T["status"], category=T.get("category"), super_category=ONT["tool_super"].get(tid), mass_kg=T.get("mass_kg"), mass_source="CATALOG_35 (density rule, estimate)", extents_m=T.get("extents_m"), length_m=T.get("length_m"),
                   n_grasps_c35=T.get("n_grasps", 0), n_grasps_c39=len(g39.get(tid, [])), grasp_ids_c39=sorted(g39.get(tid, [])), in_core20=tid in C35["core210b"],
                   split_210b=("train" if tid in S210["tools"]["train"] else "test" if tid in S210["tools"]["test"] else "unused"),
                   files=dict(ycb_collision_ply=str(src / "collision.ply"), ycb_collision_sha=sha(src / "collision.ply"), textured_sha=sha(src / "textured.obj"), hull_obj_sha=sha(d / "hull.obj"), coacd_cached=(d / "mesh.obj.coacd.ply").exists(), coacd_sha=sha(d / "mesh.obj.coacd.ply")))
        if (src / "collision.ply").exists():
            try:
                rec["ycb_collision_pieces"] = pieces_of(src / "collision.ply")
            except Exception as e:
                rec["ycb_collision_pieces"] = f"error {type(e).__name__}"
        if (d / "mesh.obj.coacd.ply").exists():
            try:
                rec["coacd_pieces"] = pieces_of(d / "mesh.obj.coacd.ply")
            except Exception as e:
                rec["coacd_pieces"] = f"error {type(e).__name__}"
        if T["status"] != "ok":
            rec["exclusion"] = T["status"] + (": " + json.dumps(T.get("reject_reasons")) if T.get("reject_reasons") else "")
        tools[tid] = rec
    targets = {}
    for split in ("train", "test", "dev_exposed"):
        for a in SP[split]:
            dm = ROOT / "results/object_decomp" / a / "meta.json"; meta = json.loads(dm.read_text()) if dm.exists() else None
            targets[a] = dict(split_v3=split, category=ONT["target_category"].get(a), super_category=ONT["target_super"].get(ONT["target_category"].get(a)), decomp=(dict(n_parts=meta["n_parts"], method=meta["method"], parts_sha=meta["parts_sha"], source_sha=meta["source_sha"], hull_fill=round(meta["hull_fill"], 3), hull_gap_max_mm=round(1000 * meta["hull_gap_max_m"], 1)) if meta else None),
                              decomp_status=("cached" if meta else "not built (built on first use by objdecomp.object_parts)"))
    S36 = json.loads((ROOT / "docs/cross_effector_wm_3_6/SPLITS_36.json").read_text()) if (ROOT / "docs/cross_effector_wm_3_6/SPLITS_36.json").exists() else {}
    ok = [t for t, r in tools.items() if r["status"] == "ok"]
    inv = dict(kind="inventory", version="3.11", created=time.strftime("%Y-%m-%d %H:%M:%S %Z"), sources=dict(catalog35="docs/cross_effector_wm_3_5/CATALOG_35.json", catalog35_sha=C35.get("sha256"), catalog39="docs/cross_effector_wm_3_9/CATALOG_39.json", catalog39_sha=C39.get("sha256"), split_v3="docs/cross_object_2_8b/SPLIT_V3.json", splits_210b="docs/cross_effector_wm_2_11/SPLITS_210B.json", ontology="docs/cross_effector_wm_3_11/ONTOLOGY_311.json", ontology_sha=sha(D / "ONTOLOGY_311.json")),
               counts=dict(tool_entries=len(tools), tools_ok=len(ok), tools_excluded=len(tools) - len(ok), grasps_c35_ok=sum(tools[t]["n_grasps_c35"] for t in ok), grasps_c39=sum(tools[t]["n_grasps_c39"] for t in ok), tools_with_ge4_c39=sum(tools[t]["n_grasps_c39"] >= 4 for t in ok), tools_with_ge8_c39=sum(tools[t]["n_grasps_c39"] >= 8 for t in ok),
                           targets=len(targets), targets_by_split={s: sum(r["split_v3"] == s for r in targets.values()) for s in ("train", "test", "dev_exposed")}, target_categories=len({r["category"] for r in targets.values()}), tool_categories_ok=len({tools[t]["category"] for t in ok}), tool_super_ok=len({tools[t]["super_category"] for t in ok}),
                           targets_decomp_cached=sum(r["decomp"] is not None for r in targets.values()), tools_coacd_cached=sum(tools[t]["files"]["coacd_cached"] for t in ok)),
               fixtures=dict(per_scene="0 or 1", heights_m=[0.002, 0.005, 0.008, 0.010], kinds="wall / rail / block / step recipes of SPLITS_210B, height overridden to 2-10 mm (Phase 3.6 rule)", table="finite table, reachable -y edge at y = -0.22 m (phase310/edge310.install_edge_scene)"),
               tools=tools, targets=targets, unresolved=[dict(tool=t, reason=r["exclusion"]) for t, r in tools.items() if r["status"] != "ok"])
    return inv


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--startup-only", action="store_true"); a = ap.parse_args()
    s = startup(); stamp = time.strftime("%Y%m%d_%H%M%S"); atomic_json(s, OUT / f"startup_{stamp}.json"); print(json.dumps({k: s[k] for k in ("time", "branch", "commit", "disk_free_gib", "ram_mib", "gpu", "versions")}, indent=0))
    if not a.startup_only:
        inv = inventory(); atomic_json(inv, D / "INVENTORY_311.json"); print(json.dumps(inv["counts"], indent=0)); print("unresolved", inv["unresolved"])


if __name__ == "__main__":
    main()
