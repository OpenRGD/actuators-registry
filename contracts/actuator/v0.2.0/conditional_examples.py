"""Synthetic only: patterns inspired by gaps, not actual manufacturer values."""
from conditional_assertions import A, B, EXT, definition_pins, inspect
from assertion_examples import fixture,raw,unknown,known,measurement

def measure(x,u):return measurement(x,u)

def base(name="hybrid",assembly="gripper"):
    m=(A.ROOT/"fixtures"/(name+".json")).read_bytes()
    source={"id":"fixture","kind":"synthetic","uri":"urn:openrgd:fixture:fixture","revision_label":"synthetic",
            "content_sha256":None,"rights":{"status":"synthetic","basis":"test only"},"review_state":"pending_review"}
    return m,{"schema_version":"0.2.0-candidate","record_kind":"actuator_conditional_assertion_bundle","maturity":"candidate",
              "data_class":"synthetic_fixture","scope":{"kind":"model_revision","model_pin":A.model_pin(m),
              "configuration":{"state":"specified","label":"synthetic configuration"},"assembly_profile":assembly},
              "definition_pins":definition_pins(),"publication_authorized":False,"physical_execution_authorized":False,
              "sources":[source],"assertions":[],"descriptors":[],"disputes":[]}

def common(ident):
    return {"id":ident,"origin":"synthetic","method":None,"review_state":"pending_review",
            "evidence":[{"source_ref":"fixture","locator":"synthetic example only"}]}

def claim(ident,q,target,rating,data,context=None):
    q="rgd:"+q
    profile=EXT["profiles"][q]
    conditions={k:unknown() for k in profile["base_conditions"]+profile["extra_conditions"]}
    conditions.update(context or {})
    return {**common(ident),"quantity":q,"target":target,"rating":rating,"conditions":conditions,
            "value":{"state":"known","data":dict(data,uncertainty=unknown())}}

def scalar(v,u):return {"kind":"scalar","measurement":measure(v,u)}
def bound(op,v,u):return {"kind":"bound","operator":op,"measurement":measure(v,u)}
def interval(lo,hi,u):return {"kind":"interval","lower":measure(lo,u),"upper":measure(hi,u),
                               "lower_inclusive":True,"upper_inclusive":True}
def varying(k):return {"state":"varying","axis_key":k}
def num(v,u):return known("context_number",measurement=measure(v,u))
def enum(v):return known("enum",value=v)
def txt(v):return known("text",text=v)
def target(kind="model",ref=None):return {"kind":kind,"ref":ref}
def sample(coords,v,u):return {"coordinates":[measure(n,k) for n,k in coords],"measurement":measure(v,u)}
def relation(axes,samples):return {"kind":"sampled_relation","axis_keys":axes,"samples":samples,"representation":"samples_only"}
def descriptor(ident,k,v,interface_ref=None):
    return {**common(ident),"descriptor":k,"interface_ref":interface_ref,"value":{"state":"known","data":v}}

def gripper():
    m,b=base()
    # A new isolated synthetic composite model, not a change to the A fixtures.
    obj=A.parse(m)
    obj["model_id"]="urn:openrgd:actuator:model:00000000-0000-4000-8000-000000000006"
    obj["identity"]["model_name"]="Synthetic gripper assembly"
    obj["classification"]["principles"]=["rgd:electromagnetic"]
    obj["classification"]["mechanisms"]=["rgd:compliant"]
    obj["outputs"]=[{"id":"jaw","kind":"rgd:linear","reference_plane":"rgd:integrated_output"}]
    obj["energy_ports"]=[{"id":"bus","domain":"rgd:electric","direction":"input"}]
    obj["interfaces"]=[{"id":"usb_link","kind":"rgd:control","technology":"demo:usb"},
                       {"id":"ethernet_link","kind":"rgd:control","technology":"rgd:ethernet"}]
    m=raw(obj);b["scope"]["model_pin"]=A.model_pin(m)
    b["assertions"]=[
      claim("payload","grasp_payload",target(),"point",
            relation(["workpiece_diameter","friction_coefficient"],[
                sample([(20,"mm"),("0.2","1")],"0.4","kg"),
                sample([(20,"mm"),("0.5","1")],"0.8","kg"),
                sample([(40,"mm"),("0.2","1")],"0.6","kg")]),
            {"grasp_mode":enum("pinch"),"workpiece_geometry":enum("cylinder"),
             "workpiece_diameter":varying("workpiece_diameter"),"friction_coefficient":varying("friction_coefficient")}),
      claim("travel","jaw_travel",target(),"parameter",scalar(17,"mm")),
      claim("opening","gripper_opening_width",target(),"max",bound("le",90,"mm")),
      claim("force","gripping_force",target(),"nominal",scalar(70,"N"),{"force_convention":enum("total_gripping_force")}),
      claim("closing","cycle_phase_duration",target(),"point",
            relation(["force_setting_index"],[sample([(1,"1")],"0.8","s"),sample([(2,"1")],"1.1","s")]),
            {"cycle_phase":enum("closing"),"cycle_definition":txt("synthetic full travel, start/end defined"),
             "force_setting_index":varying("force_setting_index"),"jaw_travel":num(17,"mm")}),
      claim("maintenance","maintenance_interval_cycles",target(),"rating",scalar(900000,"1")),
      claim("b10d","b10d_cycles",target(),"rating",scalar(1200000,"1")),
    ]
    b["descriptors"]=[descriptor("mobility","kinematic_dof",12),descriptor("driven","driven_dof",2),
       descriptor("motors","physical_actuator_count",1),descriptor("digits","finger_count",3),
       descriptor("synergies","synergy_count",1),descriptor("link","physical_interface","usb","usb_link"),
       descriptor("transport","transport_protocol","udp","ethernet_link"),descriptor("app","application_protocol","ethernet_ip","ethernet_link"),
       descriptor("ip","ingress_protection","IP54"),descriptor("cert","certificate_claim","synthetic claim only"),
       descriptor("hand","handedness","left"),descriptor("sizes","size_option_labels",["size-a","size-b"])]
    return m,b

