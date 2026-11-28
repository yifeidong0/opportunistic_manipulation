"""Phase 5.4 OnPolicy54 documentary (CLAUDE_INSTRUCTIONS_54 §16.2): every branch of an on-policy branch store (branch54; DAgger round r, one task)
in chronological order (root → decision → candidate branches → matched perturbations), rendered with the Phase 5.4 play-documentary renderer
(allvid54). The branch store has no collector registry fields, so they are filled in memory: bucket = branch kind (selected / WM rank / simulator
best / max spread / random pick / perturbation of the WM or simulator choice), outcome = executor endpoint, source = the decision state.
  P39_CTX=p54 ... PYTHONPATH=src python scripts/v54/onpolvid54.py --runs results/phase_5_4/onpol/train_r1/OnPol_reorient_s1 --speed 16 --out results/phase_5_4/videos/play_OnPolicy54_reorient_r1.mp4"""
import json, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54")
_argv = list(sys.argv); sys.argv = [sys.argv[0]]
import allvid54 as AV
sys.argv = _argv
_Reg = AV.Registry


class BranchRegistry(_Reg):
    def _recs(self):
        if not hasattr(self, "_rmap"):
            self._rmap = {}
            for rf in sorted(self.dir.parent.glob("rec_*.json")):
                for r in json.loads(rf.read_text()):
                    self._rmap[r.get("transition_id")] = r
        return self._rmap

    def load(self, kind):
        rows = super().load(kind)
        if kind == "annotation":
            rm = self._recs(); return [dict(a, stable_after_release=bool((rm.get(a["transition_id"]) or {}).get("effect", {}).get("rest"))) for a in rows]
        if kind == "transition":
            rm = self._recs()
            rows = [dict(t, termination_reason=f"{(rm.get(t['transition_id']) or {}).get('endpoint', '–')}:{(rm.get(t['transition_id']) or {}).get('reason')}", face_change=bool((rm.get(t['transition_id']) or {}).get("face_change"))) for t in rows]
            out = []; tick = 0
            for t in rows:
                b = t.get("branch") or {}; kindb = ("selected" if b.get("selected") else (f"perturb of {b['perturb_of']} choice" if b.get("perturb_of") else ("simulator best" if b.get("sim_best") else (f"WM rank {b.get('wm_rank')}" if b.get("wm_rank") is not None else "pool"))))
                tick += 1; out.append(dict(t, bucket=f"branch: {kindb}", destination_state_id=t["source_state_id"], termination_reason=t.get("termination_reason", "–"), object_lost=False, face_change=t.get("face_change", False), source_action_signature="|" * 9, accepted_for_discovery=True, tick_at_end=tick))
            return out
        if kind == "proposal":
            return []
        return rows


AV.Registry = BranchRegistry


class _JsonShim:
    """json module stand-in for allvid54: branch-store indexes get the collector name / seed fields the renderer expects (display only)."""
    def __getattr__(self, k):
        return getattr(json, k)

    def loads(self, s, *a, **k):
        x = json.loads(s, *a, **k)
        if isinstance(x, dict) and "manifest" in x and "arm" not in x["manifest"] and x["manifest"].get("play_version") == "54_onpolicy":
            x["manifest"] = dict(x["manifest"], arm="OnPol", args=dict(seed=x["manifest"].get("roots", "")))
        return x


AV.json = _JsonShim()


def main():
    # records carry the endpoint and face-change flags; expose them on the transitions through the rec files
    AV.LABEL.update({"OnPol": "On-policy branches (OnPolicy54, DAgger)"})
    AV.main()


if __name__ == "__main__":
    main()
