"""Read-only crosswalk conformance against exact pinned owner sources. Public code only."""
from pathlib import Path
import collections, hashlib, json, os, subprocess, sys
ROOT=Path(__file__).resolve().parents[3]
M=json.loads((ROOT/"docs/reviews/act-02b3b4b/core-crosswalk.json").read_text())
OLD=ROOT/"contracts/actuator/v0.1.0"
def require(ok,reason):
    if not ok:raise ValueError(reason)
def blob(raw):return hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
def pinned(root,path,pin):
    p=root/path
    require(p.is_file() and not p.is_symlink() and p.resolve()==p,"source path: "+path)
    raw=p.read_bytes()
    require(blob(raw)==pin,"source blob mismatch: "+path)
    return raw
def checkout(root,commit):
    require(subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==commit,"checkout mismatch")
def leaves(obj,p=()):
    if isinstance(obj,dict):
        for k,v in obj.items():yield from leaves(v,p+(k,))
    elif isinstance(obj,list):
        for v in obj:yield from leaves(v,p+("*",))
    else:yield ".".join(p)
def resolve(node,parts):
    if not parts:return [node]
    k,*rest=parts
    if k=="*":
        children=node.values() if isinstance(node,dict) else node if isinstance(node,list) else ()
        return [v for x in children for v in resolve(x,rest)]
    if isinstance(node,dict) and k in node:return resolve(node[k],rest)
    return []
