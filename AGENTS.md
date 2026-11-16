# Repository research and writing instructions

## Shared communication standard

For all user-facing replies and written deliverables in this repository, read and follow **“Shared communication and writing standard — Claude and Codex”** near the top of `CLAUDE.md`. That section is the shared policy for both agents across sessions and phases. Use clear, concise, evidence-grounded robotics-professional language in the user's requested language; adapt detail to the request rather than turning every reply into paper prose.

The common writing skill is `skills/embodied-ai-paper-writer/SKILL.md`, with section playbooks in `skills/embodied-ai-paper-writer/references/` and helpers in `skills/embodied-ai-paper-writer/tools/`. Read the skill and applicable playbooks for writing tasks. Its paper-focused scope does not prohibit authorized technical discussion, translation, implementation or debugging. Preserve scientific accuracy and explicit user requirements over stylistic templates. The shared policy applies to conversations, progress reports, plans and all writeups, not only manuscripts.

## Research preservation and execution

Preserve existing experiment records and user changes. New Phase 3.10 Codex work follows `docs/cross_effector_wm_3_10/PLAN_310.md`; retain original closed Phase 3.9 results and distinguish old convex-hull physics from corrected decomposition experiments. Use `scripts/v310`, `src/opportunistic_play/phase310`, `results/phase_3_10` and `interesting_results/310` for new work.

For paper sketches, manuscript sections, captions, related work and subsequent writeups, read and follow `skills/embodied-ai-paper-writer/SKILL.md` and the applicable reference playbooks. This is the user's requested writing standard. Respect the user's supplied title/outline and autonomous-work authorization; use stated/default terminology and do not stop to reconfirm routine editorial choices. Evidence, citations, implementation and experimental scope must remain accurate; label planned results and unverified references explicitly. Local robotics-paper-editing guidance additionally applies to preserving revised LaTeX paragraphs.

Monitor RAM, VRAM and free disk during experiments. Chrome and other user applications may be running. Never terminate unrelated applications or remove prior artifacts to make space. Use bounded, checkpointed jobs with atomic records and clear provenance.
