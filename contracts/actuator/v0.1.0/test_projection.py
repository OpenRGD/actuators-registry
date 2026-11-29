import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from decimal import Decimal

from validate import ROOT, VOCAB, Invalid, parse, model_pin
from assertions import inspect_bundle, sha, PROFILE
from assertion_examples import fixture,raw,known,scalar,claim
from core_projection import CORE_COMMIT, POLICY, POLICY_RAW, DEST, core_checkout, project, exact_number

CHECKOUT=Path(os.environ["ACT_CORE_REVIEW_CHECKOUT"]).resolve()
PROFILE_RAW=(CHECKOUT/"contracts/source-conformance/v0.1.0/fixtures/bhl-static-review-profile.json").read_bytes()
ROOT_HASH="sha256:c049dc3fb91c19e668ef0d35b9b40d9052caf1a458b1a108d58b1896189dd5f9"

def example():
    model,bundle,sources=fixture("rotary")
    next(a for a in bundle["assertions"] if a["id"]=="mass")["conditions"]["assembly_boundary"]=known("text",text="synthetic complete assembly")
    bundle["assertions"].append(claim("voltage","voltage","energy_port","bus","nominal",scalar(24,"V"),
       conditions={"supply_or_winding":known("enum",value="supply"),"ac_dc_convention":known("enum",value="dc")}))
    plan={"schema_version":"0.1.0-candidate","record_kind":"actuator_core_projection_plan","maturity":"candidate",
          "model_pin":model_pin(model),"assertion_bundle_digest_profile":PROFILE,"assertion_bundle_digest":sha(raw(bundle)),
          "projection_policy_digest":sha(POLICY_RAW),"core_review_commit":CORE_COMMIT,"core_source_root":ROOT_HASH,
          "core_profile_digest":sha(PROFILE_RAW),"local_catalog_key":"act_fixture_preview","mode":"new_unused_key_preview",
          "selections":[{"field":"mechanical_properties.weight_kg_float","assertion_ref":"mass","reason":"synthetic mass review"},
                        {"field":"electrical_specs.input_voltage_nominal_v_float","assertion_ref":"voltage","reason":"synthetic supply review"}],
          "publication_authorized":False,"physical_execution_authorized":False}
    return model,bundle,sources,plan

