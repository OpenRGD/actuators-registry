import copy
import json
import unittest
from source_reconciliation import PLAN_PATH,check_plan,attach_review,resolve_pointer
from validate import Invalid

RAW=PLAN_PATH.read_bytes()
def dump(x):return json.dumps(x).encode()
def plan():return json.loads(RAW)
def sample():
    # Use a synthetic historical report with the same reviewed field layout, not real product values.
    return {"state":"NORMALIZATION_PREVIEW_ONLY","source_snapshot_digest":"sha256:"+"a"*64,
            "source_snapshot_digest_profile":"ACT_CATALOG_SELECTED_JSONB_TEXT_SHA256_V0_1",
            "source_snapshot":{"manufacturer_name":"OnRobot","name":"OnRobot RG2",
                "specs_jsonb":{"stroke_mm":123,"payload_kg":4,"certification":"test only"}},
            "fields":[{"pointer":"/specs_jsonb/"+key,"raw_value":v,"variant_label_claim":None,
                       "source_locator_verified":False,"act_assertion_admissible":False}
                     for key,v in {"stroke_mm":123,"payload_kg":4,"certification":"test only"}.items()],
            **{f:False for f in ("identity_verified","evidence_verified","rights_verified","admission_authorized",
                               "publication_authorized","physical_execution_authorized")}}

class ReconciliationTests(unittest.TestCase):
    def test_plan_inventory(self):
        m,products=check_plan(RAW)
        self.assertEqual(len(products),10)
        self.assertEqual(sum(len(x["fields"]) for x in products.values()),55)
        self.assertEqual(sum(len(x["order_code_candidates"]) for x in products.values()),6)
        self.assertEqual(sum(not x["fields"] for x in products.values()),2)
    def test_two_schunk_source_scopes(self):
        _,products=check_plan(RAW)
        p=products[("SCHUNK","SCHUNK EGU 50")]
        for f in p["fields"]:
            if "/0/" in f["pointer"]:self.assertEqual({e["source"] for e in f["evidence"]},{"egu_ei"})
            if "/1/" in f["pointer"]:self.assertEqual({e["source"] for e in f["evidence"]},{"egu_ec"})
        self.assertEqual({o["code"] for o in p["order_code_candidates"]},{"1504580","1491546"})
    def test_blocked_source_not_used(self):
        m=plan();m["products"][4]["fields"]=[{"pointer":"/specs_jsonb/test","decision":"corroborated","evidence":[{"source":"gimatic_old","locator":"unavailable"}],"note":"test","variant_label":None}]
        with self.assertRaises(Invalid):check_plan(dump(m))
    def test_wrong_manufacturer_source(self):
        m=plan();m["products"][0]["source_refs"].append("egu_ei")
        with self.assertRaises(Invalid):check_plan(dump(m))
    def test_no_allocated_identity(self):
        m=plan();m["products"][2]["order_code_candidates"][0]["model_id"]="allocated"
        with self.assertRaises(Invalid):check_plan(dump(m))
    def test_no_false_rights(self):
        m=plan();m["sources"][0]["redistribution_authorized"]=True
        with self.assertRaises(Invalid):check_plan(dump(m))
    def test_duplicate_pointer(self):
        m=plan();m["products"][0]["fields"].append(copy.deepcopy(m["products"][0]["fields"][0]))
        with self.assertRaises(Invalid):check_plan(dump(m))
    def test_attach_never_authenticates(self):
        r=sample();out=attach_review(r,r["source_snapshot_digest"])
        self.assertEqual(out["state"],"SOURCE_REVIEW_PLAN_ATTACHED")
        self.assertFalse(out["identity_verified"]);self.assertFalse(out["admission_authorized"]);self.assertFalse(out["publication_authorized"])
        self.assertEqual(out["fields"]["/specs_jsonb/stroke_mm"]["original"]["raw_value"],123)
    def test_stale_pin(self):
        with self.assertRaises(Invalid):attach_review(sample(),"sha256:"+"b"*64)
    def test_coverage_drift(self):
        r=sample();r["fields"].pop()
        with self.assertRaises(Invalid):attach_review(r,r["source_snapshot_digest"])
    def test_original_drift(self):
        r=sample();r["fields"][0]["raw_value"]=7
        with self.assertRaises(Invalid):attach_review(r,r["source_snapshot_digest"])
    def test_variant_label_drift(self):
        r=sample();r["fields"][0]["variant_label_claim"]="wrong"
        with self.assertRaises(Invalid):attach_review(r,r["source_snapshot_digest"])
    def test_premature_authority(self):
        r=sample();r["publication_authorized"]=True
        with self.assertRaises(Invalid):attach_review(r,r["source_snapshot_digest"])
    def test_pointer_escaping(self):
        self.assertEqual(resolve_pointer({"x/y":{"~z":[42]}},"/x~1y/~0z/0"),42)
        with self.assertRaises(Invalid):resolve_pointer({"x":[1]},"/x/-1")
    def test_no_automatic_conflict_resolution(self):
        _,products=check_plan(RAW)
        f=[x for x in products[("Zimmer Group","Zimmer GEP2000")]["fields"] if x["pointer"].endswith("gripping_force_n")][0]
        self.assertEqual(f["decision"],"discrepancy_review")
        self.assertEqual(len(f["evidence"]),3)

if __name__=="__main__":unittest.main()
