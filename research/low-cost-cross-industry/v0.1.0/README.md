# Low-cost and cross-industry robotic actuation

**OpenRGD Research | ACT-RESEARCH-03A | exploratory documentary research brief | 2026-12-30**

Status: draft, not peer reviewed, not a normative standard, not a hardware test or an admitted registry dataset.

## 1. Research question

RQ-ACT-002 (proposed): Under what application-specific requirements can cross-industry components or low-cost manufacturing reduce the total cost of an installed robotic actuator relative to an integrated commercial alternative?

The hypothesis is conditional, not universal. A cheaper design is not an improvement if it cannot meet the same torque-speed-duty envelope, control, mounting, lifetime and safety requirements. A counterexample is an integrated actuator that meets the same requirements for less total integration cost.

## 2. Reuse and scope

Continue ACT-RS-001 on PR #17 at 2ccbbe87f2c2eea137bc194669d220d5075036f7. Reuse its separation of rating, boundary, configuration, provenance and operating conditions; the candidate ontology (#12), Core crosswalk (#14), Harvester reference (#15) and source qualification (#16) remain under their existing owner gates. Do not fork the ontology, invent canonical model identifiers, promote documentary observations to admitted models, or replicate private evidence. The extraction benchmark and the physical/techno-economic benchmark are separate questions. This brief is additive documentation only.

## 3. Discovery method

Purposive public-source discovery, observed 2026-12-30 via web retrieval of indexed manufacturer, distributor, project-author and paper abstract content; the Beurer one-page manufacturer specification was also visually reviewed. Exact source-byte digests and complete source revisions are not established. No source documents are redistributed. Values below are selected factual observations, not a representative market survey. Prices preserve source currency and scope; date of observation is not necessarily the date of the underlying quote. Stock, tax, shipping, import costs, warranty, actual orderability, hardware revision, test uncertainty and reuse rights remain unresolved unless explicitly stated. No purchases or hardware operations.

## 4. Initial evidence matrix

| Candidate / boundary | Price and scope (USD) | Selected physical declaration | Evidence / unresolved conditions |
|---|---:|---|---|
| RobStride EduLite 05, integrated | 80, manufacturer retail | 6 Nm advertised, rating unresolved | [S1]; educational positioning; continuous duty and exact configuration unknown |
| RobStride 00, integrated | 125, manufacturer retail | 14 Nm peak, 310 g, 10:1, dual magnetic encoders | [S2]; sustained torque, operating conditions unresolved |
| RobStride 01, integrated | 130, manufacturer retail | rated 6 Nm, peak 17 Nm, rated output power 170 W (+/-10%), 380 g, 7.75:1, rated 36 V | [S3]; rated is not independently established continuous; duty/thermal details needed |
| RobStride 02, integrated | 145, manufacturer retail | 17 Nm peak, 405 g, 7.75:1, dual magnetic encoders | [S4]; exact rated duty and revision unresolved |
| RobStride 04, integrated | 255, manufacturer retail | distributor reports rated 40 Nm, peak 120 Nm, rated output power 700 W (+/-10%), 1420 g, 9:1 | [S1,S5]; cross-source identity and operating conditions to qualify |
| CubeMars AK80-9 KV100, integrated listing | 479.90, storefront listing | 9 Nm rated, 390 rpm rated, 48 V | [S6]; selectable driver board and displayed sold-out status; price configuration unresolved |
| Pololu 4755, geared brushed DC motor + incremental encoder | 60.95 at one unit; 47.46/unit at 100 | 12 V; 100 rpm unloaded; 34 kgf cm extrapolated stall; recommended 10 kgf cm continuously applied load limit; 8 W at maximum recommended load; 210 g | [S7,S8]; gearbox load limit is not a measured motor continuous rating; drive and external joint support absent |
| Pololu 4745, geared brushed DC motor without encoder | 38.95 at one unit | 12 V; 100 rpm unloaded; 34 kgf cm extrapolated stall | [S9]; adjacent SKU, not a controlled encoder-cost experiment |
| Bosch FPG2, automotive window-drive family | unknown | 12 or 24 V, maximum torque 13.7 Nm; self-locking gearing, optional Hall sensor/electronics | [S10]; family-level maximum, no exact variant price, continuous torque, speed or duty established |
| Beurer MG 153, complete consumer device, item 643.10 | unknown in this study | adapter output 12 V, 2 A, 24 W; multiple massage heads and optional heating | [S11]; whole-device electrical supply boundary, not motor input or mechanical output; internal motor count, topology, torque and cost unknown |
| T-Motor MN5008 KV340, UAV bare motor | 89.99, manufacturer retail listing | winding designation KV340 | [S12]; no robot-joint torque claim or matching gearbox/controller included |
| ODrive S1, controller only | 149 at one unit; 139 at 1000 | 40 A continuous with heat spreader condition; single-axis BLDC/PMAC control | [S13]; thermal accessories and complete electrical integration not included |
| CARA 2.0, component pair | 18 TYI 5008 + 41 MKS XDrive Mini (59 total) | author reports 0.421 Nm measured bare-motor stall torque; 9:1 planetary design | [S14]; no complete joint cost from this pair; no sustained output torque inferred |
| CARA 1.0, component pair (historical) | 80 Eagle Power 8308 + 150 ODrive S1 (230 total) | author reports 1.67 Nm measured bare-motor stall torque | [S14]; author-reported historical costs/measurement, not same motor |
| Ironless QDD, printed prototype | approximately 70 including controller (40 without) | author reports 29.4 Nm holding torque | [S15]; no qualified continuous-duty or lifetime figure; BOM estimate not landed/assembled price |
| OpenQDD V1, printed prototype | 247, historical author build cost | 16.36 Nm peak holding torque, 935 g | [S16]; different boundary/date from Ironless; no sustained-duty equivalence |

