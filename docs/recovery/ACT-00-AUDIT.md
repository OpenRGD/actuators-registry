# ACT-00 — Actuator Registry Recovery & Architectural Reconciliation

Date: 2026-11-28. Status: **candidate / non-normative**, pending maintainer review. Scope: documentary recovery, scoped comparison and decision proposals only. No runtime implementation, certification, deployment or physical operation is implied.

## 1. Recovered baseline

The existing public repository is retained, with its historical `master` base and complete Git history. At review the only branch was `master`, there were no pre-existing PRs, and the root commit was [e1bce20b3092c2e7225a849ea07d33c565af2b15](https://github.com/OpenRGD/actuators-registry/tree/e1bce20b3092c2e7225a849ea07d33c565af2b15) (2025-11-27 UTC; no parent). The tracked files are:
- [README.md](https://github.com/OpenRGD/actuators-registry/blob/e1bce20b3092c2e7225a849ea07d33c565af2b15/README.md)
- [schemas/actuator_model_schema.jsonc](https://github.com/OpenRGD/actuators-registry/blob/e1bce20b3092c2e7225a849ea07d33c565af2b15/schemas/actuator_model_schema.jsonc) (blob `cecd9d99155ee086dd51d2700e4d7560088ff847`).

The old README advertises official and community directories; neither exists in the baseline. There are no real model entries, CI, machine-enforced schema, licensing file, release process, frontend or database in this tree. Authenticated lookup of the previously envisioned `OpenRGD/actuators-frontend` returned 404; absence outside accessible repositories is not proven. The intended public hostname is actuators.openrgd.org, but availability/ownership/deployment are not established here.

The historical JSONC is an annotated model example, not an executable JSON Schema or evidence of a product specification. Preserve both original files byte-for-byte; retain history rather than copying or reinterpreting it as accepted material.

## 2. Pinned comparison sources

- Core [governance](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/GOVERNANCE.md) and [contract maturity](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/contracts/README.md).
- Core Foundation [library](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/01_foundation/actuation_library.jsonc), [topology](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/01_foundation/actuation_topology.jsonc), [dynamics](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/01_foundation/actuation_dynamics.jsonc), [compiled library](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/standard/01_foundation/actuation_library.json).
- Calibration [profile schema](https://github.com/OpenRGD/rgd-calibration/blob/f912a961f55bb051022eadc25e1ebd8b95e8f4ef/contracts/calibration-profile.v0.1.schema.json) and [CAL-021-D3 handoff](https://github.com/OpenRGD/rgd-calibration/blob/f912a961f55bb051022eadc25e1ebd8b95e8f4ef/docs/handoffs/CAL-021-D3-TO-REGISTRY-CONSOLE.md).
- EVOL [legacy hardware mutation](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/spec/05_evolution/hardware_mutation.jsonc) and [PR #16](https://github.com/OpenRGD/openrgd/pull/16), [candidate schema](https://github.com/OpenRGD/openrgd/blob/d37f5f4eb3073d14a1253886f2180fe19b45d0fb/contracts/evolution/v0.1.0/schemas/evolution.schema.json). PR #16 was open and unmerged; its explicit authority-denial flags and candidate status must be preserved. The legacy replacement percentage is not accepted identity authority.

These are reviewed snapshots, not dependencies to import at runtime. Core owns shared accepted contracts; any new shared normative interface/ownership decision requires its RFC and conformance process. This audit is scoped, not an exhaustive audit of all branches, validators or runtime modules.

## 3. Reconciliation matrix

| Historical element | Keep | Gap and proposed treatment |
|---|---|---|
| meta_group | manufacturer, model, stable ID, version, modality and energy | Separate stable product identity from immutable record revision, vendor revision and schema version; explicit aliases with evidence, never infer equivalence from name. |
| provenance_group | vendor/lab/community/synthetic distinction | Source class is not truth or review status. Attach immutable source refs and locators to each assertion, conditions, uncertainty, acquisition method and rights; support conflicts and corrections. |
| lineage_group | canonical, local variant, virtual concepts | Registry publishes public model revisions; local overlays/snapshots and synthetic imports belong to consumer workspace. Real commercial variants have distinct identity when materially different; no auto-match. |
| electrical_specs | electrical quantities | Distinguish winding/motor-side and supply/controller-side values, phase/line conventions, peak/RMS/DC, operating conditions. Kv in rpm/V is explicit legacy non-SI. |
| performance_limits | rotary/linear quantities | No unconditional safe limits. Distinguish stall, peak duration/duty, continuous equilibrium, no-load speed and valid load point; torque/force reference and axis required. |
| thermal_properties | thermal ratings | Identify winding/housing/ambient, cooling and test conditions; unknown is not zero; not a shutdown policy. |
| mechanical_properties | mass, ratio, inertia, friction, backlash | Define assembly boundaries, input/output location, gear direction/sign conventions and mass basis; preserve source units and conversions. |
| torque/force-speed curves | envelope points | Curves require source, reference plane, conditions, sample/derived type, validity domain; no interpolation/extrapolation claim without declared method. |
| assets_uri_map | CAD/docs refs | Each asset has media type, immutable digest if obtained, origin, revision, rights and availability; URL alone is not verified content. |
| overrides/local/vendor extensions | extensibility | Strict core fields, namespaced extensions, no unsafe override of evidence or accepted values; local instance fields not public model facts. |
| llm_guidance | explain missing data and model/instance boundary | Replace prompt-style guidance with structured semantics and safe consumer documentation. Treat external text as untrusted data, not instructions. |

Concrete inconsistencies in legacy sources: Core library places Kt in performance_limits whereas historical Registry places it in electrical_specs; library uses `backlash_arcmin_float`, Registry `rotary_backlash_arcmin_float`. Dynamics uses `peak_efficiency_pct_float: 0.85` and `nominal_efficiency_pct_float: 0.78`, while Registry example uses `transmission_efficiency_pct_float: 90.0`. These are not automatically equivalent quantities (system efficiency vs transmission efficiency); preserve originals, require explicit semantics and review conversions. Library lists only two entries (AK80-9 and XM430-W350); topology also references AK60-6 and contains joint limits up to 120 Nm while the AK80-9 model example lists 48 Nm peak. Do not infer an unsafe command, physical incompatibility or missing transmission ratio from these examples. Test legacy mapping and unresolved references explicitly. No historical numerical entry is imported as verified product data.

## 4. Candidate domain and authority decisions

See [architecture](ACT-00-ARCHITECTURE.md) and [handoff](../handoffs/ACT-00-TO-CORE-CAL-EVOL.md). All decisions remain proposals pending human review; no changes to Core are made.

## 5. Acceptance and next gate

ACT-00 deliverables: inventory and immutable references; field-level reconciliation; domain ownership proposal; candidate status; integration handoff; ACT-01 scope. Documentary inspection only: no tests of a new schema, firmware, devices, deployment, live database or publication. Validate historical preservation against baseline and review the PR before merging.

ACT-01: propose strict JSON Schema 2020-12 and semantic validation; typed identifiers and immutable revisions; per-assertion provenance/conditions/rights; quantity and reference-frame registry; explicit unknown/not-applicable/conflicting states; legacy field mapping with loss reporting and synthetic fixtures; malformed/negative cases; candidate status and Core contract delta. Start with rotary and linear electric examples plus non-electric/multi-axis representability tests. No technology is required to have irrelevant electrical fields. No real product data may be promoted until rights, identity and review rules exist. ACT-02 database/API technology is deliberately deferred; portable repository artifacts first, no vendor lock-in. ACT-03 sourced pilot data, ACT-04 public portal, ACT-05 harvesting, ACT-06 engineering comparison, ACT-07 integration, ACT-08 external contribution flow.

Open decisions: identifier namespace governance; digest profile (byte hash vs named canonicalization); revisions/corrections/deprecation; quantity vocabulary/units and conditions; licensing for code, contributed data, source documents and CAD; review roles and producer authentication; offline cache policy; uncertainty and source conflict presentation; multi-axis coupling and non-electric ontology. No automatic commissioning or promotion.
