"""ACT-02B.3B.2 isolated v0.2 candidate. No admission, projection or physical authority."""
from __future__ import annotations
from decimal import Decimal, localcontext
from pathlib import Path
import json
import re
import sys
from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parent
LEGACY=ROOT.parent/"v0.1.0"
sys.path.insert(0,str(LEGACY))
import validate as A
import assertions as B
if Path(A.__file__).resolve()!=LEGACY/"validate.py" or Path(B.__file__).resolve()!=LEGACY/"assertions.py":
    raise RuntimeError("legacy validator module collision")
require=B.require
sha=B.sha
PROFILE="OPENRGD_ACTUATOR_CONDITIONAL_ASSERTION_JSON_BYTES_SHA256_V0_2"
EXT_RAW=(ROOT/"ontology-extension.json").read_bytes()
EXT=A.parse(EXT_RAW)
SCHEMA=Draft202012Validator(A.parse((ROOT/"conditional-assertion-bundle.schema.json").read_bytes()))
Draft202012Validator.check_schema(SCHEMA.schema)

def definition_pins():
    base=B.definition_pins()
    require(base==EXT["base_definition_pins"],"BASE_DEFINITION_PIN_MISMATCH")
    return dict(base,extension_sha256=sha(EXT_RAW))

def quantity_catalog():
    """Read-only composed vocabulary; all 50 original definitions unchanged."""
    from copy import deepcopy
    require(not (set(A.VOCAB["quantities"]) & set(EXT["added_quantities"])),"QUANTITY_COLLISION")
    return deepcopy(dict(A.VOCAB["quantities"],**EXT["added_quantities"]))

def normalize(measurement,unit,domain="signed",quantity=None,conditions=None,delta=False):
    v=measurement["unit"]
    entry=EXT["additional_conversions"].get(unit,{}).get(v)
    if entry is not None:
        require(v!=unit and v not in B.POLICY["conversions"].get(unit,{}),"CONVERSION_COLLISION")
        scale,offset,method=entry
        with localcontext() as ctx:
            ctx.prec=64
            n=Decimal(measurement["value"])*Decimal(scale)+(Decimal(0) if delta else Decimal(offset))
    else:
        n,method=B.convert(measurement,unit,quantity,delta=delta)
    if delta:
        require(n>=0,"NEGATIVE_UNCERTAINTY")
    else:
        if domain=="nonnegative":require(n>=0,"NEGATIVE_MAGNITUDE")
        if domain in ("positive","positive_integer"):require(n>0,"POSITIVE_REQUIRED")
        if domain=="positive_integer":require(n==n.to_integral_value(),"INTEGER_REQUIRED")
        if quantity in A.VOCAB["quantities"]:B.domain_value(quantity,n,conditions or {})
    return {"value":B.textnum(n),"unit":unit,"conversion":method}

def integer_domain(value):
    return type(value) is int and 0<=value<=1000000

def check_evidence(row,sources,synthetic):
    require((row["origin"]=="synthetic")==synthetic,"SYNTHETIC_ISOLATION")
    refs=[(e["source_ref"],e["locator"]) for e in row["evidence"]]
    require(len(refs)==len(set(refs)) and all(r in sources for r,_ in refs),"EVIDENCE_REF")
    require(any(sources[r]["kind"] in B.POLICY["origin_source_kinds"][row["origin"]] for r,_ in refs),"EVIDENCE_ORIGIN")
    if row["origin"] in ("independent_measurement","derived","simulation","community_estimated"):
        require(row["method"] is not None,"METHOD_REQUIRED")

def model_scope(bundle,model_raw):
    s=bundle["scope"]
    if s["kind"]=="family_summary":
        require(model_raw is None,"FAMILY_HAS_NO_MODEL_PIN")
        require(all(s[k].strip() for k in ("manufacturer_label","family_label","scope_note")),"FAMILY_SCOPE_REQUIRED")
        return None,None
    require(model_raw is not None,"MODEL_BYTES_REQUIRED")
    if s["configuration"]["state"]=="specified":
        require(bool(s["configuration"]["label"].strip()),"CONFIGURATION_LABEL_REQUIRED")
    A._revision(s["model_pin"]["revision"])
    model,_=A.read_model(model_raw)
    require(A.model_pin(model_raw)==s["model_pin"] and model["data_class"]==bundle["data_class"],"MODEL_SCOPE_PIN")
    if s["assembly_profile"] in ("gripper","robot_hand","other_composite"):
        require(model["classification"]["assembly_kind"]=="rgd:composite_module","COMPOSITE_PROFILE_REQUIRED")
    return model,B.index(model)

