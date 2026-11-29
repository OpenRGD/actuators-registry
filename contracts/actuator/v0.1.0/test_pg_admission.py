"""Isolated PostgreSQL 17 only. Every live canary payload is explicitly test-only."""
import copy
import json
import os
from pathlib import Path
import unittest
import psycopg
from validate import ROOT, parse, model_pin, Invalid
from assertions import definition_pins, sha
from assertion_examples import fixture, raw
from pg_admission import prepare, admit, SQL, LOGIN

ADMIN=os.environ["ACT_TEST_PG_ADMIN_DSN"]
WRITER=os.environ["ACT_TEST_PG_WRITER_DSN"]

def candidate(number=1):
    m,b,_=fixture("linear")
    m=parse(m)
    m["model_id"]="urn:openrgd:actuator:model:11111111-1111-4111-8111-"+f"{number:012x}"
    m["data_class"]="unreviewed_candidate"
    m["identity"]["model_name"]="TEST ONLY - admission canary (no real product)"
    mraw=raw(m)
    b["data_class"]="unreviewed_candidate"
    b["model_pin"]=model_pin(mraw)
    b["sources"]=[{"id":"canary","kind":"other","uri":"https://example.invalid/act-test",
                   "revision_label":None,"content_sha256":None,"rights":{"status":"unknown","basis":"test only"},
                   "review_state":"pending_review"}]
    b["assertions"]=[{"id":"mass_unknown","quantity":"rgd:mass","target":{"kind":"model","ref":None},"rating":"parameter",
                      "origin":"unspecified","review_state":"pending_review","method":None,
                      "evidence":[{"source_ref":"canary","locator":"test only"}],"conditions":{},
                      "value":{"state":"unknown","reason":"test only; no real measurements"}}]
    b["disputes"]=[]
    return mraw,raw(b)

def successor(mraw,braw):
    m,b=parse(mraw),parse(braw)
    m["revision"]=2;m["predecessor"]=model_pin(mraw)
    m["identity"]["model_name"]="TEST ONLY - successor"
    mraw=raw(m);b["model_pin"]=model_pin(mraw)
    return mraw,raw(b)

def counts(conn):
    return conn.execute("SELECT (SELECT count(*) FROM actuator_registry.artifact),(SELECT count(*) FROM actuator_registry.model_revision),(SELECT count(*) FROM actuator_registry.assertion_bundle),(SELECT count(*) FROM actuator_registry.admission_receipt)").fetchone()

