-- Customer Store. Column storage: a question about spending reads only the spending column.

CREATE TABLE IF NOT EXISTS event (
    id          String,
    customer_id String,
    kind        LowCardinality(String),                    -- few different values, so stored as small numbers
    sku         LowCardinality(String),
    category    LowCardinality(String),
    amount      Decimal(10, 2),
    at          DateTime64(3, 'UTC')
)
ENGINE = ReplacingMergeTree                                -- a repeated event from Kafka is kept once
PARTITION BY toYYYYMM(at)                                  -- date filters skip whole months
ORDER BY (customer_id, at, id)                             -- one customer's events sit together
TTL toDateTime(at) + INTERVAL 2 YEAR;

CREATE TABLE IF NOT EXISTS customer_profile (
    customer_id      String,
    segment          LowCardinality(String),
    events           UInt32,
    orders           UInt32,
    spend            Decimal(12, 2),
    days_since_order Nullable(UInt32),
    favourite        LowCardinality(Nullable(String)),
    updated_at       DateTime64(3, 'UTC')
)
ENGINE = ReplacingMergeTree(updated_at)                    -- the newest profile wins
ORDER BY customer_id;

CREATE TABLE IF NOT EXISTS model_run (
    name            String,
    recall          Float32,
    popular_recall  Float32,
    previous_recall Nullable(Float32),
    is_live         Bool,
    note            String,
    weights         String CODEC(ZSTD),
    finished_at     DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = MergeTree
ORDER BY finished_at;
