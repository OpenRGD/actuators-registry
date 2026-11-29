-- ACT-02B.3B: private read-only normalization preview. Never expose as public RPC.
-- Rules are a candidate catalog mapping, not a second ACT validator.
WITH rules AS (
 SELECT * FROM jsonb_to_recordset(
 $rules$
[
  {
    "context": "root",
    "key": "control",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Control/feedback description; not a control profile.",
    "signed": false
  },
  {
    "context": "root",
    "key": "subfamilies",
    "route": "IDENTITY_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Family membership; no automatic model IDs.",
    "signed": false
  },
  {
    "context": "root",
    "key": "max_speed_up_to_m_s",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:linear_speed"
    ],
    "shape": "scalar",
    "source_unit": "m/s",
    "canonical_unit": "m/s",
    "factors": {
      "m/s": "1"
    },
    "rating_hint": "max",
    "scope_hint": "family_upper_bound",
    "note": "Family maximum; not a value for every variant.",
    "signed": false
  },
  {
    "context": "root",
    "key": "line_force_plus_thrust_over_kn",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "none",
    "source_unit": "kN",
    "canonical_unit": "N",
    "factors": {},
    "rating_hint": "strict_lower_bound",
    "scope_hint": "subfamily",
    "note": "Over is not a max/peak. kN->N is not in ACT-01B conversion policy; retain original.",
    "signed": false
  },
  {
    "context": "root",
    "key": "mech_extreme_dynamic_load_up_to_kn",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "none",
    "source_unit": "kN",
    "canonical_unit": "N",
    "factors": {},
    "rating_hint": "dynamic_load_upper_bound",
    "scope_hint": "subfamily",
    "note": "Dynamic load is not necessarily actuator thrust; kN conversion not yet in policy.",
    "signed": false
  },
  {
    "context": "root",
    "key": "feedback",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Feedback technology alternatives, not proof of installed encoder.",
    "signed": false
  },
  {
    "context": "root",
    "key": "power_range",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:mechanical_power",
      "rgd:input_power"
    ],
    "shape": "mixed_power_text",
    "source_unit": "W|kW",
    "canonical_unit": "W",
    "factors": {
      "W": "1",
      "kW": "1000"
    },
    "rating_hint": "family_range",
    "scope_hint": "family",
    "note": "Power boundary and variant unresolved; not operating range.",
    "signed": false
  },
  {
    "context": "root",
    "key": "stall_torque_range",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:torque"
    ],
    "shape": "torque_text",
    "source_unit": "N.m",
    "canonical_unit": "N.m",
    "factors": {
      "N.m": "1"
    },
    "rating_hint": "stall_family_range",
    "scope_hint": "family",
    "note": "Original Nm spelling retained; endpoints describe family variation, not operational envelope.",
    "signed": false
  },
  {
    "context": "root",
    "key": "max_speed_on_request_rpm",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:angular_speed"
    ],
    "shape": "scalar",
    "source_unit": "rpm",
    "canonical_unit": "rad/s",
    "factors": {
      "rpm": "0.1047197551196597746154214461093168"
    },
    "rating_hint": "max",
    "scope_hint": "on_request",
    "note": "Optional configuration; ACT-01B rounded-pi factor.",
    "signed": false
  },
  {
    "context": "root",
    "key": "standard_rated_speed_rpm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:angular_speed"
    ],
    "shape": "scalar",
    "source_unit": "rpm",
    "canonical_unit": "rad/s",
    "factors": {
      "rpm": "0.1047197551196597746154214461093168"
    },
    "rating_hint": "rated",
    "scope_hint": "family",
    "note": "Rated speed is not max/no-load; ACT rating gap.",
    "signed": false
  },
  {
    "context": "root",
    "key": "sizes_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:envelope_dimension"
    ],
    "shape": "vector",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "size_options",
    "scope_hint": "family",
    "note": "Size options; dimension and axis not specified.",
    "signed": false
  },
  {
    "context": "root",
    "key": "max_force_n",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "scalar",
    "source_unit": "N",
    "canonical_unit": "N",
    "factors": {
      "N": "1"
    },
    "rating_hint": "max",
    "scope_hint": "family_upper_bound",
    "note": "Max is not automatically peak or continuous.",
    "signed": false
  },
  {
    "context": "root",
    "key": "max_speed_m_s",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:linear_speed"
    ],
    "shape": "scalar",
    "source_unit": "m/s",
    "canonical_unit": "m/s",
    "factors": {
      "m/s": "1"
    },
    "rating_hint": "max",
    "scope_hint": "family_upper_bound",
    "note": "Variant and load conditions unknown.",
    "signed": false
  },
  {
    "context": "root",
    "key": "max_stroke_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:stroke"
    ],
    "shape": "scalar",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "maximum_travel",
    "scope_hint": "family_upper_bound",
    "note": "Do not synthesize lower endpoint or full range.",
    "signed": false
  },
  {
    "context": "root",
    "key": "screw_pitch_mm",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "range",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "family_range",
    "scope_hint": "family",
    "note": "Screw pitch is not necessarily lead per revolution; thread starts missing.",
    "signed": false
  },
  {
    "context": "root",
    "key": "stroke_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:stroke"
    ],
    "shape": "scalar",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "declared_stroke",
    "scope_hint": "gripper",
    "note": "Opening vs total/per-jaw stroke unresolved.",
    "signed": false
  },
  {
    "context": "root",
    "key": "payload_kg",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "scalar",
    "source_unit": "kg",
    "canonical_unit": "kg",
    "factors": {
      "kg": "1"
    },
    "rating_hint": "declared_payload",
    "scope_hint": "gripper",
    "note": "Payload is not mass of the actuator, nor force without a defined loading case.",
    "signed": false
  },
  {
    "context": "root",
    "key": "certification",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Documentary certification claim; scope, certifier and record need review.",
    "signed": false
  },
  {
    "context": "root",
    "key": "dof",
    "route": "STRUCTURAL_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Kinematic DOF is not count of motors.",
    "signed": false
  },
  {
    "context": "root",
    "key": "fingers",
    "route": "STRUCTURAL_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Morphological count, not output axis count.",
    "signed": false
  },
  {
    "context": "root",
    "key": "software",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Compatibility claim; not installation authority.",
    "signed": false
  },
  {
    "context": "root",
    "key": "actuation",
    "route": "STRUCTURAL_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Motor count and synergy are distinct structural concepts.",
    "signed": false
  },
  {
    "context": "root",
    "key": "weight_kg",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:mass"
    ],
    "shape": "scalar_or_range",
    "source_unit": "kg",
    "canonical_unit": "kg",
    "factors": {
      "kg": "1"
    },
    "rating_hint": "declared_mass",
    "scope_hint": "assembly_or_family",
    "note": "Assembly boundary and variant need review.",
    "signed": false
  },
  {
    "context": "root",
    "key": "protection",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Ingress protection classification, not temperature or safety envelope.",
    "signed": false
  },
  {
    "context": "root",
    "key": "closing_time_s",
    "route": "ONTOLOGY_GAP",
    "quantities": [
      "rgd:response_time"
    ],
    "shape": "scalar",
    "source_unit": "s",
    "canonical_unit": "s",
    "factors": {
      "s": "1"
    },
    "rating_hint": "closing_duration",
    "scope_hint": "gripper",
    "note": "Closing time needs stroke/load/start/end definitions; not generic response time.",
    "signed": false
  },
  {
    "context": "root",
    "key": "communications",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Communication claims; preserve alternatives, no verified bus binding.",
    "signed": false
  },
  {
    "context": "root",
    "key": "pinch_grasp_payload_kg",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "scalar",
    "source_unit": "kg",
    "canonical_unit": "kg",
    "factors": {
      "kg": "1"
    },
    "rating_hint": "grasp_payload",
    "scope_hint": "gripper",
    "note": "Grasp-mode payload distinct from actuator mass and gripping force.",
    "signed": false
  },
  {
    "context": "root",
    "key": "power_grasp_payload_kg",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "scalar",
    "source_unit": "kg",
    "canonical_unit": "kg",
    "factors": {
      "kg": "1"
    },
    "rating_hint": "grasp_payload",
    "scope_hint": "gripper",
    "note": "Grasp-mode payload distinct from actuator mass and gripping force.",
    "signed": false
  },
  {
    "context": "root",
    "key": "interfaces",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Interface descriptors; no verified mapping or installed hardware.",
    "signed": false
  },
  {
    "context": "root",
    "key": "rotation_deg",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:angular_travel"
    ],
    "shape": "range",
    "source_unit": "deg",
    "canonical_unit": "rad",
    "factors": {
      "deg": "0.01745329251994329576923690768488613"
    },
    "rating_hint": "range",
    "scope_hint": "named_product",
    "note": "Signed angle range; origin and mechanical plane unresolved.",
    "signed": true
  },
  {
    "context": "root",
    "key": "dimensions_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:envelope_dimension"
    ],
    "shape": "vector",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "extent_vector",
    "scope_hint": "assembly",
    "note": "Keep ordered vector without assigning x/y/z.",
    "signed": false
  },
  {
    "context": "root",
    "key": "nominal_torque_nm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:torque"
    ],
    "shape": "scalar",
    "source_unit": "N.m",
    "canonical_unit": "N.m",
    "factors": {
      "N.m": "1"
    },
    "rating_hint": "nominal",
    "scope_hint": "named_product",
    "note": "Nominal is not automatically continuous or peak; rating gap.",
    "signed": false
  },
  {
    "context": "root",
    "key": "nominal_voltage_v",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:voltage"
    ],
    "shape": "scalar",
    "source_unit": "V",
    "canonical_unit": "V",
    "factors": {
      "V": "1"
    },
    "rating_hint": "nominal",
    "scope_hint": "named_product",
    "note": "Supply/winding and AC/DC convention not stated.",
    "signed": false
  },
  {
    "context": "root",
    "key": "nominal_speed_rad_s",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:angular_speed"
    ],
    "shape": "scalar",
    "source_unit": "rad/s",
    "canonical_unit": "rad/s",
    "factors": {
      "rad/s": "1"
    },
    "rating_hint": "nominal",
    "scope_hint": "named_product",
    "note": "Nominal speed is not max/no-load; rating gap.",
    "signed": false
  },
  {
    "context": "root",
    "key": "variable_stiffness_nm_rad",
    "route": "QUANTITY_CANDIDATE",
    "quantities": [
      "rgd:rotary_stiffness"
    ],
    "shape": "range",
    "source_unit": "N.m/rad",
    "canonical_unit": "N.m/rad",
    "factors": {
      "N.m/rad": "1"
    },
    "rating_hint": "range",
    "scope_hint": "named_product",
    "note": "State, reference plane, temperature and load unknown.",
    "signed": false
  },
  {
    "context": "root",
    "key": "variant_examples",
    "route": "IDENTITY_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Retain whole array; expand each object by ordinal without merging.",
    "signed": false
  },
  {
    "context": "root",
    "key": "ip_class",
    "route": "ONTOLOGY_GAP",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Protection classification alternatives; not evidence of a specific variant.",
    "signed": false
  },
  {
    "context": "root",
    "key": "gripping_force_n",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "range",
    "source_unit": "N",
    "canonical_unit": "N",
    "factors": {
      "N": "1"
    },
    "rating_hint": "family_range",
    "scope_hint": "family",
    "note": "Total vs per-jaw and grasp geometry unknown; not peak/continuous.",
    "signed": false
  },
  {
    "context": "root",
    "key": "stroke_per_jaw_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:stroke"
    ],
    "shape": "range",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "family_range",
    "scope_hint": "family",
    "note": "Per-jaw travel; endpoints may be variant choices, not operating interval.",
    "signed": false
  },
  {
    "context": "root",
    "key": "maintenance_free_cycles_max",
    "route": "ONTOLOGY_GAP",
    "quantities": [
      "rgd:service_life_cycles"
    ],
    "shape": "scalar",
    "source_unit": "1",
    "canonical_unit": "1",
    "factors": {
      "1": "1"
    },
    "rating_hint": "maintenance_free_upper_bound",
    "scope_hint": "family",
    "note": "Maintenance interval is not lifetime/failure criterion.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "model",
    "route": "IDENTITY_REVIEW",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Variant label is a claim, not independently allocated model ID.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "interface",
    "route": "METADATA",
    "quantities": [],
    "shape": "none",
    "source_unit": null,
    "canonical_unit": null,
    "factors": {},
    "rating_hint": null,
    "scope_hint": "unresolved",
    "note": "Variant interface claim; protocol mapping requires review.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "voltage_v",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:voltage"
    ],
    "shape": "scalar",
    "source_unit": "V",
    "canonical_unit": "V",
    "factors": {
      "V": "1"
    },
    "rating_hint": "unspecified",
    "scope_hint": "variant",
    "note": "No nominal rating or AC/DC convention inferred.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "stroke_per_jaw_mm",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:stroke"
    ],
    "shape": "scalar",
    "source_unit": "mm",
    "canonical_unit": "m",
    "factors": {
      "mm": "0.001"
    },
    "rating_hint": "declared_per_jaw",
    "scope_hint": "variant",
    "note": "Keep per-jaw stroke; no doubling or inferred lower endpoint.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "gripping_force_min_n",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "scalar",
    "source_unit": "N",
    "canonical_unit": "N",
    "factors": {
      "N": "1"
    },
    "rating_hint": "min",
    "scope_hint": "variant",
    "note": "Keep each endpoint and variant; no peak/continuous or jaw convention inferred.",
    "signed": false
  },
  {
    "context": "variant",
    "key": "gripping_force_max_n",
    "route": "SEMANTIC_REVIEW",
    "quantities": [
      "rgd:force"
    ],
    "shape": "scalar",
    "source_unit": "N",
    "canonical_unit": "N",
    "factors": {
      "N": "1"
    },
    "rating_hint": "max",
    "scope_hint": "variant",
    "note": "Keep each endpoint and variant; no peak/continuous or jaw convention inferred.",
    "signed": false
  }
]
$rules$::jsonb
 ) AS r(context text,key text,route text,quantities jsonb,shape text,source_unit text,
        canonical_unit text,factors jsonb,rating_hint text,scope_hint text,note text,signed boolean)
), snapshots AS (
 SELECT p.id AS product_id,p.specs_jsonb,
 jsonb_build_object('product_id',p.id,'manufacturer_id',p.manufacturer_id,'manufacturer_name',o.name,
 'name',p.name,'slug',p.slug,'family',p.family,'component_type',p.component_type,
 'model_code',p.model_code,'status',p.status,'legacy_verified',p.is_verified,'product_url',p.product_url,
 'specs_jsonb',p.specs_jsonb,
 'sources',coalesce((SELECT jsonb_agg(jsonb_build_object('id',s.id,'url',s.source_url,'type',s.source_type,
 'scope',s.evidence_scope,'verified_at',s.verified_at) ORDER BY s.id)
 FROM catalog.component_product_sources s WHERE s.component_product_id=p.id),'[]'::jsonb),
 'capabilities',coalesce((SELECT jsonb_agg(jsonb_build_object('id',c.capability_id,'evidence_status',c.evidence_status,
 'source_url',c.source_url,'verified_at',c.verified_at) ORDER BY c.capability_id)
 FROM catalog.component_product_capabilities c WHERE c.component_product_id=p.id),'[]'::jsonb)) AS source_snapshot
 FROM catalog.component_products p LEFT JOIN catalog.organizations o ON o.id=p.manufacturer_id
), fields AS (
 SELECT s.product_id,'root'::text context,e.key,e.value raw_value,
 '/specs_jsonb/'||replace(replace(e.key,'~','~0'),'/','~1') AS pointer,
 NULL::bigint variant_ordinal,NULL::text variant_label
 FROM snapshots s CROSS JOIN LATERAL jsonb_each(CASE WHEN jsonb_typeof(s.specs_jsonb)='object' THEN s.specs_jsonb ELSE '{}'::jsonb END) e
 UNION ALL
 SELECT s.product_id,'variant',e.key,e.value,
 '/specs_jsonb/variant_examples/'||(v.ord-1)::text||'/'||replace(replace(e.key,'~','~0'),'/','~1'),
 v.ord-1,v.value->>'model'
 FROM snapshots s
 CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(s.specs_jsonb->'variant_examples')='array' THEN s.specs_jsonb->'variant_examples' ELSE '[]'::jsonb END) WITH ORDINALITY v(value,ord)
 CROSS JOIN LATERAL jsonb_each(CASE WHEN jsonb_typeof(v.value)='object' THEN v.value ELSE '{}'::jsonb END) e
), mapped AS (
 SELECT f.*,r.route,r.quantities,r.shape,r.source_unit,r.canonical_unit,r.factors,r.rating_hint,r.scope_hint,r.note,r.signed,
 CASE WHEN r.shape='torque_text' AND jsonb_typeof(f.raw_value)='string'
 THEN regexp_match(f.raw_value#>>'{}','^([0-9]{1,24}(?:[.][0-9]{1,24})?)[[:space:]]*[–-][[:space:]]*([0-9]{1,24}(?:[.][0-9]{1,24})?)[[:space:]]*Nm$')
 WHEN r.shape='mixed_power_text' AND jsonb_typeof(f.raw_value)='string'
 THEN regexp_match(f.raw_value#>>'{}','^([0-9]{1,24}(?:[.][0-9]{1,24})?)[[:space:]]*(W|kW)[[:space:]]*[–-][[:space:]]*([0-9]{1,24}(?:[.][0-9]{1,24})?)[[:space:]]*(W|kW)$')
 END AS text_parts
 FROM fields f LEFT JOIN rules r ON r.context=f.context AND r.key=f.key
), extracted AS (
 SELECT m.*,
 CASE
 WHEN shape IN ('scalar','scalar_or_range') AND jsonb_typeof(raw_value)='number'
 THEN jsonb_build_array(jsonb_build_object('value',raw_value#>>'{}','unit',source_unit))
 WHEN shape IN ('range','scalar_or_range') AND jsonb_typeof(raw_value)='object'
 AND raw_value ?& ARRAY['min','max'] AND raw_value-ARRAY['min','max']='{}'::jsonb
 AND jsonb_typeof(raw_value->'min')='number' AND jsonb_typeof(raw_value->'max')='number'
 THEN jsonb_build_array(jsonb_build_object('value',raw_value->>'min','unit',source_unit),
 jsonb_build_object('value',raw_value->>'max','unit',source_unit))
 WHEN shape='vector' AND jsonb_typeof(raw_value)='array' THEN
 CASE WHEN jsonb_array_length(raw_value) BETWEEN 1 AND 64 AND NOT EXISTS(
 SELECT 1 FROM jsonb_array_elements(raw_value) v WHERE jsonb_typeof(v)<>'number')
 THEN (SELECT jsonb_agg(jsonb_build_object('value',v.value#>>'{}','unit',source_unit) ORDER BY v.ord)
 FROM jsonb_array_elements(raw_value) WITH ORDINALITY v(value,ord)) END
 WHEN shape='torque_text' AND text_parts IS NOT NULL
 THEN jsonb_build_array(jsonb_build_object('value',text_parts[1],'unit','N.m'),jsonb_build_object('value',text_parts[2],'unit','N.m'))
 WHEN shape='mixed_power_text' AND text_parts IS NOT NULL
 THEN jsonb_build_array(jsonb_build_object('value',text_parts[1],'unit',text_parts[2]),jsonb_build_object('value',text_parts[3],'unit',text_parts[4]))
 END AS source_samples
 FROM mapped m
), converted AS (
 SELECT e.*,c.vals,c.valid,
 CASE WHEN e.shape IN ('range','torque_text','mixed_power_text') OR (e.shape='scalar_or_range' AND jsonb_typeof(e.raw_value)='object')
 THEN 'ordered_endpoints' WHEN e.shape='vector' THEN 'ordered_values' ELSE 'scalar' END sample_kind
 FROM extracted e LEFT JOIN LATERAL (
 SELECT jsonb_agg(trim_scale(n)::text ORDER BY ord) AS vals,
 coalesce(bool_and(n IS NOT NULL),false) AND count(*)>0 AS valid
 FROM (
 SELECT v.ord,CASE
 WHEN v.value->>'value' ~ '^-?[0-9]{1,24}([.][0-9]{1,24})?$'
 AND e.factors ? (v.value->>'unit')
 THEN CASE WHEN e.signed OR (v.value->>'value')::numeric>=0
 THEN (v.value->>'value')::numeric * (e.factors->>(v.value->>'unit'))::numeric END
 END AS n
 FROM jsonb_array_elements(coalesce(e.source_samples,'[]'::jsonb)) WITH ORDINALITY v(value,ord)
 ) numbers
 ) c ON true
), final_fields AS (
 SELECT product_id,pointer,jsonb_build_object(
 'pointer',pointer,'context',context,'variant_ordinal',variant_ordinal,'variant_label_claim',variant_label,
 'raw_value',raw_value,'route',coalesce(route,'UNCLASSIFIED_REVIEW'),
 'quantity_candidates',coalesce(quantities,'[]'::jsonb),'rating_hint',rating_hint,'scope_hint',scope_hint,
 'source_unit_hint',source_unit,'canonical_unit_hint',canonical_unit,'note',coalesce(note,'No mapping; retain for review.'),
 'numeric_state',CASE WHEN shape IS NULL OR shape='none' THEN 'PRESERVED_ONLY'
 WHEN NOT valid THEN 'VALUE_SHAPE_REVIEW'
 WHEN sample_kind='ordered_endpoints' AND (vals->>0)::numeric>(vals->>1)::numeric THEN 'VALUE_SHAPE_REVIEW'
 ELSE 'UNIT_PREVIEW_ONLY' END,
 'numeric_preview',CASE WHEN valid AND (sample_kind<>'ordered_endpoints' OR (vals->>0)::numeric<=(vals->>1)::numeric)
 THEN jsonb_build_object('kind',sample_kind,'source_samples',source_samples,'values',vals,'unit',canonical_unit,
 'conversion_profile',CASE WHEN source_unit IN ('rpm','deg') THEN 'ACT-01B_ROUNDED_PI' ELSE 'EXACT_DECIMAL_UNIT_PREVIEW' END) END,
 'source_binding','catalog_product_context_only','source_locator_verified',false,'conditions_verified',false,
 'act_assertion_admissible',false) AS field_report
 FROM converted
)
SELECT s.product_id::text AS catalog_product_id,
 jsonb_build_object('state','NORMALIZATION_PREVIEW_ONLY','source_snapshot',s.source_snapshot,
 'source_snapshot_digest_profile','ACT_CATALOG_SELECTED_JSONB_TEXT_SHA256_V0_1',
 'source_snapshot_digest','sha256:'||encode(sha256(convert_to(s.source_snapshot::text,'UTF8')),'hex'),
 'identity_scope','model_or_family_unresolved',
 'spec_status',CASE WHEN jsonb_typeof(s.specs_jsonb)='object' THEN CASE WHEN s.specs_jsonb='{}'::jsonb THEN 'NO_SPECS' ELSE 'REVIEW_REQUIRED' END ELSE 'INVALID_OR_MISSING_SPECS' END,
 'variant_layout_review',CASE WHEN s.specs_jsonb ? 'variant_examples' THEN
 CASE WHEN jsonb_typeof(s.specs_jsonb->'variant_examples')='array' THEN
 CASE WHEN jsonb_array_length(s.specs_jsonb->'variant_examples')>0 AND NOT EXISTS(
 SELECT 1 FROM jsonb_array_elements(s.specs_jsonb->'variant_examples') v
 WHERE jsonb_typeof(v)<>'object' OR jsonb_typeof(v->'model') IS DISTINCT FROM 'string' OR btrim(v->>'model')='') THEN 'VARIANT_CLAIMS_ONLY' ELSE 'MALFORMED_VARIANT_LAYOUT' END
 ELSE 'MALFORMED_VARIANT_LAYOUT' END ELSE 'NOT_DECLARED' END,
 'fields',coalesce((SELECT jsonb_agg(f.field_report ORDER BY f.pointer) FROM final_fields f WHERE f.product_id=s.product_id),'[]'::jsonb),
 'identity_verified',false,'evidence_verified',false,'rights_verified',false,
 'admission_authorized',false,'publication_authorized',false,'physical_execution_authorized',false) AS report
FROM snapshots s ORDER BY s.product_id;
