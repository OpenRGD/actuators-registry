-- Rehearsal only. Run entire transaction, never strip ROLLBACK.
-- Check explicit API ACL preservation, NOT end-to-end authentication behavior.
BEGIN;
SET LOCAL lock_timeout='2s';
DO $$
DECLARE f regprocedure; r text;
BEGIN
 FOREACH f IN ARRAY ARRAY['public.can_access_robot(uuid,uuid,text)'::regprocedure,
 'public.get_public_robots()'::regprocedure,'public.handle_new_user()'::regprocedure,
 'public.is_super_admin(uuid)'::regprocedure] LOOP
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
   IF NOT has_function_privilege(r,f,'EXECUTE') THEN RAISE EXCEPTION 'LEGACY_GRANT_PRECHECK'; END IF;
  END LOOP;
  EXECUTE format('REVOKE EXECUTE ON FUNCTION %s FROM PUBLIC',f);
  FOREACH r IN ARRAY ARRAY['anon','authenticated','service_role'] LOOP
   IF NOT has_function_privilege(r,f,'EXECUTE') THEN RAISE EXCEPTION 'LEGACY_GRANT_REGRESSION'; END IF;
  END LOOP;
  FOREACH r IN ARRAY ARRAY['rgd_actuator_writer','rgd_actuator_admission_engine'] LOOP
   IF has_function_privilege(r,f,'EXECUTE') THEN RAISE EXCEPTION 'ACT_ROLE_STILL_HAS_EXECUTE'; END IF;
  END LOOP;
 END LOOP;
END $$;
ROLLBACK;
