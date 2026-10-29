**Conclusion: partly supported, and in a different form than stated.** A passive constraint absorbs *systematic* error but not *random* error.

Ten plans with ≥ 8/12 were re-executed on the same 12 starts with degraded perception or actuation; the simulated object stays nominal.

**Systematic error: fixtures help.** With the seen object position off by a constant 1 cm:
- plans that push the box against a stop or into staged stops keep 0.92 on average (push + stop 12/12, push + two stops 12/12, turn-in-air push + stop 12/12);
- plans without a fixture keep 0.68.

The clearest case without a fixture is the bar inserted into its 4.4 cm receptacle by a grasp: 12/12 nominal, **0/12** with the 1 cm bias. Nothing passive guides it into the hole.

**Random error: fixtures do not help.** Fixture plans are no more tolerant of per-step pose noise:
- 2 mm / 1°: 0.12 vs 0.38 without a fixture;
- action noise 10 %: 0.37 vs 0.47.

They are *less* tolerant of ×3 start noise (0.47 vs 0.82). The stop sits where the nominal start needs it, so a box starting 3 cm off meets it at the wrong place or not at all.

**The larger, unplanned finding:** most plans work *without any object feedback*. The tracker sees only its own reference: 6 of 10 plans keep 12/12, two keep 6–8/12, and two collapse (hook flip, spatula + stop tip: 0/12); 0.73 vs 0.70 by group. Yet pose noise of 5 mm / 3° per control step destroys nearly all of them (0–3/12; bar 6/12). So the executor's feedback paths (re-anchoring at segment starts, lag compensation, contact recovery) turn sensor noise into failures. On a real robot, either filter the object pose or run these quasi-static plans open-loop with a passive constraint that removes the systematic part.

**Caveats:**
- 5 plans per group, one task family (boxes) plus the bar.
- The grouping is by measured fixture contact, not by design.
- The noise models are white per-step noise; real perception noise is correlated, which would be closer to the bias condition.
