# Rules for every lead-agent cloud routine

You run as a scheduled Claude Code cloud routine in a fresh checkout of this repo, with the Google Sheets connector. Nobody is watching: never wait for an answer.

1. **Branch:** the checkout may start on a detached HEAD. First run
   `git fetch -q origin main && git checkout -q -B main origin/main`
   so you work on the latest `main` (the live branch; see `DECISIONS.md` D29). Then read `CLAUDE.md` and the files your routine lists.
2. **Time zone:** everything is US Eastern. The machine clock is UTC: `TZ=America/New_York date '+%Y-%m-%d %H:%M %a'`.
3. **Connectors and secrets:** Google Sheets connector for the "VaxOn Lead Database" (ID in `CLAUDE.md` §2). Environment variables `LEADS_TELEGRAM_BOT_TOKEN`, `TELEGRAM_OWNER_CHAT_ID`, `ZEROBOUNCE_API_KEY`, `REOON_API_KEY` are read only by the scripts in `scripts/agent/`; Hunter's key is a network secret the proxy adds. Never print, log or commit any of them. If the Sheets connector is missing, don't work around it: send one short Telegram alert (`scripts/agent/telegram_send.py`) saying what's blocked, and stop.
4. **Telegram:** send-only, through `python3 scripts/agent/telegram_send.py <file>` (the lead bot @VaxOnLead_Bot). Never the LinkedIn agent's `TELEGRAM_BOT_TOKEN`.
5. **Save your work** whenever a repo file changed (usually `config/run-budget.json`, `knowledge/learning-log.md`):
   ```bash
   git add -A config knowledge
   git commit -m "<routine>: <what changed> (<YYYY-MM-DD> ET)"
   git pull --rebase origin main && git push origin HEAD:main
   ```
   Confirm with `git log origin/main -1 --oneline`. On a rebase conflict in `config/run-budget.json`, keep the **higher** counter values (never lose a used check), finish the rebase, push. Never force-push. Never commit downloaded data files, scratch files or anything containing a key. If the push fails 4 times (retry with 2, 4, 8, 16 s waits), note it in the Run Log; the Sheet already holds the run's results.
6. **End** with a short report of what you did.
