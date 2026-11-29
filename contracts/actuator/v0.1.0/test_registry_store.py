import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from validate import Invalid, parse, model_pin
from assertions import sha, definition_pins
from assertion_examples import fixture,raw
from registry_store import PrivateStore, encoded, public_catalog, PROFILE

def stage_fixture(store,name="rotary"):
    m,b,s=fixture(name)
    r=store.stage(m,raw(b),s)
    return m,b,s,r

def selection(r):
    return {"model_pin":r["model_pin"],"bundle_digests":[r["bundle_digest"]]}

class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"private.sqlite"
        self.store=PrivateStore(self.path)
        self.addCleanup(self.store.close)

    def test_restart_and_exact_bytes(self):
        m,b,s,r=stage_fixture(self.store)
        snap=self.store.seal_preview("synthetic_fixture",[selection(r)])
        with PrivateStore(self.path) as restored:
            self.assertEqual(restored.read_member(snap,r["model_pin"]["digest"]),m)
            self.assertEqual(restored.read_member(snap,r["bundle_digest"]),raw(b))
            self.assertEqual(sha(restored.read_member(snap,snap)),snap)
            for d in definition_pins().values():
                self.assertEqual(sha(restored.read_member(snap,d)),d)
            self.assertFalse(restored.read_snapshot(snap)["publication_authorized"])

    def test_idempotent_replay(self):
        m,b,s,r=stage_fixture(self.store)
        self.assertEqual(self.store.stage(m,raw(b),s),r)
        for table in ("model_revision","assertion_bundle"):
            self.assertEqual(self.store.db.execute("SELECT count(*) FROM "+table).fetchone()[0],1)

    def test_revision_conflict_and_transaction(self):
        m,b,s,r=stage_fixture(self.store)
        changed=m+b" "
        b["model_pin"]=model_pin(changed)
        with self.assertRaises(Invalid):
            self.store.stage(changed,raw(b),s)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM model_revision").fetchone()[0],1)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM artifact WHERE digest=?",(sha(changed),)).fetchone()[0],0)

    def test_invalid_bundle_not_staged(self):
        m,b,s=fixture("rotary")
        b["model_pin"]["digest"]="sha256:"+"0"*64
        with self.assertRaises(Invalid):
            self.store.stage(m,raw(b),s)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM artifact").fetchone()[0],0)

    def successor(self,m,b):
        model=parse(m)
        model["revision"]=2;model["predecessor"]=model_pin(m)
        model["identity"]["model_name"]="Corrected synthetic label"
        updated=raw(model)
        b=copy.deepcopy(b);b["model_pin"]=model_pin(updated)
        return updated,b

    def test_successor_requires_exact_predecessor(self):
        m,b,s=fixture("rotary")
        m2,b2=self.successor(m,b)
        with self.assertRaises(Invalid):
            self.store.stage(m2,raw(b2),s)
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM artifact").fetchone()[0],0)
        self.store.stage(m,raw(b),s)
        r=self.store.stage(m2,raw(b2),s)
        self.assertEqual(r["model_pin"]["revision"],2)

    def test_successor_does_not_rebind_snapshot(self):
        m,b,s,r=stage_fixture(self.store)
        snap=self.store.seal_preview("synthetic_fixture",[selection(r)])
        m2,b2=self.successor(m,b)
        r2=self.store.stage(m2,raw(b2),s)
        newer=self.store.seal_preview("synthetic_fixture",[selection(r2)])
        self.assertNotEqual(snap,newer)
        self.assertEqual(self.store.query(snap)["items"][0]["model_pin"],r["model_pin"])
        self.assertEqual(self.store.query(newer)["items"][0]["model_pin"],r2["model_pin"])

    def test_multiple_assertion_bundles_preserved(self):
        m,b,s,r=stage_fixture(self.store)
        b2=copy.deepcopy(b)
        b2["assertions"][0]["value"]["data"]["measurement"]["value"]="21"
        r2=self.store.stage(m,raw(b2),s)
        selected=selection(r);selected["bundle_digests"].append(r2["bundle_digest"])
        snap=self.store.seal_preview("synthetic_fixture",[selected])
        result=self.store.query(snap)["items"][0]
        self.assertEqual(set(result["bundle_digests"]),{r["bundle_digest"],r2["bundle_digest"]})
        self.assertTrue(any(len({x["bundle_digest"] for x in g})==2 for g in result["multiple_claim_groups"]))
        self.assertFalse(result["comparability_verified"])

    def test_foreign_bundle_rejected(self):
        _,_,_,r=stage_fixture(self.store)
        _,_,_,r2=stage_fixture(self.store,"fluidic")
        x=selection(r);x["bundle_digests"]=[r2["bundle_digest"]]
        with self.assertRaises(Invalid):
            self.store.seal_preview("synthetic_fixture",[x])

    def test_duplicate_models_rejected(self):
        _,_,_,r=stage_fixture(self.store)
        with self.assertRaises(Invalid):
            self.store.seal_preview("synthetic_fixture",[selection(r),selection(r)])

    def test_data_class_mismatch(self):
        _,_,_,r=stage_fixture(self.store)
        with self.assertRaises(Invalid):
            self.store.seal_preview("unreviewed_candidate",[selection(r)])

    def test_deterministic_manifest_order(self):
        _,_,_,r=stage_fixture(self.store)
        _,_,_,r2=stage_fixture(self.store,"linear")
        a=[selection(r),selection(r2)]
        self.assertEqual(self.store.seal_preview("synthetic_fixture",a),
                         self.store.seal_preview("synthetic_fixture",list(reversed(a))))

    def test_snapshot_scoped_read_no_staging_leak(self):
        _,_,_,r=stage_fixture(self.store)
        _,_,_,r2=stage_fixture(self.store,"fluidic")
        snap=self.store.seal_preview("synthetic_fixture",[selection(r)])
        with self.assertRaises(Invalid):
            self.store.read_member(snap,r2["bundle_digest"])
        with self.assertRaises(Invalid):
            self.store.read_snapshot(r["bundle_digest"])

    def test_query_pagination_and_filters(self):
        a=[selection(stage_fixture(self.store,n)[3]) for n in ("rotary","fluidic","linear")]
        snap=self.store.seal_preview("synthetic_fixture",a)
        first=self.store.query(snap,limit=1)
        second=self.store.query(snap,limit=2,cursor=first["next_cursor"])
        self.assertEqual(len(first["items"]+second["items"]),3)
        self.assertIsNone(second["next_cursor"])
        self.assertEqual(len(self.store.query(snap,energy_domain="rgd:pneumatic")["items"]),1)
        self.assertEqual(len(self.store.query(snap,query="FLUIDIC")["items"]),1)
        # Unknown life is a declared quantity, not a known numerical value.
        self.assertEqual(len(self.store.query(snap,quantity="rgd:service_life_cycles")["items"]),1)
        with self.assertRaises(Invalid):
            self.store.query(snap,query="changed",cursor=first["next_cursor"])

    def test_cursor_not_reusable_on_other_snapshot(self):
        a=[selection(stage_fixture(self.store,n)[3]) for n in ("rotary","fluidic")]
        one=self.store.seal_preview("synthetic_fixture",a)
        two=self.store.seal_preview("synthetic_fixture",a[:1])
        c=self.store.query(one,limit=1)["next_cursor"]
        with self.assertRaises(Invalid):
            self.store.query(two,cursor=c)

    def test_bad_cursor_and_limits(self):
        _,_,_,r=stage_fixture(self.store)
        snap=self.store.seal_preview("synthetic_fixture",[selection(r)])
        for limit in (0,51,True):
            with self.assertRaises(Invalid):
                self.store.query(snap,limit=limit)
        with self.assertRaises(Invalid):
            self.store.query(snap,quantity="rgd:invented")
        with self.assertRaises(Invalid):
            self.store.query(snap,cursor={"snapshot_digest":snap,"filters":{"query":"","energy_domain":None,"quantity":None},"after_model_id":"absent"})

    def test_immutable_sql_rows(self):
        _,_,_,r=stage_fixture(self.store)
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("UPDATE artifact SET payload=? WHERE digest=?",(b"changed",r["bundle_digest"]))
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.db.execute("DELETE FROM model_revision")

    def test_source_bytes_not_persisted(self):
        m,b,s,r=stage_fixture(self.store)
        for payload in s.values():
            self.assertIsNone(self.store.db.execute("SELECT 1 FROM artifact WHERE digest=?",(sha(payload),)).fetchone())

    def test_public_gate_never_exposes_fixture(self):
        _,_,_,r=stage_fixture(self.store)
        self.store.seal_preview("synthetic_fixture",[selection(r)])
        self.assertEqual(public_catalog(),(503,{"code":"PUBLICATION_NOT_ENABLED"}))

    def test_unknown_database_version(self):
        other=Path(self.tmp.name)/"other.sqlite"
        with sqlite3.connect(other) as conn:conn.execute("PRAGMA user_version=99")
        with self.assertRaises(Invalid):
            PrivateStore(other)

    def test_integrity_after_privileged_tamper(self):
        _,_,_,r=stage_fixture(self.store)
        snap=self.store.seal_preview("synthetic_fixture",[selection(r)])
        # Simulate corruption/admin intervention beyond the app trust boundary.
        self.store.db.execute("DROP TRIGGER immutable_artifact_update")
        self.store.db.execute("UPDATE artifact SET payload=? WHERE digest=?",(b"corrupt",r["bundle_digest"]))
        with self.assertRaises(Invalid):
            self.store.read_snapshot(snap)

    def test_snapshot_aggregate_budget(self):
        from unittest.mock import patch
        _,_,_,r=stage_fixture(self.store)
        with patch("registry_store.MAX_SNAPSHOT_ARTIFACT_BYTES",1):
            with self.assertRaises(Invalid):
                self.store.seal_preview("synthetic_fixture",[selection(r)])
        self.assertEqual(self.store.db.execute("SELECT count(*) FROM private_snapshot").fetchone()[0],0)

    def test_two_connections_idempotent(self):
        m,b,s,r=stage_fixture(self.store)
        with PrivateStore(self.path) as other:
            self.assertEqual(other.stage(m,raw(b),s),r)

if __name__=="__main__":
    unittest.main()
