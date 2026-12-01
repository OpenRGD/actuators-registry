# From actuator datasheets to robot descriptions
## A documentary pilot on rating, scope and evidence preservation

**OpenRGD Research · ACT-RS-001 · v0.1.0 · manuscript date 1 December 2026**  
**Status:** open working-paper candidate; exploratory documentary study; not peer reviewed, not a normative OpenRGD specification.

### Abstract

Robot descriptions commonly reduce actuator information to a few scalar limits. Yet identical units do not establish identical physical meaning: ratings depend on duty, configuration, coordinate, electrical boundary and the source of a claim. This pilot asks whether a small purposive selection of real manufacturer declarations can expose concrete information-loss mechanisms during translation into robot descriptions. Six commercial subjects across four actuator classes are represented by 22 selected observation records from seven public manufacturer references. The accompanying deterministic analysis retains the source scope, rating, origin and operating context, demonstrates six deliberately lossy representations, and reproduces elementary ratios without interpreting them as physical performance. The study motivates a versioned nominal evidence model linked to the robot's local design, calibrated instance and independent execution authority. No hardware was tested and no manufacturer claim is independently validated.

**Keywords:** actuator ontology; robot description; electromechanical modeling; provenance; variable stiffness; embodied AI; digital twin.

### 1. Research question and scope

RQ-ACT-001: Which distinctions must survive when manufacturer-reported actuator characteristics become machine-readable nominal robot context? The exploratory proposition is that quantity name and SI unit alone cannot retain all the semantics needed for safe interpretation. A falsifying case for an individual proposed distinction would show that its removal is lossless under a defined consumer contract and scope, with evidence. We do not test whether a particular ontology improves robot task performance.

This is a convenience sample intentionally spanning two bare-motor winding variants, two geared modules, a smart servo and a variable-stiffness actuator. Selection follows engineering relevance, not statistical representativeness. It does not rank manufacturers, estimate market-wide error rates, or certify components.

### 2. Materials and method

We re-observed selected publicly accessible manufacturer HTML through indexed/cached text on 1 December 2026. Each record in [observations.json](observations.json) identifies the commercial subject, source, document section, reported unit and value shape, rating, reference boundary, known conditions and origin; missing context remains explicit where material. Source editions, original byte digests, hardware identity and complete test protocols are not independently established. The page observation date is not a vendor revision or an authenticated download timestamp. We deliberately exclude copies of manufacturer PDFs, CAD, images and full catalogs. This independently curated public example is not an export of the private laboratory, its holdout answers or internal database identifiers.

We compare the full documentary records with six deliberate transformations that remove a meaningful field (rating, target, paired voltage labels, configuration options, provenance of an estimate, or signed-coordinate origin). The accompanying Python analysis checks record linkage, authority flags, exact voltage-label pairing and the selected demonstrations; it calculates the two reported ratios using decimal arithmetic. The comparator is diagnostic and intentionally conservative: loss of a field is evidence of representational loss in the example, not proof of unsafe execution or performance improvement. No preregistration is claimed; the analysis follows earlier exploratory research.

### 3. Selected observations and results

| Subject | Selected declaration | Required distinction |
|---|---|---|
| maxon EC-i 40, 496660 | 18 V; 209 mNm; Kt 37.5 mNm/A; terminal R 0.233 ohm | Manufacturer explicitly defines the nominal torque as maximum continuous. Winding/current convention and measurement context matter. [S1] |
| maxon EC-i 40, 496661 | 36 V; 208 mNm; Kt 74.9 mNm/A; terminal R 0.84 ohm | A separate article with similar rated torque and different electrical constants; do not copy winding data. [S2] |
| CubeMars AK80-9 V3.0 KV100 | Peak 22 N.m; internal 9:1 reduction; board choice | Peak is not continuous; commercial driver configuration and internal gear boundary matter. [S3] |
| CubeMars AK60-6 V3.0 KV80 | Peak 9 N.m; internal 6:1 reduction; board choice | Same issue in a distinct module; do not infer installed gear or driver identity. [S4] |
| ROBOTIS XM430-W350-T/R | At 12 V: stall 4.1 N.m; no-load 46 rpm. T shop estimates continuous 0.82 N.m. | Stall, unloaded speed and a vendor estimate are different claims, not a simultaneous operating point. Shared manual is not exact T/R hardware identity. [S5, S6] |
| qbrobotics qbmove Advanced | Nominal torque 5.5 N.m; speed 5.5 rad/s; stiffness 0.5–83.5 N.m/rad; signed active angle ±180° | Nominal values and stiffness extrema are not a Cartesian workspace. Signed angle requires a reference; no safe limits inferred. [S7] |

Numbers are a limited factual selection, not complete specifications. Original units and discrete voltage pairs are retained in the dataset. Product descriptions and third-party media are not reproduced.

#### 3.1 Rating and origin

The maxon pages explicitly connect nominal torque to a continuous rating for those articles; that mapping must not be inferred for other manufacturers. ROBOTIS describes stall torque at defined voltages and separately discloses a continuous-rating estimate equal to 20% of stall torque. The arithmetic 0.82 / 4.1 = 0.2 (or 4.1 / 0.82 = 5) illustrates why the distinction is consequential. It is not a measured fivefold error, not a universal derating rule and not an independent duty-cycle test. At 12 V the no-load speed and stall torque refer to different states. A record containing just two scalars cannot establish a full torque-speed curve.

#### 3.2 Physical boundary and configuration

