import copy
import json
import unittest
from assertions import (inspect_bundle, definition_pins, POLICY, SCHEMA, sha, convert)
from validate import Invalid, ROOT, VOCAB, PIN, parse
from assertion_examples import fixture,raw,measurement,known,unknown,scalar,claim

class AssertionsTests(unittest.TestCase):
    def setUp(self):
        self.model,self.b,self.sources=fixture("rotary")

    def inspect(self):
        return inspect_bundle(self.model,raw(self.b),self.sources)

    def a(self,index=0):
        return self.b["assertions"][index]

    def bad(self):
        with self.assertRaises(Invalid):
            self.inspect()

    def test_examples(self):
        for name in ("rotary","linear","fluidic"):
            m,b,s=fixture(name)
            report=inspect_bundle(m,raw(b),s)
            self.assertEqual(report["status"],"STRUCTURE_VALID_CANDIDATE")
            for flag in ("identity_verified","evidence_verified","rights_verified","physical_applicability_verified","publication_authorized","physical_execution_authorized"):
                self.assertFalse(report[flag])
        self.assertEqual(self.inspect()["assertions"]["mass"]["normalized_value"]["data"]["measurement"]["value"],"0.485")

    def test_policy_covers_vocabulary(self):
        for q,v in VOCAB["quantities"].items():
            self.assertIn(v["rating"],POLICY["ratings"])
            self.assertTrue(set(v["conditions"])<=set(POLICY["condition_types"]))
            if v["target"]=="mechanical_axis":
                self.assertIn(q,POLICY["axis_kinds"])
            if v["target"]=="energy_port":
                self.assertIn(q,POLICY["port_domains"])
        self.assertEqual(len(VOCAB["quantities"]),50)

    def test_pin_schema_reuse(self):
        pin=SCHEMA.schema["$defs"]["ModelPin"]
        for k in ("properties","required","type","additionalProperties"):
            self.assertEqual(pin[k],PIN.schema[k])

    def test_competing_claims_preserved(self):
        r=self.inspect()
        self.assertEqual(r["multiple_claim_groups"][0]["assertion_refs"],["torque_a","torque_b"])
        self.assertEqual(r["assertions"]["torque_a"]["normalized_value"]["data"]["measurement"]["value"],"20")
        self.assertEqual(r["assertions"]["torque_b"]["normalized_value"]["data"]["measurement"]["value"],"18.4")
        self.assertFalse(r["disputes"][0]["comparability_verified"])

    def test_temperature_affine_and_percentage(self):
        r=self.inspect()["assertions"]
        self.assertEqual(r["temp"]["normalized_value"]["data"]["lower"]["value"],"-10")
        self.assertEqual(r["temp"]["normalized_value"]["data"]["upper"]["value"],"60")
        self.assertEqual(r["efficiency"]["normalized_value"]["data"]["measurement"]["value"],"0.9")

    def test_curve_and_uncertainty(self):
        r=self.inspect()["assertions"]
        p=r["curve"]["normalized_value"]["data"]["points"][1]["x"]
        self.assertEqual(p["conversion"],"pi_rounded")
        self.assertFalse(r["curve"]["normalized_value"]["data"]["extrapolation_allowed"])
        self.assertEqual(r["torque_b"]["normalized_value"]["data"]["uncertainty"]["measurement"]["value"],"0.3")

    def test_detached_exact_bundle_digest(self):
        r=self.inspect()
        self.assertEqual(r["bundle_digest"],sha(raw(self.b)))
        self.assertNotEqual(r["bundle_digest"],inspect_bundle(self.model,raw(self.b)+b" ",self.sources)["bundle_digest"])

    def test_wrong_model_pin(self):
        self.model+=b" "
        self.bad()

    def test_wrong_definition_pin(self):
        self.b["definition_pins"]["ontology_sha256"]="sha256:"+"0"*64
        self.bad()

    def test_float_revision(self):
        self.b["model_pin"]["revision"]=1.0
        self.bad()

    def test_source_digest_mismatch(self):
        self.sources["source_a"]=b"tampered"
        self.bad()

    def test_source_not_supplied_is_not_verified(self):
        r=inspect_bundle(self.model,raw(self.b))
        self.assertEqual(r["sources"]["source_a"]["byte_status"],"not_supplied")
        self.assertFalse(r["sources"]["source_a"]["source_authenticity_verified"])

    def test_missing_source_locator_ref(self):
        self.a()["evidence"][0]["source_ref"]="absent"
        self.bad()

    def test_duplicate_source_and_claim(self):
        self.b["sources"].append(copy.deepcopy(self.b["sources"][0]))
        self.bad()
        self.b["sources"].pop()
        self.b["assertions"].append(copy.deepcopy(self.a()))
        self.bad()

    def test_synthetic_isolation(self):
        self.a()["origin"]="vendor_reported"
        self.bad()

    def test_positive_authority_rejected(self):
        self.b["publication_authorized"]=True
        self.bad()
        self.b["publication_authorized"]=False
        self.a()["review_state"]="verified"
        self.bad()

    def test_wrong_axis(self):
        self.a()["quantity"]="rgd:force"
        self.bad()

    def test_wrong_target_ref(self):
        self.a()["target"]["ref"]="missing"
        self.bad()

    def test_wrong_port_domain(self):
        m,b,s=fixture("fluidic")
        b["assertions"][0]["quantity"]="rgd:voltage"
        b["assertions"][0]["rating"]="nominal"
        with self.assertRaises(Invalid):
            inspect_bundle(m,raw(b),s)

    def test_rating_mismatch(self):
        self.a()["rating"]="nominal"
        self.bad()

    def test_missing_condition_explicit(self):
        del self.a()["conditions"]["cooling"]
        self.bad()

    def test_condition_wrong_ref(self):
        self.a()["conditions"]["reference_plane"]["value"]["ref"]="rotor"
        self.bad()

    def test_condition_supply_wrong_ref(self):
        self.a()["conditions"]["supply"]["value"]["port_ref"]="shaft"
        self.bad()

    def test_peak_duration_not_equilibrium(self):
        self.a()["rating"]="peak"
        self.bad()

    def test_continuous_not_short_duration(self):
        self.a()["conditions"]["duration_or_thermal_equilibrium"]=known("duration",measurement=measurement(5,"s"))
        self.bad()

    def test_unknown_is_not_zero(self):
        r=self.inspect()["assertions"]["life"]["normalized_value"]
        self.assertEqual(r["state"],"unknown")
        self.assertNotIn("data",r)
        self.b["assertions"][-1]["value"]["data"]={"value":0}
        self.bad()

    def test_invalid_fraction(self):
        self.a(4)["value"]=scalar("101","%")
        self.bad()

    def test_unit_wrong_dimension(self):
        self.a()["value"]=scalar(20,"N")
        self.bad()

    def test_decimal_only(self):
        self.a()["value"]["data"]["measurement"]["value"]=20
        self.bad()
        self.a()["value"]["data"]["measurement"]["value"]="1e999"
        self.bad()

    def test_range_inverted(self):
        self.a(5)["value"]["data"]["lower"]["value"]="400"
        self.bad()

    def test_curve_duplicate_abscissa(self):
        self.a(2)["value"]["data"]["points"][2]["x"]="100"
        self.bad()

    def test_curve_wrong_x_quantity(self):
        self.a(2)["value"]["data"]["x_quantity"]="rgd:linear_speed"
        self.bad()

    def test_negative_uncertainty(self):
        self.a(1)["value"]["data"]["uncertainty"]["measurement"]["value"]="-0.3"
        self.bad()

    def test_affine_delta_no_offset(self):
        self.a(5)["value"]=scalar("300","K",{"state":"expanded","measurement":measurement("2","K"),"coverage_factor":"2"})
        v=self.inspect()["assertions"]["temp"]["normalized_value"]["data"]
        self.assertEqual(v["measurement"]["value"],"26.85")
        self.assertEqual(v["uncertainty"]["measurement"]["value"],"2")

    def test_dispute_incompatible_subject(self):
        self.b["disputes"][0]["assertion_refs"]=["torque_a","mass"]
        self.bad()

    def test_unexpected_source_bytes(self):
        self.sources["extra"]=b"unreferenced"
        self.bad()

    def test_source_rights_no_authority(self):
        self.b["sources"][0]["rights"]["status"]="permission_claimed"
        self.bad()

    def test_real_candidate_origin_review_only(self):
        m=parse(self.model);m["data_class"]="unreviewed_candidate";self.model=raw(m)
        self.b["data_class"]="unreviewed_candidate"
        from validate import model_pin
        self.b["model_pin"]=model_pin(self.model)
        for s in self.b["sources"]:
            s["kind"]="vendor_datasheet";s["uri"]="https://example.invalid/"+s["id"]
            s["rights"]={"status":"link_only_claimed","basis":"test claim"}
        for a in self.b["assertions"]:
            a["origin"]="vendor_reported"
        r=self.inspect()
        self.assertFalse(r["publication_authorized"])
        self.assertFalse(r["sources"]["source_a"]["rights_verified"])
        self.a()["origin"]="independent_measurement"
        self.a()["method"]="claimed test"
        self.bad()

    def test_curve_on_unsupported_quantity_fails_closed(self):
        self.a(3)["value"]=copy.deepcopy(self.a(2)["value"])
        self.a(3)["rating"]="parameter"
        self.bad()

    def test_condition_basis_required(self):
        del self.a()["conditions"]["temperature"]["value"]["basis"]
        self.bad()

    def test_absolute_negative_pressure_condition(self):
        m,b,s=fixture("fluidic")
        b["assertions"][2]["conditions"]["supply"]=known("supply",port_ref="fluid",
             quantity="rgd:pressure",basis="absolute",measurement=measurement("-1","bar"))
        with self.assertRaises(Invalid):
            inspect_bundle(m,raw(b),s)

    def test_duplicate_key_rejected(self):
        with self.assertRaises(Invalid):
            inspect_bundle(self.model,b'{"a":1,"a":2}',self.sources)

if __name__=="__main__":
    unittest.main()
