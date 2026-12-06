SET ROLE analyst;
SELECT current_user;

SELECT nct_id, status
FROM trial
WHERE nct_id = 'NCT00003599';

-- start a transaction so we can try an update without keeping the new title
BEGIN;

UPDATE trial
SET title = 'Temporary title for permissions demo'
WHERE nct_id = 'NCT00003599';

-- read the new title before undoing the update
SELECT nct_id, title
FROM trial
WHERE nct_id = 'NCT00003599';

-- put the original title back
ROLLBACK;
RESET ROLE;
