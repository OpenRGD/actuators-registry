-- Exact same-import-run subject and source joins. Do not treat robot claims as component claims.
WITH decoded AS (
 SELECT d.dataset_name,d.import_run_id,r.id,
 (SELECT jsonb_object_agg(c.name,r.payload_jsonb->(c.ord-1)::int)
 FROM jsonb_array_elements_text(d.metadata_jsonb->'columns') WITH ORDINALITY c(name,ord)) fields
 FROM research_staging.records r JOIN research_staging.datasets d ON d.id=r.dataset_id
 WHERE d.dataset_name IN ('evidence_assertions','sources','robots')
 AND d.metadata_jsonb->>'payload_encoding'='positional_array_v1'
 AND CASE WHEN jsonb_typeof(r.payload_jsonb)='array' AND jsonb_typeof(d.metadata_jsonb->'columns')='array'
 THEN jsonb_array_length(r.payload_jsonb)=jsonb_array_length(d.metadata_jsonb->'columns') ELSE false END
 AND (SELECT count(DISTINCT c.name) FROM jsonb_array_elements_text(d.metadata_jsonb->'columns') c(name))
 =jsonb_array_length(d.metadata_jsonb->'columns')
), matches AS (
 SELECT x.id,(SELECT count(*) FROM decoded s WHERE s.dataset_name='sources' AND s.import_run_id=x.import_run_id
 AND s.fields->>'source_id'=x.fields->>'source_id') source_matches,
 (SELECT count(*) FROM decoded s WHERE s.dataset_name='robots' AND s.import_run_id=x.import_run_id
 AND s.fields->>'entity_id'=x.fields->>'subject_id') robot_matches
 FROM decoded x WHERE dataset_name='evidence_assertions'
)
SELECT count(*) assertions,count(*) FILTER(WHERE source_matches=1) unique_source,
 count(*) FILTER(WHERE robot_matches=1) unique_robot,
 count(*) FILTER(WHERE source_matches>1 OR robot_matches>1) ambiguous FROM matches;
