Phase: 2 — Session token validation
Objective: Reject expired or wrong-audience tokens without changing login or deployment code.
Risk tier: R2
Risk reasons: Authentication and authorization boundary.
Baseline commit: 0123456789abcdef0123456789abcdef01234567
Expected current commit/worktree identity: isolated branch `phase/session-validation`

Allowed paths: `src/auth/token.py`, `tests/test_token.py`
Explicitly authorized protected paths (normally none): none
Relevant PLAN requirements: Token verifier checks issuer, audience, expiry, and algorithm allowlist.
Relevant security requirements: Fail closed; never log tokens; no network lookup.
Relevant effective-policy rules: Existing invariant tests may not be weakened or removed.
Relevant invariants: Invalid tokens produce a generic unauthorized result.
Acceptance criteria: Positive and negative unit tests; no token value in output.
Required verification commands: `python -m unittest tests.test_token`
Forbidden actions: No dependency, policy, verifier, STATUS, deployment, or external changes.
Stop/escalation conditions: Existing test conflicts with PLAN; key material needed; algorithm behaviour ambiguous.

Expected structured output: worker result JSON
Schema path/version: `schemas/worker-result.schema.json` / 1

