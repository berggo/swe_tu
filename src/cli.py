"""Terminal adapter for DoorLedger."""
import argparse
from contextlib import closing
import json
import sqlite3
import sys

from .rules import DomainError
from .service import Desk
from .store import Store


def positive_id(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use a positive integer ID.") from exc
    if not 1 <= number <= 2**63 - 1:
        raise argparse.ArgumentTypeError("ID is outside the positive SQLite integer range.")
    return number


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="doorledger", description="Local workshop admission desk.")
    root.add_argument("--db", default="doorledger.sqlite3", help="SQLite file (default: doorledger.sqlite3)")
    commands = root.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="Open an event with a fixed seat limit.")
    create.add_argument("title", help="Printable event title (1 to 80 characters).")
    create.add_argument("capacity", type=int, help="Integer from 1 to 1000.")
    for name, help_text in [
        ("issue", "Issue a ticket to a holder."),
        ("cancel", "Withdraw an unused ticket."),
        ("admit", "Check a ticket at the door."),
        ("roster", "Show tickets and totals for one event."),
    ]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("event_id", type=positive_id, help="ID returned by create.")
        if name == "issue":
            cmd.add_argument("holder", help="Organizer code, for example H-0001.")
        if name in ("admit", "cancel"):
            cmd.add_argument("ticket_id", type=positive_id, help="ID returned by issue.")
    return root


def main(argv: list[str] | None = None) -> int:
    args = vars(parser().parse_args(argv))
    db_path = args.pop("db")
    command = args.pop("command")
    try:
        with closing(Store(db_path)) as store:
            desk = Desk(store)
            actions = {"create": desk.create, "issue": desk.issue, "admit": desk.admit,
                       "cancel": desk.cancel, "roster": desk.roster}
            result = actions[command](**args)
    except DomainError as exc:
        print(json.dumps({"error": exc.code, "message": exc.message}), file=sys.stderr)
        return 2
    except sqlite3.Error:
        print(json.dumps({"error": "STORAGE_ERROR", "message": "Check the database path, access or lock."}),
              file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=True))
    return 0
