-- Create the summary once
CREATE MATERIALIZED VIEW intervention_type_summary AS
SELECT intervention_type, COUNT(*) AS intervention_count,
       COUNT(DISTINCT nct_id) AS trial_count
FROM intervention
GROUP BY intervention_type;

-- view it
SELECT intervention_type, intervention_count, trial_count
FROM intervention_type_summary
ORDER BY intervention_count DESC, intervention_type;

-- After a new import, run the refresh command to rebuild the saved counts: REFRESH MATERIALIZED VIEW intervention_type_summary

-- The view stores one row per intervention type so we can reuse the summary after each refresh
-- The drug row shows 846 interventions across 396 trials because a trial can report more than one drug
