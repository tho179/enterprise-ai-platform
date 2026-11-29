-- identity-service owns the accounts. workplace-service keeps a copy for its own
-- rules (who manages whom, names on requests) and for the foreign keys of leave
-- requests, tickets, approvals and notifications. The copy follows user.upserted
-- events and is reloaded at startup (UserDirectorySync); it never holds passwords.
ALTER TABLE users RENAME TO user_directory;
ALTER TABLE user_directory DROP COLUMN password;
ALTER TABLE user_directory RENAME CONSTRAINT users_pkey TO user_directory_pkey;
-- Events may bring an employee before their manager: no foreign key inside the copy.
ALTER TABLE user_directory DROP CONSTRAINT users_manager_id_fkey;
