-- What customers and the judge thought of an answer, and what the policy team did about it.
-- Everything hangs on the turn, so deleting a customer's turns deletes all of it.

ALTER TABLE turn ADD COLUMN evidence TEXT NOT NULL DEFAULT '';             -- what the answer relied on; empty for fixed replies

CREATE TABLE feedback (
    turn_id BIGINT      PRIMARY KEY REFERENCES turn (id) ON DELETE CASCADE,
    helpful BOOLEAN     NOT NULL,
    at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE judge_score (
    turn_id   BIGINT      PRIMARY KEY REFERENCES turn (id) ON DELETE CASCADE,  -- an answer is graded once
    supported BOOLEAN     NOT NULL,
    correct   BOOLEAN     NOT NULL,
    reason    TEXT        NOT NULL,
    judge     TEXT        NOT NULL,
    at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE review (
    turn_id   BIGINT      PRIMARY KEY REFERENCES turn (id) ON DELETE CASCADE,
    found_by  TEXT        NOT NULL CHECK (found_by IN ('customer', 'judge')),
    detail    TEXT        NOT NULL,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cause     TEXT,                                                         -- empty while the review is open
    editor_id TEXT        REFERENCES policy_editor (id),
    closed_at TIMESTAMPTZ
);
