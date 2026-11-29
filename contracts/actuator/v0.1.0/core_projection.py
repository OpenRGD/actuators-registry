"""ACT-01C explicit detached Foundation preview. No adoption or physical authority."""
from __future__ import annotations
import argparse
from decimal import Decimal
import hashlib
import importlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

from validate import ROOT, Invalid, parse, _schema, _shape, _revision, read_model
from assertions import inspect_bundle, sha, require

CORE_COMMIT = "06fd57f37b7dd810734873608e694e105258e0e0"
CORE_PINS = {
    "contracts/foundation-consistency/v0.1.0/consistency.py": "a85d2d104d8d9dbccb4d498ad828c524ee4d76ea",
    "contracts/foundation-consistency/v0.1.0/schemas/foundation-consistency.schema.json": "f7069d58b36e045e5073b09ebcdc1c0f8df95810",
    "contracts/source-assessment/v0.1.0/assessment.py": "5643a773b350b8c7c7bc27ee3208ae370032e163",
    "contracts/source-assessment/v0.1.0/schemas/source-assessment.schema.json": "42d90398ef59fa3daa2b41a2f3d19aefef2339d5",
    "contracts/source-conformance/v0.1.0/schemas/component-fragments.schema.json": "6114377aaacb0164e0cc58c0ea5369d9274bdda3",
    "contracts/source-conformance/v0.1.0/schemas/source-conformance.schema.json": "a7cd16c5cb0c720d5fa7e74817be4b49873b2006",
    "contracts/source-conformance/v0.1.0/source_conformance.py": "fa42034ae4259e9146755df04ef9d06194c9e247",
    "src/openrgd/core/canonical.py": "543f4da4754aa74a952aadd0c3a04724d77d0eab",
    "src/openrgd/core/config.py": "9896ebe283844e4390fb163be52f63e0ae3dc11a",
    "src/openrgd/core/utils.py": "ed9ed2279b8a75362096a311e608b7e07bdef73d",
    "src/openrgd/core/visuals.py": "453098cb538bf6c2b19d7fde92cb2b16ee9ea6e0"
}
POLICY_RAW = (ROOT / "projection-policy.json").read_bytes()
POLICY = parse(POLICY_RAW)
PLAN = _schema("core-projection-plan.schema.json")
DEST = POLICY["destination"]

def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False, indent=2)+"\n").encode()

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def core_checkout(path):
    """Explicit trusted checkout, exact commit and tracked bytes. Not a sandbox."""
    checkout = Path(path).resolve()
    try:
        revision = subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],text=True,stderr=subprocess.DEVNULL).strip()
        require(revision==CORE_COMMIT,"CORE_CHECKOUT_PIN_MISMATCH")
        subprocess.run(["git","-C",str(checkout),"diff","--quiet","HEAD","--"],check=True,timeout=15)
        for name,digest in CORE_PINS.items():
            require(blob((checkout/name).read_bytes())==digest,"CORE_FILE_PIN_MISMATCH: "+name)
    except (OSError,subprocess.SubprocessError) as exc:
        raise Invalid("CORE_CHECKOUT_UNAVAILABLE_OR_DIRTY") from exc
    expected = {"consistency":"contracts/foundation-consistency/v0.1.0/consistency.py",
                "source_conformance":"contracts/source-conformance/v0.1.0/source_conformance.py",
                "assessment":"contracts/source-assessment/v0.1.0/assessment.py",
                "openrgd.core.canonical":"src/openrgd/core/canonical.py",
                "openrgd.core.utils":"src/openrgd/core/utils.py"}
    for name,relative in expected.items():
        if name in sys.modules:
            require(Path(sys.modules[name].__file__).resolve()==(checkout/relative).resolve(),"CORE_MODULE_COLLISION")
    for name,relative in (("openrgd","src/openrgd"),("openrgd.core","src/openrgd/core")):
        if name in sys.modules:
            require({Path(x).resolve() for x in sys.modules[name].__path__}=={(checkout/relative).resolve()},"CORE_NAMESPACE_COLLISION")
    sys.path.insert(0,str(checkout/"src"))
    sys.path.insert(0,str(checkout/"contracts/foundation-consistency/v0.1.0"))
    fc=importlib.import_module("consistency")
    for name,relative in expected.items():
        require(Path(sys.modules[name].__file__).resolve()==(checkout/relative).resolve(),"CORE_MODULE_COLLISION")
    fc.source.check_core_pin()
    return fc

def read_plan(raw):
    plan=parse(raw)
    _shape(PLAN,plan)
    _revision(plan["model_pin"]["revision"])
    ids=[x["assertion_ref"] for x in plan["selections"]]
    fields=[x["field"] for x in plan["selections"]]
    require(len(ids)==len(set(ids)) and len(fields)==len(set(fields)),"DUPLICATE_SELECTION")
    return plan

