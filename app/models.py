"""SQLite schema and transaction boundary. Index, PDF and rows commit together."""
import sqlite3
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
 id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL,
 checksum TEXT UNIQUE NOT NULL, pages INTEGER NOT NULL, skipped INTEGER NOT NULL,
 pdf BLOB NOT NULL, embedding TEXT NOT NULL, vectors BLOB
);
CREATE TABLE IF NOT EXISTS chunks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 document_id INTEGER NOT NULL REFERENCES documents ON DELETE CASCADE,
 page INTEGER NOT NULL, text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS by_doc ON chunks(document_id);
CREATE TABLE IF NOT EXISTS chats (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 document_id INTEGER NOT NULL REFERENCES documents ON DELETE CASCADE,
 title TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turns (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 chat_id INTEGER NOT NULL REFERENCES chats ON DELETE CASCADE,
 question TEXT NOT NULL, answer TEXT NOT NULL, citations TEXT NOT NULL
);
"""


class Database:
    def __init__(self, root, connect=None):
        root.mkdir(parents=True, exist_ok=True)
        path = root / "workspace.sqlite"
        if connect is None:
            from sqlalchemy import create_engine, URL
            from sqlalchemy.pool import NullPool

            self.engine = create_engine(URL.create("sqlite", database=str(path)),
                                        poolclass=NullPool, connect_args={"timeout": 30})
            self.connect = self.engine.raw_connection
        else:
            self.connect = lambda: connect(path)
        with self.transaction() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)

    @contextmanager
    def transaction(self):
        handle = self.connect()
        db = getattr(handle, "driver_connection", handle)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            handle.close()
