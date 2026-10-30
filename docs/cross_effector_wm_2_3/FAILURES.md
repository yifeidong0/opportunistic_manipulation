# Phase 2.3 failures and negative results

## F1 (2.3) · the event-guarded executor as first implemented does not raise flips (gate 2, 19:30)
Flip-only cells, frozen library proposals, 300 steps, 10 starts each. Library selector: executor off 20 % in-domain (6/30, marker
pending) / 36 % held-out (18/50); privileged sensing 15 % (6/40) / 34 % (17/50); deployable sensing 12 % (5/40) / 22 % (11/50).
Matched oracle on apple / marker / sugar box: off 12/30 (40 %), with the privileged executor 4/30 (13 %). The executor's phases
(soft acquisition, pressing + tangential slow-down under tilt, re-acquisition toward the carried contact point) interfere with the
primitive's intended motion more than they help it. H2 is rejected for this design; a 'constrained-only' variant (no acquisition
slow-down, no re-acquisition) is being tested before the component is dropped.
## F2 (2.3) · own-effector play does not raise downstream success at 3 000–16 000 own ticks (gate 4)
Zero-shot 34/60 on four never-tuned effectors; after 16 000 active own ticks 34/60; after 16 000 random own ticks 32/60. Coverage
rose (useful fixture events 3–4×) but the library already contained usable records from the 15 training effectors.
## F3 (2.3) · prism object: the pipeline runs unchanged but finds no face changes
80 × 50 × 40 mm prism, 4 × 16 000 play ticks, library-only @300: 22/60 (yaw 55 %, flip 0/20).
