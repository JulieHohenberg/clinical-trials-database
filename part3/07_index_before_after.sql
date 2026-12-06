-- Make a temporary copy with the same rows and no indexes (bc we alr have indexes on the original table)
CREATE TEMP TABLE intervention_index_demo AS
SELECT *
FROM intervention;

ANALYZE intervention_index_demo;

-- Before the index
EXPLAIN (ANALYZE)
SELECT *
FROM intervention_index_demo
WHERE nct_id = 'NCT00003599';

-- make the index
CREATE INDEX intervention_index_demo_nct_id
ON intervention_index_demo (nct_id);

-- After the index
EXPLAIN (ANALYZE)
SELECT *
FROM intervention_index_demo
WHERE nct_id = 'NCT00003599';

DROP TABLE intervention_index_demo;

-- Before the index: PostgreSQL used a sequential scan and checked all 1,186 rows to find two matches
-- After the index: it used an index scan to find the same two rows by trial ID
-- The temporary copy lets me compare plans without dropping a project index
