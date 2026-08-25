from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from common import SafetyError, classify_risk, is_protected, regular_file  # noqa: E402


def run_script(name: str, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / name), *args], cwd=cwd or ROOT,
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False,
    )


class RepoFixture:
    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, shell=False)
        (self.root / "seed.txt").write_text("seed\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", "seed.txt"], check=True, shell=False)
        subprocess.run([
            "git", "-C", str(self.root), "-c", "user.name=Test",
            "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "seed",
        ], check=True, shell=False)
        self.head = subprocess.check_output(["git", "-C", str(self.root), "rev-parse", "HEAD"], text=True).strip()
        self.packet_dir = Path(self.temp.name) / "packets"
        self.packet_dir.mkdir()
        self.packet = self.packet_dir / "phase.md"
        self.packet.write_text("Phase: test\nAllowed paths: seed.txt\n", encoding="utf-8")
        return self

    def __exit__(self, *_):
        self.temp.cleanup()


class WorkerAdapterTests(unittest.TestCase):
    def dry_run(self, script: str, mode: str, fixture: RepoFixture) -> dict:
        result = run_script(
            script, "--mode", mode, "--workspace", str(fixture.root),
            "--packet", str(fixture.packet), "--packet-root", str(fixture.packet_dir), "--dry-run",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_commands_are_argument_vectors(self):
        with RepoFixture() as fixture:
            for script in ("codex-worker", "claude-worker"):
                value = self.dry_run(script, "implementation", fixture)
                self.assertIsInstance(value["command"], list)
                self.assertFalse(value["shell"])

    def test_codex_review_is_read_only(self):
        with RepoFixture() as fixture:
            value = self.dry_run("codex-worker", "review", fixture)
            index = value["command"].index("--sandbox")
            self.assertEqual(value["command"][index + 1], "read-only")
            self.assertNotIn("danger-full-access", value["command"])
            self.assertIn("--ignore-user-config", value["command"])
            approval = value["command"].index("--ask-for-approval")
            self.assertEqual(value["command"][approval + 1], "never")

    def test_claude_review_disallows_write_tools(self):
        with RepoFixture() as fixture:
            value = self.dry_run("claude-worker", "review", fixture)
            tools = value["command"][value["command"].index("--tools") + 1].split(",")
            self.assertNotIn("Edit", tools)
            self.assertNotIn("Write", tools)
            self.assertNotIn("Bash", tools)
            self.assertIn("--bare", value["command"])
            self.assertNotIn("--dangerously-skip-permissions", value["command"])
            allowed = value["command"][value["command"].index("--allowedTools") + 1].split(",")
            self.assertEqual(tools, allowed)

    def test_implementation_never_uses_permission_bypass(self):
        with RepoFixture() as fixture:
            for script in ("codex-worker", "claude-worker"):
                command = self.dry_run(script, "implementation", fixture)["command"]
                joined = " ".join(command)
                self.assertNotIn("dangerously", joined)
                self.assertNotIn("bypassPermissions", joined)

    def test_missing_binary_fails_clearly(self):
        with RepoFixture() as fixture:
            result = run_script(
                "codex-worker", "--mode", "review", "--workspace", str(fixture.root),
                "--packet", str(fixture.packet), "--binary", "definitely-not-an-sbo-binary",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("was not found", result.stderr)

    def test_rejects_packet_outside_declared_root(self):
        with RepoFixture() as fixture:
            other = Path(fixture.temp.name) / "other"
            other.mkdir()
            result = run_script(
                "codex-worker", "--mode", "review", "--workspace", str(fixture.root),
                "--packet", str(fixture.packet), "--packet-root", str(other), "--dry-run",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("escapes allowed root", result.stderr)

    def test_shell_metacharacters_remain_one_argument(self):
        with RepoFixture() as fixture:
            unusual = Path(fixture.temp.name) / "repo & harmless"
            subprocess.run(["git", "clone", "-q", str(fixture.root), str(unusual)], check=True, shell=False)
            value = self.dry_run("codex-worker", "review", type("F", (), {"root": unusual, "packet": fixture.packet, "packet_dir": fixture.packet_dir})())
            command = value["command"]
            self.assertIn(str(unusual.resolve()), command)
            self.assertFalse(value["shell"])


class GateTests(unittest.TestCase):
    def make_config(self, fixture: RepoFixture, checks: list[dict]) -> Path:
        path = fixture.root / "gates.json"
        path.write_text(json.dumps({"version": 1, "checks": checks}), encoding="utf-8")
        return path

    @staticmethod
    def command(exit_code: int) -> list[str]:
        return [sys.executable, "-c", f"raise SystemExit({exit_code})"]

    def test_required_failure_blocks(self):
        with RepoFixture() as fixture:
            config = self.make_config(fixture, [{"id": "required", "command": self.command(7), "required": True}])
            result = run_script("gate", "--workspace", str(fixture.root), "--config", str(config))
            self.assertEqual(result.returncode, 1, result.stderr)
            evidence = json.loads(result.stdout)
            self.assertEqual(evidence["status"], "failed")
            self.assertFalse(evidence["all_green"])

    def test_optional_failure_is_not_green(self):
        with RepoFixture() as fixture:
            config = self.make_config(fixture, [{"id": "optional", "command": self.command(9), "required": False}])
            result = run_script("gate", "--workspace", str(fixture.root), "--config", str(config))
            self.assertEqual(result.returncode, 0, result.stderr)
            evidence = json.loads(result.stdout)
            self.assertEqual(evidence["status"], "pass_with_optional_failures")
            self.assertFalse(evidence["all_green"])
            self.assertFalse(evidence["checks"][0]["passed"])

    def test_expected_commit_mismatch_blocks(self):
        with RepoFixture() as fixture:
            config = self.make_config(fixture, [{"id": "would-pass", "command": self.command(0), "required": True}])
            wrong = "0" * 40 if fixture.head != "0" * 40 else "1" * 40
            result = run_script("gate", "--workspace", str(fixture.root), "--config", str(config), "--expected-commit", wrong)
            self.assertEqual(result.returncode, 3, result.stderr)
            evidence = json.loads(result.stdout)
            self.assertEqual(evidence["reason"], "expected_commit_mismatch")
            self.assertEqual(evidence["checks"], [])

    def test_malformed_and_missing_configuration_fail_closed(self):
        with RepoFixture() as fixture:
            missing = run_script("gate", "--workspace", str(fixture.root), "--config", str(fixture.root / "missing.json"))
            self.assertEqual(missing.returncode, 2)
            malformed = fixture.root / "bad.json"
            malformed.write_text("not json", encoding="utf-8")
            bad = run_script("gate", "--workspace", str(fixture.root), "--config", str(malformed))
            self.assertEqual(bad.returncode, 2)

    def test_gate_rejects_shell_string(self):
        with RepoFixture() as fixture:
            config = self.make_config(fixture, [{"id": "unsafe", "command": "echo pass && do-bad", "required": True}])
            result = run_script("gate", "--workspace", str(fixture.root), "--config", str(config))
            self.assertEqual(result.returncode, 2)
            self.assertIn("argument array", result.stderr)

    def test_gate_rejects_output_path_escape(self):
        with RepoFixture() as fixture:
            config = self.make_config(fixture, [{"id": "pass", "command": self.command(0), "required": True}])
            result = run_script("gate", "--workspace", str(fixture.root), "--config", str(config), "--output", "../evidence.json")
            self.assertEqual(result.returncode, 2)
            self.assertIn("escapes workspace", result.stderr)


class PolicyAndContractTests(unittest.TestCase):
    def test_protected_paths(self):
        protected = [
            "AGENTS.md", "nested/CLAUDE.md", "PLAN.md", "SECURITY.md", "STATUS.md", "SKILL.md",
            "scripts/verify.sh", "scripts/gate", "references/mcp-security.md", "schemas/review-result.schema.json",
            "tests/test_invariant_auth.py", "deployment-policy/policy.yml",
        ]
        for path in protected:
            self.assertTrue(is_protected(path), path)
        self.assertFalse(is_protected("src/service.py"))
        self.assertFalse(is_protected("tests/test_new_feature.py"), "workers must be able to add ordinary tests")

    def test_risk_tier_examples(self):
        self.assertEqual(classify_risk([], disposable=True), "R0")
        self.assertEqual(classify_risk(["standard"]), "R1")
        self.assertEqual(classify_risk(["authentication"]), "R2")
        self.assertEqual(classify_risk(["mcp"]), "R3")
        self.assertEqual(classify_risk(["private-data", "deployment"]), "R3")

    def test_unknown_risk_feature_fails_closed(self):
        with self.assertRaises(SafetyError):
            classify_risk(["probably-safe-magic"])

    def test_sitrep_contract(self):
        template = (ROOT / "templates" / "SITREP.example.md").read_text(encoding="utf-8")
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Not authoritative project state", template)
        self.assertIn("STATUS.md and verification output are authoritative", template)
        self.assertIn("SITREP.md", ignore)
        self.assertIn("overwrite `SITREP.md`", skill)
        self.assertIn("`SITREP.md` is never agent context", skill)

    def test_worker_schema_marks_claims_informational(self):
        schema = json.loads((ROOT / "schemas" / "worker-result.schema.json").read_text(encoding="utf-8"))
        self.assertIn("Informational", schema["properties"]["tests_claimed"]["description"])
        self.assertIn("tests_claimed", schema["required"])
        self.assertFalse(schema["additionalProperties"])

    def test_review_schema_verdict_is_consistent(self):
        schema = json.loads((ROOT / "schemas" / "review-result.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["verdict"]["enum"], ["pass", "block"])
        self.assertEqual(len(schema["allOf"]), 2)

    def test_skill_requires_all_completion_gates(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        required = ("code, acceptance, tests, verifier, review, security, required drill, deployment/probe if relevant, and STATUS reconciliation")
        self.assertIn(required, skill)
        self.assertIn("update STATUS last", skill)

    def test_schema_files_are_valid_json_schema_shapes(self):
        for path in (ROOT / "schemas").glob("*.json"):
            schema = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
            self.assertEqual(schema["type"], "object")
            self.assertIsInstance(schema["required"], list)
            self.assertFalse(schema["additionalProperties"])


if __name__ == "__main__":
    unittest.main()
