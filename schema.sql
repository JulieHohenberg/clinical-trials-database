-- ClinicalTrials.gov studies and their eligibility criteria
CREATE TABLE trial (
    nct_id text PRIMARY KEY,
    title text,
    status text,
    summary text,
    eligibility_criteria text,
    start_date date,
    start_date_precision text,
    start_date_type text,
    completion_date date,
    completion_date_precision text,
    completion_date_type text,
    enrollment_count integer,
    enrollment_type text,
    minimum_age numeric,
    maximum_age numeric
);

-- treatments and other interventions reported by ClinicalTrials.gov for each study
CREATE TABLE intervention (
    intervention_id integer PRIMARY KEY,
    nct_id text NOT NULL REFERENCES trial (nct_id),
    reported_name text,
    intervention_type text
);

-- ChEMBL molecules matched to reported interventions
CREATE TABLE molecule (
    chembl_id text PRIMARY KEY,
    preferred_name text,
    max_phase numeric
);

-- ChEMBL biological targets associated with the matched molecules
CREATE TABLE target (
    target_chembl_id text PRIMARY KEY,
    target_name text,
    target_type text
);

-- ChEMBL descriptions of how molecules act on their targets
CREATE TABLE mechanism (
    mechanism_id integer PRIMARY KEY,
    chembl_id text NOT NULL REFERENCES molecule (chembl_id),
    target_chembl_id text REFERENCES target (target_chembl_id),
    mechanism_description text,
    action_type text
);

-- lINKS!!! between trial interventions and ChEMBL molecules
-- match_method records whether the reported name or an alternate name matched
CREATE TABLE intervention_molecule (
    intervention_id integer REFERENCES intervention (intervention_id),
    chembl_id text REFERENCES molecule (chembl_id),
    match_method text NOT NULL, -- "reported" or "alternate" (for which name used -> alternate require review)
    PRIMARY KEY (intervention_id, chembl_id)
);

-- find interventions for a trial
CREATE INDEX index_intervention_nct_id
ON intervention(nct_id);

-- Find mechanisms for a molecule
CREATE INDEX index_mechanism_chembl_id
ON mechanism(chembl_id);

-- find trials by the drug name reported in the trial
CREATE INDEX index_intervention_reported_name
ON intervention(reported_name);