Missing values are unknown, not zero. All price and performance entries are documentary; the project-author measurement claims are not independently reproduced. Table is a discovery set, not a ranking or a canonical catalog import.

## 5. Initial reproducible arithmetic and interpretation

- RobStride 01: 130 / 6 = 21.67 USD per declared rated Nm; 6 / 0.380 = 15.79 declared rated Nm/kg. These are nominal screening ratios, not continuous-duty test results or value rankings.
- Pololu 4755: using 1 kgf cm = 0.0980665 Nm, the recommended continuously applied gearbox load limit of 10 kgf cm is 0.980665 Nm; the extrapolated 34 kgf cm stall figure is 3.334261 Nm. Stall / load-limit = 3.4. Neither value independently establishes the motor's thermally sustainable torque at a given speed.
- Adjacent Pololu SKUs differ in retail price by 60.95 - 38.95 = 22 USD; this is a retail configuration spread, not the manufacturing cost of an encoder. 4755's unit price at 100 is approximately 22.1% lower than the single-unit listing. Neither reveals OEM margins or production cost.
- CARA component-pair cost decreases by (230 - 59)/230 = 74.35%; the reported bare-motor stall-torque ratio is 0.421 / 1.67 = 25.21%. These paired observations demonstrate why cost reduction must not be mistaken for equal performance. Do not multiply motor stall torque by gear ratio to claim delivered joint torque.
- The Beurer adapter label bounds the nominal electrical supply rating of the whole appliance. It does not establish motor power, mechanical power, shaft torque or BOM. Investigate this question by safe, separately approved component identification and measurement rather than reverse inference from perceived force.
- Manufacturer-listed integrated solutions at 80–145 USD materially change the relevant reference set: compare against these before pursuing a custom 70–100 cost target. The threshold is a research target, not achieved cost or European checkout price.
- A 2022 research paper reports two 3D-printed/off-the-shelf QDD designs under 200 USD each, characterized electrically, mechanically and thermally [S17]. A 2019 paper investigates QDD for lower-cost manipulation [S18]. These are prior art and protocol leads, not proof our proposed prototype works.

## 6. Comparative method (proposal, not preregistered or executed)

Define separate application profiles BEFORE ranking: (A) slow/low-duty geared positioning, (B) compact force-controlled robotic joint, (C) dynamic load-bearing joint. Derive numerical requirements from the relevant robot design and load cases, not from advertised product maxima. For each profile record torque-speed points, duty cycle, operating voltage/current, ambient and temperature limits, travel, mass, envelope, axial/radial loads, control/feedback, backlash, backdrive torque, efficiency, service life and allowable failure modes. Missing critical parameters mean UNRESOLVED, not a pass. Compare only exact configurations that satisfy the same application requirements.

Cost boundary:
- acquisition price or itemized BOM (distinguish quote, project estimate and actual invoice);
- gearbox, output support/bearings, driver, sensor, thermal solution, harness, shared power/control allocation;
- fabrication, assembly, calibration, integration engineering, QA and expected maintenance; include amortization quantities and explicit labor rate;
- shipping, duties and tax treatment separately, with quantity, currency, exchange source and timestamp when converted;
- measured/observed lifetime and energy cost only where evidence exists; otherwise unknown.
Prevent double counting integrated parts. Compare purchase and build alternatives at equal output boundary and quantity. Report parts subtotal separately from installed cost and lifecycle cost. Mark incomplete cost estimates rather than treating missing line items as free.

Derived metrics: price per declared rated torque (screening only); installed cost per sustained output Nm at a defined operating point and temperature/duty; installed cost per mechanical watt at the same operating point; torque/power density with explicit mass/volume boundary; backlash, backdrive friction, positioning repeatability, bandwidth, efficiency, lifetime and serviceability measured separately. No global composite score until method, weights and missing-data behavior are reviewed. Keep raw rating context and separate source-reported, calculated, and independently measured values. No extrapolation across torque-speed-temperature domains.