def target_check(q,profile,target,scope,model,tables,known):
    if profile.get("assembly")=="grasp":
        require(scope["assembly_profile"] in ("gripper","robot_hand"),"GRASP_PROFILE_REQUIRED")
    if model is None:
        require(target=={"kind":"family_documentary","ref":None},"FAMILY_TARGET_NOT_LOCAL")
        return
    require(target["kind"]!="family_documentary","MODEL_TARGET_REQUIRED")
    if q in A.VOCAB["quantities"]:
        B.check_target(q,target,tables,known)
    elif q in ("rgd:screw_pitch","rgd:screw_start_count"):
        t=tables["transmissions"].get(target["ref"])
        require(target["kind"]=="transmission" and t is not None and t["kind"]=="rgd:screw","SCREW_TARGET_REQUIRED")
        a=tables["outputs"][t["input_ref"]];b=tables["outputs"][t["output_ref"]]
        require(a["kind"]=="rgd:rotary" and b["kind"]=="rgd:linear","SCREW_COORDINATES_REQUIRED")
    else:
        require(target=={"kind":"model","ref":None},"MODEL_ASSEMBLY_TARGET_REQUIRED")

def check_extra(key,c):
    if c["state"]!="known":return dict(c)
    spec=EXT["extra_condition_types"][key];v=c["value"];out=dict(v)
    k=spec["kind"]
    if k=="text":
        require(v["kind"]=="text" and bool(v["text"].strip()),"CONDITION_TEXT")
    elif k=="enum":
        require(v["kind"]=="enum" and v["value"] in spec["values"],"CONDITION_ENUM")
    elif k=="number":
        require(v["kind"]=="context_number","CONDITION_NUMBER")
        out["measurement"]=normalize(v["measurement"],spec["unit"],spec["domain"])
    elif k=="temperature":
        require(v["kind"]=="quantity" and v["quantity"]=="rgd:temperature","CONDITION_TEMPERATURE")
        out["measurement"]=B.condition_measurement(v)
    else:raise A.Invalid("UNKNOWN_CONDITION_TYPE")
    return {"state":"known","value":out}

def normalized_axis(measurement,spec):
    return normalize(measurement,spec["unit"],spec["domain"],spec.get("quantity"))

def check_conditions(a,profile,scope,model,tables,data):
    c=a["conditions"];base=profile["base_conditions"];extra=profile["extra_conditions"]
    require(set(c)==set(base)|set(extra),"EXPLICIT_CONDITION_COVERAGE")
    axes=data.get("axis_keys",[]) if data["kind"]=="sampled_relation" else []
    require(len(axes)==len(set(axes)) and set(axes)<=set(profile["axes"]),"UNSUPPORTED_OR_DUPLICATE_AXIS")
    require({k for k,v in c.items() if v["state"]=="varying"}==set(axes)
            and all(c[k]["axis_key"]==k for k in axes),"FIXED_VARYING_CONFLICT")
    if axes:
        require(model is not None and scope["configuration"]["state"]=="specified","SAMPLES_REQUIRE_EXPLICIT_MODEL_CONFIGURATION")
    if model is None:
        # Documentary family summaries cannot claim local A-model references.
        require(all(c[k]["state"]!="known" for k in base),"FAMILY_LOCAL_CONDITION_UNSUPPORTED")
        result={k:dict(c[k]) for k in base}
    else:
        # Reuse ACT-01B for original fixed conditions. Varying base speed is
        # deliberately not a fixed measurement; its typed samples are checked below.
        fixed={k:({"state":"not_applicable","reason":"varying extension axis"} if k in axes else c[k]) for k in base}
        result=B.check_conditions(a["quantity"],a["target"],fixed,tables,a["rating"],"scalar") if base else {}
    for k in extra:result[k]=check_extra(k,c[k])
    for k in axes:result[k]=dict(c[k])
    def known_enum(k):
        v=c.get(k,{})
        return v["value"]["value"] if v.get("state")=="known" and v["value"]["kind"]=="enum" else None
    if c.get("stroke_position",{}).get("state") in ("known","varying"):
        require(c["stroke_datum"]["state"]=="known","STROKE_DATUM_REQUIRED")
    if c.get("workpiece_diameter",{}).get("state") in ("known","varying"):
        require(known_enum("workpiece_geometry") in ("cylinder","sphere"),"DIAMETER_GEOMETRY_REQUIRED")
    if a["quantity"]=="rgd:screw_pitch":
        require(known_enum("pitch_definition")=="axial_thread_spacing","PITCH_DEFINITION_REQUIRED")
    if a["quantity"]=="rgd:grasp_payload":
        require(known_enum("grasp_mode") is not None,"GRASP_MODE_REQUIRED")
    if a["quantity"]=="rgd:cycle_phase_duration":
        require(known_enum("cycle_phase") is not None and c["cycle_definition"]["state"]=="known","CYCLE_PHASE_REQUIRED")
    if data["kind"]=="ordered_dimensions":
        require(c["dimension_axis"]["state"]=="not_applicable","VECTOR_AXIS_LABEL_CONFLICT")
    return result

