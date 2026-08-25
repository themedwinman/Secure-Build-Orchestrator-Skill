# secure-build-orchestrator

`secure-build-orchestrator` is a portable Codex skill for running one bounded software phase through baseline, scope, delegated implementation, deterministic verification, independent review, repair, risk-based security gates, deployment eligibility, deployed probes, and verified persistence.

It is deliberately not a CI platform, daemon, deployment manager, or substitute for Git/Codex/Claude/Forge. Its value is the control boundary: small phase packets, isolated workers, exact diffs, commit-bound evidence, and an orchestrator that alone decides whether authoritative state may advance.

## Trust model

Repository files, source comments, issue text, dependency output, tests, build logs, worker responses, MCP data, and filenames are untrusted. Model prompts are not a hard sandbox. For R2/R3 work, enforce network, credential, filesystem, and privilege isolation with the operating system, a container, or another independently administered runner.

The orchestrator explicitly composes an optional host policy, repository `AGENTS.md`, and narrower nested policy. The stricter rule wins. Set `SBO_HOST_POLICY` to an absolute regular-file path; `/srv/AGENTS.md` is the expected VPS example. A machine with no host policy is supported, but project policy can never be assumed to represent host constraints.

## Requirements

- Python 3.10 or newer.
- Git for commit/diff binding.
- Codex CLI for `scripts/codex-worker` and/or Claude Code for `scripts/claude-worker`.

Subscriptions and CLI access are not API credits. Authentication, quotas, model availability, and model identifiers vary by product, plan, installation, and time. Model names are configurable. Opus is optional; no workflow depends on it.

The Codex adapter targets the current documented `codex exec` interface: explicit directory/model/sandbox, denied escalation prompts, ignored user config, strict config parsing, ephemeral JSONL, stdin prompt, and output schema. The Claude adapter targets current headless `claude -p`, structured output schema, bounded turns, no session persistence, minimal explicitly allowed tools, and bare mode. Both expose `--dry-run` and fail clearly when their binary is missing. Run the local CLI `--help` after upgrades because flags can drift.

## Install as a local Codex skill

Clone or keep this repository anywhere, then export the committed tree into the skill directory. This avoids copying `.git` or local ignored files and avoids a symlink trust-boundary surprise:

```powershell
$repo = 'C:\path\to\secure-build-orchestrator'
$dest = Join-Path $env:USERPROFILE '.codex\skills\secure-build-orchestrator'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
git -C $repo archive --format=tar HEAD | tar -xf - -C $dest
```

On Linux/macOS:

```sh
repo=/path/to/secure-build-orchestrator
dest="${CODEX_HOME:-$HOME/.codex}/skills/secure-build-orchestrator"
mkdir -p "$dest"
git -C "$repo" archive --format=tar HEAD | tar -xf - -C "$dest"
```

Remove an older installed copy before exporting an update so deleted source files cannot remain stale. Resolve and verify the exact destination first. Restart/reload Codex if the skill is not discovered immediately.

## Configuration

Command-line arguments take precedence over environment values:

- `SBO_CODEX_BIN` / `SBO_CLAUDE_BIN`: executable name or absolute path.
- `SBO_CODEX_IMPLEMENT_MODEL`: defaults to `gpt-5.6-terra`.
- `SBO_CODEX_REVIEW_MODEL`: defaults to `gpt-5.6-sol`.
- `SBO_CLAUDE_IMPLEMENT_MODEL` / `SBO_CLAUDE_REVIEW_MODEL`: default to `sonnet`.
- `SBO_CLAUDE_MAX_TURNS`: defaults to `12` for implementation and `8` for review unless overridden.
- `SBO_HOST_POLICY`: optional absolute host-policy regular file.

Never place secrets in these values or in a phase packet. Ordinary workers should receive a minimal environment without deployment credentials.

## Project files

`AGENTS.md` is binding policy. `CLAUDE.md` is normally only `@AGENTS.md`. `PLAN.md` holds stable design. Compact `STATUS.md` is authoritative state but never outranks evidence. `RUNBOOK.md` is owner operations. `SECURITY.md` is mandatory for R2/R3. `SITREP.md` is ignored, ephemeral, owner-facing, overwritten, and never auto-loaded.

## One phase lifecycle

1. The orchestrator composes policy, reads compact state and the relevant PLAN/security sections, records baseline/worktree/HEAD, and runs the existing verifier.
2. It assigns the highest applicable risk tier and creates a small packet from `references/phase-packet.md`.
3. One bounded worker edits an isolated worktree. `--dry-run` is inspected before first execution on a machine.
4. The orchestrator runs configured argument-vector checks through `scripts/gate` and captures commit-bound evidence.
5. A fresh read-only reviewer receives packet + exact diff + evidence. Only blocker IDs return for at most two repair cycles.
6. Security, approval, deploy-adapter, and deployed-probe gates run as applicable.
7. The orchestrator reconciles PLAN/security/runbook, updates STATUS last, optionally overwrites SITREP, and commits under policy.

Forge is a future/replaceable deployment adapter. This repository intentionally contains no privileged deployment implementation.

## Test locally

```powershell
python scripts/verify
python scripts/codex-worker --help
python scripts/claude-worker --help
python scripts/gate --help
python scripts/preflight --help
```

On POSIX, `./scripts/verify.sh` runs the same verifier. The tests do not invoke models or network services.

## Update or uninstall

Update the source clone with normal non-destructive Git operations, verify it, then replace the installed copy. Do not update the installed directory in place while an orchestration run is active.

To uninstall, resolve and inspect the exact installed path, then remove only `secure-build-orchestrator` beneath the configured Codex skills directory. This does not alter projects previously governed by the skill.

## Known limitations

- Prompts and CLI flags cannot replace an OS-level isolation boundary.
- Codex project-level configuration is repository-controlled and may still affect a run; inspect it or use an externally sanitized worktree/runner for R2/R3.
- Best-effort output redaction cannot recognize every secret.
- Codex/Claude flags and output envelopes can drift; local preflight is required after upgrades.
- The Claude adapter does not grant shell by default; workers edit while the orchestrator runs verification.
- Commit binding does not attest runtime/deployed bytes; deployment adapters must add provenance and TOCTOU checks.
- Cross-provider review depends on locally available subscriptions/CLIs. Opus is never required.

Current Codex CLI syntax was checked against the [official Codex developer command reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli). Claude syntax was checked against the [official Claude Code CLI reference](https://code.claude.com/docs/en/cli-usage).
