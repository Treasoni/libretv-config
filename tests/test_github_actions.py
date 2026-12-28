"""Exercise the installed workflow's shell steps in a real Git checkout."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "templates/starter/ai/scripts"))
import rulesync_tool
from bash_runtime import find_bash

WORKFLOW = ".github/workflows/atk-ci.yml"
SETUP = ".github/actions/atk-project-setup/action.yml"


class GitHubActionsTests(unittest.TestCase):
    def test_workflow_contract(self) -> None:
        template = ROOT / "templates/github-actions"
        workflow = (template / "atk-ci.yml").read_text(encoding="utf-8")
        for event in ("pull_request", "workflow_dispatch", "push"):
            self.assertIn(f"\n  {event}:\n", workflow)
        self.assertIn("github.ref_name == github.event.repository.default_branch", workflow)
        self.assertIn("needs: security", workflow)
        self.assertNotIn("pull_request_target", workflow)
        self.assertIn("contents: read", workflow)
        self.assertNotIn(": write", workflow)
        self.assertEqual(workflow.count("persist-credentials: false"), workflow.count("actions/checkout@"))
        self.assertIn("run: bash .ai/ci/security/audit-secrets.sh --project\n", workflow)
        self.assertIn("uses: ./.github/actions/atk-project-setup", workflow)
        self.assertEqual(workflow.count("if: steps.project.outputs.enabled == 'true'"), 2)
        self.assertIn("run: python3 .ai/agent.py verify\n", workflow)
        for path in template.rglob("*.yml"):
            for action in re.findall(r"uses: (\S+)", path.read_text(encoding="utf-8")):
                if not action.startswith("./"):
                    self.assertRegex(action, r"^[^@]+@[0-9a-f]{40}$", path)

    def test_fresh_checkout_drift_and_opt_in(self) -> None:
        try:
            rulesync_tool.resolve(download=False)
        except FileNotFoundError:
            if os.environ.get("GITHUB_ACTIONS") == "true":
                self.fail("CI must provision the verified Rulesync cache before starter tests")
            self.skipTest("Verified Rulesync cache required")

        tmp = tempfile.TemporaryDirectory(prefix="CI integration ")
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        project = base / "original"
        clone = base / "fresh checkout"
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "CI_PYTHON": Path(sys.executable).as_posix(), "PYTHONUTF8": "1",
               "GITHUB_OUTPUT": (base / "output").as_posix(),
               "GITHUB_STEP_SUMMARY": (base / "summary").as_posix()}

        def execute(cwd: Path, *args: str, ok: bool = True) -> str:
            result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8")
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode == 0, ok, output)
            return output

        execute(base, sys.executable, "-B", str(ROOT / "scripts/install.py"), "init", "--offline",
                "--target", str(project), "--with-github-actions", "--apply", "--yes")
        execute(project, "git", "init", "-q", "-b", "trunk")
        execute(project, "git", "add", ".")
        execute(project, "git", "-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                "commit", "-qm", "Install CI")
        execute(base, "git", "clone", "-q", "--no-hardlinks", str(project), str(clone))
        workflow = (clone / WORKFLOW).read_text(encoding="utf-8")
        # Use the shipped Bash bodies without adding a YAML parser dependency.
        blocks = re.findall(r"^        run: \|\n((?:          .*\n)+)", workflow, re.MULTILINE)

        def shell_step(marker: str, *, ok: bool = True) -> str:
            body, = [textwrap.dedent(block) for block in blocks if marker in block]
            body = body.replace("python3 .ai/agent.py", '"$CI_PYTHON" .ai/agent.py')
            return execute(clone, find_bash() or "bash", "-e", "-c", body, ok=ok)

        shell_step("git status")
        route = clone / ".ai/workflows/shared-assets/routing.yaml"
        route.write_text(route.read_text(encoding="utf-8").replace("Review and", "Inspect and"), encoding="utf-8")
        execute(clone, "git", "add", ".")
        execute(clone, "git", "-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                "commit", "-qm", "Forget to regenerate routing table")
        self.assertIn(".ai/guides/workflow-routing.md", shell_step("git status", ok=False))
        execute(clone, "git", "add", ".")
        execute(clone, "git", "-c", "user.name=CI", "-c", "user.email=ci@example.invalid",
                "commit", "-qm", "Include the regenerated table")
        shell_step("git status")
        (clone / "untracked.txt").write_text("do not print this content", encoding="utf-8")
        output = shell_step("git status", ok=False)
        self.assertIn("untracked.txt", output)
        self.assertNotIn("do not print this content", output)

        verification = clone / ".ai/verification.json"
        verify = (sys.executable, ".ai/agent.py", "verify")
        setup = clone / SETUP
        setup.parent.mkdir(parents=True)
        setup.touch()
        shell_step("GITHUB_OUTPUT")
        self.assertIn("enabled=true", (base / "output").read_text(encoding="utf-8"))
        self.assertIn("No checks configured", execute(clone, *verify, ok=False))
        (base / "output").write_text("", encoding="utf-8")
        setup.unlink()
        example = clone / ".ai/ci/examples/python"
        shutil.copyfile(example / "verification.json", verification)
        shell_step("GITHUB_OUTPUT")
        self.assertFalse((base / "output").read_bytes())
        self.assertIn("项目检查未运行", (base / "summary").read_text(encoding="utf-8"))
        shutil.copyfile(example / "action.yml", setup)
        tests = clone / "tests"
        tests.mkdir()
        test = tests / "test_example.py"
        test.write_text("import unittest\nclass Example(unittest.TestCase):\n    def test_ok(self): pass\n",
                        encoding="utf-8")
        self.assertIn("[PASS] python-tests", execute(clone, *verify))
        test.write_text("raise RuntimeError('test failure')\n", encoding="utf-8")
        self.assertIn("[FAIL] python-tests", execute(clone, *verify, ok=False))
