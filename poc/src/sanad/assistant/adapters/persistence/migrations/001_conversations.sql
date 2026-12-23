-- Customer assistant. Only this service's database user can connect.

CREATE TABLE conversation (
    customer_id TEXT        NOT NULL,
    id          TEXT        NOT NULL,
    order_id    TEXT,                                       -- pinned facts: a new value replaces the old one
    product     TEXT,
    summary     TEXT        NOT NULL DEFAULT '',
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_id, id)
);

CREATE TABLE turn (
    id              {auto_id},
    customer_id     TEXT        NOT NULL,
    conversation_id TEXT        NOT NULL,
    question        TEXT        NOT NULL,                   -- personal data is already masked
    answer          TEXT        NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Every chat turn reads the latest turns of one conversation. Also serves "delete this customer".
CREATE INDEX turn_latest ON turn (customer_id, conversation_id, id DESC);

-- POSTGRES ONLY
-- The nightly job that deletes chats after 90 days. BRIN stays tiny because rows arrive in time order.
CREATE INDEX turn_by_age ON turn USING BRIN (created_at);
