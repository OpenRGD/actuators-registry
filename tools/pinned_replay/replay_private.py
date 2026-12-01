#!/usr/bin/env python3
"""Offline private dataset replay. Never fetch sources, publish or connect to a DB."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = "fefb64f6b99cdff602b796b174a56426116bf6e9"
LOCK = json.loads((HERE / "upstream-lock.json").read_bytes())
FLAGS = ("identity_verified","evidence_verified","rights_verified","publication_authorized","physical_execution_authorized")
PRIVATE_FLAGS = FLAGS + ("admission_authorized",)
NAMES = ("model.v0.1.json","model-pin.json","assertions.v0.1.json","assertions.v0.2.json","review.private.json")

def check(ok, reason):
    if not ok: raise ValueError(reason)

def sha(raw): return "sha256:"+hashlib.sha256(raw).hexdigest()

def blob(raw): return hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()

def git(path,*args):
    return subprocess.check_output(["git","-C",str(path),*args],text=True).strip()

def verify_checkout(checkout):
    check(LOCK["commit"]==BASE and git(checkout,"rev-parse","HEAD")==BASE,"COMMIT_MISMATCH")
    check(git(checkout,"rev-parse","HEAD^{tree}")==LOCK["tree"],"TREE_MISMATCH")
    check(not git(checkout,"status","--porcelain","--untracked-files=all"),"CHECKOUT_NOT_CLEAN")
    for path,pin in LOCK["required_git_blobs"].items():
        f=checkout/path
        check(f.is_file() and not f.is_symlink() and f.resolve()==f,"UNSAFE_UPSTREAM_PATH")
        check(git(checkout,"rev-parse","HEAD:"+path)==pin and blob(f.read_bytes())==pin,"UPSTREAM_BLOB_MISMATCH: "+path)
    return len(LOCK["required_git_blobs"])

def zip_records(path):
    # Read in memory, never extract or run code embedded in the private ZIP.
    check(path.stat().st_size <= 16*1024*1024,"ZIP_SIZE")
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        check(1<=len(infos)<=128 and sum(i.file_size for i in infos)<=16*1024*1024,"ZIP_BUDGET")
        files={}
        for i in infos:
            p=PurePosixPath(i.filename)
            check(not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename
                  and not stat.S_ISLNK(i.external_attr>>16),"UNSAFE_ZIP_PATH")
            if i.is_dir(): continue
            check(i.filename not in files and i.file_size<=1024*1024,"ZIP_MEMBER")
            files[i.filename]=z.read(i)
        candidates=[k for k in files if PurePosixPath(k).name=="manifest.private.json"]
        check(len(candidates)==1,"MANIFEST_UNIQUE")
        prefix=candidates[0][:-len("manifest.private.json")]
        check(all(k.startswith(prefix) for k in files),"ZIP_ROOT")
        return {k[len(prefix):]:v for k,v in files.items()}

def replay(records, checkout):
    count=verify_checkout(checkout)
    version=importlib.metadata.version("jsonschema")
    check(version==LOCK["required_jsonschema"],"JSONSCHEMA_VERSION_MISMATCH")
    old=checkout/"contracts/actuator/v0.1.0"
    new=checkout/"contracts/actuator/v0.2.0"
    sys.path[:0]=[str(new),str(old)]
    import validate as A
    import assertions as B
    import conditional_assertions as C
    for mod,expected in ((A,old/"validate.py"),(B,old/"assertions.py"),(C,new/"conditional_assertions.py")):
        check(Path(mod.__file__).resolve()==expected,"IMPORT_ORIGIN")
    m=A.parse(records["manifest.private.json"])
    check(m["base_repository"]==LOCK["repository"] and m["base_commit"]==BASE,"MANIFEST_BASE")
    check(all(m.get(f) is False for f in PRIVATE_FLAGS),"MANIFEST_AUTHORITY")
    check(B.definition_pins()==m["definition_pins_v01"] and C.definition_pins()==m["definition_pins_v02"],"DEFINITION_PINS")
    for name,p in (("model.schema.json",old/"schemas/model.schema.json"),
                   ("model-pin.schema.json",old/"schemas/model-pin.schema.json"),
                   ("assertion-bundle.schema.json",old/"schemas/assertion-bundle.schema.json"),
                   ("conditional-assertion-bundle.schema.json",new/"conditional-assertion-bundle.schema.json")):
        check(records["schemas/"+name]==p.read_bytes(),"LAB_SCHEMA_MISMATCH")
    rows=m["products"]
    check(isinstance(rows,list) and len(rows)==6 and len({r["slug"] for r in rows})==6,"SIX_DISTINCT_DRAFTS")
    results=[]; seen_ids=set()
    expected_drafts=set()
    for r in rows:
        slug=r["slug"]
        check(isinstance(slug,str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,80}",slug),"DRAFT_SLUG")
        expected_drafts.update("drafts/"+slug+"/"+n for n in NAMES)
        raw={n:records["drafts/"+slug+"/"+n] for n in NAMES}
        check(set(r["file_digests"])==set(NAMES) and all(sha(raw[n])==r["file_digests"][n] for n in NAMES),"DRAFT_DIGEST_MISMATCH")
        model=A.parse(raw["model.v0.1.json"])
        mid=model["model_id"]
        check(mid.startswith("urn:openrgd:actuator:model:00000000-0000-4000-8000-") and mid not in seen_ids,"LAB_ID_BOUNDARY")
        seen_ids.add(mid)
        check(model["data_class"]=="unreviewed_candidate" and model["identity"]["manufacturer_id"] is None
              and model["identity"]["manufacturer_revision"] is None,"UNALLOCATED_IDENTITY")
        check(model["identity"]["manufacturer_part_number"]==r["commercial_code"],"COMMERCIAL_CODE_MISMATCH")
        stages={}
        def run(name,fn,expected):
            try:
                result=fn()
                check(result["status"]==expected,"VALIDATOR_STATUS")
                flags = ("identity_verified","evidence_verified","alias_binding_verified","publication_authorized","physical_execution_authorized") if name=="model" else FLAGS
                check(all(result.get(f) is False for f in flags),"VALIDATOR_AUTHORITY")
                if name=="v02":check(result.get("admission_supported") is False,"V02_ADMISSION")
                stages[name]={"status":"PASS","report":result}
            except Exception as e:
                stages[name]={"status":"FAIL","error_type":type(e).__name__,"reason":str(e)}
        def a():
            report=A.inspect_model(raw["model.v0.1.json"])
            check(A.verify_pin(raw["model.v0.1.json"],raw["model-pin.json"])==r["model_pin"],"MODEL_PIN")
            return report
        run("model",a,"STRUCTURE_VALID_CANDIDATE")
        run("v01",lambda:B.inspect_bundle(raw["model.v0.1.json"],raw["assertions.v0.1.json"]),"STRUCTURE_VALID_CANDIDATE")
        run("v02",lambda:C.inspect(raw["assertions.v0.2.json"],raw["model.v0.1.json"]),"CONDITIONAL_STRUCTURE_VALID_CANDIDATE")
        results.append({"slug":slug,"stages":stages})
    check({n for n in records if n.startswith("drafts/")}==expected_drafts,"UNEXPECTED_DRAFT_MEMBER")
    total=sum(x["status"]=="PASS" for row in results for x in row["stages"].values())
    return {"milestone":"ACT-02B.3B.4A","profile":LOCK["profile"],"commit":BASE,
            "upstream_blobs_verified":count,"jsonschema_version":version,"python":sys.version,
            "manifest_sha256":sha(records["manifest.private.json"]),
            "stages_passed":total,"stages_total":18,
            "result":"PASS_UPSTREAM_CANDIDATE_SEMANTICS" if total==18 else "FAIL_UPSTREAM_CANDIDATE_SEMANTICS",
            "results":results,**{f:False for f in PRIVATE_FLAGS},
            "source_bytes_verified":False,"physical_applicability_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path,required=True)
    p.add_argument("--lab-zip",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True,help="New private report, never a public CI artifact")
    args=p.parse_args()
    # Avoid silent replacement of existing evidence.
    check(not args.out.exists(),"REPORT_ALREADY_EXISTS")
    report=replay(zip_records(args.lab_zip),args.checkout.resolve())
    with args.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2);f.write("\n")
    print(json.dumps({k:report[k] for k in ("commit","upstream_blobs_verified","jsonschema_version","stages_passed","stages_total","result")}))
    return 0 if report["stages_passed"]==18 else 1

if __name__=="__main__":sys.exit(main())
