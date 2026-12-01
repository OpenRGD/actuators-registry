"""ACT-RS-001 diagnostic reproduction: no network or physical execution."""
import copy
from decimal import Decimal
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def num(x):
    require(isinstance(x,str) and re.fullmatch(r"-?(?:0|[1-9]\d*)(?:\.\d+)?",x) is not None, "DECIMAL")
    return Decimal(x)

def load(name):
    return json.loads((ROOT/name).read_bytes())

def index(rows):
    by_id={r["id"]:r for r in rows}
    require(len(by_id)==len(rows),"DUPLICATE_ID")
    return by_id

def field_loss(original, transformed, key):
    return key in original and (key not in transformed or original[key]!=transformed[key])

def analyze(d):
    require(d["profile"]=="ACT-RESEARCH-PUBLIC-PILOT-V1" and d["study_id"]=="ACT-RS-001","PROFILE")
    require(set(d["authority"])=={"scientific_validation","source_bytes_verified","physical_measurement","registry_admission","physical_execution"} and all(v is False for v in d["authority"].values()),"AUTHORITY")
    subjects=index(d["subjects"]);sources=index(d["sources"]);a=index(d["observations"])
    require(len(subjects)==6 and len(sources)==7 and len(a)==22,"INVENTORY")
    for s in sources.values():
        u=urlsplit(s["url"])
        require(u.scheme=="https" and u.hostname and not u.username and not u.password,"SOURCE_URI")
        require(s["source_byte_digest"] is None and s["redistribution_of_source_document_authorized"] is False,"SOURCE_PROOF")
    expected_source={"m18":{"maxon18"},"m36":{"maxon36"},"c80":{"ak80"},"c60":{"ak60"},"xm":{"xm_manual","xm_shop"},"qb":{"qb"}}
    for r in a.values():
        require(r["subject"] in subjects and r["source"] in sources and r["source"] in expected_source[r["subject"]],"SUBJECT_SOURCE")
        require(r["physical_authority"] is False and r["rating"] and r["target"] and r["origin"],"CLAIM_BOUNDARY")
        v=r["value"];k=v["kind"]
        if k=="scalar":num(v["value"])
        elif k=="interval":require(num(v["lower"])<=num(v["upper"]),"INTERVAL")
        elif k=="labeled_points":
            labels=[num(p["voltage_V"]) for p in v["points"]]
            require(len(labels)==len(set(labels)) and all(x>0 for x in labels),"VOLTAGE_LABELS")
            require(v["axis"]=="supply_voltage_V" and v["interpolation_allowed"] is False and v["extrapolation_allowed"] is False,"PAIR_AUTHORITY")
            for p in v["points"]:num(p["value"])
        elif k=="options":require(len(v["values"])==len(set(v["values"])),"OPTIONS")
        elif k!="documentary":raise ValueError("VALUE_KIND")
    for m in ("m18","m36"):
        require(a[m+"-torque"]["rating"]=="max_continuous_explicit","MAXON_EXPLICIT_RATING")
        require(a[m+"-resistance"]["target"]=="terminal_pair","TERMINAL_SCOPE")
    for m in ("c80","c60"):
        require(a[m+"-peak"]["rating"]=="peak" and a[m+"-peak"]["conditions"]["duration"]=="unknown","PEAK_RATING")
        require(a[m+"-driver"]["value"]["values"]==["without_board","with_board"],"DRIVER_CONFIGURATION")
    stall=a["xm-stall"];speed=a["xm-no-load"];est=a["xm-estimate"]
    require(stall["rating"]=="stall" and speed["rating"]=="no_load","DISTINCT_STATES")
    require(est["rating"]=="estimated_continuous" and est["origin"]=="vendor_estimated" and est["conditions"]["independent_continuous_test"]=="not_established","ESTIMATE_NOT_MEASUREMENT")
    vp=[p["voltage_V"] for p in stall["value"]["points"]]
    require(vp==[p["voltage_V"] for p in speed["value"]["points"]]==["11.1","12.0","14.8"],"PAIR_LABELS")
    t12=next(p["value"] for p in stall["value"]["points"] if p["voltage_V"]=="12.0")
    e=est["value"]["value"];ratio=num(e)/num(t12)
    require(ratio==Decimal("0.2"),"DECLARED_ESTIMATE_RATIO")
    stiff=a["qb-stiffness"]["value"]
    require(a["qb-stiffness"]["conditions"]=={"load":"unknown","preload":"unknown","speed":"unknown"},"STIFFNESS_CONTEXT")
    require(a["qb-angle"]["rating"]=="signed_active_rotation" and a["qb-angle"]["conditions"]["reference_origin"]=="unknown","SIGNED_COORDINATE")
    # Each transformation is deliberate; do not interpret this as a measured error rate.
    examples={}
    for name,row,key in [
        ("rating_dropped",stall,"rating"),
        ("reference_plane_dropped",a["m18-resistance"],"target"),
        ("voltage_pairing_dropped",stall["value"],"axis"),
        ("configuration_dropped",a["c80-driver"]["value"],"values"),
        ("origin_dropped",est,"origin"),
        ("signed_origin_dropped",a["qb-angle"]["conditions"],"reference_origin"),
    ]:
        lossy=copy.deepcopy(row);del lossy[key]
        examples[name]=field_loss(row,lossy,key)
    return {"study_id":"ACT-RS-001","subjects":len(subjects),"source_references":len(sources),"observation_records":len(a),"voltage_labels":vp,"xm_stall_at_12_V_Nm":t12,"xm_estimated_continuous_Nm":e,"estimate_fraction_of_stall":str(ratio),"stall_to_estimate_ratio":str(num(t12)/num(e)),"qb_stiffness_endpoint_ratio":str(num(stiff["upper"])/num(stiff["lower"])),"loss_demonstrations":examples,"physical_validation":False}

def main():
    report=analyze(load("observations.json"))
    require(report==load("expected-results.json"),"EXPECTED_RESULTS")
    print(json.dumps(report,indent=2,sort_keys=True))
    print("ACT_RS_001_DOCUMENTARY_REPRODUCTION_PASS")

if __name__=="__main__":
    main()
