# VaxOn Lead Generation Agent: System Proposal (Session 1)

**Status:** Draft for review. Nothing is built yet.
**Update 2026-12-14:** the requirements are recorded in `02-requirements.md`, and the runtime, data source and cadence decisions in `../DECISIONS.md`. Where they differ from this document, they win: the agent now runs as Claude Code cloud routines, not a standalone Python service.
§D (data schema) is replaced by `04-data-model.md`.
**Purpose:** Find and track organizations that fit VaxOn, identify their decision-makers, verify contact details, and store the results in Google Sheets. Sheets is the system of record for now, and the design allows a move to a CRM later.

> Items marked **[TBD]** depend on answers to the interview questions in §G. Prices are estimates from December 2026 and should be checked before we commit to a budget.

---

## A. System Architecture

### A.1 Proposed architecture

The system is a **staged pipeline with an AI agent at each judgment step**, not one free-roaming agent. Plain code moves records through fixed stages: discover, qualify, find people, enrich, verify, score, and store. Claude is called inside the stages that need judgment, such as reading a website and deciding whether an organization fits, or working out who the real decision-maker is. Three reasons for this design:

- **Predictable cost.** Each stage has a token and API budget per record, so an open-ended agent loop can't run up the bill.
- **Auditable.** Each fact in the sheet links to the source URL it came from and records the stage that wrote it.
- **Recoverable.** A record that fails at one stage can be retried at that stage without repeating the earlier work.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Scheduler (cron / GitHub Actions / Cloud Run Job)                    │
└───────────────┬──────────────────────────────────────────────────────┘
                ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Orchestrator (Python)                                                │
│  - reads Config + ICP rules from Sheets                              │
│  - pulls work queue (records by status)                              │
│  - runs stage workers, enforces budgets, retries, logging            │
└──┬──────────┬───────────┬────────────┬────────────┬────────────┬─────┘
   ▼          ▼           ▼            ▼            ▼            ▼
Discovery  Qualifier  People       Enrichment   Verifier     Scorer
 Agent      Agent     Researcher    Worker       Worker       (rules +
 (Claude    (Claude)  Agent         (APIs)       (APIs +       Claude
 + search)            (Claude +                   checks)      rationale)
                       search/fetch)
   │          │           │            │            │            │
   └──────────┴───────────┴─────┬──────┴────────────┴────────────┘
                                ▼
                ┌──────────────────────────────────┐
                │ Storage adapter (Sheets API)     │  ← one interface, so we
                │ Organizations · Contacts ·       │    can swap in Postgres or
                │ Evidence · Runs · Suppression    │    a CRM later
                └──────────────────────────────────┘
                                ▼
                     Human review in Google Sheets
                (approve / reject / correct → feedback)
