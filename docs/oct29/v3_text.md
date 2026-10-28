**Conclusion: the first automatic designs exposed a planner artefact, and fixing it was a prerequisite for comparing designs fairly.**

A rule design (closed-gripper push plus a stop beyond the box's far edge) differed from the hand-made `push_stop` by 1 mm of gap and 0.75 mm of height. It screened as infeasible, while the hand-made stop solves box tip 12/12.

A controlled re-screen located the cause, with the same allocation code and starts (`docs/oct29/caveats.md`, diagnostic):
- **Not the name:** renaming the hand stop changed nothing.
- **Not the height:** the design stop at 12 mm was still infeasible.
- **The gap:** with a 2 mm gap, the "tip over the stop" action had no LP-feasible contact; with 1 mm it had 4.

v2 rotated the object about a stop edge it did not touch yet, and the LP rejected the missing pivot contact. The same cliff made "slide toward the stop (ending 3 mm short), then tip over it" impossible, even for hand-made stops.

Planner v3 slides the object into contact before the pivot. After the fix, the 2 mm and 22 mm stops both screen as feasible ("tip over d0_stop (slid 2 mm)" / "(slid 22 mm)").

All hand-made students whose plans can involve a fixture edge were re-planned with v3 (tag `_v3`). Students with no fixture at all are unaffected by the change and keep their oct28 runs.
