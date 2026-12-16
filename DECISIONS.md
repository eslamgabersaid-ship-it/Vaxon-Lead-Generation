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

## D7. Owner answers, round 2 (2026-12-14)
- **NC only.** Zone 1 = NC sites within 50 miles of Cary with **20+ local staff** (minimum participation is waived for new clients). Zone 2 = NC sites 50–200 miles away with **100+ local staff**. VA and SC are out.
- **Straight-line distance** is fine.
- **Headcount = local staff at the site**, because that's the potential number of shots per site. Each site of a multi-site employer is its own row.
- **Segments:** add **public schools**. **Exclude** hospitals, churches, non-profits and staffing agencies.
- **Scope:** lead generation only. Outreach (email) belongs to a future, separate agent, so Brevo constraints no longer shape this design. We produce an **Approved leads** tab for that agent.
- **CRM sheet** link comes at build time, for de-duplication.
- **Plan:** Claude Pro, shared with the LinkedIn and SEO agents. A Telegram bot will be created once the frequency is agreed.
- **No building until the owner approves `docs/03-workflow.md` and this log.**

## D8. Researcher and verifier share one run; owner reviews in the Sheet (proposed 2026-12-14)
- The verifier is a separate sub-agent with its own context, run at the end of each research run. It's still independent, and it doesn't need a second scheduled run.
- The owner approves or rejects in the Google Sheet, not on Telegram. The agent doesn't need to poll Telegram: Telegram is send-only (a weekly digest).

## D9. Run schedule (proposed 2026-12-14, awaiting owner approval)
Pro has no documented daily run cap, but scheduled runs share the 5-hour and weekly usage limits with chat and the other agents. Proposal: **3 research runs a week (Tue/Thu/Sat 2:00 AM ET), 15 orgs each**, digest folded into Saturday, monthly maintenance on the 1st Sunday. Review usage after 2 weeks and scale up or down. Details: `docs/03-workflow.md` §7. This replaces the daily cadence proposed in D5.

## D10. Owner answers, round 3 (2026-12-14)
- **Public schools:** target **both** the district (district office row) and each school (school row linked to its district).
- **Schedule approved:** Tue/Thu/Sat 2:00 AM ET, 15 orgs per run (D9).
- **Work order:** mid-size businesses → largest employers → private & charter schools → colleges → municipalities → public schools → senior living. Zone 1 first, then Zone 2.
- **Owner reviews once a week.**

## D11. Check each org's current vaccination service (owner request, 2026-12-14)
While researching, the agent looks for public evidence that the org already has on-site vaccinations, and who provides them: the org's own pages and news, competitor client lists and testimonials, board minutes, public bids, pharmacy partners, student health centers. The result is a category (`vaccination_service_status`) with provider, URL and date. It feeds the score and the outreach timing, and never disqualifies an org. Max 4 searches per org. See `docs/03-workflow.md` §4a.

## D12. Categories and Sheet data model (proposed 2026-12-14, awaiting approval)
`docs/04-data-model.md` replaces §D of the first proposal: segment → sub-segment → size class → site type, parent links (HQ→branch, district→school), 8 tabs, including an **Approved Leads** handoff tab for the future outreach agent. Config stays in this repo (as in the other agents), not in a Sheet tab.

## D13. Owner answers, round 4 (2026-12-14)
- Mid-size = 20–249 local staff, large employer = 250+: **approved**.
- Categories (`docs/04-data-model.md` §1.1): **approved**.
- Fit score weights (§3.1), including a competitor-served org scoring high: **approved**.

## D14. Contact data and confidence scoring (proposed 2026-12-14, after the owner spotted the gap)
- Contacts: always 3 role rows per qualified org (empty rows show gaps). The fields cover person and role evidence, email (type, status, pattern basis, free MX check), phone (type, extension, source), sources, quality and owner columns. A list of data that is never collected. See `docs/04-data-model.md` §2.2.
- A **contact confidence score** (person & role 40, email 35, phone 15, freshness 10) with High/Medium/Low bands, and an **organization confidence score** (70% weighted contacts + headcount, address and service-check evidence). These replace the one-line confidence description. See §3.2–3.3.

