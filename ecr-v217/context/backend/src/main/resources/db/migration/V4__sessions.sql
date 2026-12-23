ALTER TABLE account ADD COLUMN verified boolean NOT NULL DEFAULT false;
ALTER TABLE account ADD COLUMN google_subject text UNIQUE;
CREATE TABLE login_session(
 id text PRIMARY KEY, owner_id text NOT NULL REFERENCES account(id),
 refresh_digest text NOT NULL UNIQUE, deadline timestamptz NOT NULL DEFAULT now()+interval '8 hours'
);
CREATE INDEX login_owner ON login_session(owner_id);
CREATE TABLE account_action(
 owner_id text NOT NULL REFERENCES account(id), purpose text NOT NULL,
 digest text NOT NULL UNIQUE, expires timestamptz NOT NULL DEFAULT now()+interval '15 minutes',
 PRIMARY KEY(owner_id,purpose)
);
CREATE TABLE auth_rate(bucket text PRIMARY KEY, attempts integer NOT NULL, until_at timestamptz NOT NULL);
