import copy
import unittest
from compare_reference import compare, canonical, digest, FLAGS, PROFILE

def synthetic():
    return {"profile":PROFILE,"baseline_id":"synthetic-only","authority":{k:False for k in FLAGS},
            "rows":[
                {"key":"test/model/definition","kind":"model","payload":{"label":"synthetic"}},
                {"key":"test/assertion/q","kind":"assertion","payload":{"value":{"state":"unknown"},"unit":"m","rating":"parameter"}},
                {"key":"test/condition/q/load","kind":"condition","payload":{"state":"unknown","candidate":{"status":"pending"}}},
                {"key":"test/source/doc","kind":"source","payload":{"content_sha256":None,"edition":"test"}},
                {"key":"test/review_topic/dispute","kind":"review_topic","payload":{"state":"unresolved"}},
                {"key":"test/descriptor/ip","kind":"descriptor","payload":{"state":"unknown"}},
                {"key":"test/documentary_review/observation","kind":"documentary_review","payload":{"status":"text_only"}}
            ]}

class ReferenceContractTests(unittest.TestCase):
    def setUp(self):
        self.ref=synthetic();self.raw=canonical(self.ref);self.pin=digest(self.raw)
    def run_candidate(self,c):
        return compare(self.raw,canonical(c),self.pin)
    def test_exact(self):
        x=self.run_candidate(self.ref)
        self.assertEqual(x["result"],"PASS_REFERENCE_REPLAY")
        self.assertEqual(x["matched_rows"],7)
        self.assertFalse(x["scientific_truth_verified"])
        self.assertFalse(x["harvester_extraction_measured"])
    def test_reorder(self):
        c=copy.deepcopy(self.ref);c["rows"].reverse()
        self.assertEqual(self.run_candidate(c)["result"],"PASS_REFERENCE_REPLAY")
    def test_wrong_digest(self):
        with self.assertRaises(ValueError):compare(self.raw,self.raw,"sha256:"+"0"*64)
    def test_missing(self):
        c=copy.deepcopy(self.ref);k=c["rows"].pop()["key"]
        self.assertEqual(self.run_candidate(c)["missing_keys"],[k])
    def test_extra(self):
        c=copy.deepcopy(self.ref);r=copy.deepcopy(c["rows"][0]);r["key"]="extra";c["rows"].append(r)
        self.assertEqual(self.run_candidate(c)["unexpected_keys"],["extra"])
        self.assertEqual(self.run_candidate(c)["result"],"FAIL_REFERENCE_REPLAY")
    def test_duplicate(self):
        c=copy.deepcopy(self.ref);c["rows"].append(c["rows"][0])
        with self.assertRaises(ValueError):self.run_candidate(c)
    def test_unknown_not_zero(self):
        c=copy.deepcopy(self.ref);c["rows"][1]["payload"]["value"]={"state":"known","value":"0"}
        self.assertEqual(self.run_candidate(c)["altered_keys"],["test/assertion/q"])
    def test_review_not_authority(self):
        c=copy.deepcopy(self.ref);c["authority"]["admission_authorized"]=True
        with self.assertRaises(ValueError):self.run_candidate(c)
    def test_unknown_condition_not_promoted(self):
        c=copy.deepcopy(self.ref);c["rows"][2]["payload"]["state"]="known"
        self.assertEqual(self.run_candidate(c)["by_kind"]["condition"]["matched"],0)
    def test_digest_not_invented(self):
        c=copy.deepcopy(self.ref);c["rows"][3]["payload"]["content_sha256"]="sha256:"+"1"*64
        self.assertEqual(self.run_candidate(c)["by_kind"]["source"]["matched"],0)
    def test_strict_envelope_and_baseline(self):
        c=copy.deepcopy(self.ref);c["baseline_id"]="other"
        with self.assertRaises(ValueError):self.run_candidate(c)
        c=copy.deepcopy(self.ref);c["extra"]=True
        with self.assertRaises(ValueError):self.run_candidate(c)
    def test_strict_json(self):
        for v in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":1e9999}'):
            with self.assertRaises(ValueError):compare(self.raw,v,self.pin)
    def test_type_sensitive(self):
        r=copy.deepcopy(self.ref);r["rows"][0]["payload"]["test"]=1
        raw=canonical(r);c=copy.deepcopy(r);c["rows"][0]["payload"]["test"]=True
        self.assertEqual(compare(raw,canonical(c),digest(raw))["result"],"FAIL_REFERENCE_REPLAY")

if __name__=="__main__":unittest.main()
