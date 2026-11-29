-- Isolated CI database only; deliberately disposable local credential.
CREATE ROLE rgd_actuator_ingest_login LOGIN PASSWORD 'act-ci-only-disposable' NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT rgd_actuator_writer TO rgd_actuator_ingest_login WITH INHERIT FALSE, SET TRUE;
