-- What happened each time the policy documents changed.

CREATE TABLE ingestion_run (
    id          {auto_id},
    fingerprint TEXT        NOT NULL,
    status      TEXT        NOT NULL CHECK (status IN ('live', 'rejected')),
    clauses     INTEGER     NOT NULL,
    embedded    INTEGER     NOT NULL,
    seconds     REAL        NOT NULL,
    note        TEXT        NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
