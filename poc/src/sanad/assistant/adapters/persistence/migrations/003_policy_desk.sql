-- The policy team's accounts, what they changed, and each step of an ingestion run.

ALTER TABLE ingestion_run ADD COLUMN steps TEXT NOT NULL DEFAULT '[]';

CREATE TABLE policy_editor (
    id            TEXT    PRIMARY KEY,
    username      TEXT    NOT NULL UNIQUE,
    full_name     TEXT    NOT NULL,
    password_hash TEXT    NOT NULL,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE policy_change (
    id        {auto_id},
    document  TEXT        NOT NULL,
    action    TEXT        NOT NULL CHECK (action IN ('published', 'withdrawn')),
    editor_id TEXT        NOT NULL REFERENCES policy_editor (id),
    at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
