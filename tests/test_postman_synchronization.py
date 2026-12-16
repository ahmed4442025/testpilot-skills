"""End-to-end imports in isolated synthetic workspaces."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / "skills/tp-sync-postman-collection"
          / "scripts/sync-postman-collection.py")


def item(route="/orders", body=None, response=None, server="https://example.test"):
    return {
        "request": {"method": "post", "url": server + route,
                    "body": {"mode": "raw", "raw": json.dumps(body or {})}},
        "response": [] if response is None else [{"code": 201, "body": json.dumps(response)}],
    }


class PostmanSynchronization(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "raw-export.json"
        self.workspace = Path(folder.name) / "معرفة tester"
        self.workspace.mkdir()
        self.api = self.workspace / "api"

    def run_import(self, items, *options, invalid=False):
        self.source.write_text(json.dumps({"item": items}), encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPT), str(self.source),
                               "--workspace", str(self.workspace), *options],
                              capture_output=True, text=True)
        if invalid:
            self.assertNotEqual(proc.returncode, 0)
            return proc.stderr
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def snapshot(self):
        return {p: p.read_bytes() for p in self.workspace.rglob("*") if p.is_file()}

    def state(self):
        return json.loads((self.api / "manifest.json").read_text(encoding="utf-8"))["endpoints"]

    def test_partial_imports_accumulate_and_preserve_manual_notes(self):
        first = item(body={"email": "someone@example.test"}, response={"items": [{"order": 3}]})
        self.assertEqual(self.run_import([first, item("/other")])["added"], 2)
        initial = self.state()
        key = next(k for k in initial if initial[k]["route"] == "/orders")
        endpoint = self.api / initial[key]["directory"]
        notes = endpoint / "endpoint.md"
        notes.write_text("Local tester notes", encoding="utf-8")
        index = self.api / "INDEX.md"
        with index.open("a", encoding="utf-8") as fp:
            fp.write("Keep my notes\n")
        new = item(body={"voucher": "TEST"}, response={"items": [{"order": "three"}]})
        result = self.run_import([new, item("/payments")])
        self.assertEqual((result["added"], result["updated"], result["preserved"]), (1, 1, 1))
        self.assertGreater(result["review"], 0)
        self.assertTrue((self.workspace / result["diff"]).exists())
        self.assertEqual(notes.read_text(), "Local tester notes")
        self.assertIn("Keep my notes", index.read_text(encoding="utf-8"))
        current = self.state()[key]
        self.assertEqual(len(current["responses"]), 2)
        self.assertEqual(len(current["requests"]), 2)
        self.assertEqual(current["facts"]["response.201.body.items[].order"], ["integer", "string"])
        self.assertIn("request.body.raw.email", current["facts"])
        self.assertIn("request.body.raw.voucher", current["facts"])
        self.assertEqual(self.run_import([first])["unchanged"], 1)
        self.assertEqual(len(self.state()), 3)

    def test_duplicate_ignores_order_and_scalar_values(self):
        self.run_import([item(body={"a": 1, "b": True}), item("/products")])
        before = self.snapshot()
        result = self.run_import([item("/products"), item(body={"b": False, "a": 2})])
        self.assertTrue(result["duplicate"])
        self.assertEqual(before, self.snapshot())

    def test_hosts_and_methods_do_not_collide(self):
        alternate = item()
        alternate["request"]["method"] = "get"
        other = item(server="{{otherBase}}")
        result = self.run_import([item(), other, alternate])
        self.assertEqual(result["total"], 3)
        nested = {"item": [{"request": {"method": "POST", "url": {
            "protocol": "https", "host": ["example", "test"], "path": ["orders"]},
            "body": {"mode": "raw", "raw": "{}"}}}]}
        self.assertEqual(self.run_import([nested])["unchanged"], 1)

    def test_redaction_and_script_fingerprinting(self):
        sensitive = "never-save-this"
        sample = item("/customers/01234567890/reset/" + sensitive + "?key=" + sensitive,
                      body={"password": sensitive, "phone": "01234567890"},
                      response={"token": sensitive, "email": "example@example.test"})
        sample["request"]["header"] = [{"key": "Authorization", "value": sensitive}]
        sample["event"] = [{"listen": "test", "script": {"exec": [sensitive]}}]
        folder = {"name": sensitive, "auth": {"type": "bearer", "bearer": [sensitive]}, "item": [sample]}
        self.run_import([folder])
        for content in self.snapshot().values():
            for secret in (sensitive, "01234567890", "example@example.test"):
                self.assertNotIn(secret.encode(), content)
        sample["event"][0]["script"]["exec"] = ["another"]
        self.assertEqual(self.run_import([folder])["updated"], 1)

    def test_form_fields_original_request_and_non_json_responses(self):
        upload = item("/profile?preview=true")
        request = upload["request"]
        request["body"] = {"mode": "formdata", "formdata": [
            {"type": "file", "key": "avatar", "src": "private"},
            {"key": "disabled", "disabled": True},
        ]}
        upload["response"] = [{"code": 422, "body": "private", "originalRequest": {
            "body": {"mode": "urlencoded", "urlencoded": [{"key": "name", "value": "private"}]},
        }}]
        self.run_import([upload])
        record = next(iter(self.state().values()))
        self.assertEqual(len(record["requests"]), 2)
        self.assertIn("request.query.preview", record["facts"])
        self.assertEqual(["file"], record["facts"]["request.body.formdata.avatar"])
        self.assertIn("request.body.urlencoded.name", record["facts"])
        self.assertNotIn("request.body.formdata.disabled", record["facts"])
        self.assertIn("response.422.body", record["facts"])
        self.assertTrue(next(iter(record["responses"])).startswith("422-response-example-"))
        for content in self.snapshot().values():
            self.assertNotIn(b"private", content)

    def test_preserve_unmanaged_index_text_and_route_safety(self):
        self.api.mkdir()
        index = self.api / "INDEX.md"
        index.write_text("# Tester reference\n", encoding="utf-8")
        self.run_import([item("/../../NUL"), item("/../../nul")])
        self.assertEqual(len(self.state()), 2)
        self.assertEqual(len(list(self.api.rglob("endpoint.md"))), 2)
        self.assertTrue(index.read_text(encoding="utf-8").startswith("# Tester reference"))
        self.assertTrue(all(path.is_relative_to(self.api) for path in self.snapshot()))

    def test_bare_postman_variables_preserve_neighboring_fields(self):
        sample = item()
        sample["request"]["body"]["raw"] = '{"id": {{secretId}}, "name":"{{localName}}", "ok":true}'
        self.run_import([sample])
        facts = next(iter(self.state().values()))["facts"]
        self.assertEqual(facts["request.body.raw.id"], ["unresolved-variable"])
        self.assertEqual(facts["request.body.raw.name"], ["string"])
        self.assertEqual(facts["request.body.raw.ok"], ["boolean"])
        self.assertFalse(any(b"secretId" in data for data in self.snapshot().values()))

    def test_dry_run_and_validation(self):
        result = self.run_import([item()], "--dry-run")
        self.assertEqual(result["added"], 1)
        self.assertIn("POST /orders", result["preview"])
        self.assertIsNone(result["diff"])
        self.assertFalse(self.api.exists())
        self.run_import([item(), {"request": {}}], invalid=True)
        self.assertEqual(self.snapshot(), {})

    def test_preview_explains_conflicts_without_writing(self):
        original = self.run_import([item(body={"count": 2})])
        previous = self.snapshot()
        report = self.run_import([item(body={"count": "two"})], "--dry-run")
        self.assertIn("request.body.raw.count previously integer", report["preview"])
        self.assertIsNone(report["diff"])
        duplicate = self.run_import([item(body={"count": 3})], "--dry-run")
        self.assertEqual(duplicate["diff"], original["diff"])
        self.assertEqual(previous, self.snapshot())

    def test_generated_edit_conflict_preserves_files(self):
        self.run_import([item()])
        evidence = next(self.api.rglob("postman-evidence.md"))
        evidence.write_text("User edit", encoding="utf-8")
        before = self.snapshot()
        self.run_import([item(body={"field": "change"}), item("/new")], invalid=True)
        self.assertEqual(before, self.snapshot())

    def test_lock_and_invalid_state(self):
        self.run_import([item()])
        lock = self.api / ".postman-import.lock"
        lock.touch()
        self.run_import([item("/more")], invalid=True)
        self.assertTrue(lock.exists())
        lock.unlink()
        (self.api / "manifest.json").write_text("malformed", encoding="utf-8")
        before = self.snapshot()
        self.run_import([item("/more")], invalid=True)
        self.assertEqual(before, self.snapshot())
