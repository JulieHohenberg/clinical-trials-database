import json
import re
from datetime import date
from decimal import Decimal
from functools import lru_cache
from time import perf_counter, sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import urlopen

from dotenv import dotenv_values
from sqlalchemy import MetaData, Table, create_engine, text
from sqlalchemy.dialects.postgresql import insert

# API addresses for trial and molecule data
TRIALS = "https://clinicaltrials.gov/api/v2/studies"
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data/"

# Keep these columns in the same order as the tuples in collect
TABLE_COLUMNS = {
    "trial": ("nct_id title status summary eligibility_criteria start_date "
              "start_date_precision start_date_type completion_date "
              "completion_date_precision completion_date_type enrollment_count "
              "enrollment_type minimum_age maximum_age"),
    "intervention": "intervention_id nct_id reported_name intervention_type",
    "molecule": "chembl_id preferred_name max_phase",
    "target": "target_chembl_id target_name target_type",
    "mechanism": (
        "mechanism_id chembl_id target_chembl_id mechanism_description action_type"
    ),
    "intervention_molecule": "intervention_id chembl_id match_method",
}

# Get JSON data and retry temporary errors up to three times -> also used in sample_trials.py
def get_json(url):
    for attempt in range(3): # try thrice
        try:
            with urlopen(url, timeout=30) as response:
                return json.load(response)
        except (TimeoutError, URLError) as error:
            # A bad URL will not get fixed by retrying
            if isinstance(error, HTTPError) and error.code not in {429, 500, 502, 503, 504}:
                raise
            if attempt == 2:
                raise
            print(f"API request failed ({error}). Retrying...", flush=True)
            # wait 1 second before the first retry and 2 before the second
            sleep(2 ** attempt)

# Get every page of ChEMBL results
def chembl_rows(endpoint, key, **params):
    rows = []
    url = CHEMBL + endpoint + ".json?" + urlencode(params)
    while url:
        page = get_json(url)
        rows.extend(page[key])
        next_page = page["page_meta"]["next"]
        # no next link means we just read the last page
        if not next_page:
            break
        # the next link can be just a path, so use the current url to fill in the rest
        url = urljoin(url, next_page)
    return rows

# Ignore case and punctuation when comparing drug names
def normalize(name):
    letters_and_numbers = []
    for character in name.casefold():
        if character.isalnum():
            letters_and_numbers.append(character)
    return "".join(letters_and_numbers)

# Reuse a lookup when the same drug appears in more than one trial
@lru_cache(maxsize=None)
def candidates(name):
    normalized = normalize(name)
    matches = {}
    if not normalized:
        return matches

    results = []
    # a trial might use another name for the same drug
    for field in ("pref_name__iexact", "molecule_synonyms__molecule_synonym__iexact"):
        # ** passes the chosen filter and drug name to the search
        results.extend(chembl_rows("molecule", "molecules", limit=100, **{field: name}))

    for molecule in results:
        names = [molecule["pref_name"]]
        for synonym in molecule["molecule_synonyms"]:
            names.append(synonym["molecule_synonym"])
        for candidate_name in names:
            if candidate_name and normalize(candidate_name) == normalized:
                # use the id so a name and a synonym don't count as two matches
                matches[molecule["molecule_chembl_id"]] = molecule
                break
    return matches

# Read the date, how exact it is, and its type
def parse_date(value):
    if not value:
        return None, None, None
    if not value.get("date"):
        # keep the date type if the api sent it without a date
        return None, None, value.get("type")
    raw = value["date"]
    precision = "day"
    if len(raw) == 7:
        # Use the first day as a placeholder and keep the month precision
        precision = "month"
        raw = raw + "-01"
    return date.fromisoformat(raw), precision, value.get("type")

# Convert an eligibility age to years
def age_in_years(value):
    if value is None:
        return None
    # Split the number from its unit -> ex: "6 months"
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s+(day|week|month|year)s?", value, re.IGNORECASE)
    if not match:
        raise ValueError(f"Unrecognized eligibility age: {value!r}")
    amount = Decimal(match.group(1))
    # Use an average year length that accounts for leap years
    factors = {
        "day": Decimal(1) / Decimal("365.25"),
        "week": Decimal(7) / Decimal("365.25"),
        "month": Decimal(1) / Decimal(12),
        "year": Decimal(1),
    }
    return amount * factors[match.group(2).lower()]

