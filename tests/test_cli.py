from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json

from src.cli import main
from tests.support import FileCase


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
            self.assertIn("usage:", result.stdout)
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
            self.assertIn("usage:", result.stderr)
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
