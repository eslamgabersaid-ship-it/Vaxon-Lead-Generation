# VaxOn Lead Generation Agent: Categories and Google Sheet Data Model (for approval)

**Status:** proposal, not built. This replaces §D of `01-system-proposal.md`.
**Related:** `03-workflow.md` (how rows are made), `../DECISIONS.md` (why).

---

## 1. How each organization is categorized

Each organization row (one row per **site**) has these category fields. All values come from fixed lists in the `Lookups` tab, so filters and pivots stay clean.

### 1.1 Segment and sub-segment

| `segment` | `sub_segment` values |
|---|---|
| **Business** | Manufacturing · Distribution & Warehousing · Retail · Technology & Software · Life Sciences, Biotech & Pharma · Professional Services (legal, accounting, consulting, engineering) · Finance & Insurance (incl. credit unions) · Construction & Trades · Automotive (dealers, service) · Hospitality & Food Service · Transportation & Logistics · Utilities & Energy · Real Estate & Property Management · Media & Telecom · Other Business |
| **K-12 Education** | Public School · Public School District · Charter School · Private School |
| **Higher Education** | Public University · Private University/College · Community College · Technical/Other |
| **Senior Living** | Independent Living · Assisted Living (adult care home) · Memory Care · Skilled Nursing Facility · CCRC (continuing care community) |
| **Government** | Municipality (city/town) · County · State Agency · Federal Agency Office · Public Authority (transit, water, airport, housing) |

Businesses also get `naics_code` (2–4 digit industry code) when a source gives one, so the industry label can be checked.

### 1.2 Business size class (Business segment only)
| `business_size_class` | Local staff at the site |
|---|---|
| Mid-size | 20–249 (Zone 1) · 100–249 (Zone 2) |
| Large employer | 250+ |

*(Proposed split, to confirm. It defines which work units count as "mid-size businesses" and which as "largest employers".)*

### 1.3 Site structure
| Field | Values | Why |
|---|---|---|
| `site_type` | Single site · Headquarters · Branch/Location · School campus · District office | One clinic happens per site |
| `parent_org_id` | Links a branch to its company HQ row, or a **school to its district** row | Public schools are targeted at **both** levels (owner, 2026-12-14) |

### 1.4 Geography and size
| Field | Values |
|---|---|
| `zone` | Zone 1 (≤ 50 mi, 20+) · Zone 2 (50–200 mi, 100+) · Out of area |
| `county` | NC county |
| `local_size_band` | 20–49 · 50–99 · 100–249 · 250–499 · 500–999 · 1,000+ |
| `population_served` | Students (schools/colleges) or residents/licensed beds (senior living) |

### 1.5 Current vaccination service (new)
| `vaccination_service_status` | Meaning | What it means for VaxOn |
|---|---|---|
| **None found** | Searched; no sign of on-site vaccination | Greenfield: explain the onsite clinic model |
| **Competitor provider** | Evidence another provider runs clinics there (`current_provider` names it) | Switch opportunity: time outreach before their booking window |
| **Health department** | County health department runs their clinic (common for public schools) | Complement: staff clinics, or schools the department doesn't cover |
| **Pharmacy partner** | Long-term-care pharmacy or retail pharmacy vouchers (common in senior living) | Switch: VaxOn handles Medicare billing on site |
| **In-house** | Own occupational health / student health center gives shots | Low fit, unless the evidence shows gaps (e.g. staff only) |
| **Past on-site clinic, provider unknown** | e.g. "flu shot clinic" in a newsletter, provider not named | Warm: they already value onsite clinics |
| **Not checked** | Not looked at yet | — |

Supporting fields: `current_provider`, `service_evidence_url`, `service_evidence_date`, `service_season` (e.g. 2025–26).

**Limitation:** "None found" means *no public evidence*, not *proven none*. Most organizations don't publish this, so the field is a signal for prioritizing and timing outreach, never a reason to disqualify.

### 1.6 Pipeline categories
| Field | Values |
|---|---|
| `fit_status` | Qualified · Needs review · Disqualified |
| `disqualify_reason` | Out of NC · Out of range · Too small · Excluded type · Competitor · Existing customer · Duplicate · Closed |
| `tier` | A · B · C (from the scores in §3) |
| `verification_status` | Unverified · Verified · Corrected · Failed |
| `review_status` | Pending · Approved · Rejected · Corrected |

