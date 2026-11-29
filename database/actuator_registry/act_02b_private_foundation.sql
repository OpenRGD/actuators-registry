-- ACT-02B private foundation. No API exposure or runtime credentials.
CREATE SCHEMA actuator_registry;
REVOKE ALL ON SCHEMA actuator_registry FROM PUBLIC, anon, authenticated, service_role, authenticator;
ALTER DEFAULT PRIVILEGES IN SCHEMA actuator_registry REVOKE ALL ON TABLES FROM PUBLIC, anon, authenticated, service_role, authenticator;
ALTER DEFAULT PRIVILEGES IN SCHEMA actuator_registry REVOKE ALL ON FUNCTIONS FROM PUBLIC, anon, authenticated, service_role, authenticator;
CREATE TABLE actuator_registry.artifact (
 digest text PRIMARY KEY CHECK (digest ~ '^sha256:[0-9a-f]{64}$' AND length(digest)=71),
 payload bytea NOT NULL CHECK(octet_length(payload) BETWEEN 1 AND 262144),
 created_at timestamptz NOT NULL DEFAULT now(),
 CHECK(digest='sha256:'||encode(pg_catalog.sha256(payload),'hex'))
);
CREATE TABLE actuator_registry.model_revision (
 model_id text NOT NULL CHECK(model_id ~ '^urn:openrgd:actuator:model:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$' AND length(model_id)=62),
 revision integer NOT NULL CHECK(revision>=1),
 digest text NOT NULL UNIQUE REFERENCES actuator_registry.artifact(digest),
 data_class text NOT NULL CHECK(data_class IN ('synthetic_fixture','unreviewed_candidate')),
 predecessor_revision integer,
 predecessor_digest text,
 PRIMARY KEY(model_id,revision),
 UNIQUE(model_id,revision,digest,data_class),
 FOREIGN KEY(model_id,predecessor_revision,predecessor_digest,data_class) REFERENCES actuator_registry.model_revision(model_id,revision,digest,data_class),
 CHECK((revision=1 AND predecessor_revision IS NULL AND predecessor_digest IS NULL) OR
       (revision>1 AND predecessor_revision IS NOT NULL AND predecessor_revision=revision-1 AND predecessor_digest IS NOT NULL))
);
CREATE TABLE actuator_registry.assertion_bundle (
 digest text PRIMARY KEY REFERENCES actuator_registry.artifact(digest),
 model_digest text NOT NULL REFERENCES actuator_registry.model_revision(digest)
);
CREATE INDEX ON actuator_registry.assertion_bundle(model_digest);
CREATE TABLE actuator_registry.private_snapshot (
 digest text PRIMARY KEY REFERENCES actuator_registry.artifact(digest)
);
-- Mapping proposals only; no claim of canonical identity equivalence.
CREATE TABLE actuator_registry.catalog_link_candidate (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 model_digest text NOT NULL REFERENCES actuator_registry.model_revision(digest),
 catalog_product_id uuid NOT NULL,
 catalog_organization_id uuid,
 evidence_note text NOT NULL CHECK(length(evidence_note) BETWEEN 1 AND 2048),
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(model_digest,catalog_product_id)
);
CREATE FUNCTION actuator_registry.reject_mutation() RETURNS trigger
 LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog
 AS $$ BEGIN RAISE EXCEPTION 'immutable candidate record' USING ERRCODE='55000'; END; $$;
DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['artifact','model_revision','assertion_bundle','private_snapshot','catalog_link_candidate'] LOOP
  EXECUTE format('ALTER TABLE actuator_registry.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE actuator_registry.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON actuator_registry.%I FOR EACH ROW EXECUTE FUNCTION actuator_registry.reject_mutation()',t);
  EXECUTE format('CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON actuator_registry.%I FOR EACH STATEMENT EXECUTE FUNCTION actuator_registry.reject_mutation()',t);
 END LOOP;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA actuator_registry FROM PUBLIC, anon, authenticated, service_role, authenticator;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA actuator_registry FROM PUBLIC, anon, authenticated, service_role, authenticator;
