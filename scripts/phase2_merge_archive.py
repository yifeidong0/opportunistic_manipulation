"""Merge an effector's play archive into the shared cross-effector archive (object-centric bins, per-effector bookkeeping, snippets kept)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from opportunistic_play.contacts.archive import ContactArchive
from opportunistic_play.common import dump_json
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
new = ContactArchive.from_dict(json.loads(src.read_text()))
if dst.exists():
    sh = ContactArchive.from_dict(json.loads(dst.read_text()))
    for attr in ("cov", "trans", "dyn_rot", "dyn_trans", "patch_pair", "pose_bins", "rest_states", "flips", "configs"):
        getattr(sh, attr).update({k: getattr(sh, attr)[k] + v for k, v in getattr(new, attr).items()})
    for attr in ("cov_by_eff", "flips_by_eff", "pose_by_eff"):
        getattr(sh, attr).update(getattr(new, attr))
    sh.n_flip_events += new.n_flip_events; sh.snippets = (sh.snippets + new.snippets)[-800:]
else:
    sh = new
dst.parent.mkdir(parents=True, exist_ok=True); dump_json(sh.to_dict(), dst); print("merged ->", dst, sh.summary()["effectors_in_archive"])