---

## 2. Google Sheet structure

One spreadsheet, **"VaxOn Lead Database"**, separate from the owner's CRM. The agent reads the CRM only to skip existing customers and contacts.

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ CONTACTS : "has up to 3 roles"
    ORGANIZATIONS ||--o{ ORGANIZATIONS : "parent of (HQ→branch, district→school)"
    ORGANIZATIONS ||--o{ EVIDENCE : "facts backed by"
    CONTACTS ||--o{ EVIDENCE : "facts backed by"
    WORK_QUEUE ||--o{ ORGANIZATIONS : "produced"
    RUN_LOG ||--o{ ORGANIZATIONS : "last touched"
    ORGANIZATIONS ||--o| APPROVED_LEADS : "copied when approved"
    SUPPRESSION }o--o{ ORGANIZATIONS : "blocks"
```

| # | Tab | Who writes | Purpose |
|---|---|---|---|
| 1 | `Organizations` | Agent (owner edits review columns only) | One row per site, with category, size, location, score and service status |
| 2 | `Contacts` | Agent (owner edits review columns only) | Up to 3 rows per org: primary DM, secondary DM, influencer |
| 3 | `Evidence` | Agent only | Source URL + quote for every fact (audit trail) |
| 4 | `Approved Leads` | Agent only | One flat row per approved org with its 3 contacts: the handoff to the future outreach agent |
| 5 | `Work Queue` | Agent (owner may reorder) | Segment × county units, in the owner's order, with progress |
| 6 | `Suppression` | Owner + agent | Do not research: competitors, existing customers, opt-outs |
| 7 | `Lookups` | Owner | The category lists in §1 (dropdowns) |
| 8 | `Run Log` | Agent only | Each run: what was done, counts, errors, usage note |

Owner review uses two **filter views** on `Organizations`: "Ready for review" (verified + pending, tier A first) and "Needs review" (fit unclear). These are views, not extra tabs.

**Live sheet:** [VaxOn Lead Database](https://docs.google.com/spreadsheets/d/1gYGybe0I-3AAH3H4XMJ6hptjWYffCGtPaFvPsoQG-Jc/edit). Dropdowns read their lists from the `Lookups` tab. A third filter view, "Imported from Brevo, not verified", is on both `Organizations` and `Contacts`.

**Columns added for the Brevo import (D19), on both `Organizations` and `Contacts`:** `previously_contacted` (Yes/No), `prior_source` (which Brevo tabs the row came from), `import_flags` (what to check, highlighted yellow). On `Organizations`, `contacts_found` and `missing_roles` are **formula columns** (one formula in row 2 calculates the whole column from `Contacts`): the agent never writes to them. New dropdown values: `email_status = From prior list (unverified)`, Evidence `source_type = Prior list (Brevo)`.

### 2.1 `Organizations`
| Column | Type | Example / notes |
|---|---|---|
| org_id | ID | `org_7f3a…` (from domain + site address) |
| org_name | Text | Acme Manufacturing (Morrisville plant) |
| parent_org_id | ID (→ Organizations) | HQ row or school district row; blank if none |
| segment | Dropdown | Business |
| sub_segment | Dropdown | Manufacturing |
| business_size_class | Dropdown | Mid-size / Large employer / blank |
| naics_code | Text | 3254 |
| site_type | Dropdown | Branch/Location |
| website | URL | acme.com |
| phone_main | Text | Main published line |
| street_address | Text | |
| city | Text | Morrisville |
| county | Dropdown | Wake |
| zip | Text | 27560 |
| latitude / longitude | Number | From the US Census geocoder |
| distance_miles | Number | 6.4 (straight line from Cary 27511) |
| zone | Dropdown | Zone 1 |
| local_staff | Number | 180 |
| local_size_band | Dropdown | 100–249 |
| staff_source | Text | "NC Commerce largest employers, Q3 2026, band 100–249" |
| population_served | Number | Students / residents (blank for businesses) |
| vaccination_service_status | Dropdown | Past on-site clinic, provider unknown |
| current_provider | Text | Named only when the evidence says so |
| service_evidence_url | URL | |
| service_evidence_date | Date | |
| signals | Text | e.g. "wellness program; benefits fair in Oct" |
| fit_status | Dropdown | Qualified |
| disqualify_reason | Dropdown | |
| fit_score | 0–100 | |
| confidence_score | 0–100 | |
| tier | Dropdown | A |
| score_rationale | Text | One line |
| contacts_found | Number 0–3 | |
| verification_status | Dropdown | Verified |
| verifier_note | Text | What the verifier checked or corrected |
| review_status | Dropdown | **Owner** sets this |
| owner_notes | Text | **Owner** |
| discovery_source | URL | Where the org was first found |
| work_unit_id | ID (→ Work Queue) | |
| created_at / updated_at / last_verified_at | Date-time (ET) | |
| last_run_id | ID (→ Run Log) | |

### 2.2 `Contacts`
One row per role per site, so **always 3 rows per qualified org**: Primary DM, Secondary DM, Influencer. **Plus** (owner, D33) up to 2 extra rows for any benefits manager (role Secondary DM) or wellness coordinator (role Influencer) found at the org, in any segment. If a role can't be filled, its row stays with `full_name` blank, `email_status = Not found`, and a LinkedIn search link, so the gap shows in the owner's review.

| Group | Column | Type | Example / notes |
|---|---|---|---|
| Keys | contact_id | ID | |
| | org_id | ID (→ Organizations) | |
| | org_name | Text | Copied for readability |
| Role | role | Dropdown | Primary DM / Secondary DM / Influencer |
| | full_name, first_name, last_name | Text | Dana Lee |
| | job_title | Text | As published: "Director of Human Resources" |
| | title_group | Dropdown | HR Director/Manager · Benefits · Wellness · Occupational Health · CHRO · Principal/Head of School · School Nurse · School Operations · University Health Services · Student Affairs · Facility Administrator · Senior Living Administrator · Procurement · Owner/GM · Other |
| | role_source_count | Number | How many independent sources show this person in this role |
| | newest_source_date | Date | Date of the most recent of those sources |
| | role_confirmed | Dropdown | 2+ sources · 1 recent source (< 12 months) · 1 older/undated source · Unconfirmed |
| Email | email | Text | Work email only, never personal |
| | email_type | Dropdown | Named (dana.lee@…) · Role address (hr@…, benefits@…) |
| | email_status | Dropdown | Published · Pattern inferred (confirmed pattern) · Pattern guessed · Not found |
| | mailbox_check | Dropdown | Not checked · Deliverable · Catch-all (domain accepts everything) · Undeliverable · Bounced (reported back by the outreach agent) |
| | mailbox_checked_at / mailbox_check_source | Date / Text | e.g. 2027-01-12 / ZeroBounce free tier |
| | email_pattern_basis | Text | e.g. "3 published staff emails at acme.com use first.last" |
| | email_check | Dropdown | MX ok · No MX · Syntax error (free checks; no paid mailbox check) |
| Phone | phone | Text | Work number in (919) 555-0123 format |
| | phone_ext | Text | Extension, if published |
| | phone_type | Dropdown | Direct line · Main line + extension · Main line only · Not found |
| | phone_source_url | URL | Where the number is published |
| Sources | source_url | URL | Main page that shows the person + title |
| | linkedin_search_url | URL | Search link for the owner to check by hand (not scraped) |
| Quality | confidence_score | 0–100 | See §3.2 |
| | verification_status | Dropdown | Unverified / Verified / Corrected / Failed |
| | verifier_note | Text | What the verifier checked or corrected |
| Owner | review_status | Dropdown | **Owner** |
| | owner_notes | Text | **Owner** |
| | do_not_contact | Checkbox | **Owner** |
| Dates | created_at / updated_at / last_verified_at | Date-time | |

**Never collected:** personal emails, mobile or home numbers, home addresses, social profiles other than the LinkedIn search link, date of birth, photos, or any health information.

### 2.3 `Evidence`
evidence_id · entity_type (Organization/Contact) · entity_id · field (e.g. `local_staff`, `job_title`, `vaccination_service_status`) · value · source_url · quote (≤ 300 chars) · source_type (Org website / Registry / Public list / News / Directory / Search result / Competitor site / Public record) · retrieved_at · run_id

### 2.4 `Approved Leads` (handoff tab, flattened)
approved_at · org_id · org_name · segment · sub_segment · city · county · zone · local_staff · tier · vaccination_service_status · current_provider · **primary_name · primary_title · primary_email · primary_phone · secondary_name · secondary_title · secondary_email · influencer_name · influencer_title · influencer_email** · owner_notes · exported_to_outreach_at (set later by the outreach agent)

### 2.5 `Work Queue`
work_unit_id · priority · zone · segment · business_size_class · county · source (which list it starts from) · status (Pending / In progress / Done / Paused) · orgs_found · orgs_qualified · cursor (where to resume) · started_at · finished_at

### 2.6 `Suppression`
value · type (Domain / Org name / Email) · reason (Competitor / Existing customer / Opted out / Owner request) · added_by · added_at · notes (e.g. the customer's address)

### 2.7 `Run Log`
run_id · started_at · finished_at · work_unit_id · orgs_processed · qualified · contacts_found · verified · corrected · failed · errors · stopped_reason (Done / Org limit / Usage limit / Error) · notes

---

## 3. Scoring (uses the categories above)

### 3.1 Fit score (0–100, one per site)
How valuable the site is for VaxOn.
| Factor | Points |
|---|---|
| Local staff band (20–49 → 8 … 1,000+ → 35) | 35 |
| Distance (Zone 1 near Cary → 20, Zone 2 far → 5) | 20 |
| Vaccination service status (past on-site, competitor or pharmacy partner → 20; none found → 12; health dept → 10; in-house → 3) | 20 |
| Extra population (students / residents VaxOn can also vaccinate) | 15 |
| Buying signals (wellness program, benefits fair, new site, growth) | 10 |

### 3.2 Contact confidence score (0–100, one per contact)
How much the contact data can be trusted: is this the right person, and will the email and phone reach them?

| Factor | Points | Scale |
|---|---|---|
| **Person & role** | 40 | 2+ independent sources → 40 · 1 source < 12 months old → 25 · 1 older or undated source → 10 · unconfirmed → 0 |
| **Email** | 35 | Mailbox check **Deliverable** → 35 (any source) · **Undeliverable or Bounced → 0** (any source) · otherwise: published named email on an official page → 35 · pattern inferred from a confirmed pattern (2+ published emails at the domain follow it) + MX ok → 20 · pattern guessed + MX ok → 10 · role address (hr@) → 8 · not found or no MX → 0 |
| **Phone** | 15 | Direct line → 15 · main line + extension → 10 · main line only → 5 · not found → 0 |
| **Freshness** | 10 | Newest source ≤ 6 months → 10 · ≤ 12 months → 6 · older/undated → 2 |

A **Catch-all** result leaves the email points as they were (the domain accepts every address, so the check can't confirm the mailbox).

Verifier override: `Failed` → score 0; `Corrected` → recomputed from the corrected data.

Bands shown in the Sheet: **High ≥ 70** (ready to use) · **Medium 40–69** (usable; check the email) · **Low < 40** (needs manual research).

### 3.3 Organization confidence score (0–100, one per site)
| Part | Weight | How |
|---|---|---|
| **Contacts** | 70 | 0.7 × (50% primary DM score + 30% secondary DM score + 20% influencer score); a missing role counts as 0 |
| **Headcount evidence** | 15 | Official public list or registry → 15 · company's own statement → 10 · job posts / indirect estimate → 5 |
| **Address** | 10 | Exact geocoder match → 10 · approximate (street or ZIP level) → 5 |
| **Vaccination service checked** | 5 | Checked (any result, including "None found") → 5 · not checked → 0 |

### 3.4 Tier
A = fit ≥ 70 and organization confidence ≥ 60 · B = fit ≥ 50 · C = the rest. The weights are a starting point and get tuned from the owner's weekly approve/reject decisions.