def check_source(fc, spec, profile_raw, expected_root):
    review=fc.review_consistency(spec,profile_raw)
    report=review["source_conformance"]
    src=report["source_assessment"]
    require(review["snapshot_binding_verified"] and report["evaluation_status"]=="ASSESSED"
            and src["integrity_status"]=="MATCH" and src["computed_source_tree_sha256"]==expected_root
            and src["indexed_jsonc_syntax_status"]=="PASS" and src["required_paths_status"]=="REQUIRED_PATHS_PRESENT"
            and report["inventory_status"]==report["fragment_schema_status"]=="PASS",
            "CORE_SOURCE_ADMISSION_FAILED")
    lib=fc.document(report,spec,DEST)
    require(lib is not None,"CORE_LIBRARY_UNAVAILABLE_OR_EXCLUDED")
    return review,lib

def exact_number(value):
    dec=Decimal(value)
    require(abs(dec)<=Decimal("1000000000000000"),"LEGACY_NUMBER_RANGE")
    if dec==dec.to_integral_value():
        return int(dec)
    out=float(dec)
    require(math.isfinite(out) and Decimal(str(out))==dec,"LEGACY_NUMBER_PRECISION_LOSS")
    return out

def select_value(rule, a, inspected, model):
    require(a["quantity"]==rule["quantity"] and a["rating"]==rule["rating"] and a["target"]["kind"]==rule["target"],"FIELD_SEMANTICS_MISMATCH")
    v=inspected["normalized_value"]
    require(v["state"]=="known" and v["data"]["kind"]=="scalar","SCALAR_KNOWN_REQUIRED")
    require(not inspected["non_known_conditions"],"INCOMPLETE_CONDITIONS")
    n=v["data"]["measurement"]
    require(n["unit"]==rule["unit"],"CANONICAL_UNIT_MISMATCH")
    if "plane" in rule:
        axis=next(row for row in model["outputs"] if row["id"]==a["target"]["ref"])
        require(axis["reference_plane"]==rule["plane"],"REFERENCE_PLANE_MISMATCH")
    c=a["conditions"]
    extra=rule.get("extra")
    def condition(key):
        return c[key]["value"]
    if extra in ("dc_supply","dc_current","phase_winding"):
        port=next(row for row in model["energy_ports"] if row["id"]==a["target"]["ref"])
        require(port["direction"] in ("input","bidirectional"),"PORT_DIRECTION_MISMATCH")
    if extra=="dc_supply":
        require(condition("supply_or_winding")["value"]=="supply" and condition("ac_dc_convention")["value"]=="dc","DC_SUPPLY_REQUIRED")
    elif extra=="dc_current":
        require(condition("peak_rms_dc")["value"]=="dc","DC_CURRENT_REQUIRED")
    elif extra=="phase_winding":
        require(condition("phase_line_convention")["value"]=="phase_winding","WINDING_CONVENTION_REQUIRED")
    elif extra=="positive_rating":
        require(Decimal(n["value"])>=0,"NEGATIVE_LEGACY_RATING")
    elif extra=="ratio":
        transmission=next(row for row in model["transmissions"] if row["id"]==a["target"]["ref"])
        axes={row["id"]:row for row in model["outputs"]}
        require(all(axes[transmission[k]]["kind"]=="rgd:rotary" for k in ("input_ref","output_ref")),
                "LEGACY_ROTARY_GEAR_RATIO_REQUIRED")
        require(condition("sign_convention")["value"]=="unsigned_magnitude" and
                condition("input_output_definition")["text"]=="input_speed_over_output_speed" and
                Decimal(n["value"])>0,"LEGACY_RATIO_CONVENTION_REQUIRED")
    return exact_number(n["value"])

