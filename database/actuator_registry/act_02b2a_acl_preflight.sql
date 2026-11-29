-- ACT-02B.2A: read-only metadata preflight, no actual function calls.
WITH principals AS (
 SELECT oid,rolname,rolcanlogin,rolinherit,rolsuper,rolcreaterole,rolcreatedb,rolreplication,rolbypassrls
 FROM pg_roles WHERE rolname IN ('rgd_actuator_writer','rgd_actuator_admission_engine','rgd_actuator_ingest_login')
), surfaces AS (
 SELECT p.rolname,n.nspname,
 has_schema_privilege(p.oid,n.oid,'CREATE') AS schema_create,
 (SELECT count(*) FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind IN ('r','p','v','m','f')
  AND (has_table_privilege(p.oid,c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
       OR has_any_column_privilege(p.oid,c.oid,'SELECT,INSERT,UPDATE,REFERENCES'))) AS table_acl,
 (SELECT count(*) FROM pg_class c WHERE c.relnamespace=n.oid AND c.relkind='S'
  AND CASE WHEN c.relkind='S' THEN has_sequence_privilege(p.oid,c.oid,'USAGE,SELECT,UPDATE') ELSE false END) AS sequence_acl,
 (SELECT count(*) FROM pg_proc f WHERE f.pronamespace=n.oid AND has_function_privilege(p.oid,f.oid,'EXECUTE')) AS routines,
 (SELECT count(*) FROM pg_proc f WHERE f.pronamespace=n.oid AND f.prosecdef AND has_function_privilege(p.oid,f.oid,'EXECUTE')) AS definers
 FROM principals p CROSS JOIN pg_namespace n
 WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname NOT IN ('information_schema','actuator_registry')
 AND (has_schema_privilege(p.oid,n.oid,'USAGE') OR has_schema_privilege(p.oid,n.oid,'CREATE'))
)
SELECT * FROM surfaces ORDER BY rolname,nspname;
