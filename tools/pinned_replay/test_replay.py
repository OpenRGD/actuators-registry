"""Only synthetic local test data. No commercial values or private input."""
import copy
import json
from pathlib import Path
import tempfile
import sys
import zipfile
from replay_private import BASE, LOCK, sha, verify_checkout, zip_records, replay, PRIVATE_FLAGS, check

def main(checkout):
    verify_checkout(checkout)
    old=checkout/"contracts/actuator/v0.1.0";new=checkout/"contracts/actuator/v0.2.0"
    sys.path[:0]=[str(new),str(old)]
    import validate as A
    import assertions as B
    import conditional_assertions as C
    def raw(x):return (json.dumps(x,sort_keys=True)+"\n").encode()
    records={}
    manifest={"base_repository":LOCK["repository"],"base_commit":BASE,
              "definition_pins_v01":B.definition_pins(),"definition_pins_v02":C.definition_pins(),
              "products":[],**{k:False for k in PRIVATE_FLAGS}}
    for name,p in (("model.schema.json",old/"schemas/model.schema.json"),
                   ("model-pin.schema.json",old/"schemas/model-pin.schema.json"),
                   ("assertion-bundle.schema.json",old/"schemas/assertion-bundle.schema.json"),
                   ("conditional-assertion-bundle.schema.json",new/"conditional-assertion-bundle.schema.json")):
        records["schemas/"+name]=p.read_bytes()
    source={"id":"example","kind":"other","uri":"https://example.invalid/synthetic",
            "revision_label":None,"content_sha256":None,"rights":{"status":"unknown","basis":"test only"},
            "review_state":"pending_review"}
    for i in range(6):
        model=A.parse((old/"fixtures/rotary.json").read_bytes())
        model["model_id"]="urn:openrgd:actuator:model:00000000-0000-4000-8000-"+f"{i+1:012x}"
        model["data_class"]="unreviewed_candidate"
        model["identity"]["model_name"]="TEST ONLY"
        code=f"TEST-{i}"
        model["identity"]["manufacturer_part_number"]=code
        modelraw=raw(model); pin=A.model_pin(modelraw)
        assertion={"id":"mass","quantity":"rgd:mass","target":{"kind":"model","ref":None},
                   "rating":"parameter","origin":"unspecified","method":None,"review_state":"pending_review",
                   "conditions":{},"value":{"state":"unknown","reason":"synthetic test"},
                   "evidence":[{"source_ref":"example","locator":"test only"}]}
        v1={"schema_version":"0.1.0-candidate","record_kind":"actuator_assertion_bundle",
            "maturity":"candidate","data_class":"unreviewed_candidate","model_pin":pin,
            "definition_pins":B.definition_pins(),"sources":[source],"assertions":[assertion],
            "disputes":[],"publication_authorized":False,"physical_execution_authorized":False}
        v2=copy.deepcopy(v1)
        v2.update(schema_version="0.2.0-candidate",record_kind="actuator_conditional_assertion_bundle",
                  scope={"kind":"model_revision","model_pin":pin,"configuration":{"state":"unknown","reason":"test only"},
                         "assembly_profile":"actuator"},definition_pins=C.definition_pins(),descriptors=[])
        del v2["model_pin"]
        files={"model.v0.1.json":modelraw,"model-pin.json":raw(pin),"assertions.v0.1.json":raw(v1),
               "assertions.v0.2.json":raw(v2),"review.private.json":b"{}"}
        slug=f"test-{i}"
        records.update({"drafts/"+slug+"/"+n:b for n,b in files.items()})
        manifest["products"].append({"slug":slug,"commercial_code":code,"model_pin":pin,"file_digests":{n:sha(b) for n,b in files.items()}})
    records["manifest.private.json"]=raw(manifest)
    with tempfile.TemporaryDirectory() as td:
        zpath=Path(td)/"test.zip"
        with zipfile.ZipFile(zpath,"w") as z:
            for n,b in records.items():z.writestr(n,b)
        check(zip_records(zpath)==records,"ZIP_ROUNDTRIP")
        result=replay(zip_records(zpath),checkout)
        check(result["stages_passed"]==18,"POSITIVE_REPLAY: "+str([(x["slug"],{k:v.get("reason") for k,v in x["stages"].items() if v["status"]!="PASS"}) for x in result["results"]]))
    broken=copy.deepcopy(records)
    f="drafts/test-0/assertions.v0.2.json"
    changed=json.loads(broken[f]);changed["assertions"][0]["rating"]="invalid"
    broken[f]=raw(changed)
    manifest["products"][0]["file_digests"]["assertions.v0.2.json"]=sha(broken[f])
    broken["manifest.private.json"]=raw(manifest)
    result=replay(broken,checkout)
    check(result["stages_passed"]==17 and result["results"][0]["stages"]["v02"]["status"]=="FAIL","NEGATIVE_REPLAY")
    print("ACT_PINNED_REPLAY_SYNTHETIC",18,"PASS; semantic negative",17,"PASS + 1 expected FAIL")

if __name__=="__main__":main(Path(sys.argv[1]).resolve())
