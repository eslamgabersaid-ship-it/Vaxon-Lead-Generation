# OSHA ITA establishment data, North Carolina

`ita_300a_2025_nc.csv`: the North Carolina rows (14,225 sites) of OSHA's public Injury Tracking Application Form 300A summary data for calendar year 2025 (file `ITA_300A_Summary_Data_2025_through_08-31-2026.csv`, downloaded by the owner on 2026-12-15 from osha.gov/Establishment-Specific-Injury-and-Illness-Data). Injury counts are left out; only the columns the agent uses are kept.

Key column: `annual_average_employees` is that site's average headcount for the year. `establishment_type`: 1 = private, 2 = state government, 3 = local government.

Refresh once a year: the owner downloads the new file to Drive (osha.gov blocks the cloud container), and the agent rebuilds this file from it. See `DECISIONS.md` D21.