## D15. Email "test signal" (mailbox check) (proposed 2026-12-14)
The owner asked whether the agent can test each email's validity.
- **No real test emails.** Sending a message to check an address is itself unsolicited outreach (out of scope, CAN-SPAM duties) and harms VaxOn's sending reputation.
- **The agent can't run a mailbox check (SMTP handshake) itself.** Tested 2026-12-14: the cloud machines the routines run on refuse outbound connections on mail port 25. Even with an open port, Microsoft 365 / Google Workspace (most employers) often accept every address or block unknown checkers, and repeated checks get an IP blacklisted.
- **Proposed:**
  1. Keep the free checks for every email: syntax, domain MX record, role-address detection.
  2. Add a **mailbox check through a verification service** for the emails that matter most: Tier A orgs, primary and secondary DMs, and only for inferred or guessed emails (published emails are already strong). Free tiers (roughly 50–100 checks/month per service, to confirm in Phase 0) cover the start. Pay-as-you-go costs a fraction of a cent per check: a few dollars a month at about 180 orgs/month, only if the owner approves spending.
  3. **Bounce feedback:** when the future outreach agent sees a hard bounce, it marks `mailbox_check = Bounced`. The contact's email points drop to 0 and the contact goes back to the research queue. This is the most reliable signal, and it's free.
- Scoring (`docs/04-data-model.md` §3.2): Deliverable → full 35 email points; Undeliverable/Bounced → 0; Catch-all → unchanged.

## D16. Mailbox checks: free tiers only (owner, 2026-12-14)
- Only free tiers of verification services. No paid plans or pay-as-you-go credits.
- Free checks go in this order until the month's free allowance runs out: Tier A primary DM → Tier A secondary DM → Tier B primary DM. Only inferred or guessed emails are checked; published emails aren't.
- The agent keeps a monthly counter per service in `config/run-budget.json` and never goes past a free limit. If the allowance runs out, the contact stays `Not checked` and is checked next month.
- Phase 0 confirms each service's current free allowance and terms (some require a sign-up, and free tiers can change).

## D17. Plan approved (owner, 2026-12-14)
The owner approved the full plan: `docs/03-workflow.md`, `docs/04-data-model.md` (categories, Sheet tabs, contact fields, fit and confidence scores), the run schedule (D9) and the free-tier mailbox checks (D16). Phase 0 starts; see `docs/05-phase0-plan.md`.

## D18. Owner's contact sheet reviewed (2026-12-14)
The owner shared "Marketing Prospects (Brevo)" (spreadsheet ID `17AfL53r6hxuNnVDAXlUpokqDmf5jOcNT3AJrk27M0CI`) for Phase 0 step 1.
- **What it is:** a list of people already loaded into Brevo for outreach, not a customer list. Tabs: `HR Managers` (about 460 rows, Brevo import format: email, first, last, landline), `School Principals` (about 290, mostly Wake, Durham, Guilford and Chapel Hill-Carrboro schools), `Seamless AI` (about 107, with title and company), `Fiverr Last Contacts` (211, with title, company, domain, city; all marked "Safe to Send"), `Sheet2` (63 WCPSS rows, also in `School Principals`).
- **Use for de-duplication:** every email in it, and its domain, is checked before research; a contact already in it isn't added again. It has no customer flag, deal stage or reply status, so **existing customers still need another source** (open question Q20).
- **Data issues seen (not fixed; the sheet is read-only for the agent):** repeated rows within and across tabs; some personal addresses (outlook.com, cox.net, me.com, earthlink.net…); a few out-of-area rows (UK, South Carolina); mobile numbers in the Seamless tab (the agent never collects mobiles); some names that don't match their email.

