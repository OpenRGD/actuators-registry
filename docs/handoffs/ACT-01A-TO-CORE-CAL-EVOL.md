# HANDOFF — ACT-01A → Core / Foundation / CAL / EVOL

Status: candidate review only. Source baselines: Core afe1a831b950a4e6560f0285a0103fc4eaa343b7; CAL 4d53599776e2377f29776c9b84d94b2dcac7459d; EVOL C.5 45890504562f27e8f37b7df59ea1cdda552123cb (unmerged). ACT-00 preserved; ACT-01A proposes identity/structure and a vocabulary only.

## Core delta candidates (no spec changes yet)

| Existing Foundation | Gap / proposed additive semantics |
|---|---|
| actuation_library model catalog key | optional typed public model pin in a separate reviewed projection, exact local key and source-root context; never substitute existing key |
| scalar torque, force, speed and inertia | reference coordinate (rotor/integrated output), rating kind, conditions, uncertainty and evidence; retain legacy fields and consumer limits |
| electrical / dynamics fields | distinguish supply/winding, phase/line, RMS/peak/DC, Kt/Kv conventions; identify dimensions and conversion method |
| efficiency fields | fraction 0–1 vs old ambiguous pct labels, transmission vs whole assembly; do not rewrite historical values |
| thermal_properties | winding/housing/ambient/material locations, test cooling, transient vs equilibrium, thermal endpoints |
| soft_body_dynamics and soft_materials_library | fluid pressure reference and domain, flow, strain, stiffness, response, rest length; material ID remains independent; actual routing/mount/limits are local |
| mechanics | multi-coordinate and multi-domain output, cross-coordinate transmission lead, mass boundary, mount/interface/feedback capability, duty/response/repeatability/service life |

No generic robot component namespace is asserted. Preserve local `component_catalog_map` / `component_model_ref_str`, existing canonical source root, and all unresolved references. In particular EVOL C.1/C.5 explicitly selects local catalog namespace; it must NOT follow a public alias or query the Internet. Core projection must be an explicit reviewed versioned operation with provenance and loss reporting. Future accepted interface belongs to Core governance, requires producer/consumer conformance. No duplicate parser, source-root hash, or alternate model ownership.

CAL profile model_ref/model_sha256 and canonical source root are not the proposed Registry model ID or per-record byte digest. Never rewrite a profile or promote nominal data to physical evidence. EVOL slot model references and physical serial claims remain separate; no implicit mutation, installation or calibration validity from catalog resolution.

Please review proposed typed reference/quantity boundary during ACT-01B/C. No change to accepted spec, source hashes, release, runtime, hardware or other candidate branches requested in A.
