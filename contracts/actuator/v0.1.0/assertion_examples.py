"""Deterministic synthetic examples built from exact ACT-01A fixture bytes."""
import json
from assertions import definition_pins, sha, inspect_bundle
from validate import ROOT, VOCAB, model_pin

def raw(record):
    return (json.dumps(record,ensure_ascii=True,sort_keys=True,indent=2)+"\n").encode()

def model(name):
    return (ROOT/"fixtures"/(name+".json")).read_bytes()

def measurement(value,unit):
    return {"value":str(value),"unit":unit}

def unknown(reason="not documented in synthetic example"):
    return {"state":"unknown","reason":reason}

def known(kind,**kwargs):
    return {"state":"known","value":{"kind":kind,**kwargs}}

def scalar(value,unit,uncertainty=None):
    return {"state":"known","data":{"kind":"scalar","measurement":measurement(value,unit),
                                     "uncertainty":unknown() if uncertainty is None else uncertainty}}

def claim(ident,q,kind,ref,rating,value,source="source_a",conditions=None):
    return {"id":ident,"quantity":"rgd:"+q,"target":{"kind":kind,"ref":ref},"rating":rating,
            "origin":"synthetic","review_state":"pending_review","method":None,
            "evidence":[{"source_ref":source,"locator":"synthetic example, section 1"}],
            "conditions":({k:unknown() for k in VOCAB["quantities"]["rgd:"+q]["conditions"]}
                          if value["state"]=="known" else {}) | (conditions or {}),
            "value":value}

def fixture(name):
    model_raw = model(name)
    payloads = {"source_a":b"synthetic test source A\n","source_b":b"synthetic test source B\n"}
    sources = [{"id":k,"kind":"synthetic","uri":"urn:openrgd:fixture:"+k,
                "revision_label":"fixture-1","content_sha256":sha(v),
                "rights":{"status":"synthetic","basis":"Generated example only"},
                "review_state":"pending_review"} for k,v in payloads.items()]
    bundle = {"schema_version":"0.1.0-candidate","record_kind":"actuator_assertion_bundle",
              "maturity":"candidate","data_class":"synthetic_fixture","model_pin":model_pin(model_raw),
              "definition_pins":definition_pins(),"publication_authorized":False,
              "physical_execution_authorized":False,"sources":sources,"assertions":[],"disputes":[]}
    if name == "rotary":
        ctx={"reference_plane":known("ref",ref="shaft"),"supply":known("supply",port_ref="bus",
                 quantity="rgd:voltage",basis="dc",measurement=measurement(24,"V")),
             "duration_or_thermal_equilibrium":known("equilibrium",criterion="synthetic steady-state claim"),
             "cooling":known("enum",value="passive"),
             "speed":known("quantity",quantity="rgd:angular_speed",measurement=measurement(10,"rad/s")),
             "temperature":known("quantity",quantity="rgd:temperature",basis="ambient",measurement=measurement(25,"degC"))}
        bundle["assertions"] = [
            claim("torque_a","torque","mechanical_axis","shaft","continuous",scalar("20","N.m"),conditions=ctx),
            claim("torque_b","torque","mechanical_axis","shaft","continuous",scalar("18.4","N.m",
                  {"state":"standard","measurement":measurement("0.3","N.m")}),"source_b",ctx),
            claim("curve","torque","mechanical_axis","shaft","point",{"state":"known","data":{
                 "kind":"curve","x_quantity":"rgd:angular_speed","x_unit":"rpm","y_unit":"N.m",
                 "representation":"sampled_only","points":[{"x":"0","y":"20"},{"x":"100","y":"15"},{"x":"200","y":"0"}],
                 "uncertainty":unknown()}},conditions={"reference_plane":known("ref",ref="shaft"),
                 "speed":{"state":"not_applicable","reason":"speed is varying curve coordinate"}}),
            claim("mass","mass","model",None,"parameter",scalar("485","g")),
            claim("efficiency","efficiency","transmission","gear","nominal",scalar("90","%")),
            claim("temp","temperature","thermal_location","winding","operating",{"state":"known","data":{
                 "kind":"range","lower":measurement("263.15","K"),"upper":measurement("333.15","K"),"uncertainty":unknown()}}),
            claim("life","service_life_cycles","model",None,"rating",unknown("not reported"))
        ]
        bundle["disputes"]=[{"id":"torque_review","assertion_refs":["torque_a","torque_b"],
                             "reason":"Two independent synthetic claims; do not select or average.","review_state":"pending_review"}]
    elif name == "fluidic":
        bundle["assertions"]=[
            claim("pressure","pressure","energy_port","fluid","operating",scalar("600","kPa"),
                  conditions={"absolute_gauge_differential":known("enum",value="gauge"),
                              "fluid":known("text",text="synthetic dry air")}),
            claim("strain","strain","mechanical_axis","strain","range",{"state":"known","data":{
                  "kind":"range","lower":measurement("-25","%"),"upper":measurement("0","%"),"uncertainty":unknown()}}),
            claim("force_curve","force","mechanical_axis","contraction","point",{"state":"known","data":{
                  "kind":"curve","x_quantity":"rgd:linear_speed","x_unit":"mm/s","y_unit":"N",
                  "representation":"sampled_only","points":[{"x":"0","y":"100"},{"x":"20","y":"50"}],
                  "uncertainty":unknown()}},conditions={"speed":{"state":"not_applicable","reason":"varying coordinate"}}),
            claim("voltage_na","voltage","energy_port","fluid","nominal",{"state":"not_applicable","reason":"pneumatic port"})
        ]
    elif name == "linear":
        bundle["assertions"]=[claim("lead","transmission_lead","transmission","screw","parameter",scalar("0.002","m/rad")),
                              claim("stroke","stroke","mechanical_axis","rod","range",{"state":"known","data":{
                                   "kind":"range","lower":measurement(0,"mm"),"upper":measurement(50,"mm"),"uncertainty":unknown()}})]
    else:
        raise ValueError("unsupported example")
    return model_raw,bundle,payloads

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("fixture",choices=["rotary","fluidic","linear"])
    p.add_argument("--inspect",action="store_true")
    args=p.parse_args()
    model_raw,bundle,payloads=fixture(args.fixture)
    print(json.dumps(inspect_bundle(model_raw,raw(bundle),payloads) if args.inspect else bundle,indent=2))
