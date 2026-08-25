# Owner runbook

## Verify

From the repository root:

```powershell
python scripts/verify
```

On a POSIX host:

```sh
./scripts/verify.sh
```

The command must print plain-English PASS/FAIL lines and exit non-zero for any required failure. It does not invoke model workers or deploy anything.

## Worker preflight

Inspect commands without invoking a model:

```powershell
python scripts/codex-worker --help
python scripts/claude-worker --help
python scripts/gate --help
python scripts/preflight --help
```

Use each worker's `--dry-run` with a real phase packet before first use on a machine. A successful dry run proves argument construction, not CLI compatibility or model access.

## Recovery

The helpers make no remote changes. If a worker invocation is interrupted, preserve its worktree and evidence, inspect `git status`, and rerun verification from the orchestrator workspace. Never deploy or mark the phase complete from worker claims.

If the reviewed commit differs from the intended deployment commit, stop. Recreate the diff and evidence from the intended baseline, repeat review/security gates, then deploy through the project-specific adapter.

## Rollback

No deployment adapter is shipped. Project runbooks must provide an out-of-band rollback path. For an accidental local installation, remove only the installed skill directory or symlink after resolving and checking its exact path; the source repository remains the recovery copy.

## Drill for this phase

Run the hostile-fixture test suite through `python scripts/verify`. Then intentionally point `scripts/preflight` at an incorrect expected commit in a temporary Git repository and observe a non-zero exit. This is non-destructive and proves commit drift is blocking.