def uncertainty(u,q,unit,shape,conditions):
    if u["state"] not in ("standard","expanded"):return dict(u)
    require(shape=="scalar","NONSCALAR_UNCERTAINTY_DEFERRED")
    out={"state":u["state"],"measurement":normalize(u["measurement"],unit,quantity=q,conditions=conditions,delta=True)}
    if u["state"]=="expanded":
        k=Decimal(u["coverage_factor"]);require(k>=1,"COVERAGE_FACTOR")
        out["coverage_factor"]=B.textnum(k)
    return out

def check_assertion(a,scope,model,tables,catalog):
    q=a["quantity"];profile=EXT["profiles"][q];known=a["value"]["state"]=="known"
    require(a["rating"] in profile["ratings"],"RATING_UNSUPPORTED")
    target_check(q,profile,a["target"],scope,model,tables,known)
    if not known:
        require(not a["conditions"],"NONVALUE_CONDITIONS")
        return dict(a["value"]),{}
    d=a["value"]["data"];kind=d["kind"];unit=catalog[q]["unit"]
    require(kind in profile["shapes"],"SHAPE_UNSUPPORTED")
    require(a["rating"]!="range" or kind=="interval","RANGE_RATING_REQUIRES_INTERVAL")
    require(kind!="sampled_relation" or a["rating"]=="point","SAMPLES_POINT_RATING_REQUIRED")
    cond=check_conditions(a,profile,scope,model,tables,d)
    def n(m):return normalize(m,unit,profile["domain"],q,a["conditions"])
    value={"kind":kind}
    if kind in ("scalar","bound"):
        value["measurement"]=n(d["measurement"])
        if kind=="bound":value["operator"]=d["operator"]
    elif kind=="interval":
        lo,hi=n(d["lower"]),n(d["upper"])
        l,h=Decimal(lo["value"]),Decimal(hi["value"])
        require(l<h or l==h and d["lower_inclusive"] and d["upper_inclusive"],"EMPTY_OR_INVERTED_INTERVAL")
        value.update(lower=lo,upper=hi,lower_inclusive=d["lower_inclusive"],upper_inclusive=d["upper_inclusive"])
    elif kind in ("options","ordered_dimensions"):
        values=[n(x) for x in d["measurements"]]
        value["measurements"]=values
        if kind=="options":
            require(len({x["value"] for x in values})==len(values),"DUPLICATE_NORMALIZED_OPTION")
        else:
            labels=d["axis_labels"]
            require(labels is None or len(labels)==len(values) and len(set(labels))==len(labels),"DIMENSION_LABELS")
            value["axis_labels"]=labels
    else:
        axes=d["axis_keys"];samples=[];seen=set()
        for s in d["samples"]:
            require(len(s["coordinates"])==len(axes),"COORDINATE_ARITY")
            coords=[normalized_axis(x,profile["axes"][k]) for k,x in zip(axes,s["coordinates"])]
            key=tuple(x["value"] for x in coords)
            require(key not in seen,"DUPLICATE_NORMALIZED_COORDINATE")
            seen.add(key);samples.append({"coordinates":coords,"measurement":n(s["measurement"])})
        value.update(axis_keys=axes,samples=samples,representation="samples_only",interpolation_allowed=False,extrapolation_allowed=False)
    value["uncertainty"]=uncertainty(d["uncertainty"],q,unit,kind,a["conditions"])
    return {"state":"known","data":value},cond

