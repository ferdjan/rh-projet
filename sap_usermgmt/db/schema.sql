-- SAP-inspired infotypes + RBAC
-- PostgreSQL

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ---------------------------------------------------------------------------
-- Core employee
-- ---------------------------------------------------------------------------
CREATE TABLE employees (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    personnel_number VARCHAR(32) NOT NULL UNIQUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- IT0001 Organizational assignment
CREATE TABLE it0001_organizational_assignment (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id     UUID NOT NULL REFERENCES employees (id) ON DELETE CASCADE,
    department      VARCHAR(128) NOT NULL,
    position_title  VARCHAR(128) NOT NULL,
    valid_from      DATE NOT NULL,
    valid_to        DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_it0001_employee_dates ON it0001_organizational_assignment (employee_id, valid_from, valid_to);

-- IT0002 Personal data
CREATE TABLE it0002_personal_data (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id     UUID NOT NULL REFERENCES employees (id) ON DELETE CASCADE,
    first_name      VARCHAR(128) NOT NULL,
    last_name       VARCHAR(128) NOT NULL,
    birth_date      DATE,
    valid_from      DATE NOT NULL,
    valid_to        DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_it0002_employee_dates ON it0002_personal_data (employee_id, valid_from, valid_to);

-- IT0008 Compensation
CREATE TABLE it0008_compensation (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id     UUID NOT NULL REFERENCES employees (id) ON DELETE CASCADE,
    base_salary     NUMERIC(14, 2) NOT NULL DEFAULT 0,
    allowances      NUMERIC(14, 2) NOT NULL DEFAULT 0,
    valid_from      DATE NOT NULL,
    valid_to        DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_it0008_employee_dates ON it0008_compensation (employee_id, valid_from, valid_to);

-- ---------------------------------------------------------------------------
-- RBAC
-- ---------------------------------------------------------------------------
CREATE TABLE roles (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(64) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE permissions (
    id          SERIAL PRIMARY KEY,
    code        VARCHAR(128) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE role_permissions (
    role_id        INTEGER NOT NULL REFERENCES roles (id) ON DELETE CASCADE,
    permission_id  INTEGER NOT NULL REFERENCES permissions (id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE app_users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(64) NOT NULL UNIQUE,
    password_hash   VARCHAR(128) NOT NULL,
    role_id         INTEGER NOT NULL REFERENCES roles (id),
    employee_id     UUID REFERENCES employees (id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- Seed RBAC + demo users (passwords: admin123, editor123, viewer123)
-- SHA256 hex for demo only — not for production
-- ---------------------------------------------------------------------------
INSERT INTO roles (name, description) VALUES
    ('admin', 'Full access'),
    ('hr_editor', 'HR can create and edit master data'),
    ('hr_viewer', 'Read-only HR')
ON CONFLICT (name) DO NOTHING;

INSERT INTO permissions (code, description) VALUES
    ('tile.master_data', 'Launchpad: Master Data tile'),
    ('tile.hiring_wizard', 'Launchpad: Hiring wizard tile'),
    ('screen.master_data', 'Open Master Data screen'),
    ('screen.hiring_wizard', 'Open Hiring wizard'),
    ('data.write', 'Create/update infotypes'),
    ('tcode.execute', 'Use T-Code bar')
ON CONFLICT (code) DO NOTHING;

-- admin: all
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r CROSS JOIN permissions p WHERE r.name = 'admin'
ON CONFLICT DO NOTHING;

-- hr_editor
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code IN (
    'tile.master_data', 'tile.hiring_wizard', 'screen.master_data',
    'screen.hiring_wizard', 'data.write', 'tcode.execute'
) WHERE r.name = 'hr_editor'
ON CONFLICT DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON p.code IN (
    'tile.master_data', 'screen.master_data', 'tcode.execute'
) WHERE r.name = 'hr_viewer'
ON CONFLICT DO NOTHING;

-- Demo app_users are inserted by sap_usermgmt.db.init_db (SHA-256 of password).