## D19. Brevo contacts imported into the new lead database (owner, 2026-12-15)
Owner's answer to Q21: **verify the existing contacts, add the missing roles, and keep everything in the new sheet.**
- Created **[VaxOn Lead Database](https://docs.google.com/spreadsheets/d/1gYGybe0I-3AAH3H4XMJ6hptjWYffCGtPaFvPsoQG-Jc/edit)** (ID `1gYGybe0I-3AAH3H4XMJ6hptjWYffCGtPaFvPsoQG-Jc`) with the 8 tabs of `docs/04-data-model.md` (Phase 0 step 5).
- Imported the Brevo sheet (D18): 5 tabs → **724 unique contacts** (de-duplicated by email) at **347 organizations** (grouped by email domain; school principals grouped under their district). Sorted: organizations by segment then name; contacts by organization, role, last name.
- Every imported row is `Unverified`, `fit_status = Needs review`, `previously_contacted = Yes`, and belongs to work unit `WQ-000` (priority 1). Nothing was researched on the web yet.
- Applied the data rules on import: personal emails (8) and mobile/non-US numbers were **not** imported; the row says so in `import_flags`. Fiverr's "Safe to Send" became `mailbox_check = Deliverable` (source noted). Roles were guessed from job titles (or the tab name when there was no title) and stay `Unconfirmed`.
- `import_flags` marks rows to check: possible excluded types (health care, non-profit, staffing), possibly outside NC, names that don't match the email, and org names taken from the email domain.
- **What the agent does with `WQ-000`:** confirm each person still holds the role (or mark `Failed` and replace them), set zone/size/fit, split districts into school campuses (Wake County alone has 169 principals), then research only the roles shown in `missing_roles`.
- Import scripts are kept in `scripts/brevo_import/` so the import can be repeated.

## D20. Source check results (2026-12-14)
Full results: `docs/06-source-check.md`. Changes to D2:
- **Mid-size businesses:** no free public list has per-site staff. Use **Data Axle Reference Solutions via NC LIVE** (free with the owner's library card), **exported by the owner by hand** if its terms allow. Chamber directories are the fallback.
- **Largest employers:** the NC Commerce QCEW tool works through browser automation (top 25 per county, county-wide ranges). The agent still researches each site's local staff.
- **Private schools:** the DNPE CSV (971 schools, administrator + email). **Public schools:** the EDDIE CSV, **exported by the owner by hand** (bot wall), or NCES CCD.
- **Senior living:** the DHSR adult care PDF (beds + administrator) and CMS nursing-home data (beds, residents). **Never the 2021 DHSR TXT file.**
- **Colleges:** IPEDS. **Municipalities:** the UNC School of Government dataset.
- **Email checks:** ZeroBounce (100/mo, business domain), Hunter (~100 checks/mo), Verifalia (25/day), Reoon (claimed 600/mo), all confirmed at sign-up.

## D21. Mid-size businesses without Data Axle (owner answer to Q22, 2026-12-15)
The owner has no library card, so Data Axle via NC LIVE is dropped. Replaces the mid-size line of D20 (details: `docs/06-source-check.md` rows 1c–1f):
- **AccessNC is not used:** its terms allow only non-commercial use.
- **Primary list: OSHA ITA establishment data** (Form 300A summaries). Free federal CSV with each site's address, NAICS and annual average employees. It covers sites with 20–249 staff in OSHA's listed industries (manufacturing, construction, wholesale, warehousing, health care and others) and all sites with 250+.
- **Office-type businesses** (finance, tech, professional services), which OSHA mostly misses: chamber directories plus per-company research. These rows land in *Needs review* more often.
- **Size cross-check:** DOL Form 5500 participant counts (company-wide). Optional: Apollo's free tier, by hand (D3).
- **Tested (2026-12-15):** the owner downloads the OSHA file once a year to Drive (osha.gov blocks the cloud container). 2025 data gives **2,089 Zone 1 sites with 20–249 staff**, about 795 of them local, fixed-site and not excluded; about 906 are chain branches and 259 construction. Results: `docs/06-source-check.md` §1a. Form 5500 is not tested yet (dol.gov blocks the container too).

## D22. Skip chain stores and pharmacy chains (owner answer to Q25, 2026-12-15)
- **Chain stores are skipped:** a retail business (NAICS 44–45) with 3 or more locations is not researched, at any of its sites. In the 2025 OSHA data this removes **440 Zone 1 sites from 31 chains** (Food Lion, Harris Teeter, Lowe's, Lowes Foods, Target, Publix, Tractor Supply, Kohl's, Walmart…).
- **Pharmacy chains are suppressed outright:** any company that runs a pharmacy in **any** of its locations (in or out of NC) is treated like a competitor, whatever its size or number of sites. Its sites are disqualified as `Competitor` and never contacted. Known examples: CVS, Walgreens, Walmart and Sam's Club, Harris Teeter, Publix, Kroger, Costco, and Target (CVS pharmacies inside). The agent keeps the list in `config/suppression` and adds a company when its research finds a pharmacy.
- **UPS is suppressed** (owner, 2026-12-15): every UPS site in any zone and at any size, including subsidiaries such as Marken. This removes 8 Zone 1 mid-size sites (Cary, Durham, Morrisville, Raleigh airport, Chapel Hill, Goldsboro, and two Marken offices in Durham), plus any larger UPS sites.
- **Other multi-site employers that aren't stores** (e.g. Duke Energy, Sodexo, Greystar, Martin Marietta): **each location is a separate lead, but only if it has its own employees on site**, and each must meet its zone's staff minimum on its own (Zone 1: 20+, Zone 2: 100+). OSHA rows already give each site's headcount. For sites from other sources, the agent confirms that staff work there; locations with no staff of their own (e.g. unstaffed substations, properties managed from elsewhere) are skipped as `Too small`.

## D23. Construction firms: fixed offices with 20+ staff only (owner answer to Q26, 2026-12-15)
- A construction company counts only at a **fixed office or yard with at least 20 employees based there** (Zone 2 still needs 100+). Project sites, job-site trailers, road and building projects, and crews that only work at clients' sites are skipped as `Excluded type`.
- Applies to all construction rows (NAICS 23: 259 Zone 1 mid-size rows in the 2025 OSHA data). Few are named as projects (e.g. three Lane Construction highway jobs on I-440, I-540 and I-40), so the agent checks each firm: the address must be the company's own office or yard, and the staff count must be for people based there. OSHA's count can include field crews reporting to that office, so the agent confirms from the company site, job posts or similar before the row goes past *Needs review*.

## D24. Public schools from NCES, not EDDIE (owner answer to Q23, 2026-12-15)
- No manual EDDIE export. Public schools and districts come from the **NCES Common Core of Data (CCD)** files (2025–26 is listed; nces.ed.gov is reachable from the cloud container). They give name, address, district, enrollment and teacher FTE for every public and charter school.
- CCD has no principal or staff names, so the agent finds the principal, school nurse and district contacts on school and district websites. Expect more research per school and lower contact confidence than EDDIE would have given.
- Public schools come sixth in the work order, so this doesn't slow the first runs.

## D25. Email-check sign-ups approved (owner answer to Q24, 2026-12-15)
- The owner signs up for the free tiers of ZeroBounce, Hunter, Verifalia and Reoon with a vaxonus.com address. Free plans only; no card on file, no paid credits (D16).
- API keys are saved in the cloud environment's network secrets through Claude's secure credential form, never in chat, the repo or the Sheet.
- Claude checks each service's free allowance and how its API takes the key at setup, and records them in `config/run-budget.json`.
- **Status (2026-12-15):**
  - **Hunter: working.** Key saved as a network secret for api.hunter.io (sent as a header; the agent never sees it). Free plan: 50 credits a month = 50 searches or 100 verifications, shared; resets on the 15th.
  - **ZeroBounce and Reoon:** their APIs take the key only in the request URL, which network secrets can't fill in. The owner adds them in the cloud environment's settings as the variables `ZEROBOUNCE_API_KEY` and `REOON_API_KEY`; the agent reads them from there and never prints them. Both were added and **tested on 2026-12-15** with the free balance calls: **ZeroBounce** key valid, 100 credits; **Reoon** key active, 20 daily credits (about 600 a month) plus 100 instant credits.
  - **Verifalia: skipped for now** (sign-up kept failing). Without it the free total is about 100 (ZeroBounce) + up to 100 (Hunter) + up to 600 (Reoon) checks a month, still above the few hundred needed.

## D26. Existing customers loaded into Suppression (owner answer to Q20, 2026-12-15)
- Source: the owner's "Existing customers list" sheet (ID `1CsADT-pnA9parXnE3symWqvfA70nzvC8NyMcY8feus8`): 28 rows, **25 unique customers** (Carolina Country Club and Momentec Brands were repeated). Each is in the `Suppression` tab as `Org name` / `Existing customer`, with its address in a new `notes` column.
- **No opt-out list exists yet.** Opt-outs are added to `Suppression` when they happen (reason `Opted out`).
- Also added under D22: the pharmacy chains (CVS, Walgreens, Walmart, Sam's Club, Harris Teeter, Publix, Kroger, Costco, Target) as `Competitor`, and UPS and Marken as `Owner request`.
- **Matches with the imported Brevo organizations (D19):** Apex Tool Group, and "Torchlight / TMSA public charter school (check)" (tmsapcs.org, which redirects to tmsaschools.org: The Math and Science Academy). Both are now `Disqualified` / `Existing customer` in `Organizations`, and both TMSA domains are in `Suppression`.
- **Full names (owner, answer to Q27):** BISM = Blind Industries and Services of Maryland; TMSA = The Math and Science Academy of Cary / of Greensboro; JHA = Johnson Hyundai of Apex; JLD = Johnson Lexus of Durham; JLR = Johnson Lexus of Raleigh. `Suppression` uses the full names.
- **Competitors** (owner, 2026-12-15): loaded from the LinkedIn agent's `competitor-intelligence.md` §1 (repo `vaxon-linkedin-agent`): Josefs Pharmacy, Southern Village Pharmacy, WakeMed, AFC Urgent Care, Concentra, Passport Health, Ramp Health and its owner Vitality, Mobile Health, BlueHive, Novir, Wake Forest Baptist BestHealth and UNC Health Wayne, plus CVS and Harris Teeter (already in as pharmacy chains). Each has an `Org name` row and, where known, a `Domain` row. No imported Brevo organization matched a competitor.
- **Keeping it current:** the LinkedIn agent rescans competitors (`routines/competitor-rescan.md`). The lead agent's monthly maintenance run re-reads that file's §1 and adds any new competitor to `Suppression`; it never removes rows on its own.
- Phase 0 step 6 is done.

## D27. Telegram bot for the lead digest (2026-12-15)
- New bot **@VaxOnLead_Bot** ("VaxOn-LeadGen-Bot"), separate from the LinkedIn and SEO bots (D1). The owner created it with @BotFather and started a chat with it.
- The token is the environment variable `LEADS_TELEGRAM_BOT_TOKEN` (Telegram puts the token in the request URL, so it can't be a network secret). Messages go to the existing `TELEGRAM_OWNER_CHAT_ID`.
- Tested 2026-12-15 from a separate session: getMe ok, one test message delivered. Neither value was printed.

## D28. Work queue built for Zone 1 (Phase 0 step 7, 2026-12-15)
- **147 work units** in the `Work Queue` tab (WQ-001 to WQ-147, priorities 2–148): 7 segments × 21 Zone 1 counties, in the owner's order (`docs/03-workflow.md`): mid-size businesses → largest employers → private & charter schools → colleges → municipalities and counties → public schools and districts → senior living. Within a segment, counties go nearest to Cary first: Wake, Durham, Chatham, Harnett, Orange, Johnston, Lee, Franklin, Granville, Alamance, Person, Vance, Nash, Wilson, Cumberland, Moore, Wayne, Caswell, Randolph, Sampson, Guilford. WQ-000 (the Brevo import, D19) stays first.
- A county is in Zone 1 if any part of it (any ZIP area centre) is within 50 miles; each site is still zoned by its own address. Edge counties (Guilford, Randolph, Sampson, Caswell, Moore…) mostly fall in Zone 2.
- Business units carry an estimate in `notes`: OSHA sites after the D22 rules and excluded types (e.g. Wake mid-size 655, Durham 172, Alamance 74; Wake large employers 66). Construction rows are still included; D23 is applied during research.
- **Zone 2 (82 counties, 574 units) is not in the sheet yet.** The agent appends Zone 2 units from `config/zones.json` when the Zone 1 queue is done, so the sheet stays short. 10 western counties are out of area.
- Files: `config/zones.json` (county lists and distances), `scripts/work_queue/` (how they were made).

## D29. The agent is written (Phase 0 step 8, 2026-12-15)
What was built (nothing was written to the Sheet, no Telegram message was sent, no scheduled task was created):
- **`CLAUDE.md`:** the agent's operating instructions: hard rules, resources, run modes (research, maintenance, interactive, dry run), the research run step by step (usage guard → owner decisions → verification backlog → next work unit → load candidates from the cursor → pre-screen for duplicates, suppression, D22/D23 and excluded types → research one org → compute distance, zone, size and scores → write the org, 3 contacts and evidence at once → verifier every 5 orgs → free mailbox checks → Run Log), safe stopping and resume, and the weekly digest.
- **Sub-agents:** `.claude/agents/researcher.md` (one site per call; returns JSON with a URL and quote for every fact; never writes to the Sheet) and `.claude/agents/verifier.md` (gets only the claims, never the researcher's reasoning; re-opens every source and looks for an independent confirmation of person ↔ role, address/NC, headcount, exclusions and named providers; Verified / Corrected / Failed per org and contact).
- **Routines** (prompt files only, step 12 creates them disabled): `routines/research-run.md` (Tue + Thu 2 AM ET), `routines/research-run-saturday.md` (Sat 2 AM ET + weekly digest), `routines/monthly-maintenance.md` (first Sunday: counters rollover, competitor refresh from the LinkedIn repo, Zone 2 units when Zone 1 is done, 90-day re-checks, yearly OSHA reminder in September, learning-log review), and `routines/_common.md`.
- **Config:** `config/role-map.json` (titles → Primary DM / Secondary DM / Influencer per segment, title groups), `config/scoring.json` (fit, contact and org confidence, tiers; middle size-band points interpolated between the documented ends), `config/run-budget.json` (15 orgs/run, time and web-action limits, email-check counters and free limits per service, Hunter search cap), `config/segments.json` (Work Queue source → loader, cursor format, NAICS → sub-segment, excluded types), `config/suppression-patterns.json` (D22 name patterns; the Sheet's Suppression tab stays the master).
- **Helper scripts** (`scripts/agent/`, standard library): OSHA candidates per county with the D21–D23 filters, Census geocoding and zone, free email checks plus D16-guarded mailbox checks (keys never printed), scoring, Zone 2 queue rows, Telegram send. `data/geo/nc_zip_centres.csv` (806 NC ZIP centres with county and miles from Cary) supports them. `knowledge/learning-log.md` collects the owner's rejections.
- **Choices made while building:**
  - The researcher and the verifier never write to the Sheet; the main agent does all writes, so writes, IDs and checkpoints are in one place.
  - Each org is written as soon as it's researched (Unverified), and the cursor moves after the write. A cut-off run loses nothing: the next run verifies the backlog first, and the duplicate check skips the half-done candidate.
  - Usage guard: org limit, a time limit (no new org after 120 minutes), a per-org web-action cap, a stop after repeated usage-limit errors, a skip when another run looks active or the last one was under 20 hours ago, and half-size runs after two `Usage limit` stops in a row.
  - Mailbox checks use Reoon first (daily allowance), then ZeroBounce, then Hunter (keeping 20 Hunter credits for Tier A email searches). The counters live in `config/run-budget.json`, and the live free balances are checked before every call, so a lost commit can't cause an overspend.
  - The owner's `Approved` on a *Needs review* org means "fit confirmed": the next run researches its contacts.
  - Routines work on `main` and push there, like the LinkedIn agent.
- Tested from the cloud container without spending credits: OSHA counts (Wake 651, Durham 171, Alamance 76; the queue notes said 655, 172, 74), geocoder, free email checks, D16 refusals, live balances, scoring, Zone 2 rows (574), Telegram dry run. Step 10 tests the whole run on the test set.

---

## D30. Owner answers to Q28–Q32 (2026-12-16)
- **Q28, live branch:** approved. The step 8 work is merged into a new `main` branch; the routines check out and push to `main`.
- **Q29, Amazon:** suppressed as a pharmacy chain (Amazon Pharmacy / PillPack, D22). Added to the Sheet's `Suppression` tab (Amazon, amazon.com, Amazon Pharmacy, PillPack; reason Competitor) and to `config/suppression-patterns.json`. No imported organization matched.
- **Q30, pace:** each run is **split across the segments** instead of finishing one segment before the next, with senior living lowest. The 15 org slots per run go to 8 lanes, worked in this order: Brevo import 3, mid-size businesses 3, large employers 2, private & charter schools 2, colleges 2, government 1, public schools 1, senior living 1. Each lane works through its own units in the Work Queue order (Zone 1 counties nearest first, then Zone 2), so several units are *In progress* at once. If a run is cut short, the later lanes wait, so senior living always comes last. A lane with nothing left passes its slots on. The weights are in `config/run-budget.json` → `run.lanes`; `CLAUDE.md` §4.4. This replaces the strict segment-by-segment order of D10/D28 for scheduling (the owner's order still sets the lane order).
- **Q31:** senior living run by a **non-profit operator is excluded** (`Disqualified / Excluded type`). The CMS loader skips non-profit ownership types; for DHSR homes the agent checks the operator.
- **Q32:** the assumptions are approved: imported Brevo emails score like guessed emails (10 of 35 points) until re-found or checked; clinics and practices that aren't part of a hospital or health system are allowed; the interpolated middle size-band points stand.

---

## D31. Test set built (Phase 0 step 9, 2026-12-16)
- 30 organizations across all 8 lanes, researched by hand from public sources: `tests/test-set/` (`candidates.json` = blind inputs for the agent, `answer-key.json` = expected results, `verifier-probes*.json` = 12 seeded claims, 8 of them wrong, to measure the verifier's catch rate). Best answers: 19 Qualified, 3 Needs review, 8 Disqualified; 13 cases are deliberate traps (excluded types, a wrong ZIP, a telecommuter row, a mailbox address, a non-profit senior home, a site of an already-imported company, stale names, a website that blocks the container).
- Step 10 scoring rules are in `tests/test-set/README.md` (fit agreement ≥ 80%, correct Primary DM ≥ 70%, no fabricated facts, verifier catch rate, usage per org).
- Found while building it: several official sites refuse the cloud container (403), so some facts will rest on search results; the DHSR nursing-facility and adult-care PDFs name senior-living administrators; small businesses rarely publish HR names; stale names on Wikipedia, Comparably and old pages are common.
- **Waiting on the owner:** a 15-minute spot-check of the key and 5 judgment calls (listed at the end of the README).

---

## D32. Owner's test-set spot-check and judgment calls (2026-12-16)
- The owner confirmed the 7 spot-checked facts in the answer key.
- **Home-health and hospice agencies are excluded** (`Disqualified / Excluded type`), like hospitals and health systems. NAICS 6216 is filtered in `config/suppression-patterns.json`. Other clinics and practices that aren't part of a hospital or health system still qualify (Q32).
- **Colleges and universities are targeted for their employees.** HR leads: Primary DM = HR Director / CHRO, Secondary DM = Benefits / HR Manager, Influencer = employee wellness, university health services director or procurement (`config/role-map.json`, `docs/02-requirements.md` §3). A student health center doesn't change this and never lowers the score: a student-only health center is not `In-house` service. All colleges in range are included.
- **Small businesses with no HR person published:** owner, president, CEO, site manager or office manager are all acceptable Primary DMs.
- Confirmed: an Amazon delivery partner with only a mailbox address is Disqualified (no staffed site of its own); senior homes with beds but no published staff count can be Qualified or Needs review.
- The answer key is updated (19 Qualified, 2 Needs review, 9 Disqualified). Step 9 is done.

---

## D33. Benefits managers and wellness coordinators always captured (owner, 2026-12-16)
- At colleges and universities, the contacts include the Benefits Manager (Secondary DM) and wellness coordinators (Influencer), with HR as Primary DM (D32).
- **At any organization, in any segment,** a benefits manager or wellness coordinator found during research is recorded, even when the Secondary DM or Influencer row is already filled. They are extra `Contacts` rows (benefits → role Secondary DM, wellness → role Influencer), at most 2 per org, never repeating a person. The 3 core rows stay as before.
- The Approved Leads handoff still has one person per role (the highest-confidence one); the extra contacts stay in `Contacts` for the outreach agent to use.
- Files: `config/role-map.json` (`always_capture`, benefits and wellness titles in every segment), `CLAUDE.md` §4.7 and §5, `.claude/agents/researcher.md`, `docs/04-data-model.md` §2.2.

---

## D34. Step 10 accuracy test passed; rule fixes (2026-12-16)
- Dry run on the 30-org test set (`tests/test-set/results-step10.md`): **fit 83%** (bar 80%), **Primary DM 95%** (bar 70%), no fabricated facts reached a Verified row, verifier caught **8/8** planted errors and kept 4/4 correct claims. All 13 trap cases handled correctly.
- Fixes from the misses: (1) **schools (public, private, charter), colleges and government bodies are never excluded as non-profits**, even as 501(c)(3)s: they are eligible segments; (2) DHSR nursing-facility and adult-care lists are the first source for senior-living administrators; (3) IPEDS / College Navigator for college staff counts; (4) `geo.py` falls back to the town centre for PO-box-only ZIPs; (5) facts seen only in a search snippet are labelled `Search result`.
- The answer key was updated where the agent found better, verified answers (Morrisville, Green Hope, Lilly, Pepsi Bottling Ventures).
- **Usage:** about 66,000 sub-agent tokens per org (researcher ~51k, verifier ~15k). The 5-hour limit was hit during the test.
- **Waiting on the owner:** Q33 BCBSNC (not-for-profit insurer), Q34 Lilly (LillyDirect Pharmacy), Q35 school district offices without a published central-office head count, Q36 run size and model.

---

## D35. Owner answers to Q33–Q36 (2026-12-16)
- **Q33, Blue Cross NC:** treated as a **business**: it offers its employees health insurance and has office staff. General rule: not-for-profits that run as businesses with their own office staff and employee benefits (insurers, credit unions, cooperatives) are businesses; the non-profit exclusion is for charities and community non-profits.
- **Q34, Lilly:** **LillyDirect Pharmacy is suppressed** (added to the Sheet's `Suppression` tab and `config/suppression-patterns.json`); **Lilly's offices and manufacturing sites are researched** as businesses. Retail chains with in-store pharmacies stay fully suppressed (D22).
- **Q35, school district offices:** stay **Needs review** until a central-office head count is found.
- **Q36, run size and model (approved):** the `researcher` and `verifier` sub-agents run on **Sonnet** (`model: sonnet` in `.claude/agents/`), and each run does **10 orgs**: lanes Brevo 2, mid-size 2, large 1, private & charter 1, colleges 1, government 1, public schools 1, senior living 1. Accuracy is re-checked on the test set with Sonnet before step 12.

---

## D36. Sonnet re-check passed (2026-12-16)
- The 30-org test re-run with the `researcher` and `verifier` on Sonnet (D35): **fit 90%**, **Primary DM 100%**, no fabricated facts, verifier 7/8 planted errors caught and 4/4 correct claims kept. ~49,000 sub-agent tokens per org (vs ~66,000), about twice as fast, and no usage limit hit. Details: `tests/test-set/results-step10.md`.
- New from the re-check: `scripts/agent/fit.py` makes the fit decision from the written rules every run (the researcher's suggestion is advice only, and a missing contact never changes the fit); the researcher must always return the site address and open status, and must mark telecommuter, remote-staff or mailbox rows as having no staff on site.
- Weak spots to watch in the first live runs: the Sonnet verifier missed one stale name that only survives in search snippets of a blocked page, and the Sonnet pair missed the telecommuter trap (now covered by an explicit instruction). Step 11 owner review decides whether to start live runs as configured or keep the verifier on the larger model.

---

## D37. Sonnet researcher + Opus verifier, and a usage watch (owner, 2026-12-16)
- **Models:** `researcher` on Sonnet, `verifier` on Opus (`model:` in `.claude/agents/`). Measured: ~39,000 + ~15,000 = ~54,000 sub-agent tokens per org; the verifier stays on the stronger model because it is the safety net (Opus caught 8/8 planted errors, Sonnet 7/8).
- **Usage watch:** Claude can't read the plan's usage meter, and the plan is shared with the LinkedIn and SEO agents and the owner's chats. So each run adds up its sub-agents' token counts, writes them at the start of the Run Log notes (`usage: … tokens`), stops at a per-run cap (650,000) and skips runs once the weekly cap (1,900,000) is reached, and the Saturday digest reports the week's total against the cap. Caps live in `config/run-budget.json` → `usage`; tune them after the first two weeks against the owner's usage meter.
- The lead runs (Tue/Thu/Sat and first Sunday, 2:07 AM ET) don't overlap the LinkedIn and SEO agents' schedules.
- Still to choose at step 12: the model for the routine's main agent (orchestration only: Sheet reads/writes and scripts; Sonnet would keep its share small).

---

## D38. Scheduled tasks created, switched off (Phase 0 step 12, 2026-12-16)
Owner: "Create routines, Sonnet". Three scheduled tasks, each starting a fresh cloud session, main agent on **Sonnet** (`claude-sonnet-5-5`); researcher Sonnet and verifier Opus come from `.claude/agents/` (D37). All are **disabled** until the owner turns them on.

| Scheduled task | When (ET) | Prompt follows | ID |
|---|---|---|---|
| VaxOn leads: research run (Tue/Thu) | Tue + Thu 2:07 AM | `routines/research-run.md` | `trig_01E1Eubx9bxpXeU3GmYmCj6R` |
| VaxOn leads: Saturday run + weekly digest | Sat 2:07 AM | `routines/research-run-saturday.md` | `trig_01SqKNrG65Hd7SWpu5HBVFxg` |
| VaxOn leads: monthly maintenance | every Sun 2:07 AM, works on the first Sunday only | `routines/monthly-maintenance.md` | `trig_0115Sife3ERgPNcsigkLgEVw` |

**Before turning them on, the owner adds the Google Sheets connector to each one** in the routine editor (claude.ai/code/routines/<ID>): this session couldn't grant connectors to them, and without it every run stops with a Telegram alert. Also check each one's repository is Vaxon-Lead-Generation and its environment has the `LEADS_TELEGRAM_BOT_TOKEN`, `TELEGRAM_OWNER_CHAT_ID`, `ZEROBOUNCE_API_KEY`, `REOON_API_KEY` variables and the Hunter network secret (the current environment does).

---

## Open questions
- None right now.

Answered: Q1–Q36.
