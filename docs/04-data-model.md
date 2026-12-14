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
| Column | Type | Example / notes |
|---|---|---|
| contact_id | ID | |
| org_id | ID (→ Organizations) | |
| org_name | Text | Copied for readability |
| role | Dropdown | Primary DM / Secondary DM / Influencer |
| full_name | Text | |
| first_name / last_name | Text | |
| job_title | Text | As published: "Director of Human Resources" |
| title_group | Dropdown | HR Director/Manager · Benefits · Wellness · Occupational Health · CHRO · Principal/Head of School · School Nurse · School Operations · University Health Services · Student Affairs · Facility Administrator · Senior Living Administrator · Procurement · Owner/GM · Other |
| email | Text | Work email only |
| email_status | Dropdown | Published · Pattern inferred · Not found |
| email_check | Dropdown | MX ok · No MX · Role address |
| phone | Text | Work number, if published |
| source_url | URL | Page that shows the person + title |
| linkedin_search_url | URL | Link for the owner to check by hand (not scraped) |
| role_confirmed | Dropdown | 2+ sources · 1 recent source (< 12 months) · Unconfirmed |
| verification_status | Dropdown | Unverified / Verified / Corrected / Failed |
| verifier_note | Text | |
| review_status | Dropdown | **Owner** |
| owner_notes | Text | **Owner** |
| do_not_contact | Checkbox | **Owner** |
| created_at / updated_at / last_verified_at | Date-time | |

### 2.3 `Evidence`
evidence_id · entity_type (Organization/Contact) · entity_id · field (e.g. `local_staff`, `job_title`, `vaccination_service_status`) · value · source_url · quote (≤ 300 chars) · source_type (Org website / Registry / Public list / News / Directory / Search result / Competitor site / Public record) · retrieved_at · run_id

### 2.4 `Approved Leads` (handoff tab, flattened)
approved_at · org_id · org_name · segment · sub_segment · city · county · zone · local_staff · tier · vaccination_service_status · current_provider · **primary_name · primary_title · primary_email · primary_phone · secondary_name · secondary_title · secondary_email · influencer_name · influencer_title · influencer_email** · owner_notes · exported_to_outreach_at (set later by the outreach agent)

### 2.5 `Work Queue`
work_unit_id · priority · zone · segment · business_size_class · county · source (which list it starts from) · status (Pending / In progress / Done / Paused) · orgs_found · orgs_qualified · cursor (where to resume) · started_at · finished_at

### 2.6 `Suppression`
value · type (Domain / Org name / Email) · reason (Competitor / Existing customer / Opted out / Owner request) · added_by · added_at

### 2.7 `Run Log`
run_id · started_at · finished_at · work_unit_id · orgs_processed · qualified · contacts_found · verified · corrected · failed · errors · stopped_reason (Done / Org limit / Usage limit / Error) · notes

---

## 3. Scoring (uses the categories above)

**Fit score (0–100):** how valuable the site is for VaxOn.
| Factor | Points |
|---|---|
| Local staff band (20–49 → 8 … 1,000+ → 35) | 35 |
| Distance (Zone 1 near Cary → 20, Zone 2 far → 5) | 20 |
| Vaccination service status (past on-site, competitor or pharmacy partner → 20; none found → 12; health dept → 10; in-house → 3) | 20 |
| Extra population (students / residents VaxOn can also vaccinate) | 15 |
| Buying signals (wellness program, benefits fair, new site, growth) | 10 |

**Confidence score (0–100):** how much the data can be trusted, based on contacts found (3/3 best), email status, how roles were confirmed, and how fresh the sources are.

**Tier:** A = fit ≥ 70 and confidence ≥ 60 · B = fit ≥ 50 · C = the rest. The weights are a starting point and get tuned from the owner's weekly approve/reject decisions.
