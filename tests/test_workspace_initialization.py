"""Exercise the public CLI in isolated workspaces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/tp-init/scripts/initialize-workspace.py"


class InitializationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "Test Project"
        self.config = self.root / ".testpilot/workspace-config.yaml"

    def execute(self, *args, success=True):
        outcome = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root), *args], capture_output=True
        )
        self.assertEqual(success, outcome.returncode == 0, outcome)
        return outcome.stdout

    def snapshot(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_minimal_setup_is_reentrant(self):
        self.execute()
        initial = self.snapshot()
        self.assertEqual(json.loads(self.config.read_bytes())["project"]["name"], "Test Project")
        self.assertFalse((self.root / ".git").exists())
        self.assertEqual(self.execute(), b"")
        self.assertEqual(self.snapshot(), initial)

    def test_multiple_apps_and_arabic_name(self):
        self.execute("--name", "توصيل", "--app", "customer-mobile:mobile:Flutter", "--backend", "Laravel")
        self.execute("--app", "crm:web", "--app", "driver", "--app", "vendor", "--app", "support")
        data = json.loads(self.config.read_bytes())
        self.assertEqual(len(data["applications"]), 5)
        self.assertEqual(data["applications"][0]["technology"], "Flutter")
        self.assertEqual(data["backend"]["technology"], "Laravel")
        self.assertEqual(data["project"]["name"], "توصيل")
        index = (self.root / "PROJECT.md").read_text(encoding="utf-8")
        for app in data["applications"]:
            path = f"applications/{app['name']}/APP.md"
            self.assertTrue((self.root / path).is_file())
            self.assertIn(path, index)

    def test_preserves_existing_files_and_team_instructions(self):
        self.root.mkdir()
        custom = b"Team rules\r\nKeep all\r\n"
        for path in ["AGENTS.md", ".gitignore", "PROJECT.md"]:
            (self.root / path).write_bytes(custom)
        existing = self.root / "applications/crm/APP.md"
        existing.parent.mkdir(parents=True)
        existing.write_bytes(custom)
        self.execute("--app", "crm")
        agents = self.root / "AGENTS.md"
        agents.write_bytes(agents.read_bytes() + b"Team footer")
        config = json.loads(self.config.read_bytes())
        config["testpilot"]["workspace_version"] = "0.9.0"
        config["git"]["enabled"] = False
        config["extra"] = {"custom": 23}
        self.config.write_text(json.dumps(config), encoding="utf-8")
        self.execute(success=False)
        self.execute("--upgrade")
        updated = json.loads(self.config.read_bytes())
        self.assertFalse(updated["git"]["enabled"])
        self.assertEqual(updated["extra"], config["extra"])
        self.assertEqual(updated["testpilot"]["workspace_version"], "1.0.0")
        self.assertTrue(agents.read_bytes().startswith(custom))
        self.assertTrue(agents.read_bytes().endswith(b"Team footer"))
        self.assertTrue((self.root / ".gitignore").read_bytes().startswith(custom))
        self.assertTrue((self.root / "PROJECT.md").read_bytes().startswith(custom))
        self.assertEqual(existing.read_bytes(), custom)

    def test_invalid_spec_or_conflict_never_clobbers_files(self):
        self.execute("--app", "crm:web", "--backend", "Laravel")
        initial = self.snapshot()
        for spec in ["../outside", "NUL", "lpt2", "crm:desktop", r"bad\slug", "x:y:z:m"]:
            self.execute("--app", spec, success=False)
        self.execute("--backend", "Node", success=False)
        self.assertEqual(self.snapshot(), initial)

    def test_local_edits_inside_managed_block_stop_upgrade(self):
        self.execute()
        agents = self.root / "AGENTS.md"
        agents.write_bytes(agents.read_bytes().replace(b"tp-sync-git", b"custom"))
        before = self.snapshot()
        self.execute("--upgrade", "--app", "crm", success=False)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "applications/crm").exists())

    def test_hardlinked_file_rejected(self):
        self.root.mkdir()
        external = self.root.parent / "outside.md"
        external.write_bytes(b"private")
        try:
            (self.root / "PROJECT.md").hardlink_to(external)
        except PermissionError:
            self.skipTest("The sandbox blocks hardlink creation")
        self.execute(success=False)
        self.assertEqual(external.read_bytes(), b"private")
        self.assertFalse(self.config.exists())

    def test_unknown_existing_config_is_protected(self):
        self.config.parent.mkdir(parents=True)
        original = b"name: original\n"
        self.config.write_bytes(original)
        self.execute("--upgrade", success=False)
        self.assertEqual(self.snapshot(), {self.config: original})


if __name__ == "__main__":
    unittest.main()
