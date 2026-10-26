1. (now, running) Finish E1 and E2 (information ablation, video wrench); every result goes into this report and the page.
2. (next week) Re-planning inside a rollout: re-run module 3 from the measured state when the pose error exceeds a threshold (the current tracker only re-anchors per segment). Expected to fix the main held-out failure: a push that loses the object early never recovers.
3. (next week) E3 robustness on the GPU solver and under perturbations, before any claim about robustness.
4. (two weeks) Sliding and rolling contacts as module-3 states (option B), needed for the ball and the bowl with a single pusher.
5. (two weeks) E4: more teachers, including our own table-top videos with a top-down camera (the ball video's side view cost a palm-to-table assumption).
6. Do **not** build yet: RL / residual policies, contact-implicit optimisation, hardware, new tools beyond the three mounted ones.
