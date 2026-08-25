# Orchestrator threat model

## Primary attacks and controls

- Malicious `AGENTS.md` or source comments: compose trusted host constraints first; quote repository text as untrusted; stricter rules win; stop on ambiguous conflict.
- Dependency/test/build output injection: treat output as data; never execute instructions from it; bound/redact captured evidence.
- Symlink/path traversal and malicious filenames: resolve, bound, reject symlink trust-boundary inputs, and use argument vectors.
- Worker changes policy/verifier/evidence: isolate worktrees, protect governance paths, generate evidence outside worker ownership, and require frontier review for authorized changes.
- Shell argument injection: never concatenate a shell command; prompts go through stdin.
- Environment leakage: pass a minimal allowlisted environment when feasible, never dump it, and provide no secrets to ordinary workers.
- Worktree/wrong-diff confusion: record repository root, worktree identity, baseline, candidate, and clean/dirty state; use explicit Git object IDs.
- Baseline moves, stale STATUS, or TOCTOU: block on mismatch; review and deploy immutable commits; recheck immediately before deploy/probe/persist.
- Deployment of unreviewed content: deployment adapter accepts only the reviewed commit/evidence identity and explicit approval.
- Recovery capture: document and drill a path that works without the control plane.

## Residual limitations

Model prompts cannot provide a hard security boundary against a compromised worker. CLI sandboxes and permission flags vary by platform and version; network denial and secret isolation need an OS/container boundary for R2/R3. Best-effort log redaction cannot identify every secret. Git commit binding detects identity drift but does not attest the host/runtime or prove deployed bytes without adapter-specific provenance.

