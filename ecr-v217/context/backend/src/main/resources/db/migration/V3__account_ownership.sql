CREATE TABLE account (
 id text PRIMARY KEY,
 email text UNIQUE,
 display_name text NOT NULL,
 role text NOT NULL CHECK(role IN ('Farmer','Consumer','Business')),
 password_hash text,
 CHECK ((email IS NULL AND password_hash IS NULL AND id=role)
     OR (email IS NOT NULL AND password_hash IS NOT NULL AND id<>role))
);
INSERT INTO account(id,display_name,role) VALUES
 ('Farmer','My Farm','Farmer'),('Business','Demo Business','Business'),('Consumer','Demo Consumer','Consumer');
ALTER TABLE lot ADD COLUMN seller text REFERENCES account(id);
ALTER TABLE demand ADD COLUMN requester text REFERENCES account(id);
ALTER TABLE trade ADD COLUMN buyer text REFERENCES account(id);
UPDATE lot SET seller='Farmer';
UPDATE demand SET requester='Business';
UPDATE trade SET buyer=role;
ALTER TABLE lot ALTER COLUMN seller SET NOT NULL;
ALTER TABLE demand ALTER COLUMN requester SET NOT NULL;
ALTER TABLE trade ALTER COLUMN buyer SET NOT NULL;
CREATE INDEX lot_seller ON lot(seller);
CREATE INDEX demand_requester ON demand(requester);
CREATE INDEX trade_buyer ON trade(buyer,id DESC);
CREATE INDEX trade_lot ON trade(lot);
