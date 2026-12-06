-- Single-table aggregation
SELECT status, COUNT(*) AS trial_count
FROM trial
GROUP BY status
ORDER BY trial_count DESC, status;

-- Grouping by status gives one row per status and counts the trials in each group
-- Completed is the largest group in this sample (with 186 trials) followed by unknown (with 83 trials)
