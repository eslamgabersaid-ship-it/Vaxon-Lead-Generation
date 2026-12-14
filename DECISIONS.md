# Lead Generation Agent: Architecture Decisions

A running log of decisions. Newest at the bottom. Requirements are in `docs/02-requirements.md`; the first full proposal is `docs/01-system-proposal.md`. Where the two differ, this log wins.

## D1. Run it like the other VaxOn agents: Claude Code cloud routines (2026-12-14)
The owner wants the lowest cost, ideally free. The LinkedIn and SEO agents already run as **Claude Code cloud routines** on the owner's Claude subscription, using claude.ai connectors and Telegram. This agent does the same:

| Part | Choice | Cost |
|---|---|---|
| Brain / runtime | Claude Code cloud routines (scheduled), on the existing subscription | $0 extra (uses plan usage limits) |
| Sub-agents | `researcher` (finds orgs + people) and `verifier` (independent fact-check), defined in `.claude/agents/` | $0 |
| Database | New Google Sheet "VaxOn Lead Database", written through the **Google Sheets connector** | $0 |
| State & knowledge | This repo (markdown + small CSV/JSON), committed by each run | $0 |
| Notifications / owner review | Daily Telegram digest from a **new, separate bot** (never the LinkedIn or SEO bot); detailed review happens in the Sheet | $0 |
| Geocoding / distance | US Census Geocoder (free, no key) + straight-line distance computed in code | $0 |
| Web research | Claude Code's built-in web search / fetch | $0 extra |

The Python + Claude API design in `01-system-proposal.md` §B stays as a **fallback** for if subscription limits become the bottleneck (estimated $20–60/mo at this volume using Claude Haiku 5.5 for bulk steps and Claude Opus 5.5 for judgment).

## D2. Structured public lists first, web search second (2026-12-14)
Free government and association datasets list most of the eligible organizations, often with size and even the administrator's name. The agent loads these first, then uses web research to fill gaps and find people.

| Segment | Free primary sources |
|---|---|
| Businesses | NC Commerce (LEAD) "Largest Employers" by county (quarterly, with employment-size bands); Virginia Employment Commission Community Profiles (top 50 employers per locality); SC Dept. of Employment & Workforce top employers by county; chamber of commerce member directories (Cary, Raleigh, Durham, Chapel Hill-Carrboro, Morrisville, Apex…); county economic-development "major employers" pages; RTP company directory |
| Private & charter schools | NC Division of Non-Public Education private school directory (with enrollment); NC DPI charter school list; NCES Private School Universe Survey; VA/SC equivalents |
| Colleges | IPEDS (enrollment, staff, coordinates); NC Community College System list |
| Senior living | NC DHHS Division of Health Service Regulation licensed facility lists (adult care homes, nursing homes: beds + administrator); CMS Care Compare provider data (beds, coordinates); VA/SC licensing lists |
| Government | NC League of Municipalities, NC Association of County Commissioners, state/federal agency office lists; city and county HR pages (public contact details) |

Each source's URL, terms and download format is checked in Phase 0 before we rely on it.

## D3. Contacts: published sources first, free-tier tools only for the best leads (2026-12-14)
1. The org's own website (staff directories, leadership pages; schools and governments often publish emails).
2. Public registries and filings (e.g., DHSR administrator names).
3. Email pattern inference + **free checks**: syntax, domain MX record, role-address detection. A full mailbox check (SMTP) isn't reliable for free from the cloud, so inferred emails are marked `pattern_inferred` and never `valid`.
4. Free-tier tools (Hunter, Apollo, Snov, Seamless), used by hand or by the agent within monthly free credits, **only for Tier A orgs**.
5. LinkedIn: **no automated scraping.** The agent adds a LinkedIn search link so the owner can check by hand.

## D4. Two-step verification (2026-12-14)
`researcher` writes rows with `verification_status = unverified`. `verifier` runs as a separate sub-agent and doesn't see the researcher's reasoning. It reopens every source URL, checks the quote is there, and confirms org ↔ person ↔ title ↔ location ↔ size ↔ distance. It sets `verified` / `corrected` / `failed` with a note. Only `verified` rows go into the owner's review view, and only owner-`approved` rows are exported for outreach.

## D5. Proposed cadence for zero cost (2026-12-14)
- **Build-out (Jan–Mar 2027):** one research routine each weekday, working on one *work unit* per run (e.g. "senior living, Wake County"), about 20–40 orgs. A verifier routine runs 2 hours later, then a Telegram digest. Order: Zone 1 finite segments (senior living → private/charter schools → colleges → municipalities → largest employers), then Zone 1 mid-size businesses, then Zone 2.
- **Maintenance (from Apr 2027):** weekly discovery of new orgs (new licenses, new employers), monthly re-check of contacts older than 90 days, quarterly refresh of the state employer lists.
- **Why this timing:** clinics run Sep–Nov and are booked 4–6 weeks ahead, so outreach should run about May–Aug. The Zone 1 database should be ready by about April 2027.
- **Matched to outreach capacity:** Brevo's 300 emails/day with a 3-email sequence is about 100 new contacts per weekday (about 33 orgs × 3 roles). Researching much faster than that would only build up contacts that go stale.

## D6. Schema changes to `01-system-proposal.md` §D (2026-12-14)
- Organizations: add `segment`, `zone` (1/2/out), `distance_miles`, `latitude`, `longitude`, `local_headcount`, `headcount_source`, `enrollment_or_beds`, `previous_onsite_clinic_evidence`, `existing_customer` (Y/N), `brevo_exported_at`.
- Contacts: `role_category` becomes **primary_dm / secondary_dm / influencer**; `email_status` adds `pattern_inferred`; add `linkedin_search_url`, `verified_by` (verifier / owner).
- Suppression: preloaded with competitors (from the LinkedIn agent's competitor file) and existing customers (from the owner's CRM sheet).

---

## Open questions (round 2)
- **Q1 Service radius.** The website says "the Triangle first, then about 100 miles of Cary", and "minimum group typically 25+". Your rules say 200 miles for 100+ employees, and 20+ employees within 50 miles. Zone 2 at 200 miles includes **Virginia and South Carolina**. Do VaxOn's pharmacists and nurses hold licenses and immunization protocols there? If not, Zone 2 should be NC-only.
- **Q2 Distance.** Is straight-line distance OK (free and consistent), or do you need driving distance?
- **Q3 Headcount.** For multi-location employers (e.g. a national retailer with 15 staff in Cary), do we count local staff or the company total?
- **Q4 Other segments.** Include public school districts, hospitals and health systems, churches, non-profits, manufacturers' plants, and staffing agencies?
- **Q5 CRM sheet.** Please share the link to your current Google Sheets CRM, so the agent can exclude existing customers and contacts and we can match its columns.
- **Q6 Subscription.** Which Claude plan are you on (Pro / Max)? This sets how many routine runs per day are realistic.
- **Q7 Brevo.** Is "better" Brevo? Its terms may not allow cold prospect lists. Would you consider sending first-touch emails from Google Workspace or a separate domain instead?
- **Q8 Telegram.** OK to create a new bot for this agent, with a once-a-day digest?
