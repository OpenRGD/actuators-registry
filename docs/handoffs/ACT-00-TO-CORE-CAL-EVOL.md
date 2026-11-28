# HANDOFF — ACT-00 → Core / Calibration / EVOL

Date: 2026-11-28. Status: review requested; no external edits or execution authorized.

Producer: OpenRGD/actuators-registry. Historical baseline e1bce20b3092c2e7225a849ea07d33c565af2b15. The ACT-00 candidate defines scope only; no accepted schema, API or model data exists.

## Core
Review Foundation actuation_library as a local materialized consumer of public nominal models. Existing component_catalog_map keys and legacy component_model_ref_str remain unchanged. ACT-01 proposes explicit alias mapping, pinned immutable reference and deterministic export/loss reporting. No live lookup, inferred model match, normalization without provenance, spec modification or canonical hash change. Shared reference contract requires Core RFC, producer/consumer conformance and explicit acceptance. Software Module Registry descriptors are separate.

## Calibration
CalibrationProfile v0.1 has physical_instance_id, model_ref and model_sha256 and instance evidence/measurements/corrections. Do not assume its model_ref currently denotes a Registry product: mapping is an open contract question. Registry may accept a separately authorized, rights-cleared lab characterization claim for a model with method, conditions and uncertainty; no direct import of an individual robot profile, private serial, zero or controller parameters. Model revision update is not automatic recalibration or validity. Existing profile and CAL software release gates stay unchanged.

## EVOL
PR #16 SlotClaim has component_model_ref and separate hardware_serial_claim. A later adapter may resolve a pinned Registry model as a nominal reference; no inference of installed hardware, identity continuity, evidence correctness, history commitment or mutation permission. Candidate authority-denial flags and independent calibration/safety review must remain. Do not change candidate schema in ACT-00.

## Questions for ACT-01
1. Which stable typed model identity and digest profile should shared references use?
2. What legacy alias map and materialization rules preserve existing local libraries without silent loss?
3. Which distinctions between nominal model references, instance-specific model hashes and as-built slot references must be preserved?
4. Which evidence and rights requirements are shared versus registry-specific?
5. How should consumers report unresolved, withdrawn, stale or contested revisions offline?

No action needed in runtime/Console until a reviewed candidate interface exists. No merge, publication, installation or device access is requested by this handoff.
