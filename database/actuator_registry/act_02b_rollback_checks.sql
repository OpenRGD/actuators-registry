-- Run in a transaction and roll back; no durable test data.
BEGIN;
DO $$
DECLARE d text; d2 text; m text := 'urn:openrgd:actuator:model:00000000-0000-4000-8000-000000000001'; t text;
BEGIN
 d := 'sha256:'||encode(sha256(convert_to('ACT-02B rollback test','UTF8')),'hex');
 d2 := 'sha256:'||encode(sha256(convert_to('ACT-02B rollback test 2','UTF8')),'hex');
 INSERT INTO actuator_registry.artifact(digest,payload) VALUES(d,convert_to('ACT-02B rollback test','UTF8')),(d2,convert_to('ACT-02B rollback test 2','UTF8'));
 INSERT INTO actuator_registry.model_revision(model_id,revision,digest,data_class) VALUES(m,1,d,'synthetic_fixture');
 BEGIN
  INSERT INTO actuator_registry.model_revision(model_id,revision,digest,data_class,predecessor_revision,predecessor_digest) VALUES(m,3,d2,'synthetic_fixture',2,d);
  RAISE EXCEPTION 'missing predecessor accepted';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
  INSERT INTO actuator_registry.artifact(digest,payload) VALUES('sha256:'||repeat('0',64),convert_to('bad','UTF8'));
  RAISE EXCEPTION 'bad digest accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  UPDATE actuator_registry.artifact SET payload=payload WHERE digest=d;
  RAISE EXCEPTION 'mutation accepted';
 EXCEPTION WHEN SQLSTATE '55000' THEN NULL; END;
 FOREACH t IN ARRAY ARRAY['anon','authenticated','service_role','authenticator'] LOOP
  IF has_schema_privilege(t,'actuator_registry','USAGE') OR has_table_privilege(t,'actuator_registry.artifact','SELECT') THEN
   RAISE EXCEPTION 'unexpected grant: %',t;
  END IF;
 END LOOP;
END $$;
ROLLBACK;
