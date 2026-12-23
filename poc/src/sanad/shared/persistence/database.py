"""Runs SQL on PostgreSQL in Docker, or on SQLite when there is no server."""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from psycopg_pool import ConnectionPool

AUTO_ID = {True: "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY", False: "INTEGER PRIMARY KEY"}
POSTGRES_ONLY = "-- POSTGRES ONLY"               # everything below this line is skipped on SQLite


class Transaction:
    def __init__(self, execute):
        self.execute = execute

    def read(self, sql: str, *values) -> list[tuple]:
        return [tuple(row) for row in self.execute(sql, values).fetchall()]

    def write(self, sql: str, *values) -> None:
        self.execute(sql, values)


class Database:
    """Repositories write ? for values. Everything in one transaction is saved together or not at all."""

    def __init__(self, url: str, migrations: Path):
        self.is_postgres = url.startswith("postgresql")
        if self.is_postgres:
            self.pool = ConnectionPool(url, min_size=1, max_size=5, open=True)
        else:
            self.lock = RLock()
            self.connection = sqlite3.connect(url, check_same_thread=False)
            self.connection.execute("PRAGMA foreign_keys = ON")
        self._migrate(migrations)

    @contextmanager
    def transaction(self) -> Iterator[Transaction]:
        if self.is_postgres:
            with self.pool.connection() as connection:
                yield Transaction(lambda sql, values: connection.execute(sql.replace("?", "%s"), values))
        else:
            with self.lock, self.connection:
                yield Transaction(self.connection.execute)

    def read(self, sql: str, *values) -> list[tuple]:
        with self.transaction() as now:
            return now.read(sql, *values)

    def write(self, sql: str, *values) -> None:
        with self.transaction() as now:
            now.write(sql, *values)

    def close(self) -> None:
        self.pool.close() if self.is_postgres else self.connection.close()

    def _migrate(self, folder: Path) -> None:
        """Runs each numbered file once, in order."""
        with self.transaction() as now:
            if self.is_postgres:
                now.read("SELECT pg_advisory_xact_lock(1)")                       # two pods may start together
            now.write("CREATE TABLE IF NOT EXISTS schema_migration (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            done = {name for (name,) in now.read("SELECT name FROM schema_migration")}
            for file in sorted(folder.glob("*.sql")):
                if file.name not in done:
                    self._run_script(now, file.read_text(encoding="utf-8").replace("{auto_id}", AUTO_ID[self.is_postgres]))
                    now.write("INSERT INTO schema_migration (name) VALUES (?)", file.name)

    def _run_script(self, now: Transaction, script: str) -> None:
        if self.is_postgres:
            now.execute(script, None)
            return
        statement = ""
        for line in script.partition(POSTGRES_ONLY)[0].splitlines(keepends=True):
            statement += line
            if sqlite3.complete_statement(statement):
                now.write(statement)
                statement = ""
