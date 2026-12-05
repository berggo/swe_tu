from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import math
import sqlite3
from threading import Barrier
from time import perf_counter_ns

from src.rules import DomainError
from src.service import Desk
from src.store import Store
from tests.support import FileCase


class StorageTests(FileCase):
    def simultaneous(self, operations):
        start = Barrier(len(operations))

        def worker(operation):
            with closing(Store(self.file)) as store:
                desk = Desk(store)
                start.wait(timeout=8)
                try:
                    return operation(desk)
                except DomainError as exc:
                    return exc.code

        with ThreadPoolExecutor(max_workers=len(operations)) as pool:
            jobs = [pool.submit(worker, operation) for operation in operations]
            return [job.result(timeout=15) for job in jobs]

    def test_T17_last_seat_races(self):
        trials = []
        with closing(Store(self.file)) as store:
            desk = Desk(store)
            for _ in range(10):
                event = desk.create("Last seat", 1)["event_id"]
                outcomes = self.simultaneous([
                    lambda d: d.issue(event, "H-0001")["state"],
                    lambda d: d.issue(event, "H-0002")["state"],
                ])
                self.assertEqual(sorted(outcomes), ["ISSUED", "SOLD_OUT"])
                self.assertEqual(desk.roster(event)["active"], 1)
                trials.append(sorted(outcomes))
        self.note({"trials": len(trials), "issued": sum(r.count("ISSUED") for r in trials),
                   "sold_out": sum(r.count("SOLD_OUT") for r in trials)})

    def test_T21_roster_latency(self):
        with closing(Store(self.file)) as store:
            desk = Desk(store)
            event = desk.create("Full house", 1000)["event_id"]
            with store.transaction(write=True) as db:
                db.executemany("INSERT INTO ticket(event_id, holder) VALUES (?, ?)",
                               ((event, f"H-{n:04}") for n in range(1000)))
            desk.roster(event)
            samples = []
            for _ in range(30):
                start = perf_counter_ns()
                roster = desk.roster(event)
                samples.append((perf_counter_ns() - start) / 1_000_000)
                self.assertEqual((len(roster["tickets"]), roster["active"]), (1000, 1000))
        p95 = sorted(samples)[math.ceil(0.95 * len(samples)) - 1]
        self.assertLessEqual(p95, 250)
        self.note({"rows": len(roster["tickets"]), "p95_ms": round(p95, 3),
                   "samples_ms": [round(sample, 3) for sample in samples]})

    def test_T22_schema_minimization(self):
        with closing(Store(self.file)) as store:
            tables = [r[0] for r in store.db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
            columns = {t: [r["name"] for r in store.db.execute("SELECT name FROM pragma_table_info(?)", (t,))]
                       for t in tables}
        self.assertEqual(columns, {"event": ["event_id", "title", "capacity"],
                                   "ticket": ["ticket_id", "event_id", "holder", "cancelled_at"],
                                   "admission": ["ticket_id", "admitted_at"]})
        self.note(columns)

    def test_T24_racing_admissions(self):
        with closing(Store(self.file)) as store:
            desk = Desk(store)
            event = desk.create("Arrival", 1)["event_id"]
            ticket = desk.issue(event, "H-0001")["ticket_id"]
            results = self.simultaneous([lambda d: d.admit(event, ticket)] * 2)
            self.assertTrue(all(isinstance(r, dict) for r in results), results)
            outcomes = sorted(r["outcome"] for r in results)
            permissions = sorted(r["allow_entry"] for r in results)
            times = {r["admitted_at"] for r in results}
            total = desk.roster(event)["admitted"]
        self.assertEqual((outcomes, permissions, len(times), total), (["ADMIT", "REPEAT"], [False, True], 1, 1))
        self.note({"outcomes": outcomes, "permissions": permissions, "times": sorted(times), "admissions": total})

    def test_T29_holder_storage_boundary(self):
        with closing(Store(self.file)) as store:
            desk = Desk(store)
            event = desk.create("Storage boundary", 1)["event_id"]
            with self.assertRaises(sqlite3.IntegrityError) as failure:
                with store.transaction(write=True) as db:
                    db.execute("INSERT INTO ticket(event_id, holder) VALUES (?, ?)",
                               (event, "H-0001" + chr(0) + "extra"))
            rows = len(desk.roster(event)["tickets"])
        self.assertEqual(rows, 0)
        self.note({"exception": type(failure.exception).__name__, "rows": rows})
