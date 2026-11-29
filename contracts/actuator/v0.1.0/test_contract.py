import copy
import json
import os
from pathlib import Path
import sys
import unittest
from validate import (Invalid, MAX_BYTES, ROOT, VOCAB, inspect_model, model_pin,
                      parse, read_model, read_pin, verify_pin, verify_successor)

def raw(value):
    return (json.dumps(value, sort_keys=True) + "\n").encode()

def fixture(name="rotary"):
    return (ROOT / "fixtures" / (name + ".json")).read_bytes()

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.record = parse(fixture())

    def bad(self, change):
        r = copy.deepcopy(self.record)
        change(r)
        with self.assertRaises(Invalid):
            read_model(raw(r))

    def test_five_platforms(self):
        for name in ("rotary", "linear", "fluidic", "hybrid", "emerging"):
            report = inspect_model(fixture(name))
            self.assertEqual(report["status"], "STRUCTURE_VALID_CANDIDATE")
            self.assertFalse(report["identity_verified"])
            self.assertFalse(report["physical_execution_authorized"])
            self.assertFalse(report["publication_authorized"])
        self.assertEqual(inspect_model(fixture("emerging"))["opaque_extension_terms"],
                         ["futurelab:unclassified_transduction"])

    def test_pin_exact_bytes(self):
        first = fixture()
        p = model_pin(first)
        self.assertEqual(verify_pin(first, raw(p)), p)
        with self.assertRaises(Invalid):
            verify_pin(first + b" ", raw(p))
        self.assertNotEqual(model_pin(first + b" ")["digest"], p["digest"])

    def test_pin_cross_profile(self):
        p = model_pin(fixture())
        p["digest_profile"] = "OPENRGD_SOURCE_TREE_SHA256_V1"
        with self.assertRaises(Invalid):
            read_pin(raw(p))

    def test_successor(self):
        previous = fixture()
        self.record["revision"] = 2
        self.record["predecessor"] = model_pin(previous)
        self.record["identity"]["model_name"] = "Corrected display name"
        self.assertEqual(verify_successor(previous, raw(self.record))["revision"], 2)

    def test_wrong_predecessor_bytes(self):
        self.record["revision"] = 2
        self.record["predecessor"] = model_pin(fixture() + b" ")
        with self.assertRaises(Invalid):
            verify_successor(fixture(), raw(self.record))

    def test_wrong_model_predecessor(self):
        self.record["revision"] = 2
        self.record["predecessor"] = model_pin(fixture("linear"))
        with self.assertRaises(Invalid):
            read_model(raw(self.record))

    def test_missing_predecessor(self):
        self.bad(lambda r: r.update(revision=2))

    def test_revision_float(self):
        self.bad(lambda r: r.update(revision=1.0))

    def test_first_revision_no_predecessor(self):
        self.bad(lambda r: r.update(predecessor=model_pin(fixture())))

    def test_bad_model_id(self):
        self.bad(lambda r: r.update(model_id="tmotor/ak80_9_v2"))

    def test_trailing_newline_identifiers(self):
        self.bad(lambda r: r.update(model_id=r["model_id"]+"\n"))
        self.bad(lambda r: r["outputs"][0].update(id="rotor\n"))
        self.bad(lambda r: r["classification"]["principles"].append("futurelab:unknown\n"))

    def test_unknown_rgd_term(self):
        self.bad(lambda r: r["classification"]["principles"].append("rgd:invented"))

    def test_wrong_term_category(self):
        self.bad(lambda r: r["outputs"][0].update(kind="rgd:hydraulic"))

    def test_duplicate_structural_ids(self):
        self.bad(lambda r: r["energy_ports"][0].update(id=r["outputs"][0]["id"]))

    def test_duplicate_classification(self):
        self.bad(lambda r: r["classification"]["principles"].append(r["classification"]["principles"][0]))

    def test_dangling_transmission(self):
        self.bad(lambda r: r["transmissions"][0].update(output_ref="missing"))

    def test_self_transmission(self):
        self.bad(lambda r: r["transmissions"][0].update(output_ref="rotor"))

    def test_no_implicit_electric_requirements(self):
        r, _ = read_model(fixture("fluidic"))
        self.assertEqual(r["energy_ports"][0]["domain"], "rgd:pneumatic")

    def test_authority_and_instance_fields(self):
        self.bad(lambda r: r.update(physical_execution_authorized=True))
        self.bad(lambda r: r.update(publication_authorized=True))
        self.bad(lambda r: r.update(can_id=12))
        self.bad(lambda r: r.update(encoder_zero=1357))

    def test_alias_requires_exact_scope(self):
        self.bad(lambda r: r["alias_claims"].append({"namespace":"core.foundation.catalog_key","scope":"main","value":"tmotor_ak80_9_v2"}))

    def test_alias_claim_not_binding(self):
        self.record["alias_claims"] = [{"namespace":"core.foundation.catalog_key","scope":"sha256:"+"a"*64,"value":"tmotor_ak80_9_v2"}]
        self.assertFalse(inspect_model(raw(self.record))["alias_binding_verified"])

    def test_alias_manufacturer_scope_mismatch(self):
        self.bad(lambda r: r["alias_claims"].append({"namespace":"manufacturer.part_number","scope":"urn:openrgd:organization:00000000-0000-4000-8000-000000000001","value":"X"}))

    def test_duplicate_alias(self):
        alias = {"namespace":"legacy.registry.model_id","scope":"git:"+"a"*40,"value":"x/y"}
        self.bad(lambda r: r["alias_claims"].extend([alias, alias]))

    def test_duplicate_json_key(self):
        with self.assertRaises(Invalid):
            parse(b'{"a":1,"a":2}')

    def test_nonfinite(self):
        for payload in (b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e999}'):
            with self.assertRaises(Invalid):
                parse(payload)

    def test_bounds(self):
        for payload in (b" "*(MAX_BYTES+1), b"["*40+b"0"+b"]"*40, b'"\\ud800"', b'\xff'):
            with self.assertRaises(Invalid):
                parse(payload)

