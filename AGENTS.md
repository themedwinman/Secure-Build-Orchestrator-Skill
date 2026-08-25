# Repository policy

This repository contains an R3 orchestration skill. Security evidence outranks model claims.

## Hard invariants

- Never invoke a worker through a shell string. Test: `test_commands_are_argument_vectors`.
- Review mode is read-only; implementation mode is workspace-write and never full-access. Tests: `test_codex_review_is_read_only`, `test_claude_review_disallows_write_tools`.
- Reject symlinked workspaces and packet/schema/config files that escape their expected roots. Test: `test_rejects_packet_outside_workspace`.
- Required gate failure makes the gate fail; optional failure remains visibly failed and cannot produce an all-green result. Tests: `test_required_failure_blocks`, `test_optional_failure_is_not_green`.
- Baseline/current commit mismatches block sensitive progression. Test: `test_expected_commit_mismatch_blocks`.
- Governance, security, verifier, deployment-policy, and existing invariant-test changes are protected by default. Test: `test_protected_paths`.
- Worker output and claimed tests are untrusted; only orchestrator-run evidence counts. Test: `test_worker_schema_marks_claims_informational`.
- A phase is not complete until code, acceptance, deterministic checks, verifier, review, security, required drills, deployment/probes where applicable, and STATUS reconciliation are all green. Test: `test_skill_requires_all_completion_gates`.
- `SITREP.md` is ignored, overwritten rather than appended, and never authoritative context. Test: `test_sitrep_contract`.

## Forbidden operations

- No force push, history rewrite, destructive reset, automatic remote push, or permission/sandbox bypass.
- No deployment, public exposure, privilege widening, secret-access widening, or external write authority without explicit owner approval and applicable green gates.
- No weakening or deletion of tests, verifiers, security contracts, acceptance criteria, or host policy to obtain a pass.
- Do not place credentials, tokens, private keys, or secret values in packets, fixtures, logs, or documentation.

## Stop and escalate

Stop for unresolved baseline failures, policy conflicts whose stricter interpretation is unclear, protected-file changes without explicit packet authority, commit/evidence drift, security blockers, a third repair attempt, or any request to make recovery depend on the control plane under test.

## Required context

Read `STATUS.md` first and update it last. Read only the active section of `PLAN.md`, relevant portions of `SECURITY.md`, and `RUNBOOK.md` only when operational commands change or verification/drills are being run.