```

### A.2 Agent responsibilities

| Component | Type | Responsibility | Output |
|---|---|---|---|
| **Orchestrator** | Code | Scheduling, queueing by status, rate limits, budgets, retries, dedup, logging | Run records |
| **Discovery Agent** | Claude + search | Turn ICP criteria into search queries, run them, pull candidate organizations from results, directories and lists | Candidate orgs (name, domain, source URL) |
| **Qualifier Agent** | Claude + web fetch | Read the org's site and other public sources, extract firmographics (industry, size, location), check each ICP rule, and give a fit verdict with reasons and cited sources | Firmographics, fit verdict, evidence |
| **People Researcher Agent** | Claude + search/fetch | Find decision-makers from team/leadership pages, press releases, public filings and the enrichment database; map them to target titles; confirm the person still works there | Contacts (name, title, seniority, source URL) |
| **Enrichment Worker** | Code + APIs | Look up work email and phone through providers, in a waterfall | Candidate emails/phones + provider confidence |
| **Verifier Worker** | Code + APIs (+ Claude for cross-checks) | Check email deliverability (SMTP/catch-all), match domains, check that the person still holds the role in two or more sources, and check suppression lists | Verification status per field |
| **Scorer** | Rules + Claude | Compute a fit score and data-confidence score, and write a one-line rationale | Score, tier (A/B/C), rationale |
| **QA / Critic (Phase 3)** | Claude | Spot-check a sample of records for hallucinations and wrong person/org matches | QA flags |

### A.3 Workflow diagram

```mermaid
flowchart TD
    A[Config & ICP rules in Sheets] --> B[Discovery Agent: generate queries & search]
    B --> C{Already in DB or suppressed?}
    C -- yes --> Z[Skip / update last_seen]
    C -- no --> D[Create Organization row: status=DISCOVERED]
    D --> E[Qualifier Agent: fetch site + sources, extract firmographics]
    E --> F{Meets ICP hard rules?}
    F -- no --> G[status=DISQUALIFIED + reason]
    F -- unsure --> H[status=NEEDS_REVIEW]
    F -- yes --> I[status=QUALIFIED]
    I --> J[People Researcher: find decision-makers]
    J --> K{Found a target role?}
    K -- no --> L[status=NO_DM_FOUND]
    K -- yes --> M[Create Contact rows]
    M --> N[Enrichment waterfall: email/phone]
    N --> O[Verifier: deliverability + role currency]
    O --> P[Scorer: fit + confidence → tier]
    P --> Q[status=READY_FOR_REVIEW]
    Q --> R{Human review in Sheets}
    R -- approve --> S[status=APPROVED → export to CRM/outreach]
    R -- reject/correct --> T[Feedback logged → tune prompts/rules]
    H --> R
