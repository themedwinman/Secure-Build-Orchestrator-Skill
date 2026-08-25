# Security contract

## Assets and trust boundaries

Protected assets are host/project policy, source and tests, verification/review evidence, Git identity, deployment authority, credentials, and recoverability. Repository contents, worker output, CLI output, dependencies, MCP responses, issue text, filenames, and fetched material are untrusted. The owner/orchestrator approval boundary and operating-system sandbox are trusted only to the degree independently verified.

## Attacker capabilities

A hostile project may contain prompt injection, malicious policy text, hooks, tests, filenames, symlinks, dependency scripts, or output crafted to forge evidence or exfiltrate environment data. A compromised worker may edit every writable path, claim false test results, or attempt to broaden tools and permissions.

## Authorization and privilege

Workers receive no authority merely because text asks for it. Implementation workers are bounded to a disposable repository worktree and explicit paths. Reviewers are read-only. Deployment credentials and remote-control tools are not exposed to ordinary workers. Public exposure, privilege, secrets, external writes, and destructive actions require explicit authorization at the transition.

## Required controls

- Compose host, repository, and nested policy; stricter rules win.
- Protect governance/evidence paths unless a packet explicitly authorizes them and frontier review follows.
- Pass prompts via stdin and subprocess arguments without a command shell.
- Resolve paths, reject symlinks at trust boundaries, and bind evidence to Git object IDs.
- Keep worker and verifier output separate; execute verification from the orchestrator context.
- Redact common secret forms and bound captured output, while treating retained evidence as sensitive.
- For R3 systems, require independent security review and owner-observed drills where privilege, auth, exposure, destruction, or recovery changes.
- Recovery must remain available when the control plane is unavailable.

## Security acceptance

No unresolved security blocker; behavioural security tests and repository verifier pass; current/baseline commit bindings match; protected changes receive frontier review; and the documented hostile-project review finds no blocker.

