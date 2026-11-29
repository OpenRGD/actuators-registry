"""Offline ACT-01A identity/structure candidate; never verifies truth or grants authority."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import re
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
PROFILE = "OPENRGD_ACTUATOR_MODEL_JSON_BYTES_SHA256_V0_1"
MAX_BYTES = 262144
MAX_DEPTH = 32

class Invalid(ValueError):
    pass

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("duplicate key")
        result[key] = value
    return result

def _bad_number(_):
    raise Invalid("non-finite number")

def _bounded(value, depth=0):
    if depth > MAX_DEPTH:
        raise Invalid("JSON too deeply nested")
    if isinstance(value, float) and not math.isfinite(value):
        raise Invalid("non-finite number")
    if isinstance(value, str) and any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise Invalid("unpaired surrogate")
    if isinstance(value, dict):
        for key, item in value.items():
            _bounded(key, depth+1)
            _bounded(item, depth+1)
    elif isinstance(value, list):
        for item in value:
            _bounded(item, depth+1)

def parse(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise Invalid("bounded bytes required")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_constant=_bad_number)
        _bounded(value)
        return value
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise Invalid(str(exc)) from exc

def _schema(name):
    schema = parse((ROOT / "schemas" / name).read_bytes())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)

MODEL = _schema("model.schema.json")
PIN = _schema("model-pin.schema.json")
VOCAB = parse((ROOT / "ontology.json").read_bytes())

def _shape(validator, record):
    error = next(validator.iter_errors(record), None)
    if error:
        raise Invalid(error.json_path + ": " + error.message)

def _term(value, category, opaque):
    if value.startswith("rgd:"):
        if value not in VOCAB["terms"][category]:
            raise Invalid("unknown rgd term for " + category + ": " + value)
    else:
        opaque.add(value)

def _revision(value):
    if type(value) is not int:
        raise Invalid("revision must be JSON integer")

def _alias(alias):
    ns, scope = alias["namespace"], alias["scope"]
    if ns == "core.foundation.catalog_key":
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", scope):
            raise Invalid("Core alias requires exact source root")
    elif ns == "legacy.registry.model_id":
        if not re.fullmatch(r"git:[0-9a-f]{40}", scope):
            raise Invalid("legacy alias requires exact reviewed Git commit")
    elif ns == "manufacturer.part_number":
        if not re.fullmatch(r"urn:openrgd:organization:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", scope):
            raise Invalid("manufacturer alias requires organization ID")
    return (ns, scope, alias["value"])

def read_pin(raw):
    record = parse(raw)
    _shape(PIN, record)
    _revision(record["revision"])
    return record

def read_model(raw):
    record = parse(raw)
    _shape(MODEL, record)
    _revision(record["revision"])
    prior = record["predecessor"]
    if prior is not None:
        _revision(prior["revision"])
        if prior["model_id"] != record["model_id"] or prior["revision"] != record["revision"] - 1:
            raise Invalid("predecessor must be immediately previous revision of same model")
    opaque = set()
    cls = record["classification"]
    _term(cls["assembly_kind"], "assembly_kind", opaque)
    for field, category in (("principles", "principle"), ("mechanisms", "mechanism")):
        if len(set(cls[field])) != len(cls[field]):
            raise Invalid("duplicate classification term")
        for value in cls[field]:
            _term(value, category, opaque)
    ids = set()
    def register(row):
        if row["id"] in ids:
            raise Invalid("duplicate structural identifier: " + row["id"])
        ids.add(row["id"])
    axes = set()
    for row in record["outputs"]:
        register(row)
        axes.add(row["id"])
        _term(row["kind"], "output_kind", opaque)
        _term(row["reference_plane"], "reference_plane", opaque)
    for field, key, category in (("energy_ports", "domain", "energy_domain"),
                                  ("thermal_locations", "kind", "thermal_kind"),
                                  ("interfaces", "kind", "interface_kind"),
                                  ("transmissions", "kind", "mechanism")):
        for row in record[field]:
            register(row)
            _term(row[key], category, opaque)
            if field == "interfaces" and row["technology"] is not None:
                _term(row["technology"], "technology", opaque)
            if field == "transmissions":
                if row["input_ref"] not in axes or row["output_ref"] not in axes or row["input_ref"] == row["output_ref"]:
                    raise Invalid("transmission endpoints must be distinct declared mechanical coordinates")
    aliases = [_alias(row) for row in record["alias_claims"]]
    if len(set(aliases)) != len(aliases):
        raise Invalid("duplicate alias claim")
    # Scope is a claim; no alias is a verified binding or automatic lookup.
    for row in record["alias_claims"]:
        if row["namespace"] == "manufacturer.part_number" and row["scope"] != record["identity"]["manufacturer_id"]:
            raise Invalid("manufacturer alias scope does not match claimed manufacturer")
    return record, sorted(opaque)

def model_pin(raw):
    record, _ = read_model(raw)
    return {"model_id": record["model_id"], "revision": record["revision"],
            "digest_profile": PROFILE, "digest": "sha256:" + hashlib.sha256(raw).hexdigest()}

def verify_pin(raw, pin_raw):
    wanted = read_pin(pin_raw)
    if model_pin(raw) != wanted:
        raise Invalid("model pin mismatch")
    return wanted

def verify_successor(previous_raw, current_raw):
    previous = model_pin(previous_raw)
    current, _ = read_model(current_raw)
    if current["predecessor"] != previous:
        raise Invalid("exact predecessor mismatch")
    return model_pin(current_raw)

def inspect_model(raw):
    record, opaque = read_model(raw)
    return {"status": "STRUCTURE_VALID_CANDIDATE", "pin": model_pin(raw),
            "opaque_extension_terms": opaque, "identity_verified": False,
            "evidence_verified": False, "alias_binding_verified": False,
            "publication_authorized": False, "physical_execution_authorized": False}

# No filesystem discovery, network lookup, allocation authority, registry index,
# signed records, graph/geometry checking, property assertions or runtime permissions.