## 7. Prioritized discovery shortlist (not procurement approval)

1. Integrated commercial reference: RobStride 01; add EduLite 05 as budget reference after exact rating qualification.
2. Slow geared reference: Pololu 4755; qualify controller and joint mounting costs.
3. Automotive transfer: Bosch FPG2 exact variant; obtain supplier quote, sensor and duty data; self-locking gearing may disqualify dynamic/backdrivable applications.
4. Consumer reverse-engineering: one documented massager assembly, starting with MG 153 if available; acquire/identify components and characterize safe low-voltage output on a separate enclosed fixture; do not operate on a person.
5. Printed/QDD route: Ironless QDD and CARA 2.0 as distinct design references; reconstruct complete BOM, revision, print process, thermal limits and controller behavior. Use published research designs [S17] as a methodological comparator.

Select the final physical sample only after source qualification, complete cost scope and an approved bench safety protocol. Lab work must be mechanically restrained, guarded, with independent power cutoff, electrical/current/thermal protection, calibrated measurement, defined abort criteria and operator supervision. No actuation authorized by this document.

## 8. Proposed next acceptance milestone

ACT-RESEARCH-03B: freeze application profiles and curate a first comparable documentary cohort (target 30 configurations, expandable only with evidence). Reuse canonical identity/quantity/provenance contracts; commercial observations are time-dependent and must not overwrite technical assertions. Deliver a source-linked, reproducible comparison with explicit missingness, scope and eligibility and a shortlist for quotation or lab qualification. Acceptance: independent review of variant linkage and units; matched operating/rating boundaries; independently recomputable costs/ratios; no unsupported continuous, performance, safety or admission claim. No numeric sample quota overrides evidence quality.

Publication proposal: RobotActuatorIndex.com is the discovery/catalog front door; ActuatorBenchmark.com initially points to its benchmark section. OpenRGD remains the common registry/standard; Italia Robotica promotes the research. Keep one underlying catalog and dataset, no DNS or publication changes in this research PR. Separate owner editorial and licensing approval, source reuse and public release checks remain required.

## References

All URLs observed on 2026-12-30 (source editions not established except document identifiers where stated).
- [S1] RobStride, product catalog: https://www.robstride.com/
- [S2] RobStride 00 manufacturer page: https://www.robstride.com/products/robStride00
- [S3] RobStride 01 manufacturer page: https://robstride.com/products/robStride01
- [S4] RobStride 02 manufacturer page: https://robstride.com/products/robStride02
- [S5] Seeed Studio, RobStride 04 product specification: https://www.seeedstudio.com/Robostride-04-Actuator-p-6775.html
- [S6] CubeMars store, AK80-9 KV100: https://store.cubemars.com/products/ak80-9
- [S7] Pololu 4755 specs: https://www.pololu.com/product/4755/specs
- [S8] Pololu 4755 overview and load recommendations: https://www.pololu.com/product/4755
- [S9] Pololu 4745: https://www.pololu.com/product/4745/resources
- [S10] Bosch Mobility, FPG2: https://www.bosch-mobility.com/en/solutions/actuators/window-lift-drive/
- [S11] Beurer MG 153 specification, document 643.10_MG153_2019-08-02_01_DS_EN_BEU, p. 1: https://pim.beurer.com/images/attribut/643.10_MG153_2019-08-02_01_DS_EN_BEU.pdf
- [S12] T-Motor MN5008 KV340: https://store.tmotor.com/product/mn5008-kv340-motor-antigravity-type.html
- [S13] ODrive S1 store: https://shop.odriverobotics.com/collections/motor-controllers/products/odrive-s1
- [S14] Aaed Musa, CARA 2.0 (component tables and author measurements): https://www.aaedmusa.com/projects/cara2
- [S15] Caden Kraft, Ironless Rotor Cycloidal Planetary Actuator: https://www.cadenkraft.com/ironless-cycloidal-planetary-actuator/ ; project repository https://github.com/javasoup/ironless-qdd-actuator
- [S16] Aaed Musa, OpenQDD V1: https://www.aaedmusa.com/projects/openqdd
- [S17] Urs et al., Design and Characterization of 3D Printed, Open-Source Actuators for Legged Locomotion (2022), abstract: https://arxiv.org/abs/2202.12395
- [S18] Gealy et al., Quasi-Direct Drive for Low-Cost Compliant Robotic Manipulation (2019), abstract: https://arxiv.org/abs/1904.03815

No claim of original-source authentication, representative sampling, independent physical measurement, validated extraction accuracy, canonical admission, certification, authorization, publication readiness or licensing clearance.
