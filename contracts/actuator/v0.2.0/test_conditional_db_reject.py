"""Disposable PostgreSQL only. Existing production admission must reject v0.2."""
import os
import unittest
import psycopg
from conditional_assertions import A, B, inspect
from conditional_examples import rotary,raw
from pg_admission import SQL

class AdmissionBoundaryTests(unittest.TestCase):
    def test_existing_sql_admission_rejects_new_profile(self):
        m,b=rotary();obj=A.parse(m)
        obj["model_id"]="urn:openrgd:actuator:model:11111111-1111-4111-8111-00000000b002"
        obj["identity"]["model_name"]="TEST ONLY extension profile"
        obj["data_class"]="unreviewed_candidate";m=raw(obj)
        b["scope"]["model_pin"]=A.model_pin(m);b["data_class"]="unreviewed_candidate"
        s=b["sources"][0];s.update(kind="other",uri="https://example.invalid/extension",rights={"status":"unknown","basis":"test only"})
        for a in b["assertions"]:a["origin"]="unspecified"
        report=inspect(raw(b),m)
        self.assertFalse(report["admission_supported"])
        params=(m,raw(b),(A.ROOT/"ontology.json").read_bytes(),(A.ROOT/"assertion-policy.json").read_bytes())
        with psycopg.connect(os.environ["ACT_TEST_PG_ADMIN_DSN"],autocommit=True) as conn:
            before=conn.execute("SELECT count(*) FROM actuator_registry.artifact").fetchone()[0]
            with self.assertRaises(psycopg.errors.InvalidParameterValue):
                with conn.transaction(force_rollback=True):
                    conn.execute("SET LOCAL ROLE rgd_actuator_writer")
                    conn.execute(SQL,params)
            self.assertEqual(conn.execute("SELECT count(*) FROM actuator_registry.artifact").fetchone()[0],before)
if __name__=="__main__":unittest.main()