class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc=core_checkout(CHECKOUT)
    def setUp(self):
        self.model,self.b,self.sources,self.plan=example()
    def run_project(self, path=CHECKOUT, profile=PROFILE_RAW):
        return project(CHECKOUT,path,profile,self.model,raw(self.b),raw(self.plan),self.sources)
    def sync(self):
        self.plan["assertion_bundle_digest"]=sha(raw(self.b))
    def bad(self):
        with self.assertRaises(Invalid):
            self.run_project()
    def claim(self, ident):
        return next(x for x in self.b["assertions"] if x["id"]==ident)
    def test_real_core_preview(self):
        before=(CHECKOUT/"spec"/DEST).read_bytes()
        manifest=(CHECKOUT/"spec/manifest.jsonc").read_bytes()
        r=self.run_project()
        self.assertEqual(r["patch"]["entry"],{"mechanical_properties":{"weight_kg_float":0.485},"electrical_specs":{"input_voltage_nominal_v_float":24}})
        self.assertEqual(r["source_root"],ROOT_HASH)
        self.assertNotEqual(r["preview_source_root"],ROOT_HASH)
        self.assertEqual(r["core_before"]["review_status"],"REVIEW_REQUIRED")
        self.assertEqual(r["core_preview"]["review_status"],"REVIEW_REQUIRED")
        self.assertEqual(sum(g["occurrences"] for g in r["core_before"]["reference_groups"]),29)
        self.assertEqual(r["core_before"]["reference_groups"],r["core_preview"]["reference_groups"])
        self.assertEqual(len(r["core_before"]["source_conformance"]["findings"]),2)
        self.assertEqual((CHECKOUT/"spec"/DEST).read_bytes(),before)
        self.assertEqual((CHECKOUT/"spec/manifest.jsonc").read_bytes(),manifest)
        for k in ("source_mutated","binding_verified","owner_accepted","publication_authorized","physical_execution_authorized","grants_authority"):
            self.assertFalse(r[k])
        print("ACT01C_PREVIEW",json.dumps({"before":ROOT_HASH,"preview":r["preview_source_root"],"unresolved":29,"projected":r["patch"]["entry"]},sort_keys=True))
    def test_deterministic_preview(self):
        self.assertEqual(self.run_project(),self.run_project())
    def test_loss_report_all_assertions(self):
        r=self.run_project()
        self.assertEqual(len(r["assertion_dispositions"]),len(self.b["assertions"]))
        byid={a["assertion_ref"]:a for a in r["assertion_dispositions"]}
        self.assertEqual(byid["curve"]["disposition"],"SIDECAR_ONLY")
        self.assertEqual(byid["life"]["disposition"],"NON_VALUE")
        self.assertEqual(byid["torque_a"]["disposition"],"REVIEW_REQUIRED")
        self.assertEqual(byid["mass"]["original_assertion"]["value"]["data"]["measurement"]["unit"],"g")
        self.assertEqual(byid["mass"]["normalized_assertion"]["normalized_value"]["data"]["measurement"]["unit"],"kg")
    def test_wrong_root(self):
        self.plan["core_source_root"]="sha256:"+"0"*64
        self.bad()
    def test_wrong_profile(self):
        self.plan["core_profile_digest"]="sha256:"+"0"*64
        self.bad()
    def test_wrong_bundle_pin(self):
        self.b["assertions"][0]["method"]="changed"
        self.bad()
    def test_wrong_policy_pin(self):
        self.plan["projection_policy_digest"]="sha256:"+"0"*64
        self.bad()
    def test_existing_key_rejected(self):
        self.plan["local_catalog_key"]="tmotor_ak80_9_v2"
        self.bad()
    def test_missing_but_referenced_key_rejected(self):
        self.plan["local_catalog_key"]="tmotor_ak60_6_v1"
        self.bad()
    def test_duplicate_selection(self):
        self.plan["selections"].append(copy.deepcopy(self.plan["selections"][0]))
        self.bad()
    def test_unknown_selection(self):
        self.plan["selections"][0]["assertion_ref"]="missing"
        self.bad()
    def test_no_partial_when_bad_selection(self):
        self.plan["selections"][0]["assertion_ref"]="life"
        r=self.run_project()
        self.assertIsNone(r["patch"])
        self.assertEqual(r["status"],"SELECTION_REJECTED")
        self.assertIsNone(r["preview_source_root"])
        self.assertIn("WITHHELD_ATOMIC",{x["disposition"] for x in r["assertion_dispositions"]})
    def test_disputed_torque_never_selected(self):
        self.plan["selections"]=[{"field":"performance_limits.continuous_torque_nm_float","assertion_ref":"torque_a","reason":"requested"}]
        self.assertIsNone(self.run_project()["patch"])
    def test_incomplete_context(self):
        self.claim("mass")["conditions"]["assembly_boundary"]={"state":"unknown","reason":"not stated"}
        self.sync()
        self.assertIsNone(self.run_project()["patch"])
    def test_wrong_electrical_basis(self):
        self.claim("voltage")["conditions"]["ac_dc_convention"]=known("enum",value="ac_rms")
        self.sync()
        self.assertIsNone(self.run_project()["patch"])
    def test_precision_loss(self):
        with self.assertRaises(Invalid):exact_number("0.123456789012345678901")
        self.assertEqual(exact_number("0.485"),0.485)
    def test_all_quantity_dispositions(self):
        self.assertEqual(set(POLICY["quantities"]),set(VOCAB["quantities"]))
        self.assertEqual(len(POLICY["rules"]),11)
    def test_authority_injection(self):
        self.plan["physical_execution_authorized"]=True
        self.bad()
    def test_source_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec=self.fc.source.snapshot_spec(CHECKOUT,tmp)
            path=spec/DEST
            path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaises(Invalid):self.run_project(spec)

if __name__=="__main__":
    unittest.main()
