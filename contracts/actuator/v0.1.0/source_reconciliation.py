"""Attach a public-source review plan to an explicitly pinned private preview.
No network, source verification, registry ID allocation, admission or publication.
"""
from __future__ import annotations
from pathlib import Path
from urllib.parse import urlsplit
import re
from validate import parse
from assertions import sha, require

ROOT=Path(__file__).resolve().parent
PLAN_PATH=ROOT/"catalog-source-reconciliation.json"
DIGEST=re.compile(r"sha256:[0-9a-f]{64}")
STATES={"corroborated","scope_refinement","discrepancy_review","not_located"}
ACCESS={"indexed_text","html_text","pdf_text_and_selected_visual","pdf_text_visual_unavailable","unavailable"}
DOMAINS={"AutomationWare":{"automationware.it","download.automationware.it"},
         "Camozzi Automation":{"media.camozzi.com","shop.camozzi.com"},
         "Gimatic":{"www.gimatic.com"},"OnRobot":{"b2b.onrobot.com","onrobot.com"},
         "qbrobotics":{"qbrobotics.com"},"SCHUNK":{"schunk.com"},
         "Zimmer Group":{"www.zimmer-group.com"}}

def check_plan(raw):
    plan=parse(raw)
    require(plan["schema_version"]=="0.1.0-candidate" and plan["milestone"]=="ACT-02B.3B.1"
            and plan["maturity"]=="candidate","PLAN_PROFILE")
    for flag in ("source_bytes_persisted","publication_authorized","physical_execution_authorized"):
        require(plan[flag] is False,"PLAN_AUTHORITY")
    sources={}
    for s in plan["sources"]:
        require(s["id"] not in sources,"DUPLICATE_SOURCE")
        u=urlsplit(s["url"])
        require(u.scheme=="https" and u.hostname in DOMAINS[s["manufacturer"]] and
                u.username is None and u.password is None and u.port is None and not u.fragment,"SOURCE_DOMAIN")
        require(s["access"] in ACCESS and s["rights_state"]=="unknown" and s["content_digest"] is None
                and s["source_authenticity_verified"] is False and s["redistribution_authorized"] is False,"SOURCE_AUTHORITY")
        sources[s["id"]]=s
    products={}
    codes=set()
    for product in plan["products"]:
        key=(product["manufacturer"],product["name"])
        require(key not in products,"DUPLICATE_PRODUCT")
        refs=product["source_refs"]
        require(bool(refs) and len(set(refs))==len(refs) and all(r in sources and sources[r]["manufacturer"]==key[0] for r in refs),"PRODUCT_SOURCE_SCOPE")
        require(any(sources[r]["access"]!="unavailable" for r in refs),"NO_OBSERVED_SOURCE")
        def evidence(ref,locator):
            require(ref in refs and sources[ref]["access"]!="unavailable"
                    and isinstance(locator,str) and bool(locator.strip()),"EVIDENCE_SCOPE")
        for order in product["order_code_candidates"]:
            require(order["model_id"] is None and order["status"]=="manufacturer_listed_code_candidate"
                    and isinstance(order["code"],str) and bool(order["code"].strip()),"ORDER_CODE_AUTHORITY")
            k=(key[0],order["code"])
            require(k not in codes,"DUPLICATE_ORDER_CODE")
            codes.add(k)
            evidence(order["source"],order["locator"])
        pointers=set()
        for field in product["fields"]:
            path=field["pointer"]
            require(isinstance(path,str) and path.startswith("/specs_jsonb/") and path not in pointers,"FIELD_POINTER")
            pointers.add(path)
            require(field["decision"] in STATES and bool(field["evidence"]) and bool(field["note"]),"FIELD_REVIEW")
            for e in field["evidence"]:evidence(e["source"],e["locator"])
            if path.startswith("/specs_jsonb/variant_examples/"):
                require(isinstance(field["variant_label"],str) and bool(field["variant_label"]),"VARIANT_LABEL_REQUIRED")
            else:require(field["variant_label"] is None,"UNEXPECTED_VARIANT_LABEL")
        products[key]=product
    return plan,products

def resolve_pointer(snapshot,pointer):
    value=snapshot
    for raw in pointer.split("/")[1:]:
        require(re.search(r"~(?![01])",raw) is None,"INVALID_JSON_POINTER")
        key=raw.replace("~1","/").replace("~0","~")
        if isinstance(value,list):
            require(re.fullmatch(r"0|[1-9][0-9]*",key) is not None and len(key)<=10 and int(key)<len(value),"POINTER_INDEX")
            value=value[int(key)]
        else:
            require(isinstance(value,dict) and key in value,"POINTER_NOT_FOUND")
            value=value[key]
    return value

def attach_review(report,expected_snapshot_digest,plan_raw=None):
    """Only for trusted B.3B SQL output; expected digest selected by operator.
    A copied digest from an untrusted report is NOT authentication.
    """
    raw=PLAN_PATH.read_bytes() if plan_raw is None else plan_raw
    plan,products=check_plan(raw)
    require(report["state"]=="NORMALIZATION_PREVIEW_ONLY","PREVIEW_PROFILE")
    for flag in ("identity_verified","evidence_verified","rights_verified","admission_authorized","publication_authorized","physical_execution_authorized"):
        require(report[flag] is False,"PREVIEW_AUTHORITY")
    require(isinstance(expected_snapshot_digest,str) and DIGEST.fullmatch(expected_snapshot_digest) is not None
            and report["source_snapshot_digest_profile"]=="ACT_CATALOG_SELECTED_JSONB_TEXT_SHA256_V0_1"
            and report["source_snapshot_digest"]==expected_snapshot_digest,"SNAPSHOT_PIN_MISMATCH")
    snapshot=report["source_snapshot"]
    key=(snapshot["manufacturer_name"],snapshot["name"])
    require(key in products,"PRODUCT_SCOPE")
    product=products[key]
    wanted={f["pointer"]:f for f in product["fields"]}
    actual={}
    for f in report["fields"]:
        ptr=f["pointer"]
        require(ptr not in actual and ptr in wanted,"FIELD_COVERAGE")
        require(f["raw_value"]==resolve_pointer(snapshot,ptr),"ORIGINAL_FIELD_MISMATCH")
        require(f["variant_label_claim"]==wanted[ptr]["variant_label"],"VARIANT_SCOPE_MISMATCH")
        require(f["source_locator_verified"] is False and f["act_assertion_admissible"] is False,"FIELD_AUTHORITY")
        actual[ptr]={"original":f,"review_plan":wanted[ptr]}
    require(set(actual)==set(wanted),"FIELD_COVERAGE")
    return {"state":"SOURCE_REVIEW_PLAN_ATTACHED","snapshot_digest":expected_snapshot_digest,
            "plan_digest":sha(raw),"product_identity_scope":product["identity_scope"],
            "order_code_candidates":product["order_code_candidates"],"fields":actual,
            "identity_verified":False,"source_authenticity_verified":False,"evidence_verified":False,
            "rights_verified":False,"admission_authorized":False,"publication_authorized":False,
            "physical_execution_authorized":False}
