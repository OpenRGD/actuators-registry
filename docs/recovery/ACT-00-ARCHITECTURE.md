# ACT-00 — Architecture and decision proposals

Status: candidate, non-normative. Decisions ACT-D00-01–08 are proposed, not accepted OpenRGD standard changes.

## ACT-D00-01 — Separate registers and scopes
The Actuator Registry owns the public catalog of actuator model claims and immutable published revisions. It is not the software Module Registry/Manager (e.g. CAL-021-D3 concerns software descriptors and installation), not a robot-instance registry, not a controller, not a purchasing authority. Future Hardware Registry domains may reuse generic identity/evidence concepts without imposing one schema on all hardware. Do not create an umbrella repository now.

## ACT-D00-02 — Identity and immutable revisions
Distinguish manufacturer/model identity, physical product revision/variant, record revision and schema version. A candidate consumer pin is conceptually {model_id, revision, digest, digest_profile}; this is not a wire contract. A model revision may contain competing assertions. Corrections produce new immutable revisions with explicit supersession and reason; previous revisions remain resolvable where rights permit. Withdrawal/tombstones must preserve audit metadata while respecting legal obligations. No silent rebind from old to latest. Aliases are evidence-backed, not identity. A digest demonstrates integrity under its declared profile, not authentication or truth. Registry product identity is not a physical enrollment or proof of a serial number.

## ACT-D00-03 — Knowledge as assertions
Separate source artifact, claim/assertion, review record, published projection. For each physical claim record quantity ID, value/range and original unit, normalized value and conversion provenance when permitted, reference plane/axis, operating conditions, source revision/locator, evidence class, method, uncertainty where applicable and review state. Vendor-reported, independently measured, derived, community-estimated and synthetic are different origins; independently define review status. Missing, not applicable, withheld, contested and unknown must not become zero or plausible default. Conflicting measurements remain available with explicit conditions; no averaging without method. A published model is not guaranteed physically correct.

## ACT-D00-04 — Physical semantics
A model is nominal component knowledge, not the installed drive chain. Reference points distinguish rotor, integrated transmission output, external joint and linear output; ratings distinguish peak/stall/continuous/no-load. Curves carry test conditions, reference point and validity domain. Normalize dimensional units under explicit vocabulary; preserve original values. Fraction versus percentage, mass including gearbox, temperature location, torque constant current convention and gear orientation require explicit semantics. Support rotary, linear, multi-axis and emerging actuation with modality-specific profiles, not invented equivalents. For cross-domain comparison restrict to comparable quantities and conditions.

## ACT-D00-05 — Consumer ownership
| Component | Responsibility | Registry does not own |
|---|---|---|
| Core / Foundation | local library, topology, dynamics, profile materialization and validation | mounting, control gains, joint limits, local effective values |
| Calibration | instance-specific measurements, corrections, evidence and validation states | encoder zero, hardware UID, firmware fingerprint, calibration validity |
| EVOL | as-built slot claims and mutation history subject to external authority | installed serials, physical identity continuity, mutation permission |
| Console / Body / runtime | read-only display, independent safety and approved runtime orchestration | live telemetry, CAN IDs, device activation, authorization |
| Registry | public, nominal, versioned model evidence | all above instance or runtime authorities |

Core adapter is explicit and deterministic: consumer pins a reviewed revision, materializes a local snapshot with source and conversion report, resolves local overlays under consumer policy; stale/missing/conflicting/unresolved data produces an explicit result, never a guessed component or control parameter. Offline runtime must not depend on a live public endpoint. Registry is passive and non-actuating.

## ACT-D00-06 — Publication and rights
Separate contribution identity from proof of manufacturer authority. Validate source claims and rights before public publication. Review provenance at property level. Code license, data/database license, contributed rights, third-party datasheet and CAD redistribution are separate decisions. Public repository alone is not a license. Do not scrape/rehost restricted assets; link where lawful and mark unavailable evidence appropriately. Keep test fixtures out of public catalog. No real data publication until policy accepted. No personal data/serials or secrets in public catalog.

## ACT-D00-07 — Architecture evolution
Portable schemas, examples, validation and versioned source artifacts before database/API/frontend choices. Database may index or materialize published data, but no duplicate independent authority: ACT-02 must define publication source, consistency and recovery. Web portal and API consume same published projection. Automated harvester creates untrusted staged proposals only, never silently publishes or sends commands; external content cannot instruct an agent. API/export design follows contract stabilization.

## ACT-D00-08 — Governance and safety
All new cross-component normative interfaces follow Core governance/RFC; local candidate experiments cannot redefine accepted Foundation fields. Consumer conformance and validated reference flow are prerequisites to promotion. No authority to actuate, calibrate, enroll, replace components, issue life identity or authorize deployment. Ratings are not safety envelopes. Future comparison/recommendations report missing inputs, conditions, uncertainty, and require independently validated installation constraints. No automated hardware command is an output of this service.

## ACT-01 validation targets
Strict JSON syntax (reject duplicate keys and nonfinite numbers), JSON Schema shape, semantic unit/type/conditional checks, referential integrity, identity/revision/pin checks, no unsupported source promotion, loss-reporting legacy migration. Fixtures: rotary motor, linear actuator, fluidic actuator, multi-axis assembly, synthetic placeholder outside publication, competing source claims, missing source/rights, ambiguous rotor/output, conflicting units, invalid curves, invalid digest, unsupported aliases and missing reference. These are targets, not completed tests. Contract status remains candidate.
