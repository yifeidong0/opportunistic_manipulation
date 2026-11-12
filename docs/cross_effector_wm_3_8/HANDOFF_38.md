# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-12 21:20 CET. Status: **STARTED 21:15; audit stage (0–2 h of the ≥ 20 h program).** Effort ledger: RUN_LOG_38.md (top table). Runtime/fallback record: RUN_LOG_38.md "Runtime and model".

## State
- No Phase 3.8 experiment has run. No bdex unit active. Audits of the 3.6/3.7 code in progress; PLAN_38.md is being written from them and will be frozen before any outcome is inspected.

## Resume
1. Read RUN_LOG_38.md (ledger + last entry), PLAN_38.md (frozen hypotheses/gates), METHOD_38.md, RESULTS_38.md.
2. `systemctl --user list-units 'bdex-*'` to see running queues; each queue's job file is named in the RUN_LOG entry that launched it; every queue command below is idempotent (skips finished outputs on disk).
3. Resume commands: (none yet).
