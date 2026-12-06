import random
from urllib.parse import urlencode

from api import TRIALS, get_json

params = {
    "query.cond": "Non-Small Cell Lung Cancer",
    "filter.advanced": "AREA[StudyType]INTERVENTIONAL",
    "fields": "NCTId",
    "pageSize": 1000,
}
nct_ids = set()
while True:
    page = get_json(TRIALS + "?" + urlencode(params))
    for study in page.get("studies", []):
        nct_ids.add(study["protocolSection"]["identificationModule"]["nctId"])
    token = page.get("nextPageToken")
    # no token means we just read the last page
    if not token:
        break
    params["pageToken"] = token

# keep the old file if the api returns no studies
if not nct_ids:
    raise SystemExit("No trial IDs found.")

all_ids = sorted(nct_ids)
sample_size = min(500, len(all_ids))
# use a fixed seed so the same ids give the same sample
random.seed(42)
sample = random.sample(all_ids, sample_size)
sample.sort()

with open("trial_ids.txt", "w", encoding="utf-8") as file:
    for nct_id in sample:
        file.write(nct_id + "\n")

print(f"Saved {len(sample)} study IDs to trial_ids.txt")