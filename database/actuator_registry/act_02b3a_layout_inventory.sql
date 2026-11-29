-- Read-only aggregate layout inventory. No stored row payloads leave this query.
WITH dataset_columns AS (
 SELECT d.id,d.dataset_name,d.expected_rows,d.imported_rows,d.import_status,
 d.metadata_jsonb->>'payload_encoding' encoding,
 CASE WHEN jsonb_typeof(d.metadata_jsonb->'columns')='array'
 THEN d.metadata_jsonb->'columns' ELSE '[]'::jsonb END cols
 FROM research_staging.datasets d
), layouts AS (
 SELECT x.*,jsonb_array_length(cols) width,
 (SELECT count(DISTINCT value) FROM jsonb_array_elements_text(cols)) unique_columns,
 (SELECT count(*) FROM jsonb_array_elements(cols) a(value)
 WHERE jsonb_typeof(value)<>'string' OR btrim(value#>>'{}')='') invalid_columns
 FROM dataset_columns x
)
SELECT l.dataset_name,l.encoding,l.width,l.unique_columns,l.invalid_columns,l.expected_rows,l.imported_rows,l.import_status,
 count(r.id) records,
 count(r.id) FILTER(WHERE CASE WHEN jsonb_typeof(r.payload_jsonb)='array'
 THEN jsonb_array_length(r.payload_jsonb)=l.width ELSE false END) shape_matches,
 count(r.id) FILTER(WHERE r.row_hash IS NULL OR btrim(r.row_hash)='') missing_hash,
 count(DISTINCT r.row_hash) distinct_hashes,
 count(r.id) FILTER(WHERE r.source_row_id IS NULL OR btrim(r.source_row_id)='') missing_source_id,
 count(r.id) FILTER(WHERE r.canonical_id IS NOT NULL) linked
FROM layouts l LEFT JOIN research_staging.records r ON r.dataset_id=l.id
GROUP BY l.id,l.dataset_name,l.encoding,l.width,l.unique_columns,l.invalid_columns,l.expected_rows,l.imported_rows,l.import_status
ORDER BY l.dataset_name,l.id;
