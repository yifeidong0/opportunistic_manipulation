# Phase 2.15 failures (append-only)

Written 2026-11-07 06:37 CET. Nothing yet.

## Trailing-comment edit error, third occurrence (06:47)
A substring replacement that appended a comment to a one-line statement commented out the rest of that line (the import of `flat_state` / `nest_state` in play214.py); the Uw smoke rerun crashed at its first scene. Fixed by putting the comment on its own line. Rule now written to memory: never append a comment at the end of a line produced by substring replacement; put it on the line above.
