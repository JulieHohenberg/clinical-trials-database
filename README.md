# Clinical Trials Database
Final project for Database Systems and Data Preparation, Fall 2026, with Dr. Arun Sharma.

This project links drug and biological interventions from ClinicalTrials.gov to molecules, mechanisms of action, and targets from ChEMBL. Trial records include the eligibility criteria as reported by ClinicalTrials.gov.

## Database diagram

```mermaid
flowchart LR
    TRIAL["TRIAL
    Source: ClinicalTrials.gov
    nct_id (PK)
    title
    status
    summary
    eligibility_criteria
    start_date
    start_date_precision
    start_date_type
    completion_date
    completion_date_precision
    completion_date_type
    enrollment_count
    enrollment_type
    minimum_age
    maximum_age"] ---|one to zero or more| INTERVENTION["INTERVENTION
    Source: ClinicalTrials.gov
    intervention_id (PK)
    nct_id (FK)
    reported_name
    intervention_type"]
    INTERVENTION ---|one to zero or more| INTERVENTION_MOLECULE["INTERVENTION_MOLECULE
    Source: our matching to link clinical trial to ChEMBL
    intervention_id (PK, FK)
    chembl_id (PK, FK)
    match_method"]
    INTERVENTION_MOLECULE ---|zero or more to one| MOLECULE["MOLECULE
    Source: ChEMBL
    chembl_id (PK)
    preferred_name
    max_phase"]
    MOLECULE ---|one to zero or more| MECHANISM["MECHANISM
    Source: ChEMBL
    mechanism_id (PK)
    chembl_id (FK)
    target_chembl_id (FK)
    mechanism_description
    action_type"]
    MECHANISM ---|zero or more to zero or one| TARGET["TARGET
    Source: ChEMBL
    target_chembl_id (PK)
    target_name
    target_type"]
```

NOTE: The diagram shows what the database allows: one intervention can link to multiple molecules, and one molecule can link to multiple interventions. For this proof of concept, the importer (api.py) saves a link only when a name lookup finds exactly one molecule. Importing more molecules could mean looking up more mechanisms and targets in ChEMBL, which could make the import take longer. When I tried this it took way too long, so for this POC, there aren't multiple molecules per intervention loaded, even though that COULD happen in theory.

## Table columns

### trial

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `nct_id` | `text` | Study identifier. | ClinicalTrials.gov |
| `title` | `text` | Brief study title. | ClinicalTrials.gov |
| `status` | `text` | Overall study status. | ClinicalTrials.gov |
| `summary` | `text` | Brief description of the study. | ClinicalTrials.gov |
| `eligibility_criteria` | `text` | Criteria for participating in the study. | ClinicalTrials.gov |
| `start_date` | `date` | Date the study started or is expected to start. | ClinicalTrials.gov |
| `start_date_precision` | `text` | Whether the start date specifies a month or a day. | ClinicalTrials.gov |
| `start_date_type` | `text` | Whether the start date is actual or estimated. | ClinicalTrials.gov |
| `completion_date` | `date` | Date the study ended or is expected to end. | ClinicalTrials.gov |
| `completion_date_precision` | `text` | Whether the completion date specifies a month or a day. | ClinicalTrials.gov |
| `completion_date_type` | `text` | Whether the completion date is actual or estimated. | ClinicalTrials.gov |
| `enrollment_count` | `integer` | Number of participants enrolled or expected. | ClinicalTrials.gov |
| `enrollment_type` | `text` | Whether the enrollment count is actual or estimated. | ClinicalTrials.gov |
| `minimum_age` | `numeric` | Minimum age for participation, in years. | ClinicalTrials.gov |
| `maximum_age` | `numeric` | Maximum age for participation, in years. | ClinicalTrials.gov |

For dates reported only as a month, the stored date uses the first day as a placeholder; the precision column records `month`. Ages reported in days, weeks, or months are converted to years.

### intervention

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `intervention_id` | `integer` | Identifier assigned to this intervention during import. | This project |
| `nct_id` | `text` | Identifier of the study reporting the intervention. | ClinicalTrials.gov |
| `reported_name` | `text` | Intervention name reported by the study. | ClinicalTrials.gov |
| `intervention_type` | `text` | Type of intervention, such as drug or procedure. | ClinicalTrials.gov |

### molecule

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `chembl_id` | `text` | Molecule identifier. | ChEMBL |
| `preferred_name` | `text` | Preferred molecule name. | ChEMBL |
| `max_phase` | `numeric` | Highest clinical development phase recorded for the molecule. | ChEMBL |

### target

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `target_chembl_id` | `text` | Target identifier. | ChEMBL |
| `target_name` | `text` | Preferred target name. | ChEMBL |
| `target_type` | `text` | Type of target, such as a protein or nucleic acid. | ChEMBL |

### mechanism

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `mechanism_id` | `integer` | Mechanism record identifier. | ChEMBL |
| `chembl_id` | `text` | Identifier of the molecule with this mechanism. | ChEMBL |
| `target_chembl_id` | `text` | Identifier of the target, when provided. | ChEMBL |
| `mechanism_description` | `text` | Description of the molecule's mechanism of action. | ChEMBL |
| `action_type` | `text` | Type of action, such as inhibitor. | ChEMBL |

### intervention_molecule

| Column | Data type | Meaning | Source |
| --- | --- | --- | --- |
| `intervention_id` | `integer` | Identifier of the linked trial intervention. | This project |
| `chembl_id` | `text` | Identifier of the linked ChEMBL molecule. | ChEMBL |
| `match_method` | `text` | `reported_name` or `alternate_name`, indicating which type of trial name matched. | This project's matching process |

## Set up and load the database

PostgreSQL must be running. From the project folder, the database and tables can be created once:

```sh
createdb clinical_trials
psql -d clinical_trials -v ON_ERROR_STOP=1 -f schema.sql
```

The import packages can be installed in a Python virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pandas sqlalchemy psycopg2-binary python-dotenv
```

`sample_trials.py` randomly picks up to 500 interventional studies on non-small cell lung cancer from ClinicalTrials.gov using seed 42 and saves their IDs to `trial_ids.txt`.

The existing `trial_ids.txt` file is read from the project folder. Each NCT ID should be on its own line. A `.env` file must also be placed beside `api.py` with the database URL:

```dotenv
DATABASE_URL=postgresql+psycopg2:///clinical_trials
```

With the virtual environment active, the API data can be loaded into the tables:

```sh
python api.py
```

Collection time and the time taken to insert each table are printed during import. Inserts use batches of up to 500 rows; the printed counts are attempted rows and may include existing records skipped on conflict. The trial count can also be checked in PostgreSQL:

```sh
psql -d clinical_trials -c 'SELECT COUNT(*) FROM trial;'
```

The import skips trials already in the database and reuses existing molecule, target, and mechanism records. It does not refresh existing records.

## Data-volume sanity check

After loading the database, run `python data_volume_check.py` to see the row count, invalid row count, and NULL counts for each table.

## How matching works

The reported intervention name is checked against ChEMBL preferred names and synonyms using case-insensitive exact filters. If it returns zero candidates, the importer checks up to five alternate names from ClinicalTrials.gov and uses the first one that identifies exactly one ChEMBL molecule. All interventions are kept in the intervention table. Alternate names can refer to another part of a treatment, so those links may need review.

## Data sources

- [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/api)
- [ChEMBL API](https://www.ebi.ac.uk/chembl/api/data/docs)
