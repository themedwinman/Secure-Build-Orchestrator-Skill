# Secure Build Orchestrator v1 Plan

## Outcome

Deliver a portable Codex skill that safely orchestrates bounded, PLAN-driven work across Codex and Claude CLI workers. The skill is itself R3 because it governs security review and deployment eligibility.

## Phase 1 — Portable skill repository

Acceptance boundary:

- A concise `SKILL.md` defines the state machine, evidence hierarchy, policy composition, worker selection, repair limits, and persistence rules.
- Focused references cover risk, packets, review, MCP security, project files, SITREP, and the orchestrator threat model.
- Dependency-free Python worker adapters enforce implementation versus review permissions and reject unsafe paths/options.
- A dependency-free verification runner executes argument-vector commands, records bounded/redacted evidence, and fails closed for required checks or commit mismatches.
- JSON Schemas constrain worker and reviewer handoffs.
- Behavioural tests prove the repository's stated invariants.
- Installation, configuration, lifecycle, update, removal, and operational recovery are documented.

## Design decisions

1. Python 3.10+ standard library is the portable implementation runtime. Extensionless entry points retain the requested CLI names.
2. Worker prompts travel on stdin, never shell interpolation. Verification commands are JSON arrays, never shell strings.
3. Model identifiers and CLI paths are configuration, not policy.
4. The orchestrator must compose host and repository policy before preparing a worker packet. A repository cannot weaken host policy.
5. Evidence is bound to baseline and current Git object IDs. R2/R3 commit drift blocks review, deployment, and persistence.
6. Deployment is an explicit future adapter. The v1 skill defines gates and evidence contracts but does not ship a privileged deployer.
7. One ordinary repair cycle may be retried once; a third attempt requires frontier escalation.

## Failure modes

- CLI drift: adapters expose preflight/help, keep command construction isolated, and fail clearly when binaries or flags are unavailable.
- Hostile repository content: packets quote requirements as untrusted data; policy and evidence files are protected; reviewers receive diffs and evidence, not author transcripts.
- Path or shell injection: all paths are resolved and bounded; subprocesses use argument vectors with `shell=False`.
- Evidence tampering: the orchestrator generates evidence outside worker ownership and verifies commit bindings before later gates.
- Secret leakage: packets must exclude secrets; gate output is size-bounded and best-effort redacted. Operators must still treat logs as sensitive.
- Recovery coupling: R3 recovery must work without the orchestrated control plane.

## Decision log

- 2026-08-25: Treat this repository as a single bounded R3 phase because its acceptance criteria form one governance boundary; do not begin a second feature phase in this session.
- 2026-08-25: Installed Claude Code is unavailable. Installed Codex is discoverable through the desktop package but Windows denies direct execution in this workspace; wrappers target documented current flags and include runtime preflight.