class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.admin=psycopg.connect(ADMIN,autocommit=True)
        self.writer=psycopg.connect(WRITER,autocommit=True)
        self.addCleanup(self.admin.close);self.addCleanup(self.writer.close)

    def sql(self,params,role="rgd_actuator_writer"):
        with self.admin.transaction(force_rollback=True):
            self.admin.execute("SET LOCAL ROLE "+role)
            return self.admin.execute(SQL,params).fetchone()[0]

    def test_validated_rollback(self):
        before=counts(self.admin)
        result=admit(self.writer,*candidate(10),rollback_only=True)
        self.assertEqual(result["state"],"PRIVATE_CANDIDATE")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(counts(self.admin),before)

    def test_admin_commit_denied(self):
        with self.assertRaises(Invalid):admit(self.admin,*candidate(11))

    def test_commit_replay_and_successor(self):
        m,b=candidate(12)
        a=admit(self.writer,m,b)
        self.assertTrue(a["persisted"])
        before=counts(self.admin)
        self.assertEqual(admit(self.writer,m,b),a)
        self.assertEqual(counts(self.admin),before)
        m2,b2=successor(m,b)
        r=admit(self.writer,m2,b2)
        self.assertEqual(r["model_pin"]["revision"],2)
        self.assertEqual(self.admin.execute("SELECT payload FROM actuator_registry.artifact WHERE digest=%s",(sha(m2),)).fetchone()[0],m2)

    def test_revision_conflict_atomic(self):
        m,b=candidate(13);admit(self.writer,m,b)
        changed=parse(m);changed["identity"]["model_name"]="TEST ONLY - conflict";changed=raw(changed)
        br=parse(b);br["model_pin"]=model_pin(changed)
        before=counts(self.admin)
        with self.assertRaises(psycopg.errors.UniqueViolation):admit(self.writer,changed,raw(br))
        self.assertEqual(counts(self.admin),before)

    def test_missing_predecessor_atomic(self):
        m,b=successor(*candidate(14))
        before=counts(self.admin)
        with self.assertRaises(psycopg.errors.ForeignKeyViolation):admit(self.writer,m,b)
        self.assertEqual(counts(self.admin),before)

    def test_actual_validators_reject_invalid_claim(self):
        m,b=candidate(15);b=parse(b);b["assertions"][0]["quantity"]="invented"
        before=counts(self.admin)
        with self.assertRaises(Invalid):admit(self.writer,m,raw(b))
        self.assertEqual(counts(self.admin),before)

    def test_no_fixture_admission(self):
        m,b,s=fixture("rotary")
        with self.assertRaises(Invalid):prepare(m,raw(b),s)
        _,good=prepare(*candidate(16))
        params,_=prepare(*candidate(16))
        with self.assertRaises(psycopg.errors.InvalidParameterValue):self.sql((m,raw(b),params[2],params[3]))

    def test_database_guard_wrong_pin_and_authority(self):
        params,_=prepare(*candidate(17))
        m,b,o,p=params
        x=parse(b);x["model_pin"]["digest"]="sha256:"+"0"*64
        with self.assertRaises(psycopg.errors.InvalidParameterValue):self.sql((m,raw(x),o,p))
        x=parse(b);x["publication_authorized"]=True
        with self.assertRaises(psycopg.errors.InvalidParameterValue):self.sql((m,raw(x),o,p))
        with self.assertRaises(psycopg.errors.InvalidParameterValue):self.sql((m,b,o+b" ",p))

    def test_writer_cannot_read_or_insert_tables(self):
        for statement in ("SELECT * FROM actuator_registry.artifact","INSERT INTO actuator_registry.artifact(digest,payload) VALUES ('x','x')",
                          "SELECT * FROM actuator_registry.private_snapshot","SELECT * FROM actuator_registry.catalog_link_candidate",
                          "SELECT * FROM actuator_registry.admission_receipt"):
            with self.subTest(statement=statement):
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    with self.writer.transaction(force_rollback=True):
                        self.writer.execute("SET LOCAL ROLE rgd_actuator_writer")
                        self.writer.execute(statement)

    def test_api_roles_cannot_execute(self):
        params,_=prepare(*candidate(18))
        for role in ("anon","authenticated","service_role","authenticator"):
            with self.subTest(role=role):
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):self.sql(params,role)

    def test_explicit_function_acl(self):
        fn="actuator_registry.admit_candidate(bytea,bytea,bytea,bytea)"
        for role,allowed in (("rgd_actuator_writer",True),("anon",False),("authenticated",False),
                             ("service_role",False),("authenticator",False)):
            with self.subTest(role=role):
                row=self.admin.execute("SELECT has_function_privilege(%s,%s,'EXECUTE')",(role,fn)).fetchone()
                self.assertEqual(row[0],allowed)
        row=self.admin.execute("SELECT count(*) FROM pg_proc p CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE p.oid=%s::regprocedure AND a.grantee=0 AND a.privilege_type='EXECUTE'",(fn,)).fetchone()
        self.assertEqual(row[0],0)

    def test_jwt_context_denied(self):
        params,_=prepare(*candidate(19))
        with self.assertRaises(psycopg.errors.InsufficientPrivilege):
            with self.admin.transaction(force_rollback=True):
                self.admin.execute("SET LOCAL ROLE rgd_actuator_writer")
                self.admin.execute("SELECT set_config('request.jwt.claims','{"+'"sub":"test"'+"}',true)")
                self.admin.execute(SQL,params)

    def test_engine_not_owner_or_bypass(self):
        row=self.admin.execute("SELECT rolcanlogin,rolbypassrls,rolsuper,rolcreaterole FROM pg_roles WHERE rolname='rgd_actuator_admission_engine'").fetchone()
        self.assertEqual(row,(False,False,False,False))
        row=self.admin.execute("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='actuator_registry' AND c.relkind='r' AND pg_get_userbyid(c.relowner)='rgd_actuator_admission_engine'").fetchone()
        self.assertEqual(row[0],0)

    def test_definition_bytes_and_receipt(self):
        m,b=candidate(20);r=admit(self.writer,m,b)
        row=self.admin.execute("SELECT db_principal,ontology_digest,policy_digest FROM actuator_registry.admission_receipt WHERE bundle_digest=%s",(r["bundle_digest"],)).fetchone()
        pins=definition_pins()
        self.assertEqual(row,(LOGIN,pins["ontology_sha256"],pins["assertion_policy_sha256"]))

if __name__=="__main__":unittest.main()
