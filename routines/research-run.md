# Routine: research-run (Tuesday and Thursday)

**Schedule (D9, D10):** Tuesday and Thursday, 2:00 AM ET (suggested cron `CRON_TZ=America/New_York 7 2 * * 2,4`: 2:07 AM, off the busy :00 minute). Created **disabled** in Phase 0 step 12; the owner enables it.
**Sources for the routine:** this repo. **Connectors:** Google Sheets.

Follow `routines/_common.md`, then `CLAUDE.md`.

1. Do one research run exactly as `CLAUDE.md` §4 says: usage guard (§4.1), owner decisions (§4.2), verification backlog (§4.3), then the work units of each lane (§4.4–§4.8), up to `orgs_per_run` orgs split across the lanes in `config/run-budget.json` (D30).
2. Stop cleanly at any limit in `CLAUDE.md` §6. Every org is written as soon as it's researched, so a cut-off run loses nothing.
3. Finish with `CLAUDE.md` §4.9: Run Log row, commit and push changed config/knowledge files. **No weekly digest** on Tuesday/Thursday; send Telegram only if something blocks the agent.
4. Report: work units per lane, orgs researched / qualified / needs review / disqualified, contacts found, verified / corrected / failed, mailbox checks used, stop reason, problems.
