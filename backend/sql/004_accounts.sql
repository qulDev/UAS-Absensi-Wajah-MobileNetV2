BEGIN;
CREATE TABLE IF NOT EXISTS accounts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    role text NOT NULL CHECK (role IN ('admin', 'student')),
    student_id bigint UNIQUE REFERENCES students(id),
    username text UNIQUE,
    password_hash text,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'active', 'disabled')),
    CHECK ((role = 'admin' AND student_id IS NULL AND username IS NOT NULL AND username = lower(username) AND btrim(username) <> '')
        OR (role = 'student' AND student_id IS NOT NULL AND username IS NULL)),
    CHECK (status <> 'active' OR password_hash IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS account_sessions (
    token_hash text PRIMARY KEY,
    account_id bigint NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS account_sessions_account ON account_sessions(account_id);
CREATE TABLE IF NOT EXISTS account_tokens (
    token_hash text PRIMARY KEY,
    account_id bigint NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    purpose text NOT NULL CHECK (purpose IN ('activate', 'reset')),
    expires_at timestamptz NOT NULL,
    UNIQUE (account_id, purpose)
);
COMMIT;
