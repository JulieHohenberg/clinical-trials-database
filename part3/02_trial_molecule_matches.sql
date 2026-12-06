-- Inner join
SELECT trial.nct_id, trial.title, intervention.reported_name,
       molecule.chembl_id, molecule.preferred_name, intervention_molecule.match_method
FROM trial
INNER JOIN intervention
    ON trial.nct_id = intervention.nct_id
INNER JOIN intervention_molecule
    ON intervention.intervention_id = intervention_molecule.intervention_id
INNER JOIN molecule
    ON intervention_molecule.chembl_id = molecule.chembl_id
ORDER BY trial.nct_id, intervention.intervention_id, molecule.chembl_id;

-- The joins connect a trial's reported intervention name to its ChEMBL molecule (which holds more metadata about the molecule, such as its mechanism of action).
-- The result has 592 saved links and match_method tells us which kind of name was used (reported name or an alternate name)
