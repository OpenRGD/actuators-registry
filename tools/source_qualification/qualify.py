"""Offline source-observation checks; not scientific or identity acceptance."""
import collections
import re
from decimal import Decimal
import json
from pathlib import Path
from urllib.parse import urlsplit

FLAGS = ("identity_verified", "evidence_verified", "rights_verified", "admission_authorized", "publication_authorized", "physical_execution_authorized")
ACCESS = ("html_text", "pdf_text_visual", "pdf_visual_only", "pdf_text_only", "index_only")
ROUTES = ("existing_quantity", "rating_or_context_review", "quantity_gap", "descriptor_review", "geometry_review", "scope_review")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def qualify(doc, catalog):
    require(doc["profile"] == "ACT-SOURCE-QUALIFICATION-V1", "PROFILE")
    require(set(doc["authority"]) == set(FLAGS) and all(doc["authority"][k] is False for k in FLAGS), "AUTHORITY")
    subjects = {s["key"]: s for s in doc["subjects"]}
    require(len(subjects) == len(doc["subjects"]) and subjects, "SUBJECT_KEYS")
    require(all(s["model_id"] is None and s["hardware_revision_verified"] is False for s in subjects.values()), "IDENTITY")
    sources = {s["id"]: s for s in doc["sources"]}
    require(len(sources) == len(doc["sources"]) and sources, "SOURCE_KEYS")
    for s in sources.values():
        u = urlsplit(s["url"])
        require(u.scheme == "https" and u.hostname and not u.username and not u.password and not u.fragment, "SOURCE_URI")
        require(s["access"] in ACCESS and set(s["subject_keys"]) <= set(subjects) and s["subject_keys"], "SOURCE_SCOPE")
        require(s["content_sha256"] is None and s["source_bytes_verified"] is False and s["rights_state"] == "unknown", "UNSUPPORTED_SOURCE_PROOF")
    observations = {o["id"]: o for o in doc["observations"]}
    require(len(observations) == len(doc["observations"]) and observations, "OBSERVATION_KEYS")
    for o in observations.values():
        require(o["subject"] in subjects and o["source"] in sources, "OBSERVATION_REF")
        require(o["subject"] in sources[o["source"]]["subject_keys"] and sources[o["source"]]["access"] != "index_only", "OBSERVATION_SCOPE")
        require(isinstance(o["locator"], str) and o["locator"].strip() and o["scope"] and o["rating"] and isinstance(o["value"], dict), "OBSERVATION_CONTEXT")
        require(o["route"] in ROUTES and (o["quantity"] is None or o["quantity"] in catalog), "QUANTITY_ROUTE")
        require(o["route"] != "existing_quantity" or o["quantity"] in catalog, "MISSING_QUANTITY")
        require(o["admission_authorized"] is False and o["publication_authorized"] is False, "OBSERVATION_AUTHORITY")
        v = o["value"]
        kind = v["kind"]
        require(kind in ("scalar", "interval", "options", "paired_options", "descriptor", "documentary"), "VALUE_KIND")
        if kind in ("scalar", "interval", "options", "paired_options"):
            require(isinstance(v["unit"], str) and v["unit"].strip(), "UNIT")
        def number(x):
            require(isinstance(x, str) and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,24})?", x), "DECIMAL_STRING")
            return Decimal(x)
        if kind == "scalar": number(v["decimal"])
        if kind == "interval": require(number(v["lower"]) <= number(v["upper"]), "INTERVAL_ORDER")
        if kind == "options":
            require(len(v["values"]) >= 1 and len({number(x) for x in v["values"]}) == len(v["values"]), "DISTINCT_OPTIONS")
        if kind == "paired_options":
            require(v["axis"] == "supply_voltage_V" and len(v["pairs"]) >= 2 and len({number(p["voltage_V"]) for p in v["pairs"]}) == len(v["pairs"]), "PAIRED_CONTEXT")
            require(all(number(p["voltage_V"]) > 0 for p in v["pairs"]) and v["pairing_basis"].strip(), "PAIRED_VOLTAGE_BASIS")
            for pair in v["pairs"]: number(pair["decimal"])
    seen = set()
    for r in doc["findings"]:
        require(r["id"] not in seen and r["status"] == "review_required" and r["selected_observation"] is None, "FINDING_AUTHORITY")
        seen.add(r["id"])
        refs = r["observation_ids"]
        require(len(refs) >= 1 and len(refs) == len(set(refs)) and all(ref in observations for ref in refs), "FINDING_REFS")
        require(len({observations[ref]["subject"] for ref in refs}) == 1, "FINDING_SUBJECT")
    return {"result": "PASS_DOCUMENTARY_LINKAGE_ONLY", "subjects": len(subjects), "sources": len(sources), "observations": len(observations), "findings": len(seen), "by_subject": dict(sorted(collections.Counter(o["subject"] for o in observations.values()).items())), "by_route": dict(sorted(collections.Counter(o["route"] for o in observations.values()).items())), "by_access": dict(sorted(collections.Counter(s["access"] for s in sources.values()).items())), "verified_source_bytes": 0, **{k: False for k in FLAGS}}


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(json.dumps(qualify(json.loads((root / "observations.private.json").read_bytes()), set(json.loads((root / "catalog-keys.json").read_bytes()))), indent=2, sort_keys=True))
