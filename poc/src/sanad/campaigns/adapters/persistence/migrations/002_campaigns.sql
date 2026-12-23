-- Products, campaigns, their versions and who approved them.

CREATE TABLE product (
    sku      TEXT          PRIMARY KEY,
    name     TEXT          NOT NULL,
    category TEXT          NOT NULL REFERENCES category (name),
    stock    INTEGER       NOT NULL CHECK (stock >= 0),
    price    NUMERIC(10,2) NOT NULL CHECK (price > 0),
    cost     NUMERIC(10,2) NOT NULL CHECK (cost >= 0)
);
CREATE INDEX product_by_category ON product (category, sku);            -- every search is inside one category

CREATE TABLE segment (
    name      TEXT    PRIMARY KEY,
    customers INTEGER NOT NULL CHECK (customers >= 0)                   -- only people who agreed to messages
);

CREATE TABLE campaign (
    id         UUID        PRIMARY KEY,
    manager_id TEXT        NOT NULL REFERENCES staff (id),
    category   TEXT        NOT NULL REFERENCES category (name),
    goal       TEXT        NOT NULL DEFAULT '',
    segment    TEXT        REFERENCES segment (name),
    discount   SMALLINT    NOT NULL DEFAULT 0 CHECK (discount BETWEEN 0 AND 70),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX campaign_by_manager ON campaign (manager_id, created_at DESC);  -- a manager's list, newest first

-- The manager's own choices. They always beat the agent's.
CREATE TABLE campaign_choice (
    campaign_id UUID    NOT NULL REFERENCES campaign (id) ON DELETE CASCADE,
    sku         TEXT    NOT NULL REFERENCES product (sku),
    is_included BOOLEAN NOT NULL,
    PRIMARY KEY (campaign_id, sku, is_included)
);

CREATE TABLE campaign_message (
    campaign_id UUID        NOT NULL REFERENCES campaign (id) ON DELETE CASCADE,
    position    INTEGER     NOT NULL,
    role        TEXT        NOT NULL CHECK (role IN ('user', 'assistant')),
    content     TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (campaign_id, position)
);

-- A version never changes after it is saved, apart from its status. An edit makes a new one.
CREATE TABLE campaign_version (
    campaign_id UUID        NOT NULL REFERENCES campaign (id) ON DELETE CASCADE,
    version     INTEGER     NOT NULL CHECK (version > 0),
    status      TEXT        NOT NULL CHECK (status IN ('draft', 'waiting_for_lead', 'live', 'replaced', 'stopped')),
    segment     TEXT        NOT NULL REFERENCES segment (name),
    discount    SMALLINT    NOT NULL CHECK (discount BETWEEN 0 AND 70),
    audience    INTEGER     NOT NULL CHECK (audience >= 0),
    message_ar  TEXT        NOT NULL,
    message_en  TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (campaign_id, version)
);
-- At most one live version per campaign, enforced by the database. The shop reads only these rows.
CREATE UNIQUE INDEX one_live_version ON campaign_version (campaign_id) WHERE status = 'live';
-- The Marketing Lead's queue.
CREATE INDEX version_waiting ON campaign_version (campaign_id) WHERE status = 'waiting_for_lead';

CREATE TABLE campaign_version_product (
    campaign_id UUID    NOT NULL,
    version     INTEGER NOT NULL,
    sku         TEXT    NOT NULL REFERENCES product (sku),
    PRIMARY KEY (campaign_id, version, sku),
    FOREIGN KEY (campaign_id, version) REFERENCES campaign_version (campaign_id, version) ON DELETE CASCADE
);

-- Who approved exactly which version, and when.
CREATE TABLE approval (
    campaign_id UUID        NOT NULL,
    version     INTEGER     NOT NULL,
    step        TEXT        NOT NULL CHECK (step IN ('manager', 'lead')),
    staff_id    TEXT        NOT NULL REFERENCES staff (id),
    approved_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (campaign_id, version, step),
    FOREIGN KEY (campaign_id, version) REFERENCES campaign_version (campaign_id, version)
);
CREATE INDEX approval_by_staff ON approval (staff_id, approved_at DESC);  -- audit: what did this person approve?

-- POSTGRES ONLY
-- Approvals are an audit record, so nobody can change or remove one.
CREATE FUNCTION keep_approval() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'approvals cannot be changed';
END $$;
CREATE TRIGGER approval_is_permanent BEFORE UPDATE OR DELETE ON approval FOR EACH ROW EXECUTE FUNCTION keep_approval();