```

### A.4 Data flow

1. **Inputs:** ICP rules, seed keywords, target geographies, target titles, exclusion lists (current customers, competitors, do-not-contact). These are all edited by people in the `Config` and `Suppression` sheets.
2. **Raw collection:** search results and fetched pages. Raw HTML is never saved to Sheets. Only the extracted facts and their source URLs are stored. Raw pages can go in a cache (local disk or cloud storage) for 30 days to support debugging and re-scoring.
3. **Extraction:** Claude returns **structured JSON (schema-enforced)** with each field linked to a source URL and a short supporting quote. The code validates it before anything is written.
4. **Enrichment:** each provider response is normalized into one shape `{value, provider, confidence, checked_at}`.
5. **Storage:** rows are upserted by stable keys (`org_id` from the normalized domain, `contact_id` from a hash of org + normalized name). Every write also adds an `Evidence` row and updates `Runs`.
6. **Human loop:** reviewers change `review_status` in Sheets. The next run reads those changes, so approved records stop being reprocessed and rejection reasons are collected for tuning.
7. **Outputs (later):** approved contacts go to the CRM or outreach tool, and a weekly summary report is produced.

### A.5 Required integrations

| Integration | Purpose | MVP? |
|---|---|---|
| Anthropic Claude API | Reasoning, extraction, qualification, scoring | ✅ |
| Web search API (Claude's built-in web search tool, or Brave/Serper/Tavily/Exa) | Discovery and people research | ✅ |
| Web fetch / scraping (Claude web fetch tool, httpx + Playwright, or Firecrawl) | Reading org websites | ✅ |
| Google Sheets API (service account) | Database / review UI | ✅ |
| Email finder (Hunter, Apollo, Prospeo, Dropcontact…) | Find work emails | Phase 2 |
| Email verifier (ZeroBounce, NeverBounce, MillionVerifier…) | Deliverability | Phase 2 |
| Firmographic/people database (Apollo, People Data Labs, Crunchbase, Companies House / OpenCorporates / national registries) | Size, industry, decision-makers | Phase 2 |
| Industry-specific directories **[TBD by vertical]** | High-quality discovery | Phase 2 |
| CRM (HubSpot / Pipedrive / Salesforce) | Final destination | Phase 4 |
| Slack/email notifications | Run summaries, review alerts | Phase 3 |

---

## B. Technology Stack

### B.1 Recommended technologies

| Layer | Recommendation | Why |
|---|---|---|
| Language | **Python 3.12** | Best ecosystem for scraping, data and the Anthropic SDK |
| LLM SDK | `anthropic` (official SDK), structured outputs + tool use | Schema-valid JSON, built-in web search/fetch tools |
| Data validation | Pydantic | One schema shared by the LLM output, validation and the Sheets mapping |
| HTTP / parsing | httpx, selectolax / trafilatura | Fast and cheap for static sites |
| Browser automation | Playwright, used only when needed | Fallback for JavaScript-heavy sites |
| Sheets | `gspread` + service account, batched writes | Simple; keeps within Sheets API quotas |
| Scheduling | GitHub Actions cron (MVP) → Cloud Run Jobs / a small VM (later) | Free or cheap; no server to run in the MVP |
| Config/secrets | `.env` locally; GitHub/GCP secret manager in production | Keys stay out of the code and the sheet |
| Observability | Structured logs + `Runs` sheet; per-call token/cost tracking | Cost control from day one |
| Tests | pytest + a hand-labeled "golden set" of about 30–50 orgs | Measures accuracy before and after prompt changes |

### B.2 Claude model and API considerations

| Model | Price (input / output per 1M tokens) | Planned use |
|---|---|---|
| **Claude Opus 5.5** (`claude-opus-5-5`) | $4 / $20 | Default for judgment-heavy steps: qualification, decision-maker identification, ambiguous cases |
| **Claude Sonnet 5.5** (`claude-sonnet-5-5`) | $2 / $10 | Candidate for high-volume research once the golden set shows quality holds |
| **Claude Haiku 5.5** (`claude-haiku-5-5`) | $0.10 / $0.50 | Bulk, simple work: cleaning search results, dedup hints, extracting fields from a known page layout |

API features we'll use:
- **Structured outputs** (`output_config.format`) and `strict: true` tools give schema-valid JSON every time, so no fragile parsing.
- **Built-in web search / web fetch tools** (`web_search_20260318`, `web_fetch_20260318`) can stand in for a separate search API in the MVP. Each search is billed per use (about $10 per 1,000 searches, to verify), and fetched page content is billed as input tokens.
- **Prompt caching:** the long, stable parts of the prompt (ICP definition, instructions, examples) are cached, which cuts repeated input cost a lot. Cache reads are about $0.20 per 1M on Opus 5.5.
- **Message Batches API:** **50% off** for work that isn't time-sensitive. Nightly qualification and re-scoring fit this well.
- **Effort control:** `low`/`medium` effort for routine extraction and `high` for hard decision-maker research. On Opus 5.5, thinking stays on, so effort is the control.
- **Refusal handling and fallbacks:** check `stop_reason` and enable server-side model fallback.
- **Rate limits:** depend on the account tier, so the orchestrator throttles and retries.
- **Hosting choice:** the MVP runs our own Python loop (Messages API). For later phases, **Claude Managed Agents** (beta) is an option: Anthropic hosts the agent loop and a sandbox, with scheduled deployments. That removes the need to run a scheduler and server, but it adds session runtime cost and is a beta dependency.

### B.3 Browser automation options

| Option | Pros | Cons | Use |
|---|---|---|---|
| **httpx + HTML parsing** | Very cheap and fast | Doesn't run JavaScript | First attempt for every site |
| **Claude web fetch tool** | No infrastructure; Claude reads the page directly | Token cost; less control | MVP convenience |
| **Playwright (self-run)** | Free, full JavaScript rendering | Our own infrastructure; easy to detect as a bot | Fallback for JavaScript sites |
| **Firecrawl / Jina Reader** | Returns clean markdown; handles JavaScript | Per-page fee | If self-run scraping gets too fiddly |
| **Browserbase / similar hosted browsers** | Scalable, stealthier | Cost; ToS grey areas | Only if really needed |

**Not proposed:** automated scraping of LinkedIn. It breaks LinkedIn's terms of service, accounts get banned, and the legal risk is real (several LinkedIn-data API vendors have been sued or shut down). LinkedIn is used only as a **manual verification link**, or through licensed data from enrichment providers.

### B.4 Search and enrichment services

| Need | Options (pick 1–2 after the trial) |
|---|---|
| Web search | Claude web search tool (MVP), Brave Search API, Serper (Google results), Tavily, Exa (semantic: "companies like X") |
| Company data | Apollo, People Data Labs, Crunchbase, national business registries (Companies House UK, OpenCorporates, SEC EDGAR), industry directories |
| Email finding | Hunter, Apollo, Prospeo, Findymail, **Dropcontact** (EU/GDPR-focused) |
| Email verification | ZeroBounce, NeverBounce, MillionVerifier, Bouncer |
| Phone (optional) | Apollo, Lusha, Cognism (strong on GDPR and phone numbers in the EU) |

**Waterfall approach:** try the cheapest or best-fit provider first, and move to the next one only if the first fails or has low confidence. Every result is verified, however confident the provider says it is.

### B.5 Database and CRM infrastructure

- **Now:** Google Sheets as both database and review interface. It handles up to roughly 10k orgs and 30k contacts comfortably, within the 10M-cell limit, if writes are batched.
- **Storage adapter:** all reads and writes go through one `Repository` interface, so changing the backend later doesn't touch the agent code.
- **Next (past ~10k orgs or several people editing at once):** **Postgres** (Supabase/Neon, free tier to about $25/mo), with Sheets kept as a read-only review view, or Airtable as an easier middle step.
- **CRM:** HubSpot (free CRM tier, good API) or the CRM VaxOn already uses **[TBD]**. Approved contacts are pushed one way first; two-way sync comes later.

### B.6 Estimated monthly operating costs

Assumptions: about 3 searches and 3–5 page fetches per org; 1.5 decision-makers per qualified org; about 40% of discovered orgs qualify; prompt caching on; Batch API used where possible. Unit cost is roughly **$0.08–0.25 per org processed** in LLM and search costs, plus about **$0.05–0.15 per enriched and verified contact**.

| Item | **Pilot** (~200 orgs/mo, ~120 contacts) | **Growth** (~1,000 orgs/mo, ~600 contacts) | **Scale** (~5,000 orgs/mo, ~3,000 contacts) |
|---|---|---|---|
| Claude API | $20–50 | $100–250 | $400–1,000 |
| Search API / search tool | $5–20 | $30–60 | $100–250 |
| Email finding / enrichment | $0–50 (free tiers / starter plan) | $100–300 | $400–1,200 |
| Email verification | $5–10 | $10–25 | $30–80 |
| Scraping / browser (if used) | $0–20 | $20–80 | $80–250 |
| Hosting / scheduler | $0 (GitHub Actions) | $0–25 | $25–75 |
| Database | $0 (Sheets) | $0 (Sheets) | $0–25 (Postgres) |
| **Total (est.)** | **~$50–200/mo** | **~$300–750/mo** | **~$1,100–2,900/mo** |

The biggest cost drivers are enrichment provider seat and credit plans, and how often research goes deep. Using Opus everywhere puts costs at the top of each range. Routing simple steps to Haiku and running the nightly work through the Batch API puts them near the bottom. We'll measure real per-record costs in the MVP and update this table.

---

## C. Research Workflow

### C.1 How an organization is discovered
1. **ICP → queries.** The Discovery Agent builds search queries from Config, for example `"{industry} {org type} in {city}"`, as well as directory listings, association member lists, event exhibitor lists, grant/tender databases, news ("opens new clinic", "raises Series A"), and job postings that signal need **[signals TBD]**.
2. **Lookalike search:** start from VaxOn's best existing customers, then look for similar organizations, using semantic search (Exa) or Claude reasoning.
3. **Structured sources:** business registries and industry directories. These are the most reliable and are preferred where they exist.
4. **Normalize and deduplicate:** canonical domain (strip `www`, follow redirects) plus a fuzzy name match. The record is skipped if it's already present, suppressed, or an existing customer.

### C.2 How suitability is evaluated
- **Hard rules (pass/fail, code + Claude extraction):** geography, industry, size band, org type, and exclusions. If any fails, the record is `DISQUALIFIED` with the reason.
- **Soft signals (weighted):** technology used, growth signals, regulatory triggers, recent news, and need indicators **[TBD with VaxOn]**.
- Claude returns a structured verdict: `fit: yes/no/unsure`, a per-rule result, `evidence[]` (URL + quote), and `confidence`. **Rule: no evidence, no claim.** A field without a source stays empty and is never guessed.
- `unsure` → the record goes to human review instead of being forced into a decision.

### C.3 How decision-makers are identified
1. **Target-role map from Config:** primary titles (e.g. Owner, CEO, Operations Director **[TBD]**), secondary titles (influencers), and titles to exclude.
2. Search order: (a) the org's own team, leadership and contact pages; (b) press releases and news quotes; (c) registry filings (directors/officers); (d) an enrichment provider's people database; (e) conference speaker lists and association boards.
3. Claude maps the titles it finds to the role map. In small orgs the owner or GM is usually the decision-maker; in larger ones it's the department head. Claude ranks the people and gives a reason for each.
4. **Is the person still in the role?** The role must be confirmed by **two or more independent sources**, or by one source dated within the last 12 months. Otherwise the contact is flagged `role_unverified`.

### C.4 How contact information is enriched and verified
1. Email: provider waterfall → pattern inference (e.g. `first.last@domain`) **only** as a last resort, and always verified afterwards.
2. Verification statuses: `valid` · `catch_all` (accept-all domain, risky) · `invalid` · `unknown` · `role_based` (info@, sales@).
3. Cross-checks: the email domain matches the org domain; the name matches the email pattern; the person is confirmed at the org.
4. Phone (optional): only work numbers published by the org or a licensed provider.
5. Suppression check: do-not-contact list, unsubscribes, existing customers.
6. **Re-verify** before outreach if the last check is more than 90 days old.

### C.5 How prospects are scored
Two separate scores, so a great-fit org with bad data isn't mixed up with an average org that has perfect data:

- **Fit score (0–100):** weighted ICP signals, e.g. industry match 25, size band 20, geography 15, need/trigger signals 25, technology/other 15 **[weights TBD]**.
- **Data confidence (0–100):** email verification status, role currency, number of independent sources, how recent the data is.
- **Tier:** A = fit ≥ 75 and confidence ≥ 70; B = fit ≥ 60; C = others; plus a one-line rationale written by Claude.
- Weights are tuned against reviewer approve/reject decisions after the first ~100 reviewed records.

### C.6 How information is stored
- Upsert into Sheets by stable IDs; batched writes (≤ 1 write call per stage per batch) to stay within API quotas.
- Each factual field has an Evidence row (URL, quote, retrieved_at, stage).
- Status fields drive the pipeline, so the sheet is also the work queue.
- Nobody deletes rows. Disqualified or rejected records stay so they aren't rediscovered, and are filtered out of the review views.

---

## D. Data Schema (Google Sheets)

One spreadsheet, **7 tabs**. Relationships: `Organizations 1─* Contacts`, `Organizations/Contacts 1─* Evidence`, `Runs 1─* (any row via last_run_id)`.

### D.1 `Organizations`
| Column | Type | Notes |
|---|---|---|
| org_id | Text (PK) | `org_` + hash of canonical domain |
| org_name | Text | |
| domain | Text (URL) | Canonical, lower-case |
| website_url | URL | |
| industry | Dropdown | From the Lookups list |
| sub_industry | Text | |
| org_type | Dropdown | e.g. private / public / non-profit / government **[TBD]** |
| employee_count | Number | Best estimate |
| size_band | Dropdown | 1–10, 11–50, 51–200, 201–1000, 1000+ |
| revenue_band | Dropdown | Optional |
| country | Dropdown | ISO country |
| region_state | Text | |
| city | Text | |
| address | Text | Optional |
| linkedin_url | URL | For manual checks only |
| discovery_source | Dropdown | search / directory / registry / lookalike / manual |
| source_url | URL | Where the org was first found |
| fit_verdict | Dropdown | yes / no / unsure |
| disqualify_reason | Text | |
| fit_score | Number 0–100 | |
| confidence_score | Number 0–100 | |
| tier | Dropdown | A / B / C |
| score_rationale | Text | One line |
| signals | Text | Semicolon-separated triggers |
| pipeline_status | Dropdown | DISCOVERED, QUALIFIED, DISQUALIFIED, NEEDS_REVIEW, NO_DM_FOUND, READY_FOR_REVIEW, APPROVED, REJECTED, EXPORTED |
| review_status | Dropdown | pending / approved / rejected / corrected |
| reviewer | Text | |
| notes | Text | Free text for people |
| created_at | Datetime (ISO 8601 UTC) | |
| updated_at | Datetime | |
| last_verified_at | Datetime | |
| last_run_id | Text (FK → Runs) | |

### D.2 `Contacts`
| Column | Type | Notes |
|---|---|---|
| contact_id | Text (PK) | `ct_` + hash(org_id + normalized full name) |
| org_id | Text (FK → Organizations) | |
| org_name | Text (lookup) | Filled by formula/VLOOKUP for readability |
| first_name / last_name / full_name | Text | |
| job_title | Text | As published |
| role_category | Dropdown | primary_dm / secondary / influencer |
| seniority | Dropdown | owner/C-level / VP/director / manager / other |
| department | Dropdown | |
| email | Text (email) | |
| email_status | Dropdown | valid / catch_all / invalid / unknown / role_based / not_found |
| email_provider | Text | Which provider found it |
| phone | Text | E.164 format |
| phone_status | Dropdown | verified / unverified / not_found |
| linkedin_url | URL | |
| source_url | URL | Main evidence of the person + role |
| role_verified | Checkbox | ≥ 2 sources, or 1 within the last 12 months |
| verification_status | Dropdown | verified / partially_verified / unverified / failed |
| confidence_score | Number 0–100 | |
| lawful_basis | Dropdown | legitimate_interest / consent / n/a (GDPR) |
| do_not_contact | Checkbox | |
| review_status | Dropdown | pending / approved / rejected / corrected |
| notes | Text | |
| created_at / updated_at / last_verified_at | Datetime | |
| last_run_id | Text (FK → Runs) | |

### D.3 `Evidence` (audit trail)
| Column | Type | Notes |
|---|---|---|
| evidence_id | Text (PK) | |
| entity_type | Dropdown | organization / contact |
| entity_id | Text (FK) | org_id or contact_id |
| field_name | Text | e.g. `employee_count`, `job_title` |
| value | Text | |
| source_url | URL | |
| quote | Text | Short supporting excerpt (≤ 300 chars) |
| source_type | Dropdown | org_website / news / registry / directory / provider / search_snippet |
| retrieved_at | Datetime | |
| stage | Dropdown | discovery / qualify / people / enrich / verify |
| run_id | Text (FK → Runs) | |

### D.4 `Runs` (observability)
run_id · started_at · finished_at · trigger (schedule/manual) · stage · records_in · records_out · errors · llm_input_tokens · llm_output_tokens · search_calls · enrichment_credits · est_cost_usd · status · notes

### D.5 `Config` (edited by people)
key · value · description. Examples: `target_countries`, `target_industries`, `size_min`, `size_max`, `primary_titles`, `secondary_titles`, `excluded_titles`, `search_seed_keywords`, `score_weights` (JSON), `max_orgs_per_run`, `monthly_budget_usd`.

### D.6 `Suppression`
value · type (domain / email / org_name) · reason (customer / competitor / unsubscribed / do-not-contact / legal request) · added_by · added_at

### D.7 `Lookups`
Lists for the dropdowns: industries, size bands, statuses, countries, role categories. Data validation on the main tabs points at these ranges.

**Sheet conventions:** row 1 is frozen headers; IDs are generated only by the agent; people edit only `review_status`, `reviewer`, `notes`, `do_not_contact`, and the Config and Suppression tabs (other columns are protected ranges); filtered views such as "Tier A ready for review" and "Needs review".

---

## E. Implementation Roadmap

| Phase | Scope | Exit criteria | Est. effort |
|---|---|---|---|
| **0. Discovery & setup** | Answer the interview; write the ICP and role map; create the Sheet with the schema; set up API keys; **hand-label a golden set of 30–50 orgs** (good fit / bad fit, with their real decision-makers) | Signed-off ICP; empty sheet with validation; golden set | 3–5 days |
| **1. MVP: Discover → Qualify → Find DM → Sheets** | Python orchestrator; Discovery + Qualifier + People Researcher using Claude web search/fetch; structured outputs; writes to Organizations/Contacts/Evidence/Runs; run by hand from the command line; no paid enrichment yet (emails only when published) | ≥ 80% agreement with the golden set on fit; ≥ 70% correct decision-maker; cost per org measured; 50 real orgs processed end to end | 1.5–2 weeks |
| **2. Enrichment & verification** | Email finder waterfall + verifier; role-currency check; suppression list; data confidence score | ≥ 90% of "valid" emails really deliverable (bounce test on a sample); no suppressed contacts written | 1–1.5 weeks |
| **3. Scoring, automation & QA** | Fit + confidence scoring and tiers; scheduled runs (GitHub Actions); dedup hardening; retries; budget caps; QA critic sampling; Slack/email run summary; feedback loop from reviewer decisions | Runs unattended for 2 weeks within budget; reviewers approve ≥ 70% of Tier A | 1.5–2 weeks |
| **4. CRM & outreach handoff** | Push approved contacts to the CRM; sync status back; re-verification before export | Approved → CRM with no manual copying | 1 week |
| **5. Scale & optimize** | Move to Postgres if needed (Sheets as the view); Haiku/Sonnet routing and Batch API for cost; more discovery sources; dashboard; optional move to Managed Agents | Cost per qualified lead down ≥ 30% from Phase 3 | Ongoing |

The MVP is deliberately narrow. It shows that the agent can find **the right organizations** and **the right people**, with cited evidence, before we pay for enrichment.

---

## F. Risks and Limitations

### Technical
- **Hallucinated or mismatched facts** (wrong person, outdated title, wrong org with a similar name). *Mitigation:* the evidence-or-empty rule, schema-enforced outputs, matching on domain, two-source role checks, the golden-set eval, QA sampling, and human review before any outreach.
- **Websites that block bots or need JavaScript**, CAPTCHAs, rate limits. *Mitigation:* polite crawling (honor robots.txt, throttle), Playwright fallback, skip and flag instead of trying to get around blocks.
- **Google Sheets limits:** 10M cells per spreadsheet; the API allows about 300 requests per minute per project and about 60 per minute per user; concurrent human edits can clash with agent writes. *Mitigation:* batched writes, protected columns, a planned move to Postgres.
- **Non-determinism:** the same org can score slightly differently between runs. *Mitigation:* structured rubrics, stored rationales, re-scoring only on purpose.

### Unreliable data sources
- Employee counts and revenue on third-party sites are often estimates, and can be years old.
- Team pages are often out of date; people change jobs (roughly 20–30% of B2B contact data goes stale each year).
- Email finders return guesses. "Catch-all" domains can't be confirmed as deliverable.
- Search engine results change and are tilted towards SEO-heavy organizations; small and offline organizations are under-represented.

### API restrictions
- **LinkedIn:** no scraping (ToS + legal risk). Manual check links only, or licensed provider data.
- Enrichment providers' ToS limit how data can be stored or re-exported; some ban re-sale or storage after the contract ends.
- Claude API rate limits depend on the account tier; web search is billed per call; the Batch API has up to 24-hour turnaround.
- Search API ToS (e.g. about storing results) must be checked per provider.

### Privacy and compliance
- **GDPR / UK GDPR** (if targeting the EU/UK): B2B prospecting usually relies on *legitimate interest* — that requires a documented legitimate interest assessment (LIA), data minimization, telling people where their data came from (Art. 14) within one month or at first contact, honoring objections and erasure, and a retention policy. **ePrivacy/PECR** rules on cold email differ by country (some EU countries need consent even for B2B).
- **CAN-SPAM** (US), **CASL** (Canada, which is stricter), and others depending on target markets **[TBD]**.
- Personal emails and phones (non-work) must not be collected.
- Storing personal data in Google Sheets: access control, sharing settings, and a Data Processing Agreement with Google Workspace are needed.
- If VaxOn is in **healthcare/pharma**, extra rules may apply to marketing to healthcare professionals (HCPs) **[TBD]**.

### Operating costs
- Costs grow with research depth, not only volume. Runaway loops or very large pages can increase token use. *Mitigation:* per-record and per-run budget caps, a monthly budget in Config, cost logged per run, alerts at 80% of budget.
- Enrichment providers often need annual contracts or seats. Start on monthly plans or credits.

### Potential failure points
| Failure | Detection | Response |
|---|---|---|
| Search/LLM/provider API outage or 429 | Error counts in Runs | Exponential backoff; resume from status |
| Schema/format drift in LLM output | Pydantic validation failure | Retry once; then mark `NEEDS_REVIEW` |
| Sheets quota exceeded / edit conflict | API errors | Batch + backoff; protected ranges |
| Duplicate orgs from name variants | Dedup report | Domain-based keys; fuzzy match review |
| Silent quality decay (prompts, model updates, site changes) | Weekly golden-set eval | Alert if accuracy drops > 10 points |
| Contact data going stale | `last_verified_at` age | Re-verify before export |
| Credentials leaked | Secret scanning | Secrets only in a secret manager; never in the Sheet |

---

## G. Interview: questions for VaxOn

Answers will be recorded in `docs/02-requirements.md` and will fill in every **[TBD]** above.

**1. Business & offer**
1. What does VaxOn sell, and what problem does it solve? What does a typical deal look like (price, sales cycle, one-off vs. recurring)?
2. Who are 5–10 of your best current customers (names/domains)? These become the lookalike seeds and the core of the golden set.
3. Who are your competitors (so we can exclude them, or target their customers)?

**2. Ideal customer profile (what "eligible" means)**
4. Which industries / organization types are eligible? Which are explicitly excluded?
5. What size range (employees, revenue, number of sites/locations/beds…)?
6. Which countries/regions/cities, and in what priority order?
7. What are the hard disqualifiers (e.g. already uses X, government-owned, too small)?
8. What buying signals mean "contact them now" (new funding, expansion, hiring for a role, regulation deadline, tender, accreditation…)?

**3. Decision-makers**
9. Which job titles make the buying decision? Which influence it? Do these differ by org size?
10. How many contacts per organization do you want (1 primary, or a buying committee of 2–3)?
11. Do you need phone numbers, or is work email enough?

**4. Volume, quality & budget**
12. How many new qualified organizations/contacts per week or month do you need?
13. Which matters more: high volume with some noise, or fewer, highly verified leads?
14. What monthly budget ceiling for APIs and data providers?
15. Who will review records in the Sheet, and how much time a week can they give?

**5. Existing tools & accounts**
16. Do you use a CRM (HubSpot, Pipedrive, Salesforce…)? An outreach tool (Lemlist, Instantly, Apollo sequences…)?
17. Do you already pay for any data provider (Apollo, ZoomInfo, Lusha, Hunter, Crunchbase…)?
18. Do you have a Google Workspace account where the Sheet and a service account should live? A Claude API (Anthropic Console) account?
19. Any industry directories, association lists, registries or databases you already know are good sources?

**6. Compliance**
20. Which countries will you contact people in? (This determines GDPR/PECR/CASL obligations.)
21. Is VaxOn in a regulated area (e.g. healthcare/vaccines/pharma) where marketing to professionals has extra rules?
22. Do you have a privacy policy / legitimate interest assessment for prospecting, and a do-not-contact list?

**7. Operations**
23. Where should this run: GitHub Actions (free, simple), your own cloud (GCP/AWS), or Anthropic-hosted Managed Agents?
24. How technical is the team that will maintain it (edit Config only vs. change code)?
25. How often should it run (daily, weekly), and who gets the run summaries (Slack, email)?
26. Outreach language(s): should the agent also draft personalized first lines, or only research?
