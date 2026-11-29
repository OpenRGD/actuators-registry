import json
import os
from pathlib import Path
import re
import unittest
import psycopg

ROOT=Path(__file__).resolve().parent
SQL=(ROOT.parents[2]/"database/actuator_registry/act_02b3b_catalog_normalization.sql").read_text()
RULES=json.loads(SQL.split("$rules$")[1])
ONTOLOGY=json.loads((ROOT/"ontology.json").read_text())
POLICY=json.loads((ROOT/"assertion-policy.json").read_text())
DSN=os.environ["ACT_TEST_PG_DSN"]

class NormalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn=psycopg.connect(DSN,autocommit=True)
        cls.conn.execute("""
        CREATE SCHEMA catalog;
        CREATE TABLE catalog.organizations(id uuid PRIMARY KEY,name text);
        CREATE TABLE catalog.component_products(id uuid PRIMARY KEY,manufacturer_id uuid,name text,slug text,family text,
         component_type text,model_code text,status text,is_verified boolean,product_url text,specs_jsonb jsonb);
        CREATE TABLE catalog.component_product_sources(id uuid PRIMARY KEY,component_product_id uuid,source_url text,
         source_type text,evidence_scope text,verified_at timestamptz);
        CREATE TABLE catalog.component_product_capabilities(component_product_id uuid,capability_id uuid,evidence_status text,
         source_url text,verified_at timestamptz);
        """)
    @classmethod
    def tearDownClass(cls):
        cls.conn.execute('DROP SCHEMA catalog CASCADE') # disposable CI database only
        cls.conn.close()
    def run_preview(self,specs):
        from psycopg.types.json import Jsonb
        with self.conn.transaction(force_rollback=True):
            self.conn.execute("INSERT INTO catalog.organizations VALUES ('00000000-0000-4000-8000-000000000001','Synthetic manufacturer')")
            self.conn.execute("""INSERT INTO catalog.component_products VALUES
              ('00000000-0000-4000-8000-000000000002','00000000-0000-4000-8000-000000000001',
               'TEST ONLY','test','synthetic family','test_type',NULL,'test',true,'https://example.invalid',%s)""",(Jsonb(specs),))
            self.conn.execute("""INSERT INTO catalog.component_product_sources VALUES
              ('00000000-0000-4000-8000-000000000003','00000000-0000-4000-8000-000000000002','https://example.invalid','test','family only',NULL)""")
            return self.conn.execute(SQL).fetchone()[1]
    def fields(self,specs):return {x["pointer"]:x for x in self.run_preview(specs)["fields"]}
    def test_rules_unique_and_quantity_vocabulary(self):
        self.assertEqual(len(RULES),len({(r["context"],r["key"]) for r in RULES}))
        for r in RULES:
            for q in r["quantities"]:self.assertIn(q,ONTOLOGY["quantities"])
            for unit,factor in r["factors"].items():
                if unit==r["canonical_unit"]:self.assertEqual(factor,"1")
                else:self.assertEqual(factor,POLICY["conversions"][r["canonical_unit"]][unit][0])
    def test_no_authority_and_lineage(self):
        r=self.run_preview({"weight_kg":1.25})
        self.assertTrue(r["source_snapshot"]["legacy_verified"])
        self.assertEqual(len(r["source_snapshot"]["sources"]),1)
        for k in ("identity_verified","evidence_verified","rights_verified","admission_authorized","publication_authorized","physical_execution_authorized"):self.assertFalse(r[k])
        self.assertRegex(r["source_snapshot_digest"],r"^sha256:[0-9a-f]{64}$")
        self.assertFalse(r["fields"][0]["source_locator_verified"])
    def test_unknown_field_and_pointer_escaping(self):
        f=self.fields({"a/b~c": {"x":42}})["/specs_jsonb/a~1b~0c"]
        self.assertEqual(f["route"],"UNCLASSIFIED_REVIEW")
        self.assertEqual(f["raw_value"],{"x":42})
    def test_variant_separation(self):
        f=self.fields({"variant_examples":[{"model":"A","stroke_per_jaw_mm":12},{"model":"B","stroke_per_jaw_mm":25}]})
        self.assertEqual(f["/specs_jsonb/variant_examples/0/stroke_per_jaw_mm"]["numeric_preview"]["values"],["0.012"])
        self.assertEqual(f["/specs_jsonb/variant_examples/1/stroke_per_jaw_mm"]["numeric_preview"]["values"],["0.025"])
        self.assertEqual(f["/specs_jsonb/variant_examples/1/stroke_per_jaw_mm"]["variant_label_claim"],"B")
    def test_variant_malformed_preserved(self):
        r=self.run_preview({"variant_examples":[42]})
        self.assertEqual(r["variant_layout_review"],"MALFORMED_VARIANT_LAYOUT")
        self.assertEqual(r["fields"][0]["raw_value"],[42])
    def test_nominal_not_continuous(self):
        f=self.fields({"nominal_torque_nm":7})["/specs_jsonb/nominal_torque_nm"]
        self.assertEqual(f["rating_hint"],"nominal")
        self.assertEqual(f["route"],"SEMANTIC_REVIEW")
        self.assertFalse(f["act_assertion_admissible"])
    def test_power_mixed_units_and_stall(self):
        f=self.fields({"power_range":"100 W – 2 kW","stall_torque_range":"1 – 9 Nm"})
        self.assertEqual(f["/specs_jsonb/power_range"]["numeric_preview"]["values"],["100","2000"])
        self.assertEqual(f["/specs_jsonb/stall_torque_range"]["numeric_preview"]["values"],["1","9"])
    def test_malformed_and_inverted_range(self):
        f=self.fields({"variable_stiffness_nm_rad":{"min":9,"max":1},"weight_kg":"unknown","dimensions_mm":[1,"x"]})
        self.assertTrue(all(v["numeric_state"]=="VALUE_SHAPE_REVIEW" and v["numeric_preview"] is None for v in f.values()))
    def test_signed_angles_and_rpm(self):
        f=self.fields({"rotation_deg":{"min":-90,"max":90},"standard_rated_speed_rpm":60})
        a=f["/specs_jsonb/rotation_deg"]["numeric_preview"]
        self.assertTrue(a["values"][0].startswith("-1.570796"))
        self.assertEqual(a["conversion_profile"],"ACT-01B_ROUNDED_PI")
        self.assertTrue(f["/specs_jsonb/standard_rated_speed_rpm"]["numeric_preview"]["values"][0].startswith("6.283185"))
    def test_payload_and_lifecycle_not_promoted(self):
        f=self.fields({"payload_kg":2,"maintenance_free_cycles_max":10000,"line_force_plus_thrust_over_kn":20})
        self.assertEqual(f["/specs_jsonb/payload_kg"]["quantity_candidates"],[])
        self.assertEqual(f["/specs_jsonb/maintenance_free_cycles_max"]["route"],"ONTOLOGY_GAP")
        self.assertIsNone(f["/specs_jsonb/line_force_plus_thrust_over_kn"]["numeric_preview"])
    def test_no_invented_stroke_lower_bound(self):
        f=self.fields({"max_stroke_mm":250})["/specs_jsonb/max_stroke_mm"]
        self.assertEqual(f["numeric_preview"]["values"],["0.25"])
        self.assertEqual(f["rating_hint"],"maximum_travel")
    def test_empty_and_invalid_spec_shape(self):
        self.assertEqual(self.run_preview({})["spec_status"],"NO_SPECS")
        self.assertEqual(self.run_preview(["unexpected"])["spec_status"],"INVALID_OR_MISSING_SPECS")
    def test_determinism_and_snapshot_digest(self):
        a=self.run_preview({"weight_kg":1})
        b=self.run_preview({"weight_kg":1})
        c=self.run_preview({"weight_kg":2})
        self.assertEqual(a,b)
        self.assertNotEqual(a["source_snapshot_digest"],c["source_snapshot_digest"])

if __name__=="__main__":unittest.main()