# Get trials, match their drugs, and collect related ChEMBL records
def collect(nct_ids, intervention_offset=0):
    rows = {}
    # Make an empty list for each table's rows
    for table in TABLE_COLUMNS:
        rows[table] = []
    molecules = {}
    targets = set()

    for study_number, nct_id in enumerate(nct_ids, start=1):
        # Trial details are grouped into sections in the response
        study = get_json(f"{TRIALS}/{nct_id}")["protocolSection"]
        status = study["statusModule"]
        enrollment = study.get("designModule", {}).get("enrollmentInfo", {})
        eligibility = study.get("eligibilityModule", {})

        start_date, start_precision, start_type = parse_date(status.get("startDateStruct"))
        end_date, end_precision, end_type = parse_date(status.get("completionDateStruct"))
        enrollment_count = enrollment.get("count")
        if enrollment_count is not None:
            enrollment_count = int(enrollment_count)

        # Put the values in the same order as the trial columns
        rows["trial"].append((
            nct_id, study["identificationModule"]["briefTitle"],
            status["overallStatus"],
            study.get("descriptionModule", {}).get("briefSummary"),
            eligibility.get("eligibilityCriteria"),
            start_date, start_precision, start_type,
            end_date, end_precision, end_type,
            enrollment_count,
            enrollment.get("type"), age_in_years(eligibility.get("minimumAge")),
            age_in_years(eligibility.get("maximumAge")),
        ))

        arms = study.get("armsInterventionsModule", {})
        interventions = arms.get("interventions", [])
        for intervention in interventions:
            # Start after the highest ID already in the database
            intervention_id = intervention_offset + len(rows["intervention"]) + 1
            name = intervention["name"]
            kind = intervention["type"]
            rows["intervention"].append((intervention_id, nct_id, name, kind))
            if kind not in {"DRUG", "BIOLOGICAL"}:
                continue

            # Only drug and biological interventions can match ChEMBL records
            try:
                matches = candidates(name)
                match_method = "reported_name"
                if not matches:
                    # Try up to five other names if the main name has no match
                    match_method = "alternate_name"
                    for alias in intervention.get("otherNames", [])[:5]:
                        matches = candidates(alias)
                        if len(matches) == 1:
                            break
            except OSError as error:
                raise RuntimeError(f"{nct_id}: lookup failed for {name}: {error}") from error

            if len(matches) == 1:
                # if more than one molecule matches, we can't tell which one the study used
                chembl_id = list(matches)[0]
                molecules[chembl_id] = matches[chembl_id]
                rows["intervention_molecule"].append((
                    intervention_id, chembl_id, match_method,
                ))
        # Print progress every 5 studies
        if study_number % 5 == 0:
            print(f"Processed {study_number}/{len(nct_ids)} study IDs", flush=True)

    # Get the mechanisms and targets for each matched molecule
    for chembl_id, molecule in molecules.items():
        rows["molecule"].append((chembl_id, molecule["pref_name"], molecule["max_phase"]))
        for mechanism in chembl_rows(
            "mechanism", "mechanisms", molecule_chembl_id=chembl_id, limit=100,
        ):
            target_id = mechanism["target_chembl_id"]
            # several mechanisms can share a target, so only get it once
            if target_id and target_id not in targets:
                target = get_json(f"{CHEMBL}target/{target_id}.json")
                rows["target"].append((target_id, target["pref_name"], target["target_type"]))
                targets.add(target_id)

            rows["mechanism"].append((
                mechanism["mec_id"], chembl_id, target_id,
                mechanism["mechanism_of_action"], mechanism["action_type"],
            ))

    return rows

# Keep the import steps together so we can stop early if there are no new trials
def main():
    config = dotenv_values(".env")
    database_url = config["DATABASE_URL"]

    with open("trial_ids.txt", encoding="utf-8") as file:
        file_text = file.read()

    nct_ids = file_text.split()

    engine = create_engine(database_url)
    # Lock the tables so two imports cannot choose the same IDs
    # if an insert fails, postgres rolls back the whole import
    with engine.begin() as connection:
        connection.execute(text("LOCK TABLE trial, intervention IN SHARE ROW EXCLUSIVE MODE"))
        result = connection.execute(text("SELECT nct_id FROM trial"))
        existing_ids = set(result.scalars())
        remaining_ids = []
        for nct_id in nct_ids:
            if nct_id not in existing_ids:
                remaining_ids.append(nct_id)
        print(f"Skipping {len(nct_ids) - len(remaining_ids)} existing trials", flush=True)
        if not remaining_ids:
            print("No new trials to import.")
            return

        # use the last id as our starting point, or 0 if the table is empty
        result = connection.execute(
            text("SELECT COALESCE(MAX(intervention_id), 0) FROM intervention")
        )
        offset = result.scalar_one()
        started = perf_counter()
        rows = collect(remaining_ids, offset)
        print(f"Collection: {perf_counter() - started:.2f} seconds", flush=True)
        metadata = MetaData()
        for table, values in rows.items():
            if not values:
                continue
            cols = TABLE_COLUMNS[table].split()
            # Pair each value with its column name before inserting the row
            records = []
            for value in values:
                records.append(dict(zip(cols, value)))
            target = Table(table, metadata, autoload_with=connection)
            statement = insert(target)
            if table in {"molecule", "target", "mechanism"}:
                # Skip these rows if they are already in the database
                statement = statement.on_conflict_do_nothing()
            started = perf_counter()
            # Add 500 rows at a time
            for start in range(0, len(records), 500):
                batch = records[start:start + 500]
                connection.execute(statement, batch)
            print(f"{table}: inserted {len(records)} attempted rows in {perf_counter() - started:.2f} seconds", flush=True)

    for table, values in rows.items():
        print(f"{table}: {len(values)} rows")

# sample_trials.py uses helpers from this file without loading the database
if __name__ == "__main__":
    main()
