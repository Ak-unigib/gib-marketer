"""The SQLite database: the tables and the only place SQL is run.

Keeping every table and query helper here means the app could move to a
different database by changing this one file (Reversibility).
"""

import sqlite3

DB_FILE = "freelance.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE,
    contact  TEXT NOT NULL DEFAULT '',
    email    TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS invoices (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    number      TEXT NOT NULL UNIQUE,
    client_id   INTEGER NOT NULL REFERENCES clients(id),
    issue_date  TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    hours       REAL NOT NULL,
    rate        REAL NOT NULL,
    total       REAL NOT NULL,
    paid        INTEGER NOT NULL DEFAULT 0,
    paid_date   TEXT
);

CREATE TABLE IF NOT EXISTS time_entries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id    INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    work_date    TEXT NOT NULL,
    description  TEXT NOT NULL,
    hours        REAL NOT NULL,
    invoice_id   INTEGER REFERENCES invoices(id)
);

CREATE TABLE IF NOT EXISTS settings (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);
"""


class Database:
    """A small wrapper around one SQLite connection."""

    def __init__(self, path=DB_FILE):
        """Open (or create) the database file and make the tables.

        Pass ":memory:" for a throw-away database, which the tests use.
        """
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.executescript(SCHEMA)
        self.connection.commit()

    def execute(self, sql, params=()):
        """Run an INSERT, UPDATE or DELETE, save it, and return the new id.

        Using "?" placeholders (never string formatting) protects the app
        from SQL injection.
        """
        cursor = self.connection.execute(sql, params)
        self.connection.commit()
        return cursor.lastrowid

    def fetch_all(self, sql, params=()):
        """Run a SELECT and return every row."""
        return self.connection.execute(sql, params).fetchall()

    def fetch_one(self, sql, params=()):
        """Run a SELECT and return the first row, or None."""
        return self.connection.execute(sql, params).fetchone()

    def close(self):
        """Close the connection when the app shuts down."""
        self.connection.close()
