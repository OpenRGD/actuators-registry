import copy
import unittest
from qualify import qualify, FLAGS


def fixture():
    return {"profile":"ACT-SOURCE-QUALIFICATION-V1", "authority":{k:False for k in FLAGS},
            "subjects":[{"key":"one","model_id":None,"hardware_revision_verified":False},{"key":"two","model_id":None,"hardware_revision_verified":False}],
            "sources":[{"id":"src","url":"https://example.invalid/test","access":"html_text","subject_keys":["one"],"content_sha256":None,"source_bytes_verified":False,"rights_state":"unknown"}],
            "observations":[{"id":"one/src/power","subject":"one","source":"src","locator":"test row","scope":"test boundary","rating":"reported","value":{"kind":"paired_options","axis":"supply_voltage_V","unit":"W","pairs":[{"voltage_V":"10","decimal":"2"},{"voltage_V":"20","decimal":"3"}],"pairing_basis":"synthetic ordered labels"},"quantity":"rgd:mechanical_power","route":"rating_or_context_review","admission_authorized":False,"publication_authorized":False}],
            "findings":[{"id":"test-review","status":"review_required","selected_observation":None,"observation_ids":["one/src/power"]}]}


class SourceQualificationTests(unittest.TestCase):
    def setUp(self): self.doc=fixture();self.catalog={"rgd:mechanical_power"}
    def reject(self):
        with self.assertRaises(ValueError): qualify(self.doc,self.catalog)
    def test_valid(self):
        r=qualify(self.doc,self.catalog);self.assertEqual(r["result"],"PASS_DOCUMENTARY_LINKAGE_ONLY");self.assertFalse(r["evidence_verified"])
    def test_wrong_subject(self): self.doc["observations"][0]["subject"]="two";self.reject()
    def test_fabricated_source_hash(self): self.doc["sources"][0]["content_sha256"]="sha256:"+"1"*64;self.reject()
    def test_index_not_evidence(self): self.doc["sources"][0]["access"]="index_only";self.reject()
    def test_rights_promotion(self): self.doc["sources"][0]["rights_state"]="permission_claimed";self.reject()
    def test_no_allocated_identity(self): self.doc["subjects"][0]["model_id"]="claimed";self.reject()
    def test_authority(self): self.doc["authority"]["publication_authorized"]=True;self.reject()
    def test_extra_authority(self): self.doc["authority"]["unsupported_authority"]=True;self.reject()
    def test_unknown_quantity(self): self.doc["observations"][0]["quantity"]="rgd:imaginary";self.reject()
    def test_duplicate_voltage(self): self.doc["observations"][0]["value"]["pairs"][1]["voltage_V"]="10.0";self.reject()
    def test_untyped_decimal(self): self.doc["observations"][0]["value"]["pairs"][0]["decimal"]=2.0;self.reject()
    def test_missing_pair_basis(self): self.doc["observations"][0]["value"]["pairing_basis"]="";self.reject()
    def test_selection_forbidden(self): self.doc["findings"][0]["selected_observation"]="one/src/power";self.reject()
    def test_duplicate_observation(self): self.doc["observations"].append(copy.deepcopy(self.doc["observations"][0]));self.reject()
    def test_invalid_finding_ref(self): self.doc["findings"][0]["observation_ids"]=["absent"];self.reject()
    def test_cross_subject_finding(self):
        self.doc["sources"][0]["subject_keys"].append("two");o=copy.deepcopy(self.doc["observations"][0]);o.update(id="two/src/power",subject="two");self.doc["observations"].append(o);self.doc["findings"][0]["observation_ids"].append(o["id"]);self.reject()


if __name__=="__main__": unittest.main()
