#!/usr/bin/env python3
"""Deterministic private reference comparison. Not an extraction or truth score."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

PROFILE = "ACT-HARVESTER-REFERENCE-REPLAY-V1"
FLAGS = ("identity_verified", "evidence_verified", "rights_verified", "source_bytes_verified",
         "physical_applicability_verified", "admission_authorized", "publication_authorized",
         "physical_execution_authorized")
KINDS = ("model", "assertion", "condition", "descriptor", "source", "review_topic", "documentary_review")
MAX_BYTES = 8 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def invalid_number(_):
    raise ValueError("NONFINITE_NUMBER")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def parse(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_BYTES, "BYTE_BUDGET")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid_number)
    canonical(obj)  # also reject overflow to infinity
    return obj


def index(document):
    require(isinstance(document, dict) and set(document) == {"profile", "baseline_id", "authority", "rows"}, "ENVELOPE_SHAPE")
    require(document["profile"] == PROFILE and isinstance(document["baseline_id"], str)
            and 1 <= len(document["baseline_id"]) <= 128, "PROFILE_OR_BASELINE")
    require(isinstance(document["authority"], dict) and set(document["authority"]) == set(FLAGS)
            and all(document["authority"][k] is False for k in FLAGS), "AUTHORITY_REJECTED")
    rows = document["rows"]
    require(isinstance(rows, list) and 0 < len(rows) <= 4096, "ROW_BUDGET")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"key", "kind", "payload"}, "ROW_SHAPE")
        key = row["key"]
        require(isinstance(key, str) and 1 <= len(key) <= 512 and key not in result, "DUPLICATE_OR_INVALID_ROW_KEY")
        require(row["kind"] in KINDS and isinstance(row["payload"], dict), "ROW_KIND_OR_PAYLOAD")
        result[key] = row
    return result


def compare(reference_raw, candidate_raw, expected_reference_digest):
    require(isinstance(expected_reference_digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", expected_reference_digest)
            and digest(reference_raw) == expected_reference_digest, "REFERENCE_PIN_MISMATCH")
    reference, candidate = parse(reference_raw), parse(candidate_raw)
    a, b = index(reference), index(candidate)
    require(reference["baseline_id"] == candidate["baseline_id"], "BASELINE_ID_MISMATCH")
    missing = sorted(a.keys() - b.keys())
    extra = sorted(b.keys() - a.keys())
    altered = sorted(k for k in a.keys() & b.keys() if canonical(a[k]) != canonical(b[k]))
    bad = set(missing) | set(altered)
    counts = collections.Counter(row["kind"] for row in a.values())
    failures = collections.Counter(a[k]["kind"] for k in bad)
    return {"profile": PROFILE, "result": "PASS_REFERENCE_REPLAY" if not (missing or extra or altered) else "FAIL_REFERENCE_REPLAY",
            "reference_rows": len(a), "matched_rows": len(a) - len(bad),
            "missing_keys": missing, "unexpected_keys": extra, "altered_keys": altered,
            "by_kind": {k: {"expected": counts[k], "matched": counts[k] - failures[k]} for k in KINDS},
            "scientific_truth_verified": False, "harvester_extraction_measured": False,
            **{flag: False for flag in FLAGS}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--reference-sha256", required=True)
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    result = compare(a.reference.read_bytes(), a.candidate.read_bytes(), a.reference_sha256)
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2); f.write("\n")
    print(result["result"], result["matched_rows"], "/", result["reference_rows"])
    return 0 if result["result"] == "PASS_REFERENCE_REPLAY" else 1


if __name__ == "__main__":
    sys.exit(main())
