-- Common table expression
WITH molecule_trial_counts AS ( -- get counts of different trials for each molecule
    SELECT intervention_molecule.chembl_id,
           COUNT(DISTINCT intervention.nct_id) AS trial_count
    FROM intervention_molecule
    INNER JOIN intervention
        ON intervention_molecule.intervention_id = intervention.intervention_id
    GROUP BY intervention_molecule.chembl_id
)

-- use molecule_trial_counts to display the trial count for each molecule with > 1 trial
SELECT molecule_trial_counts.chembl_id, molecule.preferred_name,
       molecule_trial_counts.trial_count
FROM molecule_trial_counts
INNER JOIN molecule
    ON molecule_trial_counts.chembl_id = molecule.chembl_id
WHERE molecule_trial_counts.trial_count > 1
ORDER BY molecule_trial_counts.trial_count DESC, molecule_trial_counts.chembl_id;

-- The CTE counts different trial IDs for each molecule, so repeat mentions within one trial count once
-- Carboplatin is the most common linked molecule in the result (with links across 47 trials)