def linear():
    m,b=base("linear","actuator")
    b["assertions"]=[
      claim("pitch","screw_pitch",target("transmission","screw"),"parameter",
            {"kind":"options","measurements":[measure(3,"mm"),measure(7,"mm")]},{"pitch_definition":enum("axial_thread_spacing")}),
      claim("starts","screw_start_count",target("transmission","screw"),"parameter",scalar(2,"1")),
      claim("force","force",target("mechanical_axis","rod"),"point",
            relation(["stroke_position","speed"],[
                sample([(10,"mm"),("0.1","m/s")],"0.8","kN"),
                sample([(20,"mm"),("0.1","m/s")],"0.6","kN"),
                sample([(20,"mm"),("0.2","m/s")],"0.4","kN")]),
            {"reference_plane":known("ref",ref="rod"),"stroke_position":varying("stroke_position"),
             "stroke_datum":txt("synthetic distance from retracted datum"),"speed":varying("speed")}),
      claim("travel","stroke",target("mechanical_axis","rod"),"max",bound("le",240,"mm")),
      claim("speed","linear_speed",target("mechanical_axis","rod"),"rated",scalar("0.3","m/s"))
    ]
    return m,b

def rotary():
    m,b=base("rotary","actuator")
    b["assertions"]=[
      claim("torque_nominal","torque",target("mechanical_axis","shaft"),"nominal",scalar("7.2","N.m"),{"duty_class":enum("S1")}),
      claim("speed_rated","angular_speed",target("mechanical_axis","shaft"),"rated",scalar(120,"rpm")),
      claim("dims","envelope_dimension",target(),"parameter",{"kind":"ordered_dimensions","measurements":[measure(60,"mm"),measure(70,"mm"),measure(80,"mm")],"axis_labels":None},
            {"dimension_axis":{"state":"not_applicable","reason":"unlabelled ordered vector"}}),
      claim("power","mechanical_power",target("mechanical_axis","shaft"),"rated",scalar("0.2","kW")),
      claim("mass","mass",target(),"parameter",scalar(800,"g")),
      claim("voltage","voltage",target("energy_port","bus"),"nominal",scalar(36,"V"),
            {"supply_or_winding":enum("supply"),"ac_dc_convention":enum("dc")}),
      claim("input","input_power",target("energy_port","bus"),"rated",scalar(300,"W")),
      claim("stiffness","rotary_stiffness",target("mechanical_axis","shaft"),"range",interval(2,12,"N.m/rad"))
    ]
    return m,b

def fluidic():
    m,b=base("fluidic","actuator")
    b["assertions"]=[claim("pressure","pressure",target("energy_port","fluid"),"max",bound("le",8,"bar"),
                          {"absolute_gauge_differential":enum("gauge"),"fluid":txt("synthetic dry air")})]
    return m,b

def family():
    _,b=base("linear","actuator")
    b["scope"]={"kind":"family_summary","manufacturer_label":"Synthetic family vendor","family_label":"Synthetic line",
                "aggregation":"reported_across_variants_not_operating_envelope","scope_note":"Synthetic family extrema, not a model.",
                "assembly_profile":"actuator"}
    b["assertions"]=[
       claim("power_range","mechanical_power",target("family_documentary"),"rated",
          {"kind":"interval","lower":measure(100,"W"),"upper":measure(2,"kW"),"lower_inclusive":True,"upper_inclusive":True}),
       claim("thrust","force",target("family_documentary"),"max",bound("gt",3,"kN"))
    ]
    return None,b

if __name__=="__main__":
    import json
    for f in (gripper,linear,rotary,fluidic,family):
        m,b=f();print(json.dumps(inspect(raw(b),m),indent=2))
