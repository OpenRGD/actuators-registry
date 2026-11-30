import copy
import json
import unittest

from conditional_assertions import A,B,EXT,SCHEMA,PROFILE,definition_pins,quantity_catalog,inspect
from conditional_examples import gripper,linear,rotary,fluidic,family,claim,scalar,bound,interval,measure,enum,txt,num,varying,target,relation,sample,descriptor,raw,unknown,known
from assertion_examples import fixture
from pg_admission import prepare

class ExtensionTests(unittest.TestCase):
    def reject(self,m,b):
        with self.assertRaises(A.Invalid):inspect(raw(b),m)
    def test_exact_inheritance_and_pins(self):
        catalog=quantity_catalog()
        self.assertEqual(len(A.VOCAB["quantities"]),50)
        self.assertEqual(len(EXT["added_quantities"]),9)
        self.assertEqual(len(catalog),59)
        self.assertEqual({k:catalog[k] for k in A.VOCAB["quantities"]},A.VOCAB["quantities"])
        self.assertEqual(B.definition_pins(),EXT["base_definition_pins"])
        self.assertEqual(len(EXT["profiles"]),21)
        self.assertEqual(len(EXT["descriptors"]),12)
        for q,p in EXT["profiles"].items():
            self.assertIn(q,catalog)
            if q in A.VOCAB["quantities"]:
                self.assertEqual(p["base_conditions"],A.VOCAB["quantities"][q]["conditions"])
            else:
                self.assertEqual(p["extra_conditions"],catalog[q]["conditions"])
            self.assertFalse(set(p["base_conditions"])&set(p["extra_conditions"]))
            self.assertTrue(set(p["axes"])<=set(p["base_conditions"]+p["extra_conditions"]))
    def test_parent_schema_shapes(self):
        self.assertEqual(SCHEMA.schema["$defs"]["Measurement"],B.SCHEMA.schema["$defs"]["Measurement"])
        self.assertEqual(SCHEMA.schema["$defs"]["Source"],B.SCHEMA.schema["$defs"]["Source"])
        self.assertEqual(SCHEMA.schema["$defs"]["ModelPin"]["properties"],A.PIN.schema["properties"])
    def test_all_profiles_and_descriptor_kinds_exercised(self):
        quantities=set();descriptors=set();shapes=set()
        for example in (gripper,linear,rotary,fluidic,family):
            m,b=example()
            r=inspect(raw(b),m)
            self.assertEqual(r["status"],"CONDITIONAL_STRUCTURE_VALID_CANDIDATE")
            self.assertEqual(r["bundle_digest_profile"],PROFILE)
            quantities.update(a["quantity"] for a in b["assertions"])
            descriptors.update(d["descriptor"] for d in b["descriptors"])
            shapes.update(a["value"]["data"]["kind"] for a in b["assertions"])
            for flag in ("identity_verified","evidence_verified","rights_verified","physical_applicability_verified","publication_authorized","physical_execution_authorized","admission_supported"):
                self.assertFalse(r[flag])
        self.assertEqual(quantities,set(EXT["profiles"]))
        self.assertEqual(descriptors,set(EXT["descriptors"]))
        self.assertEqual(shapes,{"scalar","interval","bound","options","ordered_dimensions","sampled_relation"})
        print("ACT_V02_COVERAGE",len(quantities),"profiles",len(descriptors),"descriptors",len(shapes),"shapes")
    def test_legacy_reader_rejects_new_envelope(self):
        m,b=rotary()
        with self.assertRaises(A.Invalid):B.inspect_bundle(m,raw(b))
        with self.assertRaises(A.Invalid):prepare(m,raw(b))
        m,old,s=fixture("rotary")
        self.assertEqual(B.inspect_bundle(m,raw(old),s)["status"],"STRUCTURE_VALID_CANDIDATE")
    def test_legacy_conversion_not_changed(self):
        with self.assertRaises(A.Invalid):B.convert(measure(1,"kN"),"N","rgd:force")
        m,b=linear();r=inspect(raw(b),m)["assertions"]["force"]["normalized_value"]["data"]
        self.assertEqual(r["samples"][0]["measurement"],{"value":"800","unit":"N","conversion":"exact"})
    def test_detached_bytes_and_definition_pin(self):
        m,b=rotary();r=inspect(raw(b),m)
        self.assertNotEqual(r["bundle_digest"],inspect(raw(b)+b" ",m)["bundle_digest"])
        self.assertEqual(r["definition_pins"],definition_pins())
        b["definition_pins"]["extension_sha256"]="sha256:"+"0"*64;self.reject(m,b)
    def test_model_bytes_pin_and_missing_model(self):
        m,b=rotary();self.reject(m+b" ",b);self.reject(None,b)
    def test_integer_revision(self):
        m,b=rotary();b["scope"]["model_pin"]["revision"]=1.0;self.reject(m,b)
    def test_family_never_model(self):
        m,b=family();r=inspect(raw(b))["assertions"]["power_range"]["normalized_value"]["data"]
        self.assertEqual(r["upper"]["value"],"2000")
        self.assertEqual(r["lower"]["value"],"100")
        self.assertEqual(b["scope"]["aggregation"],"reported_across_variants_not_operating_envelope")
        self.reject(rotary()[0],b)
        b["assertions"][0]["target"]=target("mechanical_axis","shaft");self.reject(None,b)
    def test_family_local_context_rejected(self):
        m,b=family();b["assertions"][1]["conditions"]["reference_plane"]=known("ref",ref="rod");self.reject(m,b)
    def test_family_samples_rejected(self):
        m,b=linear()
        _,f=family();f["assertions"]=[copy.deepcopy(b["assertions"][2])]
        f["assertions"][0]["target"]=target("family_documentary")
        self.reject(None,f)
    def test_samples_exact_configuration(self):
        m,b=gripper();b["scope"]["configuration"]={"state":"unknown","reason":"not stated"};self.reject(m,b)
    def test_no_interpolation_and_no_fixed_axis_conflict(self):
        m,b=gripper();a=inspect(raw(b),m)["assertions"]["payload"]["normalized_value"]["data"]
        self.assertFalse(a["interpolation_allowed"]);self.assertFalse(a["extrapolation_allowed"])
        self.assertEqual(a["axis_keys"],["workpiece_diameter","friction_coefficient"])
        self.assertEqual(a["samples"][0]["coordinates"][0]["value"],"0.02")
        b["assertions"][0]["conditions"]["workpiece_diameter"]=num(20,"mm");self.reject(m,b)
    def test_coordinate_duplicate_after_normalization(self):
        m,b=gripper();s=b["assertions"][0]["value"]["data"]["samples"]
        s[1]["coordinates"]=[measure(2,"cm"),measure("0.2","1")];self.reject(m,b)
    def test_coordinate_wrong_arity_unit(self):
        m,b=gripper();s=b["assertions"][0]["value"]["data"]["samples"][0]
        s["coordinates"].pop();self.reject(m,b)
        m,b=gripper();b["assertions"][0]["value"]["data"]["samples"][0]["coordinates"][0]=measure(20,"kg");self.reject(m,b)
    def test_unknown_axis_and_wrong_varying_key(self):
        m,b=gripper();b["assertions"][0]["value"]["data"]["axis_keys"][0]="temperature";self.reject(m,b)
        m,b=gripper();b["assertions"][0]["conditions"]["workpiece_diameter"]["axis_key"]="friction_coefficient";self.reject(m,b)
    def test_diameter_geometry_and_grasp_mode(self):
        m,b=gripper();b["assertions"][0]["conditions"]["workpiece_geometry"]=enum("prism");self.reject(m,b)
        m,b=gripper();b["assertions"][0]["conditions"]["grasp_mode"]=unknown();self.reject(m,b)
    def test_stroke_datum_required(self):
        m,b=linear();b["assertions"][2]["conditions"]["stroke_datum"]=unknown();self.reject(m,b)
    def test_phase_and_discrete_setting(self):
        m,b=gripper();b["assertions"][4]["conditions"]["cycle_definition"]=unknown();self.reject(m,b)
        m,b=gripper();b["assertions"][4]["value"]["data"]["samples"][0]["coordinates"][0]=measure("1.5","1");self.reject(m,b)
    def test_explicit_one_sided_bound_not_range(self):
        m,b=family();v=inspect(raw(b))["assertions"]["thrust"]["normalized_value"]["data"]
        self.assertEqual(v["operator"],"gt");self.assertEqual(v["measurement"]["value"],"3000")
        self.assertNotIn("upper",v);self.assertNotIn("lower",v)
        b["assertions"][1]["rating"]="range";self.reject(m,b)
    def test_open_empty_or_inverted_interval(self):
        m,b=family();a=b["assertions"][0]["value"]["data"]
        a["lower"]=measure(3,"kW");self.reject(m,b)
        a["lower"]=measure(2,"kW");a["upper_inclusive"]=False;self.reject(m,b)
    def test_discrete_options_not_continuous_and_pitch(self):
        m,b=linear();v=inspect(raw(b),m)["assertions"]["pitch"]["normalized_value"]["data"]
        self.assertEqual(v["kind"],"options")
        self.assertEqual([x["value"] for x in v["measurements"]],["0.003","0.007"])
        b["assertions"][0]["value"]["data"]["measurements"][1]=measure("0.3","cm");self.reject(m,b)
        m,b=linear();b["assertions"][0]["conditions"]["pitch_definition"]=unknown();self.reject(m,b)
    def test_screw_target_and_count(self):
        m,b=linear();b["assertions"][0]["target"]=target("mechanical_axis","rod");self.reject(m,b)
        m,b=linear();b["assertions"][1]["value"]["data"]["measurement"]=measure("1.2","1");self.reject(m,b)
    def test_grasp_target_boundary(self):
        m,b=gripper();b["scope"]["assembly_profile"]="actuator";self.reject(m,b)
        m,b=gripper();b["assertions"][1]["target"]=target("mechanical_axis","jaw");self.reject(m,b)
    def test_ratings_and_missing_context(self):
        m,b=rotary();r=inspect(raw(b),m)["assertions"]["torque_nominal"]
        self.assertEqual(r["original"]["rating"],"nominal")
        self.assertIn("duration_or_thermal_equilibrium",r["non_known_conditions"])
        del b["assertions"][0]["conditions"]["cooling"];self.reject(m,b)
    def test_unlabelled_vector_and_no_invented_axes(self):
        m,b=rotary();v=inspect(raw(b),m)["assertions"]["dims"]["normalized_value"]["data"]
        self.assertIsNone(v["axis_labels"])
        b["assertions"][2]["value"]["data"]["axis_labels"]=["x","x","z"];self.reject(m,b)
    def test_temperature_and_pressure_basis(self):
        m,b=gripper();b["assertions"][0]["conditions"]["temperature"]=known("quantity",quantity="rgd:temperature",measurement=measure(20,"degC"));self.reject(m,b)
        m,b=fluidic();b["assertions"][0]["conditions"]["absolute_gauge_differential"]=enum("absolute")
        b["assertions"][0]["value"]["data"]["measurement"]=measure(-1,"bar");self.reject(m,b)
    def test_separate_lifecycle_semantics(self):
        m,b=gripper();v=inspect(raw(b),m)["assertions"]
        self.assertEqual(v["maintenance"]["original"]["quantity"],"rgd:maintenance_interval_cycles")
        self.assertEqual(v["b10d"]["original"]["quantity"],"rgd:b10d_cycles")
        self.assertNotIn("rgd:service_life_cycles",[a["original"]["quantity"] for a in v.values()])
        b["assertions"][6]["value"]["data"]["measurement"]=measure("1.5","1");self.reject(m,b)
    def test_descriptor_layers_and_counts(self):
        m,b=gripper();r=inspect(raw(b),m)["descriptors"]
        self.assertEqual(r["mobility"]["value"]["data"],12);self.assertEqual(r["motors"]["value"]["data"],1)
        self.assertEqual(r["transport"]["value"]["data"],"udp")
        b["descriptors"][0]["value"]["data"]=12.0;self.reject(m,b)
        m,b=gripper();b["descriptors"][6]["interface_ref"]="absent";self.reject(m,b)
    def test_descriptor_invalid_ip_and_protocol(self):
        m,b=gripper();b["descriptors"][8]["value"]["data"]="IP99";self.reject(m,b)
        m,b=gripper();b["descriptors"][5]["value"]["data"]="udp";self.reject(m,b)
    def test_unknown_not_zero(self):
        m,b=rotary();a=b["assertions"][0];a["value"]=unknown("not reported");a["conditions"]={}
        r=inspect(raw(b),m)["assertions"]["torque_nominal"]["normalized_value"]
        self.assertEqual(r["state"],"unknown");self.assertNotIn("data",r)
        a["conditions"]={"cooling":unknown()};self.reject(m,b)
    def test_uncertainty_and_no_non_scalar_uncertainty(self):
        m,b=rotary();b["assertions"][0]["value"]["data"]["uncertainty"]={"state":"expanded","measurement":measure("0.2","N.m"),"coverage_factor":"2"}
        v=inspect(raw(b),m)["assertions"]["torque_nominal"]["normalized_value"]["data"]
        self.assertEqual(v["uncertainty"]["coverage_factor"],"2")
        m,b=gripper();b["assertions"][0]["value"]["data"]["uncertainty"]={"state":"standard","measurement":measure("0.1","kg")};self.reject(m,b)
    def test_competing_claims_preserved(self):
        m,b=rotary();other=copy.deepcopy(b["assertions"][0]);other["id"]="torque_b";other["value"]["data"]["measurement"]=measure("8.1","N.m");b["assertions"].append(other)
        b["disputes"]=[{"id":"review","assertion_refs":["torque_nominal","torque_b"],"reason":"synthetic competing claims","review_state":"pending_review"}]
        r=inspect(raw(b),m)
        self.assertEqual(r["multiple_claim_groups"][0]["assertion_refs"],["torque_nominal","torque_b"])
        self.assertFalse(r["disputes"][0]["comparability_verified"])
        self.assertEqual(r["assertions"]["torque_b"]["normalized_value"]["data"]["measurement"]["value"],"8.1")
    def test_false_authority_and_source_digest(self):
        m,b=rotary();b["publication_authorized"]=True;self.reject(m,b)
        m,b=rotary();b["sources"][0]["content_sha256"]=B.sha(b"synthetic")
        r=inspect(raw(b),m,{"fixture":b"synthetic"})
        self.assertEqual(r["sources"]["fixture"]["byte_status"],"exact_bytes_match")
        self.assertFalse(r["sources"]["fixture"]["rights_verified"])
        with self.assertRaises(A.Invalid):inspect(raw(b),m,{"fixture":b"changed"})
    def test_invalid_evidence_and_duplicate_ids(self):
        m,b=gripper();b["assertions"][0]["evidence"][0]["source_ref"]="missing";self.reject(m,b)
        m,b=gripper();b["descriptors"][0]["id"]="payload";self.reject(m,b)

if __name__=="__main__":unittest.main()
