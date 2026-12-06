-- Left outer join
SELECT intervention.intervention_type,
       COUNT(DISTINCT intervention.intervention_id) AS total_interventions,
       COUNT(DISTINCT intervention_molecule.intervention_id) AS matched_interventions,
       COUNT(DISTINCT intervention.intervention_id) - COUNT(DISTINCT intervention_molecule.intervention_id) AS unmatched_interventions
FROM intervention
LEFT JOIN intervention_molecule
    ON intervention.intervention_id = intervention_molecule.intervention_id
WHERE intervention.intervention_type IN ('DRUG', 'BIOLOGICAL')
GROUP BY intervention.intervention_type
ORDER BY intervention.intervention_type;

-- The left join keeps drug and biological interventions even if they have no match
-- Counting distinct IDs gives 294 unmatched drug interventions and 40 unmatched biological interventions
