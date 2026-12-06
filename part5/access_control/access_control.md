# Part 5: Access control

I gave the analyst permission to read and update trial rows. The guest can only read a summary that counts trials by status.

## Run the demo

Run the first command once to create the roles and view. If those already exist, start with the second command!

```sh
psql -X -d clinical_trials -v ON_ERROR_STOP=1 -f part5/access_control/access_control.sql
psql -X -d clinical_trials -a -f part5/access_control/demo_analyst.sql
psql -X -d clinical_trials -a -f part5/access_control/demo_guest.sql
```

## Analyst

The analyst read the trial row and updated its title. ROLLBACK restored the original title.

![Analyst reads and updates one trial](analyst_output.png)

## Guest

The guest could read the summary. PostgreSQL returned permission denied when the guest tried to read or update a trial row.

![Guest reads the summary and gets two permission errors](guest_output.png)

## HIPAA and GLBA

This database holds public study records and enrollment totals -> it contains no individual patient records or financial customer records.

HIPAA would be relevant if a covered organization used the database to store identifiable health information. GLBA concerns customer information held by covered financial institutions. [HHS HIPAA summary](https://www.hhs.gov/hipaa/for-professionals/privacy/laws-regulations/index.html) [FTC GLBA guidance](https://www.ftc.gov/business-guidance/resources/ftc-safeguards-rule-what-your-business-needs-know)
