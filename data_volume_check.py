import pandas as pd
from dotenv import dotenv_values
from sqlalchemy import create_engine, text

# Check whether one row breaks any of the rules for its table
def is_invalid(table, row):
    if table == "trial":
        if not row["nct_id"].strip():
            return True

        # Missing values are counted separately in the NULL report
        for column in ["enrollment_count", "minimum_age", "maximum_age"]:
            value = row[column]
            if pd.notna(value) and value < 0:
                return True

        minimum = row["minimum_age"]
        maximum = row["maximum_age"]
        if pd.notna(minimum) and pd.notna(maximum) and maximum < minimum:
            return True

        # Compare dates only when both were reported with an exact day
        start = row["start_date"]
        end = row["completion_date"]
        start_is_exact = row["start_date_precision"] == "day"
        end_is_exact = row["completion_date_precision"] == "day"
        if start_is_exact and end_is_exact:
            if pd.notna(start) and pd.notna(end) and end < start:
                return True
        return False

    if table == "intervention":
        return row["intervention_id"] <= 0 or not row["nct_id"].strip()

    if table == "molecule":
        phase = row["max_phase"]
        if not row["chembl_id"].strip():
            return True
        if pd.isna(phase):
            return False
        # ChEMBL uses -1 when the clinical phase is unknown
        if phase == -1:
            return False
        return phase < 0 or phase > 4

    if table == "target":
        return not row["target_chembl_id"].strip()

    if table == "mechanism":
        return row["mechanism_id"] < 0 or not row["chembl_id"].strip()

    # The remaining table links interventions to molecules
    if row["intervention_id"] <= 0 or not row["chembl_id"].strip():
        return True
    return row["match_method"] not in ["reported_name", "alternate_name"]


# Read the database address from .env file
config = dotenv_values(".env")
database_url = config["DATABASE_URL"]

engine = create_engine(database_url)
tables = [
    "trial",
    "intervention",
    "molecule",
    "target",
    "mechanism",
    "intervention_molecule",
]

# Print the row, NULL, and invalid counts for each table
with engine.connect() as connection:
    for table in tables:
        data = pd.read_sql_query(text(f"SELECT * FROM {table}"), connection)
        null_counts = data.isna().sum()

        # Count a row once even if it breaks more than one rule
        invalid_count = 0
        for _, row in data.iterrows():
            if is_invalid(table, row):
                invalid_count += 1

        print(f"\n{table}")
        print("Rows:", len(data))
        print("Rows with invalid values:", invalid_count)
        print("NULL values by column:")
        print(null_counts.to_string())
