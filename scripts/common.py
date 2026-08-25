"""Shared, dependency-free security primitives for SBO helper scripts."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Iterable, Mapping

MAX_INPUT_BYTES = 256 * 1024
SECRET_NAME = re.compile(r"(SECRET|TOKEN|PASSWORD|PASSWD|API[_-]?KEY|PRIVATE[_-]?KEY|CREDENTIAL)", re.I)
REDACTIONS = (
    re.compile(r"(?i)(authorization\s*:\s*(?:bearer|basic)\s+)[^\s\"']+"),
    re.compile(r"(?i)((?:api[_-]?key|token|password|secret)\s*[=:]\s*)[^\s,;]+"),
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.S),
)

PROTECTED_EXACT = {
    "agents.md",
    "claude.md",
    "plan.md",
    "security.md",
    "status.md",
    "skill.md",
}


class SafetyError(ValueError):
    """Input or environment violates a fail-closed helper boundary."""


def _has_symlink_component(path: Path) -> bool:
    candidate = Path(path.anchor) if path.is_absolute() else Path.cwd()
    parts = path.parts[1:] if path.is_absolute() else path.parts
    for part in parts:
        candidate = candidate / part
        if candidate.exists() and candidate.is_symlink():
            return True
    return False


def regular_file(path_value: str | os.PathLike[str], *, root: Path | None = None, max_bytes: int = MAX_INPUT_BYTES) -> Path:
    raw = Path(path_value).expanduser()
    if _has_symlink_component(raw):
        raise SafetyError(f"symlinked path is not allowed: {raw}")
    path = raw.resolve(strict=True)
    if not path.is_file():
        raise SafetyError(f"expected a regular file: {path}")
    if path.stat().st_size > max_bytes:
        raise SafetyError(f"file exceeds {max_bytes} bytes: {path}")
    if root is not None and not path.is_relative_to(root.resolve(strict=True)):
        raise SafetyError(f"file escapes allowed root {root}: {path}")
    return path


def workspace_dir(path_value: str | os.PathLike[str]) -> Path:
    raw = Path(path_value).expanduser()
    if _has_symlink_component(raw):
        raise SafetyError(f"symlinked workspace is not allowed: {raw}")
    path = raw.resolve(strict=True)
    if not path.is_dir():
        raise SafetyError(f"workspace is not a directory: {path}")
    marker = path / ".git"
    if not marker.exists():
        raise SafetyError(f"workspace is not a Git worktree: {path}")
    if marker.is_symlink():
        raise SafetyError(f"symlinked Git metadata is not allowed: {marker}")
    return path


def bounded_child(workspace: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or "\x00" in relative:
        raise SafetyError(f"path must be relative and NUL-free: {relative!r}")
    raw = workspace / candidate
    if _has_symlink_component(raw):
        raise SafetyError(f"symlinked path is not allowed: {raw}")
    resolved = raw.resolve(strict=True)
    if not resolved.is_relative_to(workspace):
        raise SafetyError(f"path escapes workspace: {relative}")
    return resolved


def bounded_output(workspace: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute() or "\x00" in relative:
        raise SafetyError("output path must be relative and NUL-free")
    raw = workspace / candidate
    if _has_symlink_component(raw):
        raise SafetyError(f"symlinked output path is not allowed: {raw}")
    resolved = raw.resolve(strict=False)
    if not resolved.is_relative_to(workspace):
        raise SafetyError(f"output path escapes workspace: {relative}")
    return resolved


def executable(binary: str) -> str:
    if not binary or "\x00" in binary:
        raise SafetyError("binary name is empty or malformed")
    found = shutil.which(binary)
    if not found:
        raise SafetyError(f"required CLI executable was not found: {binary}")
    return found


def minimal_environment(pass_names: Iterable[str] = ()) -> dict[str, str]:
    base_names = {
        "PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP",
        "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_CONFIG_HOME",
        "LANG", "LC_ALL", "TERM", "COLORTERM", "CODEX_HOME", "ANTHROPIC_CONFIG_DIR",
    }
    requested = set(pass_names)
    for name in requested:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise SafetyError(f"invalid environment variable name: {name!r}")
        if SECRET_NAME.search(name):
            raise SafetyError(f"refusing to pass a secret-like environment variable: {name}")
    selected = base_names | requested
    return {name: value for name, value in os.environ.items() if name.upper() in {x.upper() for x in selected}}


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise SafetyError(f"file must be UTF-8 text: {path}") from exc


def load_json(path: Path) -> object:
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise SafetyError(f"malformed JSON in {path}: {exc}") from exc


def redact(text: str, limit: int = 32_000) -> tuple[str, bool]:
    value = text
    for pattern in REDACTIONS:
        value = pattern.sub(lambda match: (match.group(1) if match.lastindex else "") + "[REDACTED]", value)
    truncated = len(value) > limit
    if truncated:
        value = value[:limit] + "\n[OUTPUT TRUNCATED]"
    return value, truncated


def git(workspace: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(workspace), *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=False,
        timeout=30,
        env=minimal_environment(),
    )
    if completed.returncode != 0:
        message, _ = redact(completed.stderr, 4000)
        raise SafetyError(f"git {' '.join(args)} failed: {message.strip()}")
    return completed.stdout.strip()


def is_protected(path_value: str) -> bool:
    value = path_value.replace("\\", "/").lstrip("./")
    lower = value.lower()
    name = Path(lower).name
    if name in PROTECTED_EXACT:
        return True
    if lower.startswith(("schemas/", "references/", "agents/", "templates/")):
        return True
    if lower.startswith("scripts/verify") or lower.startswith("scripts/gate") or lower.startswith("scripts/preflight"):
        return True
    if lower.startswith("tests/") and "invariant" in name:
        return True
    return any(term in lower for term in ("deployment-policy", "security-policy", "security_verify", "security-verify"))


R3_FEATURES = {"mcp", "agent-tools", "deployment", "docker-control", "root", "system-privilege", "credentials", "identity", "security-tooling", "destructive-remote", "control-plane", "recovery-control-plane"}
R2_FEATURES = {"authentication", "secrets", "private-data", "persistent-data", "external-write", "public-backend", "authorization"}


def classify_risk(features: Iterable[str], *, disposable: bool = False) -> str:
    values = {value.strip().lower() for value in features}
    unknown = values - R3_FEATURES - R2_FEATURES - {"standard"}
    if unknown:
        raise SafetyError(f"unknown risk features: {', '.join(sorted(unknown))}")
    if values & R3_FEATURES:
        return "R3"
    if values & R2_FEATURES:
        return "R2"
    if disposable and not values:
        return "R0"
    return "R1"


def json_print(value: Mapping[str, object]) -> None:
    print(json.dumps(value, sort_keys=True, separators=(",", ":")))
