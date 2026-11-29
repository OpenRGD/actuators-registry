"""Read-only positional layout reconstruction. No scientific assertions or publication."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POLICY = json.loads((ROOT / "historical-discovery-inventory.json").read_text(encoding="utf-8"))
SCOPES = {r["name"]:r["scope"] for r in POLICY["datasets"]}

def decode_record(*,dataset_name,import_run_id,dataset_id,row_id,row_number,row_hash,source_row_id,metadata,payload):
    """Exact decoded strings; row_hash is an unverified legacy claim, not recomputed."""
    for label, value in (("dataset_name",dataset_name),("import_run_id",import_run_id),
                         ("dataset_id",dataset_id),("row_id",row_id),("row_hash",row_hash)):
        if not isinstance(value,str) or not value.strip() or len(value)>512:
            raise ValueError("invalid "+label)
    if type(row_number) is not int or row_number<1:
        raise ValueError("invalid row number")
    if source_row_id is not None and not isinstance(source_row_id,str):
        raise ValueError("invalid optional source row ID")
    if not isinstance(metadata,dict) or metadata.get("payload_encoding")!="positional_array_v1":
        raise ValueError("unsupported encoding")
    cols=metadata.get("columns")
    if (not isinstance(cols,list) or not 1<=len(cols)<=256
        or any(not isinstance(x,str) or not x.strip() or len(x)>256 for x in cols)
        or len(set(cols))!=len(cols)):
        raise ValueError("invalid column layout")
    if not isinstance(payload,list) or len(payload)!=len(cols) or any(not isinstance(v,str) for v in payload):
        raise ValueError("invalid positional payload")
    # Bound serialized UTF-8 representation, not original CSV bytes.
    material=json.dumps({"columns":cols,"values":payload},ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(material)>1048576:raise ValueError("row budget exceeded")
    return {"state":"DISCOVERY_ONLY","scope":SCOPES.get(dataset_name,"unclassified_review"),
            "lineage":{"dataset_name":dataset_name,"import_run_id":import_run_id,"dataset_id":dataset_id,
                       "row_id":row_id,"row_number":row_number,"legacy_row_hash":row_hash,
                       "source_row_id":source_row_id,"legacy_hash_verified":False,
                       "decoded_layout_value_sha256":"sha256:"+hashlib.sha256(material).hexdigest()},
            "fields":dict(zip(cols,payload)),
            "source_row_id_missing":source_row_id is None or not source_row_id.strip(),
            "identity_verified":False,"evidence_verified":False,"rights_verified":False,
            "publication_authorized":False,"physical_execution_authorized":False}
