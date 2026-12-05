"""Application service for the five admission-desk use cases."""
from collections.abc import Callable
from datetime import datetime, timezone
import sqlite3

from .rules import DomainError, event_details, holder_code
from .store import Store


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class Desk:
    def __init__(self, store: Store, clock: Callable[[], str] = utc_now):
        self.store = store
        self._clock = clock

    def create(self, title: str, capacity: int) -> dict:
        title, capacity = event_details(title, capacity)
        with self.store.transaction(write=True) as db:
            cursor = db.execute("INSERT INTO event(title, capacity) VALUES (?, ?)", (title, capacity))
            return {"event_id": cursor.lastrowid, "title": title, "capacity": capacity}

    def _event(self, event_id: int) -> sqlite3.Row:
        event = self.store.db.execute("SELECT * FROM event WHERE event_id = ?", (event_id,)).fetchone()
        if event is None:
            raise DomainError("EVENT_NOT_FOUND", "No event has that ID.")
        return event

    def _ticket(self, event_id: int, ticket_id: int) -> sqlite3.Row:
        ticket = self.store.db.execute(
            "SELECT * FROM ticket_view WHERE event_id = ? AND ticket_id = ?",
            (event_id, ticket_id),
        ).fetchone()
        if ticket is None:
            raise DomainError("TICKET_NOT_FOUND", "No such ticket for the selected event.")
        if ticket["state"] == "CANCELLED":
            raise DomainError("TICKET_CANCELLED", "This ticket has been cancelled.")
        return ticket

    def issue(self, event_id: int, holder: str) -> dict:
        holder = holder_code(holder)
        with self.store.transaction(write=True) as db:
            event = self._event(event_id)
            duplicate = db.execute(
                "SELECT 1 FROM ticket WHERE event_id = ? AND holder = ? AND cancelled_at IS NULL",
                (event_id, holder),
            ).fetchone()
            if duplicate:
                raise DomainError("DUPLICATE_HOLDER", "This holder already has an active ticket.")
            active = db.execute(
                "SELECT count(*) FROM ticket WHERE event_id = ? AND cancelled_at IS NULL",
                (event_id,),
            ).fetchone()[0]
            if active >= event["capacity"]:
                raise DomainError("SOLD_OUT", "All seats for this event are allocated.")
            cursor = db.execute("INSERT INTO ticket(event_id, holder) VALUES (?, ?)", (event_id, holder))
            return {"event_id": event_id, "ticket_id": cursor.lastrowid, "holder": holder, "state": "ISSUED"}

    def cancel(self, event_id: int, ticket_id: int) -> dict:
        with self.store.transaction(write=True) as db:
            ticket = self._ticket(event_id, ticket_id)
            if ticket["state"] == "ADMITTED":
                raise DomainError("ALREADY_ADMITTED", "An admitted ticket cannot be cancelled.")
            db.execute("UPDATE ticket SET cancelled_at = ? WHERE ticket_id = ?", (self._clock(), ticket_id))
            return {"event_id": event_id, "ticket_id": ticket_id, "state": "CANCELLED"}

    def admit(self, event_id: int, ticket_id: int) -> dict:
        with self.store.transaction(write=True) as db:
            ticket = self._ticket(event_id, ticket_id)
            if ticket["state"] == "ADMITTED":
                raise DomainError("ALREADY_ADMITTED", "This ticket has already been used.")
            admitted_at = self._clock()
            db.execute("INSERT INTO admission(ticket_id, admitted_at) VALUES (?, ?)", (ticket_id, admitted_at))
            return {"outcome": "ADMIT", "allow_entry": True, "admitted_at": admitted_at}

    def roster(self, event_id: int) -> dict:
        with self.store.transaction() as db:
            event = self._event(event_id)
            tickets = [dict(row) for row in db.execute(
                "SELECT ticket_id, holder, state, admitted_at FROM ticket_view "
                "WHERE event_id = ? ORDER BY ticket_id", (event_id,)
            )]
            active = sum(ticket["state"] != "CANCELLED" for ticket in tickets)
            admitted = sum(ticket["state"] == "ADMITTED" for ticket in tickets)
            return {**dict(event), "active": active, "admitted": admitted,
                    "available": event["capacity"] - active, "tickets": tickets}
