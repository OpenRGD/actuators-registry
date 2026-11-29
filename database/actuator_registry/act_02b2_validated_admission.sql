-- ACT-02B.2: closed system-role admission; no login or public RPC.
CREATE ROLE rgd_actuator_writer NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE rgd_actuator_admission_engine NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
-- Administrative rollback canary only. No API-role membership.
GRANT rgd_actuator_writer TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT rgd_actuator_admission_engine TO postgres WITH INHERIT FALSE, SET TRUE;
GRANT USAGE ON SCHEMA actuator_registry TO rgd_actuator_writer, rgd_actuator_admission_engine;
CREATE TABLE actuator_registry.admission_receipt (
 bundle_digest text PRIMARY KEY REFERENCES actuator_registry.assertion_bundle(digest),
 ontology_digest text NOT NULL REFERENCES actuator_registry.artifact(digest),
 policy_digest text NOT NULL REFERENCES actuator_registry.artifact(digest),
 admission_profile text NOT NULL CHECK(admission_profile='ACT-02B.2-PRIVATE-ADMISSION-V1'),
 db_principal text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE actuator_registry.admission_receipt ENABLE ROW LEVEL SECURITY;
ALTER TABLE actuator_registry.admission_receipt FORCE ROW LEVEL SECURITY;
CREATE TRIGGER immutable_rows BEFORE UPDATE OR DELETE ON actuator_registry.admission_receipt
 FOR EACH ROW EXECUTE FUNCTION actuator_registry.reject_mutation();
CREATE TRIGGER immutable_truncate BEFORE TRUNCATE ON actuator_registry.admission_receipt
 FOR EACH STATEMENT EXECUTE FUNCTION actuator_registry.reject_mutation();
-- The engine is neither table owner nor BYPASSRLS. The writer has no table grants.
DO $$
DECLARE t text;
BEGIN
 FOREACH t IN ARRAY ARRAY['artifact','model_revision','assertion_bundle','admission_receipt'] LOOP
  EXECUTE format('GRANT SELECT, INSERT ON actuator_registry.%I TO rgd_actuator_admission_engine',t);
  EXECUTE format('CREATE POLICY engine_read ON actuator_registry.%I FOR SELECT TO rgd_actuator_admission_engine USING (true)',t);
  IF t='model_revision' THEN
   EXECUTE format('CREATE POLICY engine_insert ON actuator_registry.%I FOR INSERT TO rgd_actuator_admission_engine WITH CHECK (data_class=''unreviewed_candidate'')',t);
  ELSE
   EXECUTE format('CREATE POLICY engine_insert ON actuator_registry.%I FOR INSERT TO rgd_actuator_admission_engine WITH CHECK (true)',t);
  END IF;
 END LOOP;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA actuator_registry FROM PUBLIC, anon, authenticated, service_role, authenticator, rgd_actuator_writer;

CREATE FUNCTION actuator_registry.admit_candidate(p_model bytea,p_bundle bytea,p_ontology bytea,p_policy bytea)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog
AS $$
DECLARE
 m jsonb; b jsonb; mp jsonb; prev jsonb; defs jsonb;
 mid text; rev integer; md text; bd text; od text; pd text; prior_digest text;
 prior_revision integer; existing record; item record;
BEGIN
 -- This is a direct PostgreSQL SYSTEM principal, not a Supabase Auth endpoint.
 -- Reject REST/JWT context and require the deliberately selected writer role.
 IF current_setting('role',true) IS DISTINCT FROM 'rgd_actuator_writer'
    OR session_user::text NOT IN ('postgres','rgd_actuator_ingest_login')
    OR NOT pg_has_role(session_user,'rgd_actuator_writer','MEMBER')
    OR coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}') <> '{}'
 THEN RAISE EXCEPTION 'ADMISSION_ROLE_REQUIRED' USING ERRCODE='42501'; END IF;
 IF p_model IS NULL OR p_bundle IS NULL OR p_ontology IS NULL OR p_policy IS NULL
    OR octet_length(p_model) NOT BETWEEN 1 AND 262144 OR octet_length(p_bundle) NOT BETWEEN 1 AND 262144
    OR octet_length(p_ontology) NOT BETWEEN 1 AND 262144 OR octet_length(p_policy) NOT BETWEEN 1 AND 262144
 THEN RAISE EXCEPTION 'ADMISSION_BYTE_BUDGET' USING ERRCODE='22023'; END IF;
 IF NOT (convert_from(p_model,'UTF8') IS JSON OBJECT WITH UNIQUE KEYS)
    OR NOT (convert_from(p_bundle,'UTF8') IS JSON OBJECT WITH UNIQUE KEYS)
 THEN RAISE EXCEPTION 'ADMISSION_JSON_OBJECT_REQUIRED' USING ERRCODE='22023'; END IF;
 m:=convert_from(p_model,'UTF8')::jsonb; b:=convert_from(p_bundle,'UTF8')::jsonb;
 md:='sha256:'||encode(sha256(p_model),'hex'); bd:='sha256:'||encode(sha256(p_bundle),'hex');
 od:='sha256:'||encode(sha256(p_ontology),'hex'); pd:='sha256:'||encode(sha256(p_policy),'hex');
 IF od<>'sha256:4a5ef86c68bb6b12017973f3c8c9a4fe7f43189d2640605ed75d27cb8998786d' OR pd<>'sha256:d0b4dc13c47cee5ed3d2f4ac914125cddbf82fe4be75bd20f4f027d21aca4875'
 THEN RAISE EXCEPTION 'DEFINITION_PIN_MISMATCH' USING ERRCODE='22023'; END IF;
 defs:=jsonb_build_object('ontology_sha256',od,'assertion_policy_sha256',pd);
 IF m->>'schema_version' IS DISTINCT FROM '0.1.0-candidate'
    OR b->>'schema_version' IS DISTINCT FROM '0.1.0-candidate'
    OR m->>'record_kind' IS DISTINCT FROM 'actuator_model'
    OR b->>'record_kind' IS DISTINCT FROM 'actuator_assertion_bundle'
    OR m->>'maturity' IS DISTINCT FROM 'candidate' OR b->>'maturity' IS DISTINCT FROM 'candidate'
    OR m->>'data_class' IS DISTINCT FROM 'unreviewed_candidate'
    OR b->>'data_class' IS DISTINCT FROM 'unreviewed_candidate'
    OR m->'publication_authorized' IS DISTINCT FROM 'false'::jsonb
    OR b->'publication_authorized' IS DISTINCT FROM 'false'::jsonb
    OR m->'physical_execution_authorized' IS DISTINCT FROM 'false'::jsonb
    OR b->'physical_execution_authorized' IS DISTINCT FROM 'false'::jsonb
 THEN RAISE EXCEPTION 'PRIVATE_CANDIDATE_REQUIRED' USING ERRCODE='22023'; END IF;
 mid:=m->>'model_id';
 IF mid IS NULL OR length(mid)<>63 OR mid !~ '^urn:openrgd:actuator:model:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
    OR mid LIKE 'urn:openrgd:actuator:model:00000000-0000-4000-8000-%'
    OR jsonb_typeof(m->'revision') IS DISTINCT FROM 'number' OR coalesce(m->>'revision','') !~ '^[1-9][0-9]{0,9}$'
 THEN RAISE EXCEPTION 'MODEL_ID_OR_REVISION_INVALID' USING ERRCODE='22023'; END IF;
 rev:=(m->>'revision')::integer;
 mp:=jsonb_build_object('model_id',mid,'revision',rev,'digest_profile','OPENRGD_ACTUATOR_MODEL_JSON_BYTES_SHA256_V0_1','digest',md);
 IF b->'model_pin' IS DISTINCT FROM mp OR b->'definition_pins' IS DISTINCT FROM defs
 THEN RAISE EXCEPTION 'BUNDLE_PIN_MISMATCH' USING ERRCODE='22023'; END IF;
 IF jsonb_typeof(b->'sources') IS DISTINCT FROM 'array' OR jsonb_typeof(b->'assertions') IS DISTINCT FROM 'array'
 THEN RAISE EXCEPTION 'BUNDLE_ARRAYS_REQUIRED' USING ERRCODE='22023'; END IF;
 IF jsonb_array_length(b->'sources') NOT BETWEEN 1 AND 64 OR jsonb_array_length(b->'assertions') NOT BETWEEN 1 AND 128
    OR EXISTS(SELECT 1 FROM jsonb_array_elements(b->'sources') s WHERE s->>'kind' IS NULL OR s->>'kind'='synthetic' OR s#>>'{rights,status}' IS NULL OR s#>>'{rights,status}'='synthetic' OR s->>'review_state' IS DISTINCT FROM 'pending_review')
    OR EXISTS(SELECT 1 FROM jsonb_array_elements(b->'assertions') a WHERE a->>'origin' IS NULL OR a->>'origin'='synthetic' OR a->>'review_state' IS DISTINCT FROM 'pending_review')
 THEN RAISE EXCEPTION 'UNREVIEWED_EVIDENCE_REQUIRED' USING ERRCODE='22023'; END IF;
 -- A per-model transaction lock serializes concurrent identical/revision claims.
 PERFORM pg_advisory_xact_lock(hashtextextended('actuator_registry:'||mid,0));
 prev:=m->'predecessor';
 IF rev=1 THEN
  IF prev IS DISTINCT FROM 'null'::jsonb THEN RAISE EXCEPTION 'GENESIS_PREDECESSOR' USING ERRCODE='22023'; END IF;
 ELSE
  prior_revision:=rev-1; prior_digest:=prev->>'digest';
  IF prior_digest IS NULL OR prev IS DISTINCT FROM jsonb_build_object('model_id',mid,'revision',prior_revision,'digest_profile','OPENRGD_ACTUATOR_MODEL_JSON_BYTES_SHA256_V0_1','digest',prior_digest)
     OR NOT EXISTS (SELECT 1 FROM actuator_registry.model_revision r WHERE r.model_id=mid AND r.revision=prior_revision AND r.digest=prior_digest AND r.data_class='unreviewed_candidate')
  THEN RAISE EXCEPTION 'PREDECESSOR_NOT_ADMITTED' USING ERRCODE='23503'; END IF;
 END IF;
 SELECT r.digest,r.data_class,r.predecessor_revision,r.predecessor_digest INTO existing
 FROM actuator_registry.model_revision r WHERE r.model_id=mid AND r.revision=rev;
 IF FOUND AND (existing.digest IS DISTINCT FROM md OR existing.data_class IS DISTINCT FROM 'unreviewed_candidate'
    OR existing.predecessor_revision IS DISTINCT FROM prior_revision OR existing.predecessor_digest IS DISTINCT FROM prior_digest)
 THEN RAISE EXCEPTION 'MODEL_REVISION_CONFLICT' USING ERRCODE='23505'; END IF;
 -- Preserve exact bytes. Hash match is integrity, not authenticity.
 FOR item IN SELECT * FROM (VALUES (od,p_ontology),(pd,p_policy),(md,p_model),(bd,p_bundle)) AS x(d,p) LOOP
  INSERT INTO actuator_registry.artifact(digest,payload) VALUES(item.d,item.p) ON CONFLICT (digest) DO NOTHING;
  IF NOT EXISTS (SELECT 1 FROM actuator_registry.artifact a WHERE a.digest=item.d AND a.payload=item.p)
  THEN RAISE EXCEPTION 'ARTIFACT_BYTES_MISMATCH' USING ERRCODE='22023'; END IF;
 END LOOP;
 INSERT INTO actuator_registry.model_revision(model_id,revision,digest,data_class,predecessor_revision,predecessor_digest)
 VALUES(mid,rev,md,'unreviewed_candidate',prior_revision,prior_digest) ON CONFLICT (model_id,revision) DO NOTHING;
 INSERT INTO actuator_registry.assertion_bundle(digest,model_digest) VALUES(bd,md) ON CONFLICT (digest) DO NOTHING;
 IF NOT EXISTS (SELECT 1 FROM actuator_registry.assertion_bundle x WHERE x.digest=bd AND x.model_digest=md)
 THEN RAISE EXCEPTION 'BUNDLE_MODEL_CONFLICT' USING ERRCODE='23505'; END IF;
 INSERT INTO actuator_registry.admission_receipt(bundle_digest,ontology_digest,policy_digest,admission_profile,db_principal)
 VALUES(bd,od,pd,'ACT-02B.2-PRIVATE-ADMISSION-V1',session_user::text) ON CONFLICT (bundle_digest) DO NOTHING;
 IF NOT EXISTS (SELECT 1 FROM actuator_registry.admission_receipt r WHERE r.bundle_digest=bd AND r.ontology_digest=od AND r.policy_digest=pd)
 THEN RAISE EXCEPTION 'RECEIPT_CONFLICT' USING ERRCODE='23505'; END IF;
 RETURN jsonb_build_object('model_pin',mp,'bundle_digest',bd,'definition_pins',defs,
   'state','PRIVATE_CANDIDATE','admission_profile','ACT-02B.2-PRIVATE-ADMISSION-V1',
   'identity_verified',false,'evidence_verified',false,'rights_verified',false,
   'publication_authorized',false,'physical_execution_authorized',false);
END $$;
-- The definer is a narrowly scoped NOLOGIN engine, NOT postgres and not a table owner.
GRANT CREATE ON SCHEMA actuator_registry TO rgd_actuator_admission_engine;
ALTER FUNCTION actuator_registry.admit_candidate(bytea,bytea,bytea,bytea) OWNER TO rgd_actuator_admission_engine;
REVOKE CREATE ON SCHEMA actuator_registry FROM rgd_actuator_admission_engine;
REVOKE ALL ON FUNCTION actuator_registry.admit_candidate(bytea,bytea,bytea,bytea)
 FROM PUBLIC, anon, authenticated, service_role, authenticator;
GRANT EXECUTE ON FUNCTION actuator_registry.admit_candidate(bytea,bytea,bytea,bytea) TO rgd_actuator_writer;
