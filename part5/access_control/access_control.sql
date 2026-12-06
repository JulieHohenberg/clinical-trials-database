-- create permission groups that can be used with set role
CREATE ROLE analyst;
CREATE ROLE guest;

-- show trial counts without exposing the underlying rows
CREATE VIEW trial_status_summary AS
SELECT status, COUNT(*) AS trial_count
FROM trial
GROUP BY status;

-- the analyst can read and update trial rows
GRANT SELECT, UPDATE ON trial TO analyst;

-- both roles can read the summary
GRANT SELECT ON trial_status_summary TO analyst, guest;
