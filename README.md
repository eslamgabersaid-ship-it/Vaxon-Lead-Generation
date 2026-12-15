# VaxOn Lead Generation Agent

An AI agent that finds eligible organizations, identifies their decision-makers, verifies contact details, and stores the results in Google Sheets.

## Status
Plan approved 2026-12-14. Phase 0 steps 1–8 done (2026-12-15): Sheet, suppression, work queue and the agent itself. Next: test set and accuracy run (steps 9–10). No scheduled runs yet.

## Agent files
- [`CLAUDE.md`](CLAUDE.md): the agent's operating instructions for every run.
- [`.claude/agents/`](.claude/agents/): the `researcher` and `verifier` sub-agents.
- [`routines/`](routines/): prompts for the scheduled cloud routines (created in step 12).
- [`config/`](config/): zones, segments, role map, scoring, run budget, suppression patterns.
- [`scripts/agent/`](scripts/agent/): helper scripts (OSHA candidates, geocoding, email checks, scoring, Telegram).

## Documents
- [`docs/01-system-proposal.md`](docs/01-system-proposal.md): architecture, tech stack, research workflow, Sheets schema, roadmap, risks, and interview questions.
- [`docs/02-requirements.md`](docs/02-requirements.md): eligibility rules, decision-maker roles and constraints, from the owner interview.
- [`docs/03-workflow.md`](docs/03-workflow.md): workflow flowcharts and run schedule (awaiting approval).
- [`docs/04-data-model.md`](docs/04-data-model.md): organization categories, Google Sheet tabs and columns, scoring (awaiting approval).
- [`docs/05-phase0-plan.md`](docs/05-phase0-plan.md): Phase 0 setup and accuracy-test checklist.
- [`docs/06-source-check.md`](docs/06-source-check.md): results of the free data source and email-check tier checks.
- [`DECISIONS.md`](DECISIONS.md): decision log (runtime, data sources, cadence) and open questions.
