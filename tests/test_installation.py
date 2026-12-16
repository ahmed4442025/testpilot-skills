"""Verify a local release against isolated Codex homes and a disposable product."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "اختبار profile"
        self.skills = self.home / "skills"
        self.script = ROOT / "installation/manage-testpilot.py"

    def invoke(self, action, *options, success=True):
        result = subprocess.run(
            [sys.executable, str(self.script), action, "--codex-home", str(self.home), *options],
            capture_output=True)
        self.assertEqual(result.returncode == 0, success, result)
        return result.stdout

    def test_unowned_or_edited_skills_stop_before_mutations(self):
        conflict = self.skills / "tp-analyze-change-impact/SKILL.md"
        conflict.parent.mkdir(parents=True)
        conflict.write_bytes(b"my own skill")
        self.invoke("install", success=False)
        self.assertEqual(list(self.skills.iterdir()), [conflict.parent])
        self.assertEqual(conflict.read_bytes(), b"my own skill")
        conflict.parent.rename(self.skills / "other-skill")
        self.invoke("install")
        conflict.write_bytes(b"tester edits")
        self.invoke("update", success=False)
        self.invoke("uninstall", success=False)
        self.assertEqual(conflict.read_bytes(), b"tester edits")
        self.assertTrue((self.skills / "tp-init/SKILL.md").is_file())

    def test_preview_and_upgrade_from_a_different_checkout(self):
        self.invoke("install", "--dry-run")
        self.assertFalse(self.home.exists())
        self.invoke("install")
        copy = self.root / "new release"
        for name in ("skills", "installation"):
            shutil.copytree(ROOT / name, copy / name)
        (copy / "VERSION").write_text("1.0.1")
        self.script = copy / "installation/manage-testpilot.py"
        path = Path("skills/tp-workspace-helper/SKILL.md")
        previous = (self.home / path).read_bytes()
        (copy / path).write_bytes(previous + b"\nAn updated instruction.\n")
        self.invoke("update", "--dry-run")
        self.assertEqual((self.home / path).read_bytes(), previous)
        self.invoke("update")
        self.assertEqual((self.home / path).read_bytes(), (copy / path).read_bytes())
        backup = next(self.home.glob("testpilot-backup-*"))
        self.assertEqual((backup / "tp-workspace-helper/SKILL.md").read_bytes(), previous)
        self.assertIn(b"Already", self.invoke("update"))

    def test_clean_profile_round_trip(self):
        unrelated = self.skills / "qa-example/SKILL.md"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_bytes(b"keep")
        self.invoke("install")
        self.assertIn(b"Already", self.invoke("install"))
        config = json.loads((self.home / "testpilot-installation.json").read_bytes())
        installed = set(config["skills"])
        self.assertEqual(len(installed), 11)
        self.assertEqual(installed, {p.name for p in (ROOT / "skills").glob("tp-*")})
        project = self.root / "tester workspace"

        def launch(skill, script, *args):
            cli = self.skills / ("tp-" + skill) / "scripts" / (script + ".py")
            return subprocess.run([sys.executable, str(cli), *map(str, args)],
                                  capture_output=True, check=True).stdout

        launch("init", "initialize-workspace", project, "--app", "customer", "--app", "crm")
        instructions = (project / "AGENTS.md").read_text(encoding="utf-8")
        for skill in installed:
            self.assertIn(skill, instructions)
            self.assertTrue((self.skills / skill / "SKILL.md").exists())
        source = self.root / "sample.json"
        source.write_text(json.dumps({"item": [{"request": "https://example.test/orders"}]}))
        output = launch("sync-postman-collection", "sync-postman-collection", source, "--workspace", project)
        self.assertEqual(json.loads(output)["added"], 1)
        launch("review-project-knowledge", "check-knowledge-integrity", project)
        self.invoke("uninstall")
        self.assertEqual(list(self.skills.iterdir()), [unrelated.parent])
        self.assertEqual(unrelated.read_bytes(), b"keep")
        self.assertTrue((project / "api/INDEX.md").is_file())
        self.assertIn(b"Already", self.invoke("uninstall"))

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell Core unavailable")
    def test_powershell_wrappers_use_selected_home(self):
        for action in ["install", "update", "uninstall"]:
            wrapper = ROOT / "installation" / f"{action}-testpilot.ps1"
            proc = subprocess.run(["pwsh", "-NoProfile", "-File", str(wrapper), "-CodexHome", str(self.home)],
                                  capture_output=True)
            self.assertEqual(proc.returncode, 0, proc)
            self.assertEqual((self.skills / "tp-init/SKILL.md").is_file(), action != "uninstall")
