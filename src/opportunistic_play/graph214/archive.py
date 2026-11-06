"""Phase 2.14 global frontier archive (arms Ua / Gg): full restorable simulator snapshots of settled branch ends, grouped by graph node (binning of
Phase 2.13), with a bounded reservoir per node, expansion / dead-end bookkeeping, the frozen priority of DESIGN_214.json and the two selection
rules (uniform = Ua, softmax priority with an epsilon uniform draw = Gg). An entry holds the flattened simulator state dict (object pose and
velocity, robot q / qd, fixture pose), its provenance (scene, decision, edge id, tick key), the charged ticks at acquisition and the node record.
Entries are small (a few hundred floats); the whole archive of a session is persisted per scene as archive_<scene>.npz + archive.json and reloaded
on resume. Restoration itself is the environment's set_state_dict; determinism is checked by scripts/v214/smoke214.py on 20 random entries."""
import json
import math

import numpy as np


class Archive:
    def __init__(self, w, temperature=0.3, epsilon=0.2, reservoir=5, visits_of=None):
        self.w = dict(w); self.T = float(temperature); self.eps = float(epsilon); self.cap = int(reservoir); self.visits_of = visits_of or (lambda key: 0)
        self.entries = []; self.by_node = {}; self.nodes = {}; self.n_dropped = 0; self.n_replaced = 0; self.current = set(); self.selections = []

    # ------------------------------------------------------------------ storage
    def _node(self, key):
        return self.nodes.setdefault(key, dict(expansions=0, dead_ends=0, new_nodes=0, settled_ends=0))

    def add(self, node, state, prov, charged, settled=True, com=None, yaw=None):
        """Store a snapshot; returns its id or None when the node's reservoir rejects it (duplicate of a stored pose)."""
        key = node["key"]; ids = self.by_node.setdefault(key, []); com = np.asarray(com if com is not None else node.get("com", [0, 0, 0]), float); yaw = float(yaw if yaw is not None else 0.0)
        e = dict(id=len(self.entries), key=key, cell=node["cell"], ucell=node["ucell"], tip_ease=float(node["tip_ease"]), gap_bin=node["gap_bin"], settled=bool(settled) and bool(node.get("settled", True)), state=state, prov=dict(prov), charged=int(charged), com=com.round(4).tolist(), yaw=round(yaw, 3), expansions=0, restores=0, dead_ends=0, new_nodes=0, alive=True)
        self._node(key)
        if len(ids) >= self.cap:
            far = all(np.linalg.norm(com - np.asarray(self.entries[j]["com"])) > 0.03 or abs((yaw - self.entries[j]["yaw"] + math.pi) % (2 * math.pi) - math.pi) > math.radians(20) for j in ids)
            if not far:
                self.n_dropped += 1; return None
            j = max(ids, key=lambda j: (self.entries[j]["expansions"], j)); self.entries[j]["alive"] = False; ids.remove(j); self.n_replaced += 1
        self.entries.append(e); ids.append(e["id"]); return e["id"]

    def mark_current(self, ids):
        self.current = {int(i) for i in ids if i is not None}

    def eligible(self):
        return [e for e in self.entries if e["alive"] and e["settled"]]

    # ------------------------------------------------------------------ priority (DESIGN_214.json priority.form)
    def priority(self, e):
        w = self.w; nd = self._node(e["key"]); visits = float(self.visits_of(e["key"])); ex = nd["expansions"]
        terms = dict(novelty=w["w_n"] / math.sqrt(1.0 + visits), tip=w["w_t"] * min(e["tip_ease"] / 3.0, 1.0), fixture=w["w_f"] * float(e["gap_bin"] in ("touch", "near")),
                     info=w["w_i"] * (nd["new_nodes"] + 0.5) / (ex + 1.0), uncertainty=w["w_u"] / math.sqrt(1.0 + ex), repeat=-w["w_e"] * math.log1p(e["expansions"]),
                     dead_end=-w["w_d"] * (nd["dead_ends"] / ex if ex else 0.0), reset=-w["w_r"] * float(e["id"] not in self.current), quality=-w["w_q"] * float(not e["settled"]))
        return sum(terms.values()), terms

    def select(self, rng, mode):
        """mode 'uniform' (Ua): one eligible entry uniformly. mode 'priority' (Gg): with probability epsilon a uniform draw, else a node by softmax of
        its best entry priority (temperature T) and an entry within the node uniformly. Returns (entry, info) with the probability of the drawn node,
        the selection entropy over nodes and the priority terms of the chosen entry; None when the archive is empty."""
        E = self.eligible()
        if not E:
            return None, dict(reason="empty")
        if mode == "uniform":
            e = E[int(rng.integers(len(E)))]; p, terms = self.priority(e); info = dict(mode="uniform", p=1.0 / len(E), n_eligible=len(E), terms=terms, priority=p, entropy=math.log(len(E)))
        else:
            keys = sorted({e["key"] for e in E}); best = {k: max((e for e in E if e["key"] == k), key=lambda e: self.priority(e)[0]) for k in keys}; pr = np.array([self.priority(best[k])[0] for k in keys])
            z = (pr - pr.max()) / self.T; q = np.exp(z); q /= q.sum(); ent = float(-(q * np.log(q + 1e-12)).sum())
            if rng.random() < self.eps:
                e = E[int(rng.integers(len(E)))]; p_node = float(q[keys.index(e["key"])]); how = "epsilon"
            else:
                k = keys[int(rng.choice(len(keys), p=q))]; cand = [e for e in E if e["key"] == k]; e = cand[int(rng.integers(len(cand)))]; p_node = float(q[keys.index(k)]); how = "softmax"
            p, terms = self.priority(e); info = dict(mode=how, p=p_node, n_eligible=len(E), n_nodes=len(keys), terms=terms, priority=p, entropy=ent, p_max=float(q.max()))
        info.update(id=e["id"], key=e["key"], current=e["id"] in self.current, restore=e["id"] not in self.current); e["restores"] += int(e["id"] not in self.current); self.selections.append(dict(info, id=e["id"]))
        return e, info

    def select_jump(self, rng, w_rep=1.0):
        """Gh (user variant, 2026-11-06 17:40): the best *never-expanded* eligible entry by novelty + tipping ease + fixture term minus a repeat penalty
        on its node (w_rep * log(1 + node expansions)) and the node's dead-end rate; argmax with random tie-break (no softmax, no epsilon). Falls back
        to the least-expanded entry when every entry has been expanded."""
        E = self.eligible()
        if not E:
            return None, dict(reason="empty")
        fresh = [e for e in E if e["expansions"] == 0]; pool = fresh if fresh else sorted(E, key=lambda e: e["expansions"])[:max(1, len(E) // 4)]
        def score(e):
            nd = self._node(e["key"]); ex = nd["expansions"]; w = self.w
            return (w["w_n"] / math.sqrt(1.0 + float(self.visits_of(e["key"]))) + w["w_t"] * min(e["tip_ease"] / 3.0, 1.0) + w["w_f"] * float(e["gap_bin"] in ("touch", "near")) - w_rep * math.log1p(ex) - w["w_d"] * (nd["dead_ends"] / ex if ex else 0.0) - w["w_q"] * float(not e["settled"]))
        sc = np.array([score(e) for e in pool]); best = np.flatnonzero(sc >= sc.max() - 1e-9); e = pool[int(best[int(rng.integers(len(best)))])]
        info = dict(mode="jump", score=float(sc.max()), n_fresh=len(fresh), n_eligible=len(E), id=e["id"], key=e["key"], current=e["id"] in self.current, restore=e["id"] not in self.current, entropy=float(math.log(max(len(pool), 1))))
        e["restores"] += int(info["restore"]); self.selections.append(dict(info)); return e, info

    # ------------------------------------------------------------------ outcome bookkeeping of one expansion (the K branches executed from an entry)
    def note_expansion(self, e, n_settled, new_nodes, dead_end):
        nd = self._node(e["key"]); e["expansions"] += 1; nd["expansions"] += 1; nd["settled_ends"] += int(n_settled); nd["new_nodes"] += int(new_nodes)
        if dead_end:
            e["dead_ends"] += 1; nd["dead_ends"] += 1

    # ------------------------------------------------------------------ persistence
    def stats(self):
        E = self.eligible(); ex = [e["expansions"] for e in self.entries]
        return dict(entries=len(self.entries), alive=sum(e["alive"] for e in self.entries), eligible=len(E), nodes=len(self.by_node), dropped=self.n_dropped, replaced=self.n_replaced, restores=sum(e["restores"] for e in self.entries),
                    expansions=sum(ex), repeated_expansions=sum(max(0, x - 1) for x in ex), dead_ends=sum(nd["dead_ends"] for nd in self.nodes.values()), new_nodes=sum(nd["new_nodes"] for nd in self.nodes.values()),
                    selections=len(self.selections), mean_entropy=(float(np.mean([s["entropy"] for s in self.selections if "entropy" in s])) if any("entropy" in s for s in self.selections) else None))

    def save(self, npz_path, json_path, atomic_savez, atomic_json, new_from=0):
        """Snapshots of entries >= new_from go to npz_path (one file per scene); the bookkeeping of every entry goes to json_path (rewritten)."""
        arr = {f"{e['id']}/{k}": np.asarray(v) for e in self.entries[new_from:] for k, v in e["state"].items()}
        if arr:
            atomic_savez(npz_path, **arr)
        meta = [dict({k: v for k, v in e.items() if k != "state"}, file=(npz_path.name if e["id"] >= new_from else e.get("file"))) for e in self.entries]
        for e, m in zip(self.entries, meta):
            e["file"] = m["file"]
        atomic_json(json_path, dict(entries=meta, nodes=self.nodes, dropped=self.n_dropped, replaced=self.n_replaced, selections=self.selections))

    @classmethod
    def load(cls, json_path, dir_path, **kw):
        a = cls(**kw); M = json.loads(json_path.read_text()); files = {}
        for m in M["entries"]:
            if m["file"] not in files:
                files[m["file"]] = np.load(dir_path / m["file"])
            z = files[m["file"]]; pre = f"{m['id']}/"; st = {k[len(pre):]: z[k] for k in z.files if k.startswith(pre)}; e = dict(m, state=st); a.entries.append(e)
            if e["alive"]:
                a.by_node.setdefault(e["key"], []).append(e["id"])
        a.nodes = M["nodes"]; a.n_dropped = M["dropped"]; a.n_replaced = M["replaced"]; a.selections = M.get("selections", []); return a
