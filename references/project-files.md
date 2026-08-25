# Project file roles

- `AGENTS.md`: binding policy, invariants, forbidden actions, stop rules, and required-context pointers. Compose host/repository/nested files; stricter wins.
- `CLAUDE.md`: compatibility shim, normally exactly `@AGENTS.md`; do not duplicate policy.
- `PLAN.md`: durable architecture, phases, acceptance, failure modes, security decisions, and decision log. Change rarely.
- `STATUS.md`: compact authoritative state relative to PLAN. Evidence outranks it; update last and never let workers claim completion.
- `RUNBOOK.md`: exact owner operations, recovery, rollback, verification, drills, and maintenance. Keep aligned with deterministic verification.
- `README.md`: external documentation, never agent policy.
- `SECURITY.md`: required R2/R3 trust, attacker, authorization, privilege, data, recovery, and security acceptance contract.
- `SITREP.md`: ignored, ephemeral owner handoff. It is never authoritative or auto-loaded. Overwrite it after substantial sessions.

When a verifier and STATUS disagree, the disagreement is the highest-priority bug. A phase is complete only when the verifier can prove every applicable completion condition and required owner drills actually ran.

