-- A single commit-ordered version for the local marketplace. New databases get a separate cache namespace.
CREATE TABLE market_revision (
  singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
  namespace uuid NOT NULL DEFAULT gen_random_uuid(),
  revision bigint NOT NULL DEFAULT (extract(epoch FROM clock_timestamp()) * 1000000)::bigint
);
INSERT INTO market_revision DEFAULT VALUES;