Terminal resistance need not equal a single phase resistance. A motor coefficient cannot be moved to a geared output or to a different current convention without supporting information. The two CubeMars listings offer a board-selection choice in addition to the named mechanical module. A commercial name is therefore insufficient to establish the installed controller, firmware, transmission chain or external joint coordinate.

#### 3.3 Observable position and compliance

The ROBOTIS manual documents position-register resets under several state transitions, including boot/reboot. Software state and single-turn sensing cannot establish an installed, calibrated absolute pose. Calibration and actual firmware are separate evidence.

For qbmove, the ratio of the two published stiffness endpoints is 83.5 / 0.5 = 167. This arithmetic describes only the ratio of reported range endpoints; it does not demonstrate achievable stiffness under every torque, speed or preload. A suitable future representation must accommodate coupled performance, internal and output coordinates, uncertainty and bounded constitutive-model evidence. The active signed rotation interval is also distinct from an unsigned travel magnitude. No fitted equation, interpolation or physical extrapolation is supplied by this pilot.

### 4. Implications for OpenRGD

Use three separate reference levels: nominal manufacturer/laboratory evidence; designed or configured robot (local mounting, reduction, controller and application limits); observed installed instance (identity, calibration, operating state and history). A fourth, independent safety/runtime decision determines whether a physical action is authorized.

The existing [candidate ontology v0.2](https://github.com/OpenRGD/actuators-registry/blob/fefb64f6b99cdff602b796b174a56426116bf6e9/contracts/actuator/v0.2.0/ontology-extension.json) and [Core crosswalk](https://github.com/OpenRGD/actuators-registry/blob/3b3fcb5e137dff75d2cf278155516f7ff439a291/docs/reviews/act-02b3b4b/core-crosswalk.json) distinguish model, conditional claims and consumer projection. The crosswalk covers 59 composed quantities and identifies 11 scalar preview rules for 9 distinct quantities; these are code/review scope counts, not empirical coverage of all hardware. The candidate binding is a proposal, not accepted Core authority. Preserve the exact model and evidence revision locally and record adoption/loss explicitly; do not look up the latest product data automatically while operating a robot.

### 5. Reproduction, limitations and next work

From this study directory, run `python3 check_study.py` and `python3 -m unittest -v test_study.py` (Python 3.10+ standard library). The computed result must equal [expected-results.json](expected-results.json). The checker verifies the exact curated input and documentary semantics, not vendor source authenticity. Changing a number or a semantic label requires a new reviewed dataset version. All intentionally lossy examples are diagnostic counterexamples to faithful serialization, not independent observations. A passing test does not certify truth, metrological uncertainty, source rights, physical applicability, safety or Harvester extraction accuracy.

Limitations: small purposive sample, no physical experiments, no original-source byte snapshots, no independent review of hardware identity or test conditions, possible page drift and conflicting editions. We make no claim of manufacturer defects. Private research and benchmark answers are not available in this release. Next stages: qualified source versions and explicit rights, richer coupled/electrothermal model representation, independent reference-frame and unit review with Core/CAL/EVOL, then predefined physical measurement studies with separate safety approval. No retrospective claim of preregistration.

### References

[S1] maxon EC-i 40 High Torque, article 496660. Specifications: values at nominal voltage; characteristics. https://www.maxongroup.com/maxon/view/product/motor/ecmotor/EC-i/496660 (text observed 2026-12-01; edition not established).

[S2] maxon EC-i 40 High Torque, article 496661. Specifications: values at nominal voltage; characteristics. https://www.maxongroup.com/maxon/view/product/motor/ecmotor/EC-i/496661?download=show (text observed 2026-12-01; edition not established).

[S3] CubeMars AK80-9 V3.0 KV100. Product description; core specifications; driver-board selection. https://www.cubemars.com/product/ak80-9-v3-0-robotic-actuator.html (text observed 2026-12-01; edition not established).

[S4] CubeMars AK60-6 V3.0 KV80. Product description; core specifications; driver-board selection. https://www.cubemars.com/product/ak60-6-v3-0-kv80-robotic-actuator.html (text observed 2026-12-01; edition not established).

[S5] ROBOTIS XM430-W350-T/R e-Manual. Specifications; Present Position(132); Operating Mode(11). https://emanual.robotis.com/docs/en/dxl/x/xm430-w350/ (text observed 2026-12-01; edition not established).

[S6] ROBOTIS America XM430-W350-T. Estimated rated torque disclosure; comparison table. https://robotis.us/products/dynamixel-xm430-w350-t?dxl1=XM430-W350-T&dxl2=XM430-W210-R (text observed 2026-12-01; edition not established).

[S7] qbrobotics qbmove Advanced. Product details and specifications. https://qbrobotics.com/product/qbmove-advanced/ (text observed 2026-12-01; edition not established).

Methodological context: [OpenRGD Research Methodology](https://openrgd.org/research/methodology), [FAIR Guiding Principles](https://doi.org/10.1038/sdata.2016.18).

**Suggested citation:** OpenRGD Research (2026), *From actuator datasheets to robot descriptions: a documentary pilot on rating, scope and evidence preservation*, ACT-RS-001, v0.1.0 working-paper candidate. Cite the exact public Git commit; no DOI or journal acceptance has been assigned.

**Availability and rights:** Public reading of this newly authored study, selected factual observations and diagnostic code. Existing repository terms apply to original contributed code; explicit publication/reuse licensing for research prose/data is an owner review item. No license to third-party source files or content is granted. All trademarks and source material remain with their respective owners; use the original links. This is not a blanket authorization to republish the historical research archive.
