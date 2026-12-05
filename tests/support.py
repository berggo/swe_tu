from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from src.rules import DomainError
from src.service import Desk
from src.store import Store

ROOT = Path(__file__).resolve().parents[1]
FIRST = "2026-11-29T09:00:00Z"
LATER = "2026-11-29T10:30:00Z"


class Case(unittest.TestCase):
    def note(self, observation):
        self.observation = observation

    def rejection(self, operation, *args):
        with self.assertRaises(DomainError) as caught:
            operation(*args)
        return caught.exception


class DeskCase(Case):
    def setUp(self):
        self.store = Store(":memory:")
        self.addCleanup(self.store.close)
        self.desk = Desk(self.store, lambda: FIRST)

    def event(self, capacity=1):
        return self.desk.create("Workshop", capacity)["event_id"]

    def ticket(self, event, holder="H-0001"):
        return self.desk.issue(event, holder)["ticket_id"]


class FileCase(Case):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "desk.sqlite3"

    def command(self, *args, path=None):
        return subprocess.run(
            [sys.executable, "-m", "src", "--db", str(path or self.file), *map(str, args)],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        )

    def success(self, *args):
        process = self.command(*args)
        self.assertEqual((process.returncode, process.stderr), (0, ""))
        return json.loads(process.stdout)
