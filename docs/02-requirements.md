# VaxOn Lead Generation Agent: Requirements (Session 1 interview)

Recorded 2026-12-14 from the owner's answers. This file overrides the **[TBD]** items in `01-system-proposal.md`. Decisions and their reasons are in `../DECISIONS.md`.

## 1. Business context
- VaxOn (vaxonus.com, Cary NC 27511) runs fully managed **on-site / mobile flu and COVID-19 vaccination clinics**. It bills insurance and Medicare directly, so covered participants cost the organization $0. A minimum guarantee may apply, set in each proposal.
- Clinics run September–November. The website recommends booking 4–6 weeks ahead. Capacity is about 200 people in 4–6 hours, or a 100-bed facility in 3–4 hours.
- Business facts come from `vaxon-linkedin-agent/vaxon-website-knowledge.md` and `vaxon-seo-agent/knowledge/brand-facts.md`. We reuse them and don't keep a third copy.
- Competitors (for exclusion/suppression): see `vaxon-linkedin-agent/competitor-intelligence.md` §1 (Josefs Pharmacy, Passport Health, Ramp Health, WakeMed Corporate Wellness, CVS, Harris Teeter, Southern Village Pharmacy, AFC, Concentra, …).

## 2. Eligibility rules (ICP)
Center point: **Cary, NC 27511** (35.7915, -78.7811).

| Zone | Distance from Cary | Minimum size | What this covers (straight-line) |
|---|---|---|---|
| **Zone 1** | ≤ 50 miles, NC | **20+ local staff** (minimum participation waived for new clients) | Raleigh, Durham, Chapel Hill, RTP, Johnston/Harnett/Chatham/Franklin/Granville counties; Fayetteville (51 mi) is just outside |
| **Zone 2** | 50–200 miles, **NC only** | **100+ local staff** | Rocky Mount, Greensboro, Greenville, Winston-Salem, Wilmington, Charlotte (VA and SC excluded: VaxOn serves NC only) |
| Out | > 200 miles | — | e.g. Asheville (212 mi) |

### 2.1 Eligible segments
1. Businesses and corporations
2. Private, charter **and public** schools and educational institutions
3. Colleges and universities (incl. community colleges)
4. Senior living communities and assisted living facilities (incl. skilled nursing, memory care, CCRCs)
5. Municipalities and government agencies
6. Other organizations with substantial employee populations or communities

**Excluded:** hospitals and health systems, churches, non-profits, staffing agencies, competitors.

### 2.2 Size measure by segment (proposed, to confirm)
| Segment | Size measure used for the threshold |
|---|---|
| Businesses, government | Staff **at that site** (owner confirmed: local staff = potential shots per site) |
| Schools | Staff count, plus student enrollment recorded separately |
| Colleges | Staff + students (IPEDS) |
| Senior living | Staff, plus licensed beds / residents recorded separately (residents are Medicare patients VaxOn can vaccinate) |

## 3. Decision-makers: three roles per organization
Each organization gets a **Primary decision-maker**, a **Secondary decision-maker** and an **Influencer**. Titles depend on the segment:

| Segment | Primary DM | Secondary DM | Influencer |
|---|---|---|---|
| Businesses | CHRO / VP HR / HR Director (owner or GM if no HR, < 100 staff) | Benefits Manager / HR Manager | Employee Wellness Coordinator, Occupational Health / EHS Manager, Facilities Manager, Procurement & Vendor Management Director |
| Private & charter schools | Head of School / Principal | School Operations Director / Business Manager | School Nurse |
| Colleges & universities | HR Director / CHRO (owner, D32: VaxOn targets employees) | Benefits Manager / HR Manager | Employee Wellness Coordinator, University Health Services Director, Procurement |
| Senior living | Senior Living Administrator / Executive Director | Director of Nursing / Health Services | Facility Administrator, Wellness/Activities Director, regional operations |
| Municipalities & government | HR Director | Benefits / Risk Manager | Wellness Coordinator, Purchasing / Procurement Director |

Owner's title list (all mapped above): HR Directors and Managers, Benefits Managers, Employee Wellness Coordinators, Occupational Health Managers, CHROs, School Principals, School Nurses, School Operations Directors, University Health Services Directors, Student Affairs Directors, Facility Administrators, Senior Living Administrators, Procurement and Vendor Management Directors.

## 4. Volume, budget, tools
- **Volume:** "the more the better". The real limit is outreach capacity, see below.
- **Budget:** aim for **$0 extra spend**: free data sources and the owner's existing Claude subscription. Paid tools only if the owner approves them later.
- **CRM:** Google Sheets (basic CRM).
- **Outreach:** out of scope. A future, separate agent will use the **Approved leads** tab.
- **Lead lookup so far:** Seamless.ai free and a LinkedIn Sales Navigator trial. No paid data tool now.

## 5. Verification and review
- A **separate verifier subagent** independently checks every row the researcher writes, before the owner sees it.
- Then the **owner** gives final approval.

## 6. Compliance scope
- NC only. This agent only collects published, professional contact details. CAN-SPAM duties fall on the future outreach agent.
- Only work contact details that are published or professional. No personal emails or phones. No PHI.

## 7. Answers to round 2 (2026-12-14)
NC only; straight-line distance; local staff per site; add public schools; exclude hospitals, churches, non-profits, staffing agencies; outreach out of scope. Details in `../DECISIONS.md` D7.
Open questions are at the end of `../DECISIONS.md`.