def check_descriptor(d,scope,model,tables):
    k=d["descriptor"];spec=EXT["descriptors"][k];v=d["value"]
    if k in ("physical_interface","transport_protocol","application_protocol"):
        if model is None:require(d["interface_ref"] is None,"FAMILY_INTERFACE_NOT_LOCAL")
        else:require(d["interface_ref"] in tables["interfaces"],"INTERFACE_REF_REQUIRED")
    else:require(d["interface_ref"] is None,"UNEXPECTED_INTERFACE_REF")
    if k in ("finger_count","handedness"):
        require(scope["assembly_profile"] in ("gripper","robot_hand"),"GRASP_PROFILE_REQUIRED")
    if v["state"]!="known":return
    x=v["data"];kind=spec["kind"]
    if kind=="count":require(integer_domain(x),"COUNT_INTEGER_REQUIRED")
    elif kind=="enum":require(isinstance(x,str) and x in spec["values"],"DESCRIPTOR_ENUM")
    elif kind=="ip_code":require(isinstance(x,str) and re.fullmatch(r"IP[0-6X][0-9X]",x) is not None,"IP_CODE")
    elif kind=="text":require(isinstance(x,str) and bool(x.strip()),"DESCRIPTOR_TEXT")
    elif kind=="labels":require(isinstance(x,list) and all(isinstance(y,str) and y.strip() for y in x) and len(set(x))==len(x),"SIZE_LABELS")
    else:raise A.Invalid("UNKNOWN_DESCRIPTOR_KIND")

def inspect(raw,model_raw=None,source_bytes=None):
    bundle=A.parse(raw);A._shape(SCHEMA,bundle)
    require(bundle["definition_pins"]==definition_pins(),"EXTENSION_DEFINITION_PIN_MISMATCH")
    require(bundle["assertions"] or bundle["descriptors"],"EMPTY_BUNDLE")
    model,tables=model_scope(bundle,model_raw)
    scope=bundle["scope"];catalog=quantity_catalog()
    sources,reports=B.check_sources(bundle,{} if source_bytes is None else source_bytes)
    synthetic=bundle["data_class"]=="synthetic_fixture"
    ids=set();claims={};descriptors={};groups={}
    for a in bundle["assertions"]:
        ident=a["id"];require(ident not in ids,"DUPLICATE_RECORD_ID");ids.add(ident)
        check_evidence(a,sources,synthetic)
        value,conditions=check_assertion(a,scope,model,tables,catalog)
        claims[ident]={"original":a,"normalized_value":value,"normalized_conditions":conditions,
                       "non_known_conditions":sorted(k for k,v in conditions.items() if v["state"] not in ("known","varying"))}
        key=(a["quantity"],a["target"]["kind"],a["target"]["ref"],a["rating"])
        groups.setdefault(key,[]).append(ident)
    for d in bundle["descriptors"]:
        ident=d["id"];require(ident not in ids,"DUPLICATE_RECORD_ID");ids.add(ident)
        check_evidence(d,sources,synthetic);check_descriptor(d,scope,model,tables)
        descriptors[ident]=d
    disputes=[];seen=set()
    for d in bundle["disputes"]:
        refs=d["assertion_refs"]
        require(d["id"] not in seen and len(refs)==len(set(refs)) and all(r in claims for r in refs),"DISPUTE_REFS")
        seen.add(d["id"])
        require(any(set(refs)<=set(g) for g in groups.values())
                and all(claims[r]["normalized_value"]["state"]=="known" for r in refs),"DISPUTE_SUBJECT")
        disputes.append(dict(d,comparability_verified=False))
    return {"status":"CONDITIONAL_STRUCTURE_VALID_CANDIDATE","scope":scope,"definition_pins":bundle["definition_pins"],
            "bundle_digest":sha(raw),"bundle_digest_profile":PROFILE,"sources":reports,"assertions":claims,"descriptors":descriptors,
            "multiple_claim_groups":[{"assertion_refs":g,"comparability_verified":False} for g in groups.values() if len(g)>1],
            "disputes":disputes,"legacy_projection":"not_supported","admission_supported":False,
            "identity_verified":False,"evidence_verified":False,"rights_verified":False,"physical_applicability_verified":False,
            "publication_authorized":False,"physical_execution_authorized":False}
