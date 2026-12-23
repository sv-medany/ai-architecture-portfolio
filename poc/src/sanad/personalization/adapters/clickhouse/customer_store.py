import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import clickhouse_connect

from ...domain.models import CustomerFacts, Event, ModelRun, Profile, Segment
from ...domain.ports import CustomerStore


class ClickHouseCustomerStore(CustomerStore):
    def __init__(self, url: str):
        parts = urlsplit(url)
        connect = {"host": parts.hostname, "port": parts.port or 8123, "username": parts.username or "default", "password": parts.password or ""}
        database = parts.path.strip("/") or "customers"
        clickhouse_connect.get_client(**connect).command(f"CREATE DATABASE IF NOT EXISTS {database}")
        self.db = clickhouse_connect.get_client(**connect, database=database, autogenerate_session_id=False)
        for statement in (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8").split(";\n"):
            if statement.strip():
                self.db.command(statement)

    def add(self, events: list[Event]) -> None:
        rows = [[e.id, e.customer_id, e.kind.value, e.sku, e.category, e.amount, e.at] for e in events]
        self.db.insert("event", rows, column_names=["id", "customer_id", "kind", "sku", "category", "amount", "at"])

    def facts(self, now: datetime) -> list[CustomerFacts]:
        rows = self.db.query("""
            SELECT customer_id, count(), countIf(kind = 'purchase') AS orders, toFloat64(sumIf(amount, kind = 'purchase')),
                   intDiv(dateDiff('second', maxIf(at, kind = 'purchase'), {now:DateTime64(3, 'UTC')}), 86400),
                   intDiv(dateDiff('second', min(at), {now:DateTime64(3, 'UTC')}), 86400),
                   sumMap(map(toString(category), toUInt64(1)))
            FROM event FINAL WHERE at < {now:DateTime64(3, 'UTC')}
            GROUP BY customer_id ORDER BY customer_id""", parameters={"now": now}).result_rows
        return [CustomerFacts(*row[:4], row[4] if row[2] else None, row[5], dict(row[6])) for row in rows]

    def interactions(self, since: datetime, until: datetime) -> list[tuple[str, str, int]]:
        return [tuple(row) for row in self.db.query("""
            SELECT customer_id, toString(sku), sum(multiIf(kind = 'purchase', 5, kind = 'cart', 3, 1))
            FROM event FINAL WHERE at >= {since:DateTime64(3, 'UTC')} AND at < {until:DateTime64(3, 'UTC')}
            GROUP BY customer_id, sku ORDER BY customer_id, sku""", parameters={"since": since, "until": until}).result_rows]

    def save_profiles(self, profiles: list[Profile]) -> None:
        now = datetime.now(UTC)
        rows = [[p.customer_id, p.segment.value, p.events, p.orders, p.spend, p.days_since_order, p.favourite, now] for p in profiles]
        if rows:
            self.db.insert("customer_profile", rows)

    def profiles(self) -> list[Profile]:
        rows = self.db.query("SELECT customer_id, segment, events, orders, toFloat64(spend), days_since_order, favourite FROM customer_profile FINAL ORDER BY customer_id").result_rows
        return [Profile(row[0], Segment(row[1]), *row[2:]) for row in rows]

    def add_run(self, run: ModelRun) -> None:
        self.db.insert("model_run", [[run.name, run.recall, run.popular_recall, run.previous_recall, run.is_live, run.note, json.dumps(run.weights)]],
                       column_names=["name", "recall", "popular_recall", "previous_recall", "is_live", "note", "weights"])

    def runs(self, limit: int) -> list[ModelRun]:
        rows = self.db.query("SELECT name, recall, popular_recall, previous_recall, is_live, note, weights FROM model_run ORDER BY finished_at DESC LIMIT {limit:UInt32}", parameters={"limit": limit}).result_rows
        return [ModelRun(name, round(recall, 3), round(popular, 3), None if before is None else round(before, 3), live, note, json.loads(weights)) for name, recall, popular, before, live, note, weights in rows]
