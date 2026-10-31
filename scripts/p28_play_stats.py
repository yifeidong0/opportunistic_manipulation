"""Stage A coverage per pair, from realised logs only: python scripts/p28_play_stats.py <arm> [...] -> results/oplay28/play_stats_<arm>.json and a printed summary."""
import json, sys, glob, collections
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
S = json.load(open("docs/cross_object_2_8/SPLIT.json"))
for arm in sys.argv[1:]:
    rows = {}; T = collections.Counter()
    for idxf in sorted(glob.glob(f"results/oplay28/play/{arm}/*/*/ds/index.json")):
        d = Path(idxf).parent; a = d.parent.parent.name; e = d.parent.name; idx = json.load(open(idxf)); st = idx["stats"]; downs = np.array([p["down_b"] for p in S["objects"][a]["poses"]])
        L = json.load(open(d / "effect_library.json")); recs = L["records"] if isinstance(L, dict) else L; own = [r for r in recs if r["eff"].endswith(e)]
        n = len(own); ct = sum(1 for r in own if r["effect"].get("contact", 0) > 0); mv = sum(1 for r in own if r["effect"]["ang"] > np.radians(3) or np.linalg.norm(r["effect"]["dp_b"]) > 0.005); big = sum(1 for r in own if r["effect"]["ang"] > np.radians(20)); env = sum(1 for r in own if r["effect"]["env"])
        changes = 0; trans = collections.Counter(); ticks = 0; fix_ticks = 0
        for ep in idx["episodes"]:
            z = np.load(d / ep["file"], allow_pickle=True); q = z["cube_q"]; w = np.linalg.norm(z["cube_w"], axis=1); v = np.linalg.norm(z["cube_v"], axis=1); act = (z["tokens"][:, :, 0] > 0.5).astype(int); ticks += len(q) - 1; fix_ticks += int(act[:, 2].sum())
            rest = np.where((w < 0.05) & (v < 0.01))[0]
            if len(rest) > 1:
                Rm = R.from_quat(q[rest][:, [1, 2, 3, 0]]); g = Rm.inv().apply(np.tile([0, 0, -1.0], (len(rest), 1))); pid = np.argmax(g @ downs.T, 1); changes += int((pid[1:] != pid[:-1]).sum())
            key = act[:, 0] * 4 + act[:, 1] * 2 + act[:, 2]
            for a0, a1 in zip(key[:-1], key[1:]):
                if a0 != a1:
                    trans[f"{a0}>{a1}"] += 1
        rows[f"{a}/{e}"] = dict(ticks=ticks, contact_ticks=st["contact_ticks"], intents=st["intents"], records=n, contact_records=ct, moved=mv, big=big, env=env, support_changes=changes, transitions=sum(trans.values()), kinds=len(trans), fixture_ticks=fix_ticks, resets=[r for r in st["resets"] if r != "episode_end"][:0], bad_resets=sum(1 for r in st["resets"] if r != "episode_end"), wall=st.get("wall_s"))
        for k in ("ticks", "contact_ticks", "records", "contact_records", "moved", "big", "env", "support_changes", "transitions", "fixture_ticks", "bad_resets"):
            T[k] += rows[f"{a}/{e}"][k]
    json.dump(rows, open(f"results/oplay28/play_stats_{arm}.json", "w"), indent=0)
    k = T["ticks"] / 1000 or 1
    print(arm, len(rows), "pairs", dict(T)); print(f"  per 1000 ticks: contact {T['contact_ticks']/k:.0f}, intents {T['records']/k:.1f}, with contact {T['contact_records']/k:.1f}, moved {T['moved']/k:.1f}, >20deg {T['big']/k:.2f}, fixture records {T['env']/k:.2f}, support changes {T['support_changes']/k:.2f}, contact-set transitions {T['transitions']/k:.1f}")
    obj = collections.defaultdict(collections.Counter)
    for key, r in rows.items():
        o, e = key.split("/"); obj[o]["big"] += r["big"]; obj[o]["sup"] += r["support_changes"]; obj[o]["rec"] += r["records"]; obj["tool:" + e]["big"] += r["big"]; obj["tool:" + e]["sup"] += r["support_changes"]; obj["tool:" + e]["rec"] += r["records"]
    for o in sorted(obj): print(f"   {o[:26]:26s}", dict(obj[o]))
