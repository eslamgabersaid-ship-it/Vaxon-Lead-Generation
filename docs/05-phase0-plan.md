# Phase 0: Setup and accuracy test (approved 2026-12-14)

Goal: everything is in place, and the agent's accuracy is measured on a small test set, before any scheduled run is turned on.

| # | Step | Who | Needs |
|---|---|---|---|
| 1 | Send the link to the current Google Sheets CRM (read access for de-duplication). **Done 2026-12-14:** Brevo prospects sheet (D18); customer list loaded 2026-12-15 (D26) | **Owner** | — |
| 2 | ✅ **Done 2026-12-15 (D27):** bot @VaxOnLead_Bot ("VaxOn-LeadGen-Bot") created; token saved as the environment variable `LEADS_TELEGRAM_BOT_TOKEN`; test message delivered to the owner chat (`TELEGRAM_OWNER_CHAT_ID`) | **Owner** | Telegram app |
| 3 | ✅ Done 2026-12-14: see `06-source-check.md` | Claude | — |
| 4 | ✅ Tiers checked 2026-12-14 (`06-source-check.md` §2); sign-ups approved 2026-12-15 (D25). Owner signs up, then saves each API key through Claude's credential form | Claude, owner signs up | A vaxonus.com address |
| 5 | Create the "VaxOn Lead Database" spreadsheet: 8 tabs, columns, dropdowns, protected ranges, filter views (`04-data-model.md`). **Done 2026-12-15**, with the Brevo contacts imported (D19) | Claude via the Google Sheets connector | Step 1 (to copy the CRM's style) |
| 6 | Load suppression: competitors (from the LinkedIn agent's competitor file), **pharmacy chains** (D22) and existing customers from the CRM. ✅ **Done 2026-12-15 (D26):** 25 customers, 13 competitors, pharmacy chains and UPS | Claude | Steps 1, 5 |
| 7 | ✅ **Done 2026-12-15 (D28):** 147 Zone 1 units (7 segments × 21 counties) in the `Work Queue` tab; Zone 2 added by the agent later from `config/zones.json` | Claude | Step 5 |
| 8 | ✅ **Done 2026-12-15 (D29):** `CLAUDE.md`, `.claude/agents/researcher.md` and `verifier.md`, routine files in `routines/`, `config/` (role map, segments, scores, run budget, suppression patterns), helper scripts in `scripts/agent/`. Open questions Q28–Q32 answered (D30) | Claude | Steps 3–7 |
| 9 | **Test set:** about 30 orgs across all segments, researched by hand (Claude + owner spot-check), as the answer key. ✅ **Done 2026-12-16 (D31, D32):** `tests/test-set/`, 30 orgs; owner spot-check done | Claude, owner reviews | Step 5 |
| 10 | Run the agent on the test set in an interactive session; measure fit accuracy, correct decision-makers, verifier catch rate, usage per org. ✅ **Done 2026-12-16 (D34):** fit 83%, Primary DM 95%, verifier 12/12, ~66k tokens/org; `tests/test-set/results-step10.md` | Claude | Steps 8–9 |
| 11 | Owner reviews the results; adjust rules and prompts. **In progress:** owner answers applied (D34, D35); Sonnet re-check passed 2026-12-16 (D36: fit 90%, Primary DM 100%); owner's go for step 12 pending | **Owner** + Claude | Step 10 |
| 12 | Create the 3 cloud routines (Tue/Thu/Sat 2 AM ET research run, monthly maintenance), **disabled**; enable after the owner says go. **Created 2026-12-16 (D38), disabled, main agent on Sonnet.** Google Sheets connector added to all 3 by the owner; preflight fired 2026-12-16 (research-run task, read-only): repo `main`, sub-agent models, Sheet read, env vars, email balances, Telegram dry run all PASS. **Enabled 2026-12-16 on the owner's go** (first run Thu 2026-12-17 2:07 AM ET) | Claude, **owner approves enabling** | Step 11 |

**Pass bar for going live (from `01-system-proposal.md` §E):** ≥ 80% agreement with the test set on fit, ≥ 70% correct decision-maker for the primary role, and no fabricated facts found by the owner's spot-check.
