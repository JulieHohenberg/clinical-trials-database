SET ROLE guest;
SELECT current_user;

SELECT status, trial_count
FROM trial_status_summary
ORDER BY trial_count DESC, status;

-- both queries below should fail because the guest only has access to the view
SELECT nct_id, status
FROM trial
WHERE nct_id = 'NCT00003599';

-- try the same update as the analyst and expect permission denied
BEGIN;

UPDATE trial
SET title = 'Temporary title for permissions demo'
WHERE nct_id = 'NCT00003599';

-- undo the update if the guest was accidentally given write access
ROLLBACK;
RESET ROLE;
