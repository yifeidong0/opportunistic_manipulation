"""Freeze the Phase 2.10b controller and write FROZEN_210B.json (controller config as registered, checkpoint and model file hashes, manifest
and validity hashes, metric definitions, source snapshot and commit). Afterwards nothing here may change; the official run reads only this.
  python scripts/v210b/freeze210b.py --ctrl <name> --baseline ours210 --reason "..." """
import argparse, hashlib, json, subprocess, time
from pathlib import Path

D = Path("docs/cross_effector_wm_2_11")


def sha(p):
    h = hashlib.sha256()
    for f in sorted(Path(p).rglob("*")) if Path(p).is_dir() else [Path(p)]:
        if f.is_file() and f.suffix in (".pt", ".json", ".npz", ".pkl"):
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", required=True); ap.add_argument("--baseline", default="ours210"); ap.add_argument("--reason", required=True); a = ap.parse_args()
    R = json.loads((D / "CONTROLLERS_210B.json").read_text()); C = R[a.ctrl]; B = R[a.baseline]
    snap = subprocess.run(["bash", "scripts/v210b/snap.sh", "frozen"], capture_output=True, text=True).stdout.strip()
    files = {k: sha(v) for k, v in (("checkpoint", C.get("checkpoint")), ("om", C.get("om")), ("value", C.get("planner", {}).get("value_path"))) if v}
    body = dict(frozen=time.strftime("%Y-%m-%d %H:%M CET"), controller=a.ctrl, config=C, baseline=a.baseline, baseline_config=B, reason=a.reason, model_hashes=files,
                manifest=dict(name="official", sha256=json.loads((D / "MANIFEST_210B_official.json").read_text())["sha256"]), validity_sha=hashlib.sha256((D / "VALIDITY_210B_official.json").read_bytes()).hexdigest()[:16],
                metric=dict(success="30 deg geodesic and/or 3 cm planar COM (scored parts), supported, at rest (2 cm/s, 0.3 rad/s), 3 consecutive control ticks after first robot contact; stop at success",
                            cap_ticks=600, denominators="trials valid by VALIDITY_210B_official.json (controller-free)", targets="macro ID >= 80 % and macro OOD >= 80 %, separately"),
                snapshot=snap, commit=subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    out = D / "FROZEN_210B.json"; assert not out.exists(), "already frozen"; out.write_text(json.dumps(body, indent=1)); print(out, body["frozen"], files)


if __name__ == "__main__":
    main()
