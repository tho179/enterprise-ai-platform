-- identity-service: its tables as they stood in the monolith when it was split
-- (ADR 0015). A database copied from the monolith already has them and
-- starts at version 1 (baseline-on-migrate); an empty one is created here.

CREATE TABLE users (
    id uuid NOT NULL,
    created_at timestamp(6) without time zone NOT NULL,
    email character varying(255) NOT NULL,
    full_name character varying(255) NOT NULL,
    password character varying(255) NOT NULL,
    role character varying(255) NOT NULL,
    active boolean,
    manager_id uuid,
    "position" character varying(120),
    department character varying(120),
    phone character varying(30),
    must_change_password boolean DEFAULT false NOT NULL,
    password_changed_at timestamp without time zone,
    updated_at timestamp without time zone
);

ALTER TABLE ONLY users
    ADD CONSTRAINT uk6dotkott2kjsp8vw4d0m25fb7 UNIQUE (email);

ALTER TABLE ONLY users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);

ALTER TABLE ONLY users
    ADD CONSTRAINT users_manager_id_fkey FOREIGN KEY (manager_id) REFERENCES users(id) ON DELETE SET NULL;

CREATE INDEX idx_users_manager ON users USING btree (manager_id);
