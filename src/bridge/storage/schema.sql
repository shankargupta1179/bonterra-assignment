-- SPEC 4. Composite foreign keys make cross-nonprofit links impossible.
CREATE TABLE organizations (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
) STRICT;

CREATE TABLE staff (
    id     TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations (id),
    name   TEXT NOT NULL,
    role   TEXT NOT NULL CHECK (role IN ('case_worker', 'program_manager', 'finance')),
    UNIQUE (org_id, id)
) STRICT;

CREATE TABLE participants (
    id     TEXT PRIMARY KEY,
    org_id TEXT NOT NULL REFERENCES organizations (id),
    name   TEXT NOT NULL,
    UNIQUE (org_id, id)
) STRICT;

CREATE TABLE funds (
    id               TEXT PRIMARY KEY,
    org_id           TEXT NOT NULL REFERENCES organizations (id),
    name             TEXT NOT NULL,
    allocation_cents INTEGER NOT NULL CHECK (allocation_cents > 0),
    UNIQUE (org_id, id)
) STRICT;

CREATE TABLE requests (
    id               TEXT PRIMARY KEY,
    org_id           TEXT NOT NULL REFERENCES organizations (id),
    participant_id   TEXT NOT NULL,
    fund_id          TEXT NOT NULL,
    purpose          TEXT NOT NULL,
    amount_cents     INTEGER NOT NULL CHECK (amount_cents > 0),
    status           TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'paid')),
    idempotency_key  TEXT NOT NULL,
    created_by       TEXT NOT NULL,
    created_at       TEXT NOT NULL,
    decided_by       TEXT,
    decided_at       TEXT,
    rejection_reason TEXT,
    UNIQUE (org_id, id),
    UNIQUE (org_id, created_by, idempotency_key),
    FOREIGN KEY (org_id, participant_id) REFERENCES participants (org_id, id),
    FOREIGN KEY (org_id, fund_id)        REFERENCES funds (org_id, id),
    FOREIGN KEY (org_id, created_by)     REFERENCES staff (org_id, id),
    FOREIGN KEY (org_id, decided_by)     REFERENCES staff (org_id, id)
) STRICT;

CREATE INDEX requests_by_fund ON requests (org_id, fund_id, status);

CREATE TABLE payments (
    id           TEXT PRIMARY KEY,
    org_id       TEXT NOT NULL REFERENCES organizations (id),
    request_id   TEXT NOT NULL UNIQUE,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    recorded_by  TEXT NOT NULL,
    recorded_at  TEXT NOT NULL,
    FOREIGN KEY (org_id, request_id)  REFERENCES requests (org_id, id),
    FOREIGN KEY (org_id, recorded_by) REFERENCES staff (org_id, id)
) STRICT;
