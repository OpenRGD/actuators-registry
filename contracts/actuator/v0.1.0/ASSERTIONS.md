# ACT-01B — Quantity Assertions, Conditions & Evidence

Candidate / non-normative / offline. Stacked on ACT-01A exact 3af4ac2ffa77c86fcfa74c10760d6faea0dc373f (PR #2). Reuses ACT-01A model reader, exact-byte model pin, ontology (50 quantities), strict parser and schema loader; no Core, CAL, EVOL, legacy field, fixture or A contract mutation.

## Bundle identity and boundaries

Separate immutable assertion bundle, detached exact JSON byte SHA-256 profile OPENRGD_ACTUATOR_ASSERTION_JSON_BYTES_SHA256_V0_1. Bind exact model bytes via A pin plus exact ontology and assertion-policy bytes. No new model identity, canonical source-tree hash, signatures, global uniqueness or revision/withdrawal ledger. Different bundle bytes yield different digest; no automatic update of a model or consumer. Assertion and source IDs are bundle-scoped. Candidate model and bundle data classes must match; synthetic sources/claims isolated. All publication, physical execution, rights, evidence and identity verification flags false. Not a Core accepted contract.

## Assertions

Every assertion binds a quantity, typed target (local declared model/coordinate/port/transmission/thermal location/interface), rating, origin, method and source locators. Scalar, inclusive range, sampled or claimed piecewise-linear curve. Unknown, not applicable, withheld carry reason and no value or operating conditions. No missing-to-zero coercion. Rating and target follow A vocabulary and explicit B policy; only known coordinate/energy semantics admitted for values, no guessed external extension. Ratio is like-coordinate only; screw lead is rotary input to linear output. Curve profile initially supports torque/angular speed and force/linear speed on the same axis, strict increasing x, no interpolation implementation or extrapolation permission. Values are decimal **strings**, not JSON floats, bounded; source value/unit preserved in original bundle. Derived normalized output uses fixed Decimal precision 64, explicit conversion table (exact decimal factors or explicitly labelled rounded pi factor); no dimensional guessing or unlisted conversion. Percent restricted to specified fraction quantities, fraction bounds, temperature offset vs uncertainty delta, selected nonnegative magnitudes and absolute pressure check. Signed coordinates are not automatically converted to magnitude. No derived power/torque/efficiency estimates, engineering safety ceilings, automatic compare or numeric rounding to display precision.

## Conditions and uncertainty

For a known claim require exactly the A condition keys, with typed known value or unknown/not_applicable/withheld plus reason. Structured values include measurement, supply port, local references, duration, equilibrium claim, typed enums and thermal endpoints; known temperature, pressure and voltage conditions require explicit temperature location, pressure basis and electrical basis respectively; free text preserved as opaque context. Context-only frequency and strain-rate use Hz and 1/s. A curve has varying speed instead of fixed speed condition. A continuous rating cannot claim a short duration instead of thermal equilibrium; peak cannot use equilibrium instead of duration. Missing context stays visible; condition completeness alone never proves comparability. Standard/expanded scalar uncertainty, expanded factor >=1; unknown/withheld/no uncertainty explicitly marked. Per-endpoint/point uncertainty and correlated errors not implemented; known uncertainty on non-scalars rejected, no inferred intervals.

## Sources and rights

Every assertion cites at least one declared source and locator; compatible source-type claim and method for independent/derived/estimated/simulation claims. Source origin is not review status. Source URI is a candidate HTTPS link (or isolated fixture URN); no retrieval, crawling, URL dereference, vendor identity or license certification. Optional SHA-256 digest; if bytes provided explicitly by caller, exact digest match is checked under aggregate bound, otherwise not_supplied. Unknown, link-only claimed, permission claimed, restricted and synthetic rights are documentary claims only; publication remains false even if bytes match. Do not include private or third-party documents in this public repository. No automatic rights clearance, source authentication, signature or measurement validity. Method text is not executed.

Competing known assertions retained independently with explicit dispute references; same quantity/target/rating grouping is for review, not proven comparability or statistical conflict. No winner, averaging, interpolation, default or automatic adoption. Cross-bundle conflict/index and governance are later steps.

## Run

From this directory:
```sh
python assertion_examples.py rotary --inspect
python assertion_examples.py fluidic --inspect
python assertion_examples.py linear --inspect
ACT_CORE_CHECKOUT=/path/to/pinned/core python -m unittest -v test_contract.py test_assertions.py
ACT_CORE_CHECKOUT=/path/to/pinned/core python -O -m unittest -v test_contract.py test_assertions.py
```
Synthetic fixtures assembled reproducibly from actual A model bytes, never real product claims. Need jsonschema==4.23.0 and Core's existing historical helper dependencies. No network or hardware in validator. Strict candidate validation is not proof of physical truth, completeness, authority, compatibility or safe motion. Resource limits are not a sandbox. ACT-01C will propose reviewed offline Core projection and loss report, no automatic assertion selection or alias inference. Public data, identity allocation, cross-bundle revision and rights governance remain HOLD.
