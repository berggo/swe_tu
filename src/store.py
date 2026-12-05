"""SQLite connection lifecycle and transaction boundaries."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3


class Store:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path, timeout=5.0, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        try:
            self.db.execute("PRAGMA foreign_keys = ON")
            schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
            self.db.executescript(schema)
        except BaseException:
            self.close()
            raise

    @contextmanager
    def transaction(self, write: bool = False):
        self.db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield self.db
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def close(self) -> None:
        self.db.close()
