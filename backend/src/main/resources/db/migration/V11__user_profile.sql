-- Accounts are provisioned by an administrator (ADR 0012): HR details the admin
-- keeps, a phone the user keeps, and password state for the first-login change
-- and for ending older sessions after a password change.
ALTER TABLE users ADD COLUMN position varchar(120);
ALTER TABLE users ADD COLUMN department varchar(120);
ALTER TABLE users ADD COLUMN phone varchar(30);
ALTER TABLE users ADD COLUMN must_change_password boolean NOT NULL DEFAULT false;
ALTER TABLE users ADD COLUMN password_changed_at timestamp;
ALTER TABLE users ADD COLUMN updated_at timestamp;

-- Demo accounts: positions so the profile pages show something real.
UPDATE users SET position = 'Quản trị hệ thống', department = 'Phòng Công nghệ thông tin' WHERE email = 'admin@congty.vn';
UPDATE users SET position = 'Trưởng phòng', department = 'Phòng Hành chính - Nhân sự' WHERE email = 'manager@congty.vn';
UPDATE users SET position = 'Chuyên viên', department = 'Phòng Hành chính - Nhân sự' WHERE email = 'nva@congty.vn';
UPDATE users SET position = 'Chuyên viên', department = 'Phòng Kinh doanh' WHERE email = 'lhb@congty.vn';
UPDATE users SET position = 'Kế toán viên', department = 'Phòng Tài chính - Kế toán' WHERE email = 'vtc@congty.vn';
UPDATE users SET position = 'Kỹ thuật viên hỗ trợ IT', department = 'Phòng Công nghệ thông tin' WHERE email = 'it@congty.vn';
