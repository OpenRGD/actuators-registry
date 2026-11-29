# ACT-01C — Core Projection & Compatibility

Candidate / non-normative / offline / preview only. Based on exact ACT-01B 3c6c605adb823c255281efbc437e9d5e0dddf6ef, PR #3. Reuses A/B identity, ontology, assertion validator and conversion policy without modification. Core owner issue #35 remains open; no accepted ABI.

## Actual Core composition

Use the explicitly provided trusted checkout of CORE-CAL-01C [Core PR #24](https://github.com/OpenRGD/openrgd/pull/24), exact 06fd57f37b7dd810734873608e694e105258e0e0. Verify Git HEAD, tracked cleanliness, eleven file blob pins and existing Core pin guard. Use actual bounded source snapshot, review_consistency, document raw binding and canonical V1 reseal. No new JSONC parser, root algorithm, reference checker or CAL binding. Trusted stable local code/interpreter/filesystem assumed; not a sandbox. No network lookup. Independent ACT-01A/B tests use original main pin, run in separate interpreter processes.

The operator provides exact model, assertion bundle, profile, plan and robot source tree. The plan pins model/bundle/policy, exact existing V1 source root, external profile bytes and explicit unused local catalog key and selected assertion IDs/fields/reasons. No inference from aliases, name or latest. Review input first; require exact root, syntax, required inventory, covered fragment, raw binding. Existing unresolved references and findings remain visible. Refuse existing key or key already referenced in scoped Core report (including missing AK60-6). This is scoped namespace review, not a guarantee all arbitrary extension references are covered.

## Projection

Eleven initial legacy scalar rules only, all 50 ontology quantities have explicit supported-rule or sidecar-only disposition. Check quantity/rating/target/axis, condition completeness, applicable electrical conventions, signed/rotary-to-rotary ratio semantics, canonical unit and decimal roundtrip into bounded legacy JSON number. Do not silently round or promote unknown, ranges, curves, competing/disputed claims, irrelevant conditions or other quantities. Selection is an operator proposal, never an authenticated approval. Known text context remains unverified. Context and source data are retained outside scalar fields. No metadata guessing or manufactured defaults; no joint, HAL, dynamics, safety or calibration changes. Only new unused keys; no overwrite, patch application or production publication.

All assertions receive a disposition, original and normalized claim, selected field and reason when requested. Full source and model records, source byte verification status, dispute groups, plan/model/bundle/definition digests and full Core reports retained. If any selected value fails, withhold the entire patch. No auto-selection. No numerical values in the repository are claimed to represent real products. Float serialization uses exact decimal text roundtrip, not proof of exact IEEE binary representation; larger or higher-precision values are rejected. No projection of per-point uncertainty, curves, unsupported mappings or extensions.

Test the patch against a private temporary copy: insert only proposed entry, reserialize the library (comments removed **only in private copy**), reseal manifest using actual Core, re-review exact new root. Require unchanged scoped reference rows, findings, groups and review status; only library and manifest bytes change. Original source is never written. Result is detached fragment plus hypothetical root, not a persisted new robot revision, not a recipe for applying or trusting the patch. The open Core catalog fragment accepts objects but does not certify all actuator properties; owner and consumer acceptance remain HOLD. No CAL/EVOL hash migration or actuation permission.

## Test

```sh
ACT_CORE_REVIEW_CHECKOUT=/path/to/exact/core-01c python -m unittest -v test_projection.py
ACT_CORE_REVIEW_CHECKOUT=/path/to/exact/core-01c python -O -m unittest -v test_projection.py
```
The actual BHL historical reference remains REVIEW_REQUIRED (29 unresolved occurrences, two findings); this is not Paky-01 hardware. Tests exercise actual exact-root review, private reseal, all eleven positive scalar rules on a synthetic rotary model, preservation, rejected selections and pin mismatches. CLI prints detached review JSON only (source bytes optional through Python API). No signed approvals, persistent projection ledger, automatic migration, real consumer install or hardware testing.

Next: ACT-01C.2 Core-owner review of a separate consumer contract / sidecar and broader property projection; ACT-02 registry persistence can prepare independently but no publication until governance.
