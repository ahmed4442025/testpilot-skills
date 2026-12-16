"""Behavioral fixtures for the workspace Markdown integrity checker."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = (Path(__file__).resolve().parents[1] / "skills" / "tp-review-project-knowledge"
           / "scripts" / "check-knowledge-integrity.py")


class KnowledgeReviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "تجربة project"
        self.write("PROJECT.md", "# Project")

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def review(self, expected):
        process = subprocess.run([sys.executable, "-X", "utf8", str(CHECKER), str(self.root)],
                                 capture_output=True, encoding="utf-8")
        self.assertEqual(process.returncode, expected, process.stderr + process.stdout)
        return process.stdout

    def test_traces_rules_across_apps_with_examples_and_history_excluded(self):
        self.write("business/orders.md", "### BR-ORD-003\nActive orders")
        self.write("applications/customer/orders/count-screen.md",
                   "[Rule](../../../business/orders.md#br-ord-003)\n"
                   "![Limit](screenshots/customer%20limit.png)\n"
                   "[API](../../../api/endpoints/orders/endpoint.md)\n"
                   "[More](https://example.invalid/missing)\n"
                   "`[sample](missing.md)`\n```md\n### BR-ORD-003\n[example](missing.md)\n```")
        self.write("applications/customer/orders/screenshots/customer limit.png", "")
        self.write("api/endpoints/orders/endpoint.md", "## API-ORD-003")
        self.write("testing/test-cases/active-limit.md",
                   "### TC-ORD-001\n[BR-ORD-003](../../business/orders.md#br-ord-003)")
        for name in ("testing/test-runs/old.md", "business/archive/orders.md",
                     "api/endpoints/orders/postman-evidence.md", "api/collections/untrusted.md",
                     "api/diffs/old.md", "exchange/received/report.md", "source/readme.md"):
            self.write(name, "").write_bytes(b"\xff\xfe")
        self.review(0)

    def test_reports_files_and_lines_for_missing_image_anchor_and_duplicate(self):
        self.write("business/orders.md", "## BR-ORD-003")
        self.write("knowledge/orders.md", "# Findings\n### BR-ORD-003")
        self.write("testing/bugs/orders.md", "![Proof](missing.png)\n"
                   "[Rule](../../business/orders.md#br-ord-008)")
        result = self.review(1)
        self.assertIn("testing/bugs/orders.md:1 missing missing.png", result)
        self.assertIn("testing/bugs/orders.md:2 missing ID anchor #br-ord-008", result)
        self.assertIn("knowledge/orders.md:2 duplicate BR-ORD-003", result)
        self.assertIn("business/orders.md:1", result)

    def test_rejects_reference_outside_workspace(self):
        self.write("PROJECT.md", "[Elsewhere](%2e%2e/another-project.md)")
        self.assertIn("unsafe local target", self.review(1))

    def test_implementation_and_conflict_links_need_exact_id_headings(self):
        self.write("knowledge/orders.md", "### IMP-ORD-001\n### CONFLICT-ORD-002 Reopened")
        self.write("PROJECT.md", "[Observation](knowledge/orders.md#imp-ord-001)\n"
                   "[Conflict](knowledge/orders.md#conflict-ord-002)")
        result = self.review(1)
        self.assertIn("missing ID anchor #conflict-ord-002", result)
        self.assertNotIn("missing ID anchor #imp-ord-001", result)

    def test_requires_a_project(self):
        self.root = self.root / "empty"
        self.root.mkdir()
        self.review(2)


if __name__ == "__main__":
    unittest.main()
