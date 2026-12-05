from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
import json
import sqlite3

from src.cli import main
from tests.support import FileCase, ROOT


class TerminalTests(FileCase):
    def test_T18_process_persistence(self):
        event = self.success("create", "Workshop", 1)["event_id"]
        ticket = self.success("issue", event, "H-0001")["ticket_id"]
        first = self.success("admit", event, ticket)
        roster = self.success("roster", event)
        row = roster["tickets"][0]
        self.assertEqual((row["ticket_id"], row["state"], roster["admitted"]), (ticket, "ADMITTED", 1))
        self.assertEqual(first["admitted_at"], row["admitted_at"])
        self.assertRegex(first["admitted_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.note({"fresh_processes": 4, "ticket": row["ticket_id"], "state": row["state"],
                   "first_time": first["admitted_at"], "reopened_time": row["admitted_at"]})

    def test_T19_command_help(self):
        exits = {}
        for name in ("create", "issue", "admit", "cancel", "roster"):
            result = self.command(name, "--help")
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertIn(f"doorledger {name}", result.stdout)
            exits[name] = result.returncode
        self.note(exits)

    def test_T20_cli_business_error(self):
        value = "test@example.org"
        result = self.command("issue", 1, value)
        payload = json.loads(result.stderr)
        self.assertEqual((result.returncode, result.stdout, payload["error"]), (2, "", "INVALID_HOLDER"))
        self.assertEqual(set(payload), {"error", "message"})
        self.assertNotIn(value, result.stderr)
        self.note({"exit": result.returncode, "stdout": result.stdout, "stderr": payload})

    def test_T23_storage_failure(self):
        result = self.command("roster", 1, path=self.file.parent)
        payload = json.loads(result.stderr)
        self.assertEqual((result.returncode, result.stdout, payload["error"]), (3, "", "STORAGE_ERROR"))
        self.note({"exit": result.returncode, "stdout": result.stdout, "stderr": payload})

    def test_T27_argument_id_range(self):
        exits = []
        for invalid in ("0", "cat", str(2**63)):
            result = self.command("cancel", 1, invalid)
            self.assertIn("doorledger cancel", result.stderr)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            exits.append(result.returncode)
        self.note({"rejected_exits": exits})

    def test_T28_adapter_contract(self):
        def invoke(*args, path=self.file):
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = main(["--db", str(path), *args])
            return status, json.loads(out.getvalue() or err.getvalue())

        created, event = invoke("create", "Session", "2")
        issued, ticket = invoke("issue", str(event["event_id"]), "H-0001")
        rejected, error = invoke("issue", str(event["event_id"]), "H-0001")
        failed, storage = invoke("roster", "1", path=self.file.parent)
        self.assertEqual((created, issued, rejected, failed), (0, 0, 2, 3))
        self.assertEqual((ticket["state"], error["error"], storage["error"]),
                         ("ISSUED", "DUPLICATE_HOLDER", "STORAGE_ERROR"))
        self.note({"statuses": [created, issued, rejected, failed],
                   "results": [ticket["state"], error["error"], storage["error"]]})

    def test_T30_upgrade_from_baseline(self):
        with closing(sqlite3.connect(self.file)) as db:
            db.executescript((ROOT / "tests/fixtures/step-3.sql").read_text(encoding="utf-8"))
            original = db.execute("SELECT admitted_at FROM admission WHERE ticket_id = 1").fetchone()[0]
        repeat = self.success("admit", 1, 1)
        roster = self.success("roster", 1)
        self.assertEqual(repeat, {"outcome": "REPEAT", "allow_entry": False, "admitted_at": original})
        self.assertEqual((roster["admitted"], roster["tickets"][0]["admitted_at"]), (1, original))
        self.note({"baseline_time": original, "result": repeat, "admissions": roster["admitted"]})