def project(core_path,bundle_path,profile_raw,model_raw,assertion_raw,plan_raw,source_bytes=None):
    plan=read_plan(plan_raw)
    result=inspect_bundle(model_raw,assertion_raw,source_bytes)
    require(plan["model_pin"]==result["model_pin"] and plan["assertion_bundle_digest"]==result["bundle_digest"],"REGISTRY_INPUT_PIN_MISMATCH")
    require(plan["projection_policy_digest"]==sha(POLICY_RAW) and plan["core_profile_digest"]==sha(profile_raw),"PROJECTION_OR_CORE_PROFILE_PIN_MISMATCH")
    model,_=read_model(model_raw)
    record=parse(assertion_raw)
    original={a["id"]:a for a in record["assertions"]}
    selected={s["assertion_ref"]:s for s in plan["selections"]}
    require(set(selected)<=set(original),"UNKNOWN_SELECTION")
    conflicts={ref for g in result["multiple_claim_groups"]+result["disputes"] for ref in g["assertion_refs"]}
    rows=[]; entry={}; rejected=False
    for ident,a in original.items():
        s=selected.get(ident)
        inspected=result["assertions"][ident]
        row={"assertion_ref":ident,"original_assertion":a,"normalized_assertion":inspected,
             "destination_field":None,"selection_reason":None,"disposition":"NOT_SELECTED","reason":"explicit selection required"}
        if s is None:
            if a["value"]["state"]!="known":row.update(disposition="NON_VALUE",reason="no numerical value")
            elif a["quantity"] not in {r["quantity"] for r in POLICY["rules"].values()}:row.update(disposition="SIDECAR_ONLY",reason="no legacy scalar rule")
            elif a["value"]["data"]["kind"]!="scalar":row.update(disposition="SIDECAR_ONLY",reason="range/curve not projected")
            elif ident in conflicts:row.update(disposition="REVIEW_REQUIRED",reason="multiple/disputed subject claims")
        else:
            field=s["field"];row.update(destination_field=field,selection_reason=s["reason"])
            try:
                require(ident not in conflicts,"COMPETING_CLAIMS_REQUIRE_SEPARATE_REVIEW")
                value=select_value(POLICY["rules"][field],a,inspected,model)
            except Invalid as exc:
                rejected=True;row.update(disposition="REJECTED",reason=str(exc))
            else:
                group,key=field.split(".")
                entry.setdefault(group,{})[key]=value
                row.update(disposition="PROJECTED_PREVIEW",reason="legacy scalar preview; context/evidence retained outside scalar")
        rows.append(row)
    fc=core_checkout(core_path)
    with tempfile.TemporaryDirectory(prefix="act-core-projection-") as tmp:
        spec=fc.source.snapshot_spec(bundle_path,tmp)
        before,(library,raw_library)=check_source(fc,spec,profile_raw,plan["core_source_root"])
        local=plan["local_catalog_key"]
        catalog=library["component_catalog_map"]
        require(local not in catalog,"LOCAL_KEY_ALREADY_EXISTS")
        refs=before["source_conformance"]["references"]
        require(not any(x["target_path"]==DEST and x["target_symbol"]==local for x in refs),"LOCAL_KEY_ALREADY_REFERENCED")
        patch=None;after=None;new_root=None
        if not rejected:
            # Only disposable snapshot is serialized. No change to caller files.
            original_files={f.relative_to(spec).as_posix():f.read_bytes() for f in spec.rglob("*") if f.is_file()}
            catalog[local]=entry
            (spec/DEST).write_bytes(encoded(library))
            reseal=fc.source.canonical.update_manifest_integrity(spec)
            require(reseal.matches and reseal.computed!=plan["core_source_root"],"PREVIEW_RESEAL_FAILED")
            new_root=reseal.computed
            after,(after_lib,_)=check_source(fc,spec,profile_raw,new_root)
            require(after_lib==library,"PREVIEW_LIBRARY_MISMATCH")
            after_sc=after["source_conformance"];before_sc=before["source_conformance"]
            require(after_sc["references"]==before_sc["references"] and after_sc["findings"]==before_sc["findings"]
                    and after["reference_groups"]==before["reference_groups"] and after["review_status"]==before["review_status"],
                    "PREVIEW_CHANGED_EXISTING_REVIEW")
            now={f.relative_to(spec).as_posix():f.read_bytes() for f in spec.rglob("*") if f.is_file()}
            require(set(now)==set(original_files) and {k for k in now if now[k]!=original_files[k]}=={DEST,"manifest.jsonc"},"PREVIEW_CHANGED_UNEXPECTED_FILES")
            patch={"path":DEST,"catalog_key":local,"entry":entry,"expected_library_sha256":sha(raw_library)}
        else:
            for row in rows:
                if row["disposition"]=="PROJECTED_PREVIEW":
                    row.update(disposition="WITHHELD_ATOMIC",reason="another requested selection failed")
        return {"status":"SELECTION_REJECTED" if rejected else "DETACHED_PREVIEW_REVIEW_REQUIRED",
                "plan_sha256":sha(plan_raw),"projection_policy_sha256":sha(POLICY_RAW),"core_commit":CORE_COMMIT,
                "core_profile_sha256":sha(profile_raw),"source_root":plan["core_source_root"],
                "preview_source_root":new_root,"model_pin":result["model_pin"],"bundle_digest":result["bundle_digest"],
                "definition_pins":result["definition_pins"],"source_records":record["sources"],"source_reports":result["sources"],
                "disputes":result["disputes"],"multiple_claim_groups":result["multiple_claim_groups"],
                "assertion_dispositions":rows,"original_model":model,"patch":patch,
                "core_before":before,"core_preview":after,
                "source_mutated":False,"binding_verified":False,"owner_accepted":False,
                "publication_authorized":False,"physical_execution_authorized":False,"grants_authority":False}

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ("core-checkout","bundle","profile","model","assertions","plan"):
        ap.add_argument("--"+arg,required=True,type=Path)
    args=ap.parse_args(argv)
    try:
        def read(path,limit=262144):
            with path.open("rb") as f:
                b=f.read(limit+1)
            require(len(b)<=limit,"INPUT_TOO_LARGE")
            return b
        report=project(args.core_checkout,args.bundle,read(args.profile,65536),
                       read(args.model),read(args.assertions),read(args.plan))
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print("PROJECTION_REJECTED: "+str(exc),file=sys.stderr);return 2
    print(encoded(report).decode(),end="")
    return 0 if report["patch"] is not None else 2

if __name__=="__main__":
    raise SystemExit(main())
