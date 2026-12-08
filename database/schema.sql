-- University Lost & Found Portal: PostgreSQL schema
-- Matches backend/app/models.py. Run: psql -d lostfound -f database/schema.sql

BEGIN;

DROP VIEW IF EXISTS v_open_reports, v_pending_claims, v_dashboard_stats;
DROP TABLE IF EXISTS report_status_history, audit_logs, notifications, feedback, claims, report_images, reports, users CASCADE;
DROP TYPE IF EXISTS role_t, report_type_t, report_status_t, claim_status_t;

CREATE TYPE role_t          AS ENUM ('student', 'staff', 'admin');
CREATE TYPE report_type_t   AS ENUM ('lost', 'found');
-- open/claimed/returned/closed = normal lifecycle; hidden/duplicate/removed = admin moderation (FR-21, FR-28)
CREATE TYPE report_status_t AS ENUM ('open', 'claimed', 'returned', 'closed', 'hidden', 'duplicate', 'removed');
CREATE TYPE claim_status_t  AS ENUM ('pending', 'approved', 'rejected');

-- Accounts (students, staff, admins)
CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(255) NOT NULL UNIQUE,
    registration_number VARCHAR(30) UNIQUE,        -- students only (FR-01, FR-02); NULL for admin/staff
    password_hash VARCHAR(255) NOT NULL,           -- bcrypt hash, never plain text
    role          role_t       NOT NULL DEFAULT 'student',
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP    NOT NULL DEFAULT now()
);

-- Lost and found reports
CREATE TABLE reports (
    id          SERIAL PRIMARY KEY,
    owner_id    INTEGER         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type        report_type_t   NOT NULL,
    title       VARCHAR(150)    NOT NULL,
    description TEXT            NOT NULL,
    category    VARCHAR(60)     NOT NULL,
    location    VARCHAR(150)    NOT NULL,
    date_event  TIMESTAMP       NOT NULL,
    status      report_status_t NOT NULL DEFAULT 'open',
    created_at  TIMESTAMP       NOT NULL DEFAULT now()
);

-- Photos attached to a report
CREATE TABLE report_images (
    id        SERIAL PRIMARY KEY,
    report_id INTEGER      NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    file_path VARCHAR(255) NOT NULL
);

-- Who changed a report's status, when and why (FR-20, FR-21)
CREATE TABLE report_status_history (
    id         SERIAL PRIMARY KEY,
    report_id  INTEGER         NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    old_status report_status_t,                      -- NULL for the first entry (creation)
    new_status report_status_t NOT NULL,
    actor_id   INTEGER         REFERENCES users(id) ON DELETE SET NULL,
    note       VARCHAR(255)    NOT NULL DEFAULT '',
    created_at TIMESTAMP       NOT NULL DEFAULT now()
);

-- Ownership claims, reviewed by an admin
CREATE TABLE claims (
    id          SERIAL PRIMARY KEY,
    report_id   INTEGER        NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    claimant_id INTEGER        NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    proof_text  TEXT           NOT NULL,                 -- claimant's explanation (FR-32)
    identifying_details TEXT   NOT NULL DEFAULT '',      -- optional extra proof (FR-32)
    status      claim_status_t NOT NULL DEFAULT 'pending',
    reviewed_by INTEGER        REFERENCES users(id) ON DELETE SET NULL,
    decision_note VARCHAR(500) NOT NULL DEFAULT '',      -- required when rejecting (FR-38)
    decided_at  TIMESTAMP,                               -- FR-39
    created_at  TIMESTAMP      NOT NULL DEFAULT now()
);

CREATE TABLE feedback (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER   NOT NULL REFERENCES users(id)  ON DELETE CASCADE,
    claim_id   INTEGER   NOT NULL REFERENCES claims(id) ON DELETE CASCADE,   -- the approved claim = the recovery
    rating     INTEGER   NOT NULL CHECK (rating >= 1),   -- upper limit is set in the app config (SRS TBD-09)
    comment    TEXT      NOT NULL DEFAULT '',
    reopened   BOOLEAN   NOT NULL DEFAULT FALSE,         -- admin allowed the author to correct it (FR-56)
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT uq_feedback_user_claim UNIQUE (user_id, claim_id)   -- no duplicate feedback (FR-56)
);

CREATE TABLE notifications (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message    VARCHAR(255) NOT NULL,
    report_id  INTEGER      REFERENCES reports(id) ON DELETE CASCADE,   -- what the notification is about
    is_read    BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP    NOT NULL DEFAULT now()
);

-- Record of important actions (logins, claim decisions, deletions)
CREATE TABLE audit_logs (
    id         SERIAL PRIMARY KEY,
    actor_id   INTEGER      REFERENCES users(id) ON DELETE SET NULL,
    action     VARCHAR(100) NOT NULL,
    detail     TEXT         NOT NULL DEFAULT '',
    created_at TIMESTAMP    NOT NULL DEFAULT now()
);

-- Indexes for search, filters and dashboards
CREATE INDEX idx_reports_owner    ON reports(owner_id);
CREATE INDEX idx_reports_type     ON reports(type);
CREATE INDEX idx_reports_status   ON reports(status);
CREATE INDEX idx_reports_category ON reports(category);
CREATE INDEX idx_reports_created  ON reports(created_at DESC);
CREATE INDEX idx_history_report   ON report_status_history(report_id, created_at);
CREATE INDEX idx_claims_report    ON claims(report_id);
CREATE INDEX idx_claims_claimant  ON claims(claimant_id);
CREATE INDEX idx_feedback_claim   ON feedback(claim_id);
CREATE INDEX idx_claims_status    ON claims(status);
CREATE INDEX idx_notif_user       ON notifications(user_id, is_read);
CREATE INDEX idx_audit_created    ON audit_logs(created_at DESC);

-- A student can have only one pending claim per report
CREATE UNIQUE INDEX uq_one_pending_claim
    ON claims(report_id, claimant_id) WHERE status = 'pending';

-- Handy views for the API and admin dashboard
CREATE VIEW v_open_reports AS
SELECT r.*, u.full_name AS owner_name
FROM reports r JOIN users u ON u.id = r.owner_id
WHERE r.status = 'open';

CREATE VIEW v_pending_claims AS
SELECT c.id, c.report_id, r.title AS item_title, c.claimant_id,
       u.full_name AS claimant_name, c.proof_text, c.created_at
FROM claims c
JOIN reports r ON r.id = c.report_id
JOIN users   u ON u.id = c.claimant_id
WHERE c.status = 'pending';

CREATE VIEW v_dashboard_stats AS
SELECT (SELECT count(*) FROM reports)                              AS total_reports,
       (SELECT count(*) FROM reports WHERE status = 'open')        AS open_reports,
       (SELECT count(*) FROM reports WHERE status = 'returned')    AS returned_reports,
       (SELECT count(*) FROM claims  WHERE status = 'pending')     AS pending_claims;

COMMIT;
