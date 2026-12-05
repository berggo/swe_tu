from src.service import Desk
from tests.support import DeskCase, FIRST, LATER


class DeskTests(DeskCase):
    def test_T05_last_seat(self):
        event = self.event()
        issued = self.desk.issue(event, "H-0001")["state"]
        code = self.rejection(self.desk.issue, event, "H-0002").code
        roster = self.desk.roster(event)
        actual = [issued, code, len(roster["tickets"]), roster["available"]]
        self.assertEqual(actual, ["ISSUED", "SOLD_OUT", 1, 0])
        self.note(actual)

    def test_T06_duplicate_precedence(self):
        results = {}
        for capacity in (1, 2):
            event = self.event(capacity)
            ticket = self.ticket(event)
            first = self.rejection(self.desk.issue, event, "H-0001").code
            self.desk.admit(event, ticket)
            second = self.rejection(self.desk.issue, event, "H-0001").code
            actual = [first, second, len(self.desk.roster(event)["tickets"])]
            self.assertEqual(actual, ["DUPLICATE_HOLDER", "DUPLICATE_HOLDER", 1])
            results[str(capacity)] = actual
        self.note(results)

    def test_T07_same_holder_two_events(self):
        events = [self.event(), self.event()]
        tickets = [self.ticket(event) for event in events]
        self.assertNotEqual(tickets[0], tickets[1])
        self.assertEqual([self.desk.roster(event)["active"] for event in events], [1, 1])
        self.note({"events": events, "tickets": tickets})

    def test_T08_cancel_and_reissue(self):
        event = self.event()
        old = self.ticket(event)
        self.desk.cancel(event, old)
        free = self.desk.roster(event)["available"]
        new = self.ticket(event)
        roster = self.desk.roster(event)
        states = [row["state"] for row in roster["tickets"]]
        self.assertEqual((free, states, roster["active"]), (1, ["CANCELLED", "ISSUED"], 1))
        self.assertNotEqual(old, new)
        self.note({"freed": free, "ids": [old, new], "states": states})

    def test_T09_cannot_cancel_admitted(self):
        event = self.event()
        ticket = self.ticket(event)
        self.desk.admit(event, ticket)
        error = self.rejection(self.desk.cancel, event, ticket)
        roster = self.desk.roster(event)
        actual = [error.code, roster["tickets"][0]["admitted_at"], roster["active"]]
        self.assertEqual(actual, ["ALREADY_ADMITTED", FIRST, 1])
        self.note(actual)

    def test_T10_cancel_twice(self):
        event = self.event()
        ticket = self.ticket(event)
        first = self.desk.cancel(event, ticket)["state"]
        second = self.rejection(self.desk.cancel, event, ticket).code
        actual = [first, second, self.desk.roster(event)["available"]]
        self.assertEqual(actual, ["CANCELLED", "TICKET_CANCELLED", 1])
        self.note(actual)

    def test_T11_first_entry(self):
        event = self.event()
        result = self.desk.admit(event, self.ticket(event))
        self.assertEqual(result, {"outcome": "ADMIT", "allow_entry": True, "admitted_at": FIRST})
        self.note(result)

    def test_T12_repeat_entry(self):
        event = self.event()
        ticket = self.ticket(event)
        self.desk.admit(event, ticket)
        later = Desk(self.store, lambda: LATER)
        repeat = later.admit(event, ticket)
        roster = later.roster(event)
        self.assertEqual(repeat, {"outcome": "REPEAT", "allow_entry": False, "admitted_at": FIRST})
        self.assertEqual((roster["admitted"], roster["tickets"][0]["admitted_at"]), (1, FIRST))
        self.note({"repeat": repeat, "admissions": roster["admitted"]})

    def test_T13_event_isolation(self):
        event, other = self.event(), self.event()
        ticket = self.ticket(event)
        codes = [self.rejection(call, selected, key).code
                 for call in (self.desk.admit, self.desk.cancel)
                 for selected, key in ((other, ticket), (event, 99999))]
        state = self.desk.roster(event)["tickets"][0]["state"]
        self.assertEqual(codes, ["TICKET_NOT_FOUND"] * 4)
        self.assertEqual(state, "ISSUED")
        self.note({"errors": codes, "original_state": state})

    def test_T14_cannot_admit_cancelled(self):
        event = self.event()
        ticket = self.ticket(event)
        self.desk.cancel(event, ticket)
        actual = [self.rejection(self.desk.admit, event, ticket).code, self.desk.roster(event)["admitted"]]
        self.assertEqual(actual, ["TICKET_CANCELLED", 0])
        self.note(actual)

    def test_T15_roster_mixed(self):
        event = self.event(3)
        tickets = [self.ticket(event, f"H-{n:04}") for n in range(1, 4)]
        self.ticket(self.event(), "H-0001")
        self.desk.admit(event, tickets[1])
        self.desk.cancel(event, tickets[2])
        roster = self.desk.roster(event)
        ids = [t["ticket_id"] for t in roster["tickets"]]
        self.assertEqual(ids, tickets)
        self.assertEqual([t["holder"] for t in roster["tickets"]], ["H-0001", "H-0002", "H-0003"])
        states = [t["state"] for t in roster["tickets"]]
        times = [t["admitted_at"] for t in roster["tickets"]]
        totals = [roster[k] for k in ("active", "admitted", "available")]
        self.assertEqual((states, times, totals), (["ISSUED", "ADMITTED", "CANCELLED"], [None, FIRST, None], [2, 1, 1]))
        self.note({"ids": ids, "states": states, "active_admitted_available": totals})

    def test_T16_missing_event(self):
        codes = [self.rejection(self.desk.issue, 678, "H-0001").code,
                 self.rejection(self.desk.roster, 678).code]
        self.assertEqual(codes, ["EVENT_NOT_FOUND", "EVENT_NOT_FOUND"])
        self.note(codes)

    def test_T25_empty_roster(self):
        roster = self.desk.roster(self.event(3))
        actual = [roster[k] for k in ("tickets", "active", "admitted", "available")]
        self.assertEqual(actual, [[], 0, 0, 3])
        self.note(actual)

    def test_T26_rollback(self):
        event = self.event()
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            with self.store.transaction(write=True) as db:
                db.execute("INSERT INTO ticket(event_id, holder) VALUES (?, ?)", (event, "H-0001"))
                raise RuntimeError("interrupted")
        roster = self.desk.roster(event)
        actual = [len(roster["tickets"]), roster["available"], self.desk.issue(event, "H-0001")["state"]]
        self.assertEqual(actual, [0, 1, "ISSUED"])
        self.note(actual)
