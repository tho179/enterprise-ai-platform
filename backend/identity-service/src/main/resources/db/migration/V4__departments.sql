-- Departments as a catalogue instead of free text on each account. The first six
-- are the choices the Users page used to offer; any other name already typed on an
-- account becomes a department of its own, so nobody loses theirs.
CREATE TABLE departments (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code character varying(20) NOT NULL UNIQUE,
    name character varying(120) NOT NULL UNIQUE,
    field character varying(120),
    head_id uuid REFERENCES users (id) ON DELETE SET NULL,
    created_at timestamp without time zone NOT NULL DEFAULT now()
);

INSERT INTO departments (code, name, field) VALUES
    ('BGD', 'Ban Giám đốc', 'Điều hành'),
    ('HCNS', 'Phòng Hành chính - Nhân sự', 'Nhân sự'),
    ('TCKT', 'Phòng Tài chính - Kế toán', 'Tài chính, kế toán'),
    ('KD', 'Phòng Kinh doanh', 'Kinh doanh'),
    ('MKT', 'Phòng Marketing', 'Marketing'),
    ('CNTT', 'Phòng Công nghệ thông tin', 'Công nghệ thông tin');

INSERT INTO departments (code, name)
SELECT 'PB' || row_number() OVER (ORDER BY min(trim(u.department))), min(trim(u.department))
FROM users u
WHERE trim(coalesce(u.department, '')) <> ''
  AND NOT EXISTS (SELECT 1 FROM departments d WHERE lower(d.name) = lower(trim(u.department)))
GROUP BY lower(trim(u.department));

ALTER TABLE users ADD COLUMN department_id uuid REFERENCES departments (id);
UPDATE users u SET department_id = d.id FROM departments d WHERE lower(d.name) = lower(trim(u.department));
ALTER TABLE users DROP COLUMN department;

-- An account without a value has always counted as active; say so in the data.
UPDATE users SET active = true WHERE active IS NULL;
ALTER TABLE users ALTER COLUMN active SET NOT NULL, ALTER COLUMN active SET DEFAULT true;

CREATE INDEX idx_users_department ON users (department_id);
CREATE INDEX idx_users_created ON users (created_at DESC);