def leaves(value, path=""):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, (path+"." if path else "")+key)
    elif isinstance(value, list):
        for child in value:
            yield from leaves(child, path+".*")
    else:
        yield path

class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.mapping = parse((ROOT / "legacy-map.json").read_bytes())

    def test_quantity_mapping_targets(self):
        r = self.mapping["historical_registry"]
        c = self.mapping["core"]
        for fields in (r["quantities"],r["curve_fields"],c["library"]["quantity_fields"],c["dynamics"]["fields"]):
            for value in fields.values():
                if "quantity" in value:
                    self.assertIn(value["quantity"], VOCAB["quantities"])
        self.assertTrue(self.mapping["no_automatic_import"])

    def test_historical_and_core_field_coverage(self):
        # Actual exact Core checkout is mandatory for this test (CI supplies it).
        checkout = Path(os.environ["ACT_CORE_CHECKOUT"]).resolve()
        import subprocess
        self.assertEqual(subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],text=True).strip(),self.mapping["core"]["commit"])
        sys.path.insert(0, str(checkout / "src"))
        try:
            from openrgd.core.utils import strip_jsonc
            historical_path = ROOT.parents[2] / self.mapping["historical_registry"]["path"]
            legacy = parse(strip_jsonc(historical_path.read_text(encoding="utf-8")).encode("utf-8"))
        finally:
            sys.path.pop(0)
        h = self.mapping["historical_registry"]
        missing = sorted({p for p in leaves(legacy) if p.split(".")[0] not in h["group_dispositions"] and p not in h["quantities"] and p not in h["curve_fields"]})
        self.assertEqual(missing, [])
        self.assertTrue(set(h["quantities"]).issubset(set(leaves(legacy))))
        library = self.mapping["core"]["library"]
        dynamics = self.mapping["core"]["dynamics"]
        lib = parse((checkout/library["path"]).read_bytes())[library["catalog"]]
        dyn = parse((checkout/dynamics["path"]).read_bytes())[dynamics["catalog"]]
        missing = sorted({p for row in lib.values() for p in leaves(row) if p.split(".")[0] not in library["metadata_prefixes"] and p not in library["quantity_fields"]})
        self.assertEqual(missing, [])
        missing = sorted({p for row in dyn.values() for p in leaves(row) if p not in dynamics["fields"]})
        self.assertEqual(missing, [])
        self.assertIn("tmotor_ak80_9_v2", lib)
        self.assertIn("dynamixel_xm430_w350", lib)
        topo = parse((checkout/"standard/01_foundation/actuation_topology.json").read_bytes())
        unresolved = {row["component_model_ref_str"] for row in topo["joint_actuator_mapping_map"].values() if row["component_model_ref_str"] not in lib}
        self.assertIn("tmotor_ak60_6_v1", unresolved)
        print("ACT01A_COMPAT legacy scalar fields",len(h["quantities"]),"curve fields",len(h["curve_fields"]),"core models",len(lib),"unresolved catalog keys",sorted(unresolved))

if __name__ == "__main__":
    unittest.main()
