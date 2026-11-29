# ACT-01A — Universal Actuator Ontology & Model Identity

2026-11-29. Candidate / non-normative / offline. Stacked on ACT-00 PR #1; no accepted standard change.

## Sources and compatibility

Historical schema blob cecd9d99155ee086dd51d2700e4d7560088ff847; preserve all historical bytes. Core main reviewed at [afe1a831b950a4e6560f0285a0103fc4eaa343b7](https://github.com/OpenRGD/openrgd/tree/afe1a831b950a4e6560f0285a0103fc4eaa343b7) (Foundation library/dynamics/topology plus soft-body, soft-material, power and calibration). CAL main [4d53599776e2377f29776c9b84d94b2dcac7459d](https://github.com/OpenRGD/rgd-calibration/tree/4d53599776e2377f29776c9b84d94b2dcac7459d) distinguishes a whole robot's source root and legacy profile model hash. EVOL C.1/C.5 [PR #30](https://github.com/OpenRGD/openrgd/pull/30), [PR #34](https://github.com/OpenRGD/openrgd/pull/34), exact [45890504562f27e8f37b7df59ea1cdda552123cb](https://github.com/OpenRGD/openrgd/tree/45890504562f27e8f37b7df59ea1cdda552123cb): explicitly selected local catalog namespace, exact source-root binding, no aliases or physical validity. CORE-CAL-01B [#23](https://github.com/OpenRGD/openrgd/pull/23) reports 8 unresolved occurrences of AK60-6 in the historical BHL example. Do not repair these by guessing. These branches remain separate candidates, not runtime dependencies.

The legacy map accounts for every historical physical scalar and curve field and the model-level compiled Core library/dynamics fields. Metadata/asset/lineage groups are explicitly deferred or consumer-owned. Map entries denote a potential quantity and contextual review requirement, never conversion or publication. Legacy sample values are not evidence; no model ID assigned to any real product. CI tests use the actual pinned Core checkout and existing Core strip_jsonc only for the historical read, not for new strict JSON admission. No changes to the Core parser, source tree hash, spec, mirror, seeds or existing reference resolution.

## Ontology

A model has independent assembly boundary, physical principles, mechanisms, mechanical coordinates, energy ports, thermal locations, interface and transmission descriptors. Multiple domains and axes can coexist. Mechanical coordinates can include internal rotor, transducer output, integrated output, strain, stiffness and generalized coordinates. The `outputs` array is a catalog of coordinates, not a declaration that all are externally accessible. Transmissions refer explicitly to distinct local coordinate IDs; no dynamic coupling, graph connectivity, kinematic frame or geometry verification in A. No electrical block is required for fluidic technology. Core vocabulary terms are typed by category; other namespaced terms are retained as opaque and not automatically assigned meaning. Future namespace governance remains open.

The quantity dictionary describes physical quantities, target kinds, rating families and condition names, not actual measurement/assertion records. ACT-01B will define scalar/range/curve values, axes applicability, evidence, uncertainty, units conversion, method, source rights, conflicting or absent values and validation of conditions. Do not compute or compare ratings solely on the basis of this structural model. No parameter values are accepted yet.

## Model identity and revision candidate

Proposed opaque stable model URI: `urn:openrgd:actuator:model:<lowercase UUIDv4>`. No manufacturer slug or product label in identity. Manufacturer organization, part number, variant and manufacturer's hardware revision are separate claims; null = unknown. Allocation, duplicate-product resolution, merge/split and authority are later governance decisions; no ID is asserted to be globally allocated, official or real by this package. Product changes affecting physical interchangeability may need a separate model; record corrections use revisions, not new hardware identity. Do not auto-deduplicate or use a mutable label as identity.

Record revision is a positive integer distinct from schema version and manufacturer's revision. Revision 1 has no predecessor; later revisions pin the immediately previous revision of the same model. A pairwise verifier checks exact bytes; global uniqueness, forks, revocation, tombstones, signatures and repository publication are not implemented.

Detached candidate pin: model_id, revision, digest_profile, digest. Digest profile `OPENRGD_ACTUATOR_MODEL_JSON_BYTES_SHA256_V0_1` is SHA-256 over the exact UTF-8 JSON bytes, including whitespace, without self-reference; no canonical reserialization, no JCS and no reuse of Core V1 source-root semantics or CAL model_sha256. The JSON file is the immutable object. Format-only edits change the digest. An alias claim never verifies identity. Core aliases are scoped to exact source root; legacy Registry aliases to the exact historical Git commit; manufacturer aliases to the claimed organization ID. No name folding, automatic matching or resolution of latest. Core's local keys remain unchanged. ACT-01C will propose an explicit pinned snapshot and loss-reporting adapter under Core ownership, not alter EVOL or CAL lookup.

Five synthetic fixtures cover rotary, screw-linear, fluidic, hybrid/multi-axis and emerging namespace extension. All records are non-publishable and non-actuating. Data policy, actual public entries and producer authority remain HOLD.

## Tests and limits

From this directory run `ACT_CORE_CHECKOUT=/absolute/path/to/pinned/core python -m unittest -v test_contract.py` with Python 3.10+ and jsonschema==4.23.0, typer and rich for the pinned historical Core helper. CI checks exact Core commit and runs normal and optimized Python. Local validation admits candidate structure only, not truthful physical data, verified identity, compatibility, completeness, source authenticity or permission. Resource bounds cover raw bytes/depth, not hostile filesystem or code sandbox. No new accepted contract or runtime dependency.

## Next

ACT-01B — Quantity Assertions, Conditions & Evidence: add strict assertion/range/curve contracts, source/rights review, known/unknown states, per-property provenance and validation. ACT-01C — Core Projection & Compatibility: explicit exact-root local mapping, consumer pin, loss report, fixtures and producer/consumer conformance. Separate Core owner decision for additive Foundation fields; no normative promotion or release before explicit review.
