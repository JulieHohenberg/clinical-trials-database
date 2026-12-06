-- Window function
SELECT nct_id, title, status, enrollment_count,
       AVG(enrollment_count) OVER (PARTITION BY status) AS average_enrollment -- avg enrollment BY status (WINDOWS FUNC!)
FROM trial
WHERE enrollment_type = 'ACTUAL'
  AND enrollment_count IS NOT NULL
ORDER BY status, enrollment_count DESC, nct_id;

-- the average is calculated separately for each status using actual enrollment counts
-- each trial keeps its own row so we can compare its enrollment with the average for its status
