Conclusion: the stable-state pipeline is the cheapest credible option; contact-implicit optimisation is the strongest replacement for its transition stage, and learning is premature until the role priors are shown to matter.

| option | what it is | implementation cost | expected value | risk |
|---|---|---|---|---|
| A. This pipeline | resting-state transition search + wrench LP + short physics checks + CEM, teacher as prior and soft cost | built (this stage) | measures what each kind of teacher information adds at equal budget | primitives (tip, slide, climb, carry) limit the strategies it can find |
| B. Trajectory tracking (previous stage, GCT) | the student follows the teacher's object path through re-planned contacts | built; kept as the "follow" candidate of the trajectory arms | high where the paths can match, none where the student cannot lift or hold | fails by construction on the in-air teacher (A3) |
| C. Contact-implicit trajectory optimisation for transitions | replace primitives and short rollouts by an optimiser over contact forces and object motion between resting states | high (weeks) | continuous strategies (rolling, sliding pivots) the primitives cannot express | solver brittleness with 3-D friction; slow |
| D. RL with teacher-derived shaping | goal reward + role / subgoal terms; the planner's plans as demonstrations | medium-high | robustness to noise once a strategy exists | reward hacking; GPU budget (one job at a time) |
| E. Learned role-allocation prior | predict which surface takes which role from many teachers | high (needs many teachers) | transfer across tasks | premature: the value of a single teacher's roles is not shown yet |
