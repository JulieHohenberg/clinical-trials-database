-- add a column for the study duration in days
ALTER TABLE trial
ADD COLUMN duration_days integer;

-- calculate + add duration_days col
UPDATE trial
SET duration_days = completion_date - start_date
WHERE start_date_type = 'ACTUAL'
  AND completion_date_type = 'ACTUAL'
  AND start_date_precision = 'day'
  AND completion_date_precision = 'day'
  AND completion_date >= start_date;

-- display it
SELECT nct_id, duration_days
FROM trial
WHERE duration_days IS NOT NULL
ORDER BY duration_days DESC;

-- subtracting the start date from the completion date = the duration in days of the trial !
-- 130 trials had actual dates with exact days in the right order, so their duration could be calculated
