# Routine: research-run-saturday (research + weekly digest)

**Schedule (D9, D10):** Saturday, 2:00 AM ET (suggested cron `CRON_TZ=America/New_York 7 2 * * 6`). Created **disabled** in Phase 0 step 12; the owner enables it.
**Sources for the routine:** this repo. **Connectors:** Google Sheets.

Follow `routines/_common.md`, then `CLAUDE.md`.

1. Do one research run exactly as `routines/research-run.md` steps 1–2.
2. Before the end-of-run steps, build the **weekly digest** (`CLAUDE.md` §7) for the 7 days ending now:
   - counts from `Run Log` rows of this week (runs, stop reasons) and from `Organizations` rows with `last_run_id` from this week's runs (new verified orgs by tier, corrected, failed);
   - waiting for the owner: verified + `review_status = Pending` (the "Ready for review" view) and `fit_status = Needs review`;
   - work queue position (units done/total; each lane's current unit and county);
   - free email checks left: `python3 scripts/agent/email_check.py balances`;
   - notes: new pharmacy chains or competitors added to Suppression, sources that blocked the agent, anything the owner must decide.
   Write it to a scratch file and send it with `python3 scripts/agent/telegram_send.py <file>`. No contact names, emails or phones in the message.
3. Finish with `CLAUDE.md` §4.9 and report as `routines/research-run.md` step 4, plus "digest sent" (or why not).
