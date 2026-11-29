-- ACT-02B.2 follow-up: owner-context ACLs on managed, non-superuser PostgreSQL.
-- Retain original applied migration; its REVOKE/GRANT after ALTER OWNER may be
-- ineffective when postgres has SET membership but does not inherit engine rights.
SET ROLE rgd_actuator_admission_engine;
REVOKE ALL ON FUNCTION actuator_registry.admit_candidate(bytea,bytea,bytea,bytea)
 FROM PUBLIC, anon, authenticated, service_role, authenticator;
GRANT EXECUTE ON FUNCTION actuator_registry.admit_candidate(bytea,bytea,bytea,bytea)
 TO rgd_actuator_writer;
RESET ROLE;
DO $$
DECLARE fn oid := 'actuator_registry.admit_candidate(bytea,bytea,bytea,bytea)'::regprocedure;
DECLARE r text;
BEGIN
 IF NOT has_function_privilege('rgd_actuator_writer',fn,'EXECUTE')
 THEN RAISE EXCEPTION 'WRITER_FUNCTION_GRANT_MISSING'; END IF;
 FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role','authenticator'] LOOP
  IF has_function_privilege(r,fn,'EXECUTE') OR has_schema_privilege(r,'actuator_registry','USAGE')
  THEN RAISE EXCEPTION 'ADMISSION_API_PRIVILEGE_PRESENT: %',r; END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM pg_proc p CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE p.oid=fn AND a.grantee=0 AND a.privilege_type='EXECUTE')
 THEN RAISE EXCEPTION 'ADMISSION_PUBLIC_EXECUTE_PRESENT'; END IF;
END $$;
