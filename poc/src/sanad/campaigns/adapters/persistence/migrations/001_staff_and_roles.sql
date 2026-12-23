-- Who works here and what each role may do.

CREATE TABLE role (
    name        TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE permission (
    name        TEXT PRIMARY KEY,
    description TEXT NOT NULL
);

CREATE TABLE role_permission (
    role       TEXT NOT NULL REFERENCES role (name),
    permission TEXT NOT NULL REFERENCES permission (name),
    PRIMARY KEY (role, permission)
);

CREATE TABLE category (
    name TEXT PRIMARY KEY
);

CREATE TABLE staff (
    id            TEXT        PRIMARY KEY,
    username      TEXT        NOT NULL UNIQUE,              -- the unique index also serves the login lookup
    full_name     TEXT        NOT NULL,
    password_hash TEXT        NOT NULL,
    role          TEXT        NOT NULL REFERENCES role (name),
    category      TEXT        REFERENCES category (name),
    is_active     BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (role <> 'category_manager' OR category IS NOT NULL)
);

INSERT INTO role (name, description) VALUES
    ('category_manager', 'Builds campaigns for one category'),
    ('marketing_lead',   'Gives the second approval for big campaigns');

INSERT INTO permission (name, description) VALUES
    ('campaign.draft',       'Create and edit own campaigns'),
    ('campaign.approve',     'Approve own campaigns'),
    ('campaign.approve_big', 'Give the second approval'),
    ('campaign.stop',        'Take a live campaign down');

INSERT INTO role_permission (role, permission) VALUES
    ('category_manager', 'campaign.draft'),
    ('category_manager', 'campaign.approve'),
    ('category_manager', 'campaign.stop'),
    ('marketing_lead',   'campaign.approve_big'),
    ('marketing_lead',   'campaign.stop');
