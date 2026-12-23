# ADR-7: Separate serving from analytics
**Status:** Accepted, 23 December 2026

**Context:** The home page must load fast. Training and reports read years of history.

**Decision:** Customer-facing services use PostgreSQL, Redis and Qdrant. Analytics uses the Customer Store in ClickHouse. Debezium copies changes from the Commerce DB through Kafka, so the live orders database gets no heavy queries. A two-tower model is trained in Airflow and its vectors go to Qdrant.

| Rejected | Why |
|---|---|
| One database | A report could slow down checkout |
| Language model picks products | Slow, costly and hard to measure |

**Consequences:** Analytics is slightly behind. Both towers must always come from the same training run, so they go live together through one alias switch.

**Revisit when:** personal picks don't beat segment lists in a test.