def main():
    core=Path(os.environ["ACT_CORE_CHECKOUT"]).resolve()
    checkout(core,M["core"]["commit"])
    sys.path.insert(0,str(core/"src"))
    from openrgd.core.utils import strip_jsonc
    docs={};canonical={}
    for path,pin in M["core"]["source_pins"].items():
        raw=pinned(core,path,pin)
        if path.startswith("spec/"):docs[path]=json.loads(strip_jsonc(raw.decode("utf8")))
        else:canonical[path]=json.loads(raw)
    # The 4 central artifacts were checked as semantically equal mirrors.
    for name in ("actuation_library","actuation_dynamics","actuation_topology","description"):
        require(docs["spec/01_foundation/"+name+".jsonc"]==canonical["standard/01_foundation/"+name+".json"],"central mirror drift")
    actual=set()
    for file,group in (("spec/01_foundation/actuation_library.jsonc","component_catalog_map"),("spec/01_foundation/actuation_dynamics.jsonc","actuator_model_dynamics_map")):
        for record in docs[file][group].values():
            actual.update((file,group,k) for k in leaves(record))
    rows=M["direct_fields"]
    declared={(x["file"],x["group"],x["field"]) for x in rows}
    require(len(rows)==len(declared)==M["direct_field_count"] and declared==actual,"exact primary field coverage")
    for path,key in ((OLD/"legacy-map.json","legacy_map_blob"),(OLD/"projection-policy.json","projection_policy_blob"),(OLD/"ontology.json","ontology_blob"),(ROOT/"contracts/actuator/v0.2.0/ontology-extension.json","extension_blob")):
        require(blob(path.read_bytes())==M["registry"][key],"registry definition changed")
    old=json.loads((OLD/"ontology.json").read_text())
    ext=json.loads((ROOT/"contracts/actuator/v0.2.0/ontology-extension.json").read_text())
    rules=json.loads((OLD/"projection-policy.json").read_text())["rules"]
    rule_rows=[r for r in rows if r["projection_rule"]]
    require({r["projection_rule"] for r in rule_rows}==set(rules) and len(rule_rows)==11,"projection coverage")
    for r in rows:
        require(resolve(docs[r["file"]],r["selector"].split("/")[1:]),"primary selector unresolved")
        if r["quantity"] is not None:require(r["quantity"] in old["quantities"],"quantity missing")
        if r["projection_rule"]:require(rules[r["projection_rule"]]["quantity"]==r["quantity"],"rule quantity drift")
        if r["status"].startswith("CORE_"):require(r["projection_rule"] is None and r["quantity"] is None,"local policy imported")
    require(dict(collections.Counter(r["status"] for r in rows))==M["direct_dispositions"],"counts")
    for r in M["adjacent_scope_links"]:
        require(resolve(docs[r["file"]],r["selector"].split("/")[1:]),"adjacent selector unresolved: "+r["selector"])
        require(r["registry_action"] in ("KEEP_LOCAL","REVIEW_NOMINAL_DESCRIPTOR"),"unexpected action")
    require(len({x["id"] for x in M["gaps"]})==12 and all(x["accepted"] is False for x in M["gaps"]),"gap authority")
    catalog=set(old["quantities"])|set(ext["added_quantities"])
    require(len(catalog)==59 and len(ext["profiles"])==21,"ontology baseline")
    inverse=M["registry_to_core"]
    require(len(inverse)==len({r["quantity"] for r in inverse})==59 and {r["quantity"] for r in inverse}==catalog,"inverse coverage")
    for r in inverse:
        q=r["quantity"]
        require(r["unit"]==(old["quantities"].get(q) or ext["added_quantities"][q])["unit"],"inverse unit")
        require(r["conditional_reader_profile_supported"]==(q in ext["profiles"]),"conditional reader distinction")
        require(set(r["legacy_preview_rules"])=={k for k,v in rules.items() if v["quantity"]==q},"inverse projector rules")
        require({(p["file"],p["field"]) for p in r["primary_example_paths"]}=={(p["file"],p["field"]) for p in rows if p["quantity"]==q},"inverse primary paths")
        require(r["automatic_import_authorized"] is False,"inverse authority")
        if q in ext["added_quantities"]:require(r["disposition"]=="V02_EXTENSION_EVIDENCE_ONLY","extension cannot project")
    require(dict(collections.Counter(r["disposition"] for r in inverse))==M["inverse_dispositions"],"inverse counts")
    require(M["binding_proposal"]["status"]=="OWNER_REVIEW_ONLY" and M["binding_proposal"]["not_a_schema"],"binding acceptance")
    legacy=json.loads((OLD/"legacy-map.json").read_text())
    for r in rows:
        prior=legacy["core"]["library"]["quantity_fields"].get(r["field"]) if r["group"]=="component_catalog_map" else legacy["core"]["dynamics"]["fields"].get(r["field"])
        if r["quantity"] is not None:require(prior is not None and prior["quantity"]==r["quantity"],"legacy quantity mapping drift")
    require(all(set(x["reuses"])<=catalog for x in M["gaps"]),"unresolved quantity")
    require(not M["publication_authorized"] and not M["physical_execution_authorized"],"authority")
    # CAL and EVOL owner references are exact but not accepted authority.
    cal=Path(os.environ["ACT_CAL_CHECKOUT"]).resolve();cal_c=Path(os.environ["ACT_CAL_CANDIDATE"]).resolve()
    evol=Path(os.environ["ACT_EVOL_CHECKOUT"]).resolve()
    own=M["owners"];r=own["cal_register"];checkout(cal,r["commit"])
    entries=json.loads(pinned(cal,r["path"],r["blob"]))["entries"]
    require(len(entries)==r["rows"]==125,"CAL register row drift")
    r=own["cal_metrology_candidate"];checkout(cal_c,r["commit"]);pinned(cal_c,r["path"],r["blob"])
    r=own["evol_candidate"];checkout(evol,r["commit"])
    for f in r["documents"]:pinned(evol,f["path"],f["blob"])
    print("ACT_CROSSWALK_PASS",len(rows),"primary patterns",len(M["adjacent_scope_links"]),"adjacent selectors",len(M["gaps"]),"candidate gap groups",len(inverse),"inverse quantity mappings",len(entries),"CAL rows")
if __name__=="__main__":main()
