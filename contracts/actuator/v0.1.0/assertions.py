"""ACT-01B offline candidate checks; reuse ACT-01A bytes and identity, not authority."""
from __future__ import annotations
from decimal import Decimal, localcontext
import hashlib
import json
from urllib.parse import urlsplit
from validate import (ROOT, VOCAB, Invalid, parse, read_model, model_pin,
                      _schema, _shape, _revision)

SCHEMA = _schema("assertion-bundle.schema.json")
POLICY_RAW = (ROOT / "assertion-policy.json").read_bytes()
POLICY = parse(POLICY_RAW)
PROFILE = "OPENRGD_ACTUATOR_ASSERTION_JSON_BYTES_SHA256_V0_1"
MAX_SOURCE_BYTES = 1048576

def sha(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()

def definition_pins():
    return {"ontology_sha256": sha((ROOT / "ontology.json").read_bytes()),
            "assertion_policy_sha256": sha(POLICY_RAW)}

def require(ok, reason):
    if not ok:
        raise Invalid(reason)

def d(value):
    return Decimal(value)

def textnum(value):
    if not value:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result

def convert(m, canonical, quantity=None, *, delta=False):
    unit = m["unit"]
    v = d(m["value"])
    if unit == canonical:
        return v, "identity"
    if unit == "%" and quantity not in POLICY["percentage_quantities"]:
        raise Invalid("percent is not the same dimensionless semantic quantity")
    entry = POLICY["conversions"].get(canonical, {}).get(unit)
    require(entry is not None, "unsupported unit conversion: " + unit + " -> " + canonical)
    scale, offset, method = entry
    with localcontext() as ctx:
        ctx.prec = 64
        converted = v*d(scale) + (Decimal(0) if delta else d(offset))
    return converted, method

def domain_value(quantity, v, conditions):
    if quantity in POLICY["nonnegative_quantities"]:
        require(v >= 0, "negative magnitude for " + quantity)
    if quantity in POLICY["fraction_01"]:
        require(0 <= v <= 1, "fraction outside [0,1]")
    if quantity == "rgd:temperature":
        require(v >= Decimal("-273.15"), "temperature below absolute zero")
    if quantity == "rgd:service_life_cycles":
        require(v == v.to_integral_value(), "cycle count must be integral")
    if quantity in ("rgd:transmission_ratio", "rgd:transmission_lead"):
        require(v != 0, "zero transmission ratio/lead")
    if quantity in ("rgd:pressure", "rgd:burst_pressure"):
        basis = conditions.get("absolute_gauge_differential", {})
        if basis.get("state") == "known" and basis["value"]["value"] == "absolute":
            require(v >= 0, "negative absolute pressure")

def normalized(measurement, q, conditions, *, delta=False):
    canonical = VOCAB["quantities"][q]["unit"]
    value, conversion = convert(measurement, canonical, q, delta=delta)
    if delta:
        require(value >= 0, "negative uncertainty")
    else:
        domain_value(q, value, conditions)
    return {"value": textnum(value), "unit": canonical, "conversion": conversion}

def index(model):
    return {k: {r["id"]:r for r in model[k]} for k in
            ("outputs","energy_ports","thermal_locations","interfaces","transmissions")}

TABLES = {"mechanical_axis":"outputs", "energy_port":"energy_ports",
          "thermal_location":"thermal_locations", "interface":"interfaces",
          "transmission":"transmissions"}

def check_target(q, target, tables, known):
    kind, ident = target["kind"], target["ref"]
    allowed = VOCAB["quantities"][q]["target"]
    require(kind in (("model","transmission") if allowed == "transmission_or_model" else (allowed,)),
            "quantity target type mismatch")
    if kind == "model":
        require(ident is None, "model target ref must be null")
        return None
    require(ident in tables[TABLES[kind]], "unknown target ref")
    row = tables[TABLES[kind]][ident]
    if not known:
        return row
    if kind == "mechanical_axis":
        require(row["kind"] in POLICY["axis_kinds"].get(q, []), "coordinate kind unsupported for quantity")
        require(row["reference_plane"] in VOCAB["terms"]["reference_plane"] and row["reference_plane"] != "rgd:unknown",
                "unresolved mechanical reference plane")
    if kind == "energy_port":
        require(row["domain"] in POLICY["port_domains"].get(q, []), "energy domain unsupported for quantity")
    if kind == "transmission" and q in ("rgd:transmission_ratio","rgd:transmission_lead"):
        a,b = (tables["outputs"][row[k]]["kind"] for k in ("input_ref","output_ref"))
        if q == "rgd:transmission_ratio":
            require(a == b and a in ("rgd:rotary","rgd:linear"), "ratio requires like coordinate types")
        else:
            require(a == "rgd:rotary" and b == "rgd:linear", "lead m/rad requires rotary input, linear output")
    return row

def condition_measurement(v):
    q = v["quantity"]
    basis = v.get("basis")
    allowed = {
        "rgd:temperature": ("ambient","winding","housing","fluid","active_material"),
        "rgd:pressure": ("absolute","gauge","differential"),
        "rgd:voltage": ("dc","ac_rms","ac_peak","ac_peak_to_peak")
    }.get(q)
    require((basis in allowed) if allowed else basis is None, "missing or incompatible condition measurement basis")
    condition_context = {}
    if q == "rgd:pressure":
        condition_context["absolute_gauge_differential"] = {"state":"known","value":{"value":basis}}
    return normalized(v["measurement"],q,condition_context)

def check_conditions(q, target, conditions, tables, rating, data_kind):
    expected = set(VOCAB["quantities"][q]["conditions"])
    require(set(conditions) == expected, "conditions must explicitly cover the quantity vocabulary")
    result = {}
    for key, condition in sorted(conditions.items()):
        if condition["state"] != "known":
            result[key] = {"state": condition["state"], "reason": condition["reason"]}
            continue
        spec = POLICY["condition_types"][key]
        v = condition["value"]
        kind = spec["kind"]
        require(v["kind"] == kind or
                (kind == "quantity_special" and v["kind"] == "context_number") or
                (kind == "duration_or_equilibrium" and v["kind"] in ("duration","equilibrium")),
                "condition type mismatch: " + key)
        out = dict(v)
        if kind == "enum":
            require(v["value"] in spec["values"], "condition enum mismatch: " + key)
        elif kind == "ref":
            require(v["ref"] in tables[spec["table"]], "condition ref missing: " + key)
            if key in ("reference_plane","axis","temperature_location"):
                require(v["ref"] == target["ref"], "condition ref does not match assertion target")
        elif kind == "thermal_boundary":
            require(v["from_ref"] != v["to_ref"] and v["from_ref"] in tables["thermal_locations"] and
                    v["to_ref"] in tables["thermal_locations"] and target["ref"] in (v["from_ref"],v["to_ref"]),
                    "thermal boundary requires distinct declared locations and target endpoint")
        elif kind == "supply":
            port = tables["energy_ports"].get(v["port_ref"])
            require(port is not None and port["direction"] in ("input","bidirectional"), "supply port is not declared input")
            require(v["quantity"] in ("rgd:voltage","rgd:pressure","rgd:input_power"), "unsupported supply quantity")
            require(port["domain"] in POLICY["port_domains"][v["quantity"]], "supply domain mismatch")
            out["measurement"] = condition_measurement(v)
        elif kind == "quantity":
            require(v["quantity"] in spec["quantities"], "condition quantity mismatch: " + key)
            if key in ("speed","load","test_load") and target["kind"] == "mechanical_axis":
                axis = tables["outputs"][target["ref"]]["kind"]
                require(axis in POLICY["axis_kinds"].get(v["quantity"],[]), "condition coordinate mismatch: " + key)
            out["measurement"] = condition_measurement(v)
        elif kind == "quantity_special":
            number, method = convert(v["measurement"],spec["unit"])
            if key == "frequency":
                require(number >= 0, "frequency must be nonnegative")
            out["measurement"] = {"value":textnum(number),"unit":spec["unit"],"conversion":method}
        elif v["kind"] == "duration":
            number, method = convert(v["measurement"],"s")
            require(number > 0, "duration must be positive")
            out["measurement"] = {"value":textnum(number),"unit":"s","conversion":method}
            if key == "duration_or_thermal_equilibrium" and rating == "continuous":
                raise Invalid("continuous rating requires equilibrium claim or explicit unknown")
        elif v["kind"] == "equilibrium":
            require(rating != "peak", "peak duration cannot be replaced with equilibrium")
        result[key] = {"state":"known","value":out}
    if data_kind == "curve":
        # The x-coordinate is the varying speed, not a fixed speed condition.
        require(conditions["speed"]["state"] == "not_applicable", "curve speed is varying, not a fixed condition")
    return result

def check_uncertainty(u,q,conditions,shape):
    state = u["state"]
    if state not in ("standard","expanded"):
        return dict(u)
    require(shape == "scalar", "per-endpoint/point uncertainty is deferred; use explicit unknown")
    result = {"state":state,"measurement":normalized(u["measurement"],q,conditions,delta=True)}
    if state == "expanded":
        k = d(u["coverage_factor"])
        require(k >= 1, "coverage factor must be at least one")
        result["coverage_factor"] = textnum(k)
    return result

def check_value(a,tables):
    q = a["quantity"]
    rating = a["rating"]
    require(rating in POLICY["ratings"][VOCAB["quantities"][q]["rating"]], "rating not allowed for quantity")
    known = a["value"]["state"] == "known"
    check_target(q,a["target"],tables,known)
    if not known:
        require(not a["conditions"], "non-value states carry reason, not operating values")
        return {"state":a["value"]["state"],"reason":a["value"]["reason"]}, {}
    data = a["value"]["data"]
    kind = data["kind"]
    require(rating != "range" or kind == "range", "range rating requires interval")
    require(kind != "curve" or rating == "point", "curves use point rating, not unconditional peak/continuous limit")
    if kind == "curve":
        require(POLICY["curve_pairs"].get(q) == data["x_quantity"],"unsupported curve pair")
    cond = check_conditions(q,a["target"],a["conditions"],tables,rating,kind)
    if kind == "scalar":
        value = {"kind":kind,"measurement":normalized(data["measurement"],q,a["conditions"])}
    elif kind == "range":
        low = normalized(data["lower"],q,a["conditions"])
        high = normalized(data["upper"],q,a["conditions"])
        require(d(low["value"]) <= d(high["value"]), "inverted range")
        if q in ("rgd:transmission_ratio","rgd:transmission_lead"):
            require(not (d(low["value"]) <= 0 <= d(high["value"])), "transmission interval crosses zero")
        value = {"kind":kind,"lower":low,"upper":high}
    else:
        xq = data["x_quantity"]
        require(POLICY["curve_pairs"].get(q) == xq,"unsupported curve pair")
        check_target(xq,a["target"],tables,True)
        xs, ys = [], []
        for p in data["points"]:
            xs.append(normalized({"value":p["x"],"unit":data["x_unit"]},xq,a["conditions"]))
            ys.append(normalized({"value":p["y"],"unit":data["y_unit"]},q,a["conditions"]))
        require(all(d(left["value"]) < d(right["value"]) for left,right in zip(xs,xs[1:])),
                "curve x must strictly increase after normalization")
        value = {"kind":kind,"x_quantity":xq,"points":[{"x":x,"y":y} for x,y in zip(xs,ys)],
                 "representation":data["representation"],"extrapolation_allowed":False}
    value["uncertainty"] = check_uncertainty(data["uncertainty"],q,a["conditions"],kind)
    return {"state":"known","data":value},cond

def check_sources(bundle, source_bytes):
    require(isinstance(source_bytes,dict), "source bytes must be explicit mapping")
    require(all(isinstance(v,bytes) for v in source_bytes.values()), "evidence payloads must be bytes")
    require(sum(len(v) for v in source_bytes.values()) <= MAX_SOURCE_BYTES, "evidence byte limit exceeded")
    sources, reports = {}, {}
    synthetic = bundle["data_class"] == "synthetic_fixture"
    for row in bundle["sources"]:
        ident = row["id"]
        require(ident not in sources, "duplicate source ID")
        sources[ident] = row
        require((row["kind"] == "synthetic") == synthetic, "synthetic evidence isolation")
        require((row["rights"]["status"] == "synthetic") == synthetic, "synthetic rights isolation")
        if synthetic:
            require(row["uri"] == "urn:openrgd:fixture:" + ident, "fixture source URI mismatch")
        else:
            try:
                u = urlsplit(row["uri"])
                valid = (u.scheme == "https" and bool(u.hostname) and u.username is None and
                         u.password is None and u.port in (None,443) and not u.fragment and
                         not any(ch.isspace() or ord(ch)<32 for ch in row["uri"]))
            except ValueError:
                valid = False
            require(valid, "source URI must be https, without credentials/fragment; never fetched")
        match = "not_supplied"
        if ident in source_bytes:
            require(row["content_sha256"] is not None and sha(source_bytes[ident]) == row["content_sha256"],
                    "source bytes digest mismatch or undeclared digest")
            match = "exact_bytes_match"
        reports[ident] = {"byte_status":match,"rights_claim":row["rights"]["status"],
                          "rights_verified":False,"source_authenticity_verified":False}
    require(set(source_bytes) <= set(sources), "unreferenced supplied source bytes")
    return sources,reports

def inspect_bundle(model_raw,bundle_raw,source_bytes=None):
    model,_ = read_model(model_raw)
    bundle = parse(bundle_raw)
    _shape(SCHEMA,bundle)
    _revision(bundle["model_pin"]["revision"])
    require(bundle["model_pin"] == model_pin(model_raw),"exact model revision pin mismatch")
    require(bundle["definition_pins"] == definition_pins(),"definition digest mismatch")
    require(bundle["data_class"] == model["data_class"],"model/bundle data class mismatch")
    sources,source_reports = check_sources(bundle,{} if source_bytes is None else source_bytes)
    tables = index(model)
    synthetic = bundle["data_class"] == "synthetic_fixture"
    assertions, reports = {}, {}
    for a in bundle["assertions"]:
        ident = a["id"]
        require(ident not in assertions,"duplicate assertion ID")
        assertions[ident] = a
        require((a["origin"] == "synthetic") == synthetic,"synthetic assertion isolation")
        refs = [(e["source_ref"],e["locator"]) for e in a["evidence"]]
        require(len(refs) == len(set(refs)) and all(r in sources for r,_ in refs),"invalid or duplicate evidence ref")
        require(any(sources[r]["kind"] in POLICY["origin_source_kinds"][a["origin"]] for r,_ in refs),
                "assertion origin unsupported by cited source type")
        if a["origin"] in ("independent_measurement","derived","simulation","community_estimated"):
            require(a["method"] is not None,"method required for measured/derived/estimated/simulated claim")
        value,conditions = check_value(a,tables)
        missing = sorted(k for k,v in conditions.items() if v["state"] != "known")
        reports[ident] = {"quantity":a["quantity"],"target":a["target"],"rating":a["rating"],
                          "origin":a["origin"],"normalized_value":value,"conditions":conditions,
                          "non_known_conditions":missing,"evidence":a["evidence"],"review_state":"pending_review"}
    disputes = []
    seen = set()
    def subject(a):
        return (a["quantity"],a["target"]["kind"],a["target"]["ref"],a["rating"])
    for row in bundle["disputes"]:
        ident, refs = row["id"],row["assertion_refs"]
        require(ident not in seen,"duplicate dispute ID")
        seen.add(ident)
        require(len(refs)==len(set(refs)) and all(r in assertions for r in refs),"invalid dispute references")
        require(len({subject(assertions[r]) for r in refs})==1 and all(assertions[r]["value"]["state"]=="known" for r in refs),
                "dispute must reference known assertions of same quantity, target and rating")
        disputes.append({"id":ident,"assertion_refs":refs,"reason":row["reason"],
                         "status":"review_required","comparability_verified":False})
    grouped = {}
    for a in assertions.values():
        grouped.setdefault(subject(a),[]).append(a["id"])
    groups = [{"assertion_refs":ids,"status":"multiple_claims_review_required","comparability_verified":False}
              for ids in grouped.values() if len(ids)>1]
    return {"status":"STRUCTURE_VALID_CANDIDATE", "bundle_digest_profile":PROFILE,
            "bundle_digest":sha(bundle_raw), "model_pin":bundle["model_pin"],
            "definition_pins":bundle["definition_pins"],"sources":source_reports,
            "assertions":reports,"multiple_claim_groups":groups,"disputes":disputes,
            "identity_verified":False,"evidence_verified":False,"rights_verified":False,
            "physical_applicability_verified":False,"publication_authorized":False,
            "physical_execution_authorized":False}
