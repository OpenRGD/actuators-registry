import unittest
from historical_discovery import decode_record, POLICY

def fixture(**kw):
    args=dict(dataset_name="evidence_assertions",import_run_id="synthetic-run",dataset_id="synthetic-dataset",
              row_id="synthetic-row",row_number=1,row_hash="legacy-hash",source_row_id="synthetic-id",
              metadata={"payload_encoding":"positional_array_v1","columns":["value","unit","notes"]},
              payload=["UNKNOWN","mm",'["a","b"]'])
    args.update(kw)
    return decode_record(**args)

class DiscoveryTests(unittest.TestCase):
    def test_exact_strings_and_no_authority(self):
        x=fixture()
        self.assertEqual(x["fields"],{"value":"UNKNOWN","unit":"mm","notes":'["a","b"]'})
        for k in ("identity_verified","evidence_verified","rights_verified","publication_authorized","physical_execution_authorized"):
            self.assertFalse(x[k])
        self.assertFalse(x["lineage"]["legacy_hash_verified"])
    def test_lineage_preserved(self):
        x=fixture(source_row_id=None)
        self.assertTrue(x["source_row_id_missing"])
        self.assertEqual(x["lineage"]["row_id"],"synthetic-row")
        self.assertIsNone(x["lineage"]["source_row_id"])
    def test_digest_determinism_and_difference(self):
        a=fixture()["lineage"]["decoded_layout_value_sha256"]
        self.assertEqual(a,fixture()["lineage"]["decoded_layout_value_sha256"])
        self.assertNotEqual(a,fixture(payload=["UNKNOWN","mm","changed"])["lineage"]["decoded_layout_value_sha256"])
    def test_duplicate_columns_rejected(self):
        with self.assertRaises(ValueError):fixture(metadata={"payload_encoding":"positional_array_v1","columns":["x","x","y"]})
    def test_width_rejected(self):
        with self.assertRaises(ValueError):fixture(payload=["x"])
    def test_no_implicit_coercion(self):
        with self.assertRaises(ValueError):fixture(payload=[1,"mm",""])
    def test_unknown_encoding_rejected(self):
        with self.assertRaises(ValueError):fixture(metadata={"payload_encoding":"different","columns":["x"]})
    def test_unknown_dataset_review(self):
        self.assertEqual(fixture(dataset_name="new_dataset")["scope"],"unclassified_review")
    def test_observed_inventory_arithmetic(self):
        rows=POLICY["datasets"]
        self.assertEqual(len({r["name"] for r in rows}),25)
        self.assertEqual(sum(r["records"] for r in rows),5601)
        self.assertEqual(sum(r["records"]*r["width"] for r in rows),74059)
        self.assertEqual(sum(r["missing_legacy_source_row_id"] for r in rows),1060)
        self.assertEqual(sum(r["lexical_hits"] for r in rows),23)
    def test_empty_values_remain_empty(self):
        self.assertEqual(fixture(payload=["","UNKNOWN","[]"])["fields"]["value"],"")

if __name__=="__main__":unittest.main()
