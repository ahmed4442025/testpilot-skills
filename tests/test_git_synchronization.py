"""Use a disposable bare repository and two real clones. No network or user profile writes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HELPER = Path(__file__).resolve().parents[1] / "skills/tp-sync-git/scripts/inspect-git-sync.py"


@unittest.skipUnless(shutil.which("git"), "Git is unavailable")
class GitSynchronization(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        # Prevent ambient checkout and Git configurations from touching any real repository.
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
            GIT_AUTHOR_NAME="Tester", GIT_AUTHOR_EMAIL="tester@example.invalid",
            GIT_COMMITTER_NAME="Tester", GIT_COMMITTER_EMAIL="tester@example.invalid",
        )
        self.left, self.right = self.root / "tester one", self.root / "tester two"
        self.git(self.root, "init", "--bare", "-b", "main", "origin.git")
        self.git(self.root, "clone", "origin.git", self.left.name)
        self.commit(self.left, "orders.md", "3")
        self.git(self.left, "push", "-u", "origin", "main")
        self.git(self.root, "clone", "origin.git", self.right.name)

    def git(self, cwd, *arguments, expected=0):
        result = subprocess.run(["git", *arguments], cwd=cwd, env=self.env, capture_output=True)
        if arguments[0] == "clone" and b"NtCreateDirectoryObject" in result.stderr:
            self.skipTest("Windows sandbox blocks MSYS local Git transport. Run in an unrestricted test environment.")
        self.assertEqual(result.returncode, expected, result)
        return result.stdout.decode("utf-8").strip()

    def commit(self, cwd, name, body):
        (cwd / name).write_text(body, encoding="utf-8")
        self.git(cwd, "add", "--", name)
        self.git(cwd, "commit", "-m", "Document " + name, "--", name)

    def inspect(self, *args, success=True):
        p = subprocess.run(
            [sys.executable, str(HELPER), str(self.right), *args],
            cwd=self.root, env=self.env, capture_output=True,
        )
        if not success:
            self.assertEqual(p.returncode, 1, p)
            self.assertIn("error", json.loads(p.stderr))
            return
        self.assertEqual(p.returncode, 0, p)
        return json.loads(p.stdout)

    def advance(self, name="orders.md", body="5"):
        self.commit(self.left, name, body)
        self.git(self.left, "push")
        self.git(self.right, "fetch", "origin")

    def test_fast_forward_rechecks_reviewed_target_and_dirty_files(self):
        self.advance()
        before = self.inspect()
        self.assertEqual(before["state"], "behind")
        self.inspect("--fast-forward", before["head"], success=False)
        self.assertEqual(self.inspect(), before)
        local = self.right / "orders.md"
        local.write_text("unpublished", encoding="utf-8")
        self.inspect("--fast-forward", before["upstream"], success=False)
        self.assertEqual(local.read_text(), "unpublished")
        local.write_text("3", encoding="utf-8")
        after = self.inspect("--fast-forward", before["upstream"])
        self.assertEqual(after["state"], "current")
        self.assertEqual(after["head"], before["upstream"])
        self.assertEqual(local.read_text(), "5")

    def test_merge_disjoint_edits_and_review_outgoing_scope(self):
        self.advance("crm.md", "CRM")
        self.commit(self.right, "mobile tester.md", "Mobile")
        self.assertTrue(self.inspect("--preview-merge")["merge_clean"])
        self.git(self.right, "merge", "--no-ff", "--no-edit", "origin/main")
        self.assertEqual((self.right / "crm.md").read_text(), "CRM")
        self.assertEqual((self.right / "mobile tester.md").read_text(), "Mobile")
        self.inspect("--check-outgoing", "orders.md", success=False)
        reviewed = self.inspect("--check-outgoing", "mobile tester.md", "--check-outgoing", "crm.md")
        self.assertTrue(reviewed["scope_matches"])
        self.git(self.right, "push", "origin", reviewed["head"] + ":refs/heads/main")
        self.git(self.left, "pull", "--ff-only")
        self.assertEqual((self.left / "mobile tester.md").read_text(), "Mobile")

    def test_divergent_rule_needs_human_decision(self):
        self.advance()
        self.commit(self.right, "orders.md", "4")
        before = self.inspect()
        self.assertEqual(before["state"], "diverged")
        preview = self.inspect("--preview-merge")
        self.assertFalse(preview["merge_clean"])
        self.assertIn("orders.md", preview["conflict_paths"])
        self.inspect("--fast-forward", before["upstream"], success=False)
        self.assertEqual(before, self.inspect())
        self.git(self.right, "merge", "--no-edit", "origin/main", expected=1)
        conflict = self.inspect()
        self.assertIn("merge", conflict["operations"])
        self.assertIn("UU orders.md", conflict["changes"])
        self.inspect("--check-outgoing", "orders.md", success=False)
        self.assertEqual(conflict, self.inspect())

    def test_transient_and_renamed_paths_require_review(self):
        self.commit(self.right, "notes.md", "draft")
        self.git(self.right, "mv", "notes.md", "approved.md")
        self.git(self.right, "commit", "-m", "Rename draft")
        self.inspect("--check-outgoing", "approved.md", success=False)
        info = self.inspect("--check-outgoing", "notes.md", "--check-outgoing", "approved.md")
        self.assertEqual(info["outgoing_paths"], ["approved.md", "notes.md"])

    def test_ignored_data_is_preserved(self):
        self.advance("local-only.txt", "published")
        (self.right / ".git/info/exclude").write_text("local-only.txt\n")
        private = self.right / "local-only.txt"
        private.write_text("local")
        info = self.inspect()
        self.inspect("--fast-forward", info["upstream"], success=False)
        self.assertEqual(private.read_text(), "local")


if __name__ == "__main__":
    unittest.main()
