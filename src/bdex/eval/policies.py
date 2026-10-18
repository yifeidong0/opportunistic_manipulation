"""Selection policies evaluated offline on benchmark sweep rows (every screened-in (tool, grasp, contact-mode)
option was executed from the same start state, so a policy's choice can be scored by lookup).

A policy ranks the options of one (seed, stage) group; success@k = any of its top-k options completed the stage
(matched execution budget k). The semantic and generic-grasp baselines may pick options that the geometric screen
rejected; those count as failed attempts (they would not be executable).

Policies (plan §6): random, semantic (tool names only, generic grasp), geometry-only (contact fit, generic grasp),
physical (contact fit + grasp-aware wrench terms, joint grasp choice), learned (scorer trained on other seeds or
other tools), single-best-tool, bare-gripper, oracle.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from bdex.assets.tools import bare_gripper, default_inventory, heldout_inventory

TOOLS = {t.tool_id: t for t in default_inventory() + heldout_inventory() + [bare_gripper()]}

# what a language model would say each stage needs, as words, and which display-name words "sound right"
SEMANTIC = {
    ("slot_extract_align", 1): ["hook", "pick", "key"],
    ("slot_extract_align", 2): ["spatula", "turner", "knife", "ruler"],
    ("recessed_dial_slide", 1): ["key", "knife", "screwdriver", "pick", "chopstick"],
    ("recessed_dial_slide", 2): ["spatula", "ruler", "knife", "chopstick"],
    ("edge_lift_seat", 1): ["putty knife", "knife", "spatula", "file", "pick"],
    ("edge_lift_seat", 2): ["putty knife", "knife", "spatula", "file", "pick"],      # same continuous contact
    ("coin_lock", 1): ["coin", "screwdriver", "key", "knife"],
    ("coin_lock", 2): ["spatula", "knife", "card", "ruler"],
    ("shelf_tablet", 1): ["spatula", "ruler", "card", "knife"],
    ("shelf_tablet", 2): ["knife", "spatula", "card", "ruler"],
}

FEATS = ["align", "engage", "tool_face_area", "tool_face_exposed", "lever_arm", "lever_vert", "grasp_s", "pencil",
         "standoff", "corridor_over", "push_len", "fit_clear", "fill_ratio", "part_thin", "part_wide", "overlap_area",
         "insert_depth", "dz"]


def load_rows(root: Path, task: str):
    rows = []
    f = Path(root) / task / "rows.jsonl"
    if not f.exists():
        return rows
    for l in f.read_text().splitlines():
        try:
            r = json.loads(l)
        except json.JSONDecodeError:
            continue
        if r.get("cid") != "__screen__":
            rows.append(r)
    return rows


def groups(rows, stage_key=None):
    """(seed, stage) -> rows; for EdgeLiftAndSeat one row carries both stages (stage_key picks which eval)."""
    G = defaultdict(list)
    for r in rows:
        G[(r["seed"], r["stage"])].append(r)
    return G


def ok(r, stage):
    return bool(r["eval"].get(f"stage{stage}"))


def tool_descriptors(tool_id: str, tool_patch: str, tool=None) -> dict:
    """Geometry of the tool and of the box carrying the functional face (no names)."""
    t = tool if tool is not None else TOOLS[tool_id]
    lo, hi = t.shape.aabb()
    dims = np.sort(hi - lo)
    try:
        bi = int(tool_patch.split(":b")[1][0])
    except (IndexError, ValueError):
        bi = len(t.shape.boxes) - 1
    b = t.shape.boxes[min(bi, len(t.shape.boxes) - 1)]
    bd = np.sort(np.asarray(b.half) * 2)
    return dict(tool_d0=dims[0], tool_d1=dims[1], tool_d2=dims[2], tool_mass=t.mass, part_t=bd[0], part_w=bd[1],
                part_l=bd[2], part_drop=-b.pos[2], part_reach=abs(b.pos[0]))


def feature_vector(r) -> np.ndarray:
    f = r.get("features", {})
    v = [float(f.get(k, 0.0) or 0.0) for k in FEATS]
    d = r.get("tool_geom") or tool_descriptors(r["tool"], r.get("tool_patch", ""))
    v += list(d.values())
    v += [float(r.get("mode") == m) for m in ("face", "slot", "under")]
    v += [float(r.get("flip", False))]
    return np.asarray(v, float)


# ----------------------------------------------------------------------------- scoring rules (higher = better)
def generic_grasp(r) -> bool:
    return r["grasp"] in ("top+0mm", "pencil+0mm", "bare") and not r["flip"]


def score_geometry(r):
    f = r.get("features", {})
    return (f.get("align", 0) + 20 * min(f.get("engage", 0), 0.01) + 4 * min(f.get("fill_ratio", 0), 1)
            + 2000 * min(f.get("overlap_area", 0), 0.0005) + 200 * min(f.get("tool_face_area", 0), 0.004))


def score_physical(r):
    """Contact fit + wrench/grasp terms: broad faces for translations (resist B yaw), deep groove fill for moments,
    small moment arms between grasp and contact (tool twisting in the fingers), mid-handle grasps."""
    f = r.get("features", {})
    d = r.get("tool_geom") or tool_descriptors(r["tool"], r.get("tool_patch", ""))
    s = score_geometry(r)
    s += 30 * min(d["part_w"], 0.07)                       # contact width
    s -= 3.0 * f.get("lever_vert", 0) * (1 - f.get("pencil", 0))
    s -= 1.5 * f.get("lever_arm", 0)
    s -= 2.0 * abs(f.get("grasp_s", 0))                     # grasps near the handle ends twist more
    if r.get("mode") == "slot":
        s += 3 * min(f.get("fill_ratio", 0), 1) - 50 * max(0.0, f.get("fit_clear", 0) - 0.002)
    return s


def semantic_rank(task, stage, options, all_tool_ids):
    words = SEMANTIC.get((task, stage), [])

    def name_score(tid):
        n = TOOLS[tid].display_name.lower()
        return max([len(words) - i for i, w in enumerate(words) if w in n] or [0])
    order = sorted(all_tool_ids, key=lambda t: -name_score(t))
    out = []
    for t in order:
        if t == "bare_gripper":
            continue
        cands = [r for r in options if r["tool"] == t and generic_grasp(r)]
        out.append(cands[0] if cands else None)            # None = chosen but not executable (screened out)
    return out


def ranked(policy, task, stage, options, all_tool_ids, rng=None, model=None, best_tool=None):
    if policy == "random":
        o = list(options)
        rng.shuffle(o)
        return o
    if policy == "semantic":
        return semantic_rank(task, stage, options, all_tool_ids)
    if policy == "geometry_generic_grasp":
        by_tool = defaultdict(list)
        for r in options:
            by_tool[r["tool"]].append(r)
        tools = sorted(by_tool, key=lambda t: -max(score_geometry(r) for r in by_tool[t]))
        out = []
        for t in tools:
            g = [r for r in by_tool[t] if generic_grasp(r)]
            out.append(max(g, key=score_geometry) if g else None)
        return out
    if policy == "physical":
        return sorted(options, key=lambda r: -score_physical(r))
    if policy == "physics":           # physics-aware grounding: margin >= 1, push alignment, transmissible force
        def key(r):
            f = r.get("features", {})
            return (float(f.get("phys_margin", 0) >= 1.0) + float(f.get("push_margin", 10.0) >= 2.0)
                    + float(f.get("ins_margin", 10.0) >= 1.0),
                    round(f.get("align", 0), 1), min(f.get("push_margin", 10.0), 6.0),
                    float(np.log10(max(f.get("phys_margin", 1e-6), 1e-6))),
                    -abs(f.get("grasp_s", 0)))
        return sorted(options, key=key, reverse=True)
    if policy in ("learned", "learned_lcb"):
        if not options:
            return []
        X = np.stack([feature_vector(r) for r in options])
        p = model.lcb(X) if policy == "learned_lcb" and hasattr(model, "lcb") else model(X)
        return [options[i] for i in np.argsort(-p)]
    if policy == "single_best_tool":
        return sorted([r for r in options if r["tool"] == best_tool], key=lambda r: -score_physical(r))
    if policy == "bare_gripper":
        return [r for r in options if r["tool"] == "bare_gripper"]
    if policy == "oracle":
        return sorted(options, key=lambda r: -int(r["_ok"]))
    raise KeyError(policy)


def success_at(rank, k):
    return float(any(r is not None and r["_ok"] for r in rank[:k]))


# ----------------------------------------------------------------------------- learned scorer
def train_scorer(X, y, seed=0, members=5, epochs=300):
    import torch
    from torch import nn
    torch.manual_seed(seed)
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Xt = torch.tensor((X - mu) / sd, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.float32)
    nets = []
    for m in range(members):
        torch.manual_seed(seed * 100 + m)
        net = nn.Sequential(nn.Linear(X.shape[1], 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU(), nn.Linear(64, 1))
        opt = torch.optim.AdamW(net.parameters(), lr=3e-3, weight_decay=1e-3)
        idx = torch.randint(0, len(Xt), (len(Xt),))           # bootstrap
        for _ in range(epochs):
            loss = nn.functional.binary_cross_entropy_with_logits(net(Xt[idx]).squeeze(-1), yt[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
        nets.append(net.eval())

    def members_p(Xn):
        with torch.no_grad():
            z = torch.tensor((Xn - mu) / sd, dtype=torch.float32)
            return np.stack([torch.sigmoid(n(z)).squeeze(-1).numpy() for n in nets])

    def predict(Xn):
        return members_p(Xn).mean(0)

    def predict_lcb(Xn, k=1.0):
        P = members_p(Xn)
        return P.mean(0) - k * P.std(0)
    predict.lcb = predict_lcb
    return predict
