# Phase 0, step 3–4: Data source and free-tier check (2026-12-14)

Each source was opened from the cloud environment the agent will run in. **Tested** = downloaded or queried here. **Found** = confirmed from search results and official pages, not yet opened.

## 1. Results by segment (owner's work order)

| # | Segment | Source | Status | What it gives | Limits / notes |
|---|---|---|---|---|---|
| 1 | **Mid-size businesses** (20–249) | **Data Axle Reference Solutions** via NC LIVE (free with a NC public library card + PIN) | Found, **owner must test** | Business listings by county and industry (NAICS); Data Axle records usually include an employee count per location | Login is personal (library card), so the cloud agent **can't** use it. The owner exports lists by hand per county and size band (export caps per session apply), and the agent researches from those files. **Check its terms allow this business use before relying on it.** |
| 1b | Mid-size businesses (backup) | Chamber of commerce directories (e.g. Cary Chamber, ~1,200 members, by category) | Found | Names, addresses, phones, categories | No staff counts: headcount comes from the company site, job posts or LinkedIn company size (seen by hand), so more rows land in *Needs review* |
| 1c | — | NC Commerce AccessNC business search (Data Axle) | **Ruled out** (2026-12-15) | Same Data Axle data, with an employee-size filter (20–49, 50–99, 100–249) | **50 records per search**, and its terms allow only internal or personal **non-commercial** use. Prospecting is commercial, so it isn't used |
| 1d | **Mid-size businesses** (new primary, 2026-12-15) | **OSHA Injury Tracking Application (ITA) data**: Form 300A summaries by establishment (osha.gov/Establishment-Specific-Injury-and-Illness-Data) | **Tested 2026-12-15:** owner downloaded the 2025 summary file (88 MB CSV, through 08-31-2026) to Drive; the agent reads it from there. osha.gov blocks automated requests from the cloud container | Per site: company and site name, street address, NAICS, **annual average employees at that site**, total hours worked. Federal public data, free, CSV | Only sites that must file: **20–249 staff in OSHA's listed industries** (Appendix A: e.g. manufacturing, construction, utilities, wholesale, warehousing and transport, some retail, health care) and **all sites with 250+**. Office-type businesses (finance, tech, professional services) are mostly missing. Not every required site files. Annual (2025 data posted 2026) |
| 1e | Mid-size businesses (cross-check) | DOL **Form 5500** datasets (employee benefit plan filings) | Found; download not yet tested (same bot block) | Plan sponsor name, address, EIN, **plan participant counts**, plan administrator | Counts are **company-wide**, not per site. Good for confirming size and that the company offers health benefits |
| 1f | Mid-size businesses (office-type gap) | Apollo free tier company search, used **by hand** within free credits (D3) | Not tested | Company search by location and headcount band | Headcount is **company-wide** (fits single-site local companies). Free credits are limited |
| 2 | **Largest employers** (250+) | NC Commerce **QCEW Largest Employers** (d4.nccommerce.com) | **Tested:** works with browser automation; Wake County 2026 Q2 returned 25 rows (name, industry, public/private, employment range) | **Top 25 per county**, quarterly | Employment is **county-wide per employer, not per site** (e.g. Walmart "1000+" covers all Wake stores). Each site's local staff still needs research. Some entries are excluded types (hospitals, YMCA), which the rules filter out. |
| 3 | **Private schools** | NC Division of Non-Public Education **private school directory CSV** | **Tested:** 971 schools, updated Jan 2026 | Name, physical address, county, phone, **email, website, administrator name** | No enrollment/staff: use NCES Private School Survey (2023–24) or the school site |
| 3b | **Charter schools** | NCES Common Core of Data (CCD) 2025–26 | Found (data files listed) | All public incl. charter: address, district, enrollment, teacher FTE | No principal names: from the school website |
| 4 | **Colleges** | IPEDS (federal) HD2024 files | **Tested:** download available | Address, coordinates, type, enrollment and staff (other IPEDS files) | Annual |
| 5 | **Municipalities** | UNC School of Government municipal database ("Download Full Dataset", Excel) | Found | All ~540 NC municipalities | Staff counts: town budgets/websites, or the Census *Annual Survey of Public Employment* (to check) |
| 6 | **Public schools & districts** | NC DPI **EDDIE** directory | **Blocked for the agent:** Cloudflare bot check (the agent never bypasses these) | Principal names + emails, district contacts | **Not used (owner, 2026-12-15, D22):** no manual export. Public schools come from **NCES CCD** (row 3b), with principal and district contacts from websites |
| 7 | **Senior living: assisted living / adult care homes** | NC DHHS DHSR **adult care home list (PDF, as of 03/2026)** | **Tested:** text extracts cleanly | Name, **licensed beds**, address, phone, **administrator name + title**, star rating | Monthly PDF; no spreadsheet version. Family care homes (2–6 beds) are listed separately and fall below the size threshold |
| 7b | **Senior living: nursing homes / skilled nursing** | **CMS Provider Data** (nursing homes, updated 2026-11-01) | **Tested:** NC query works through the free API | Name, address, phone, county, **certified beds, average residents/day**, ownership | No administrator name. **Don't use** the DHSR nursing home TXT: it's from **2021**. The current DHSR PDF has garbled text |
| — | All segments | **US Census Geocoder** | Found (official docs) | Address → coordinates, free, no key | Up to 10,000 addresses per batch |

## 1a. OSHA ITA test results (2026-12-15)

File: `ITA_300A_Summary_Data_2025_through_08-31-2026.csv` (2025 data). Zone from the straight-line distance between the ZIP's centre and Cary 27511 (a real address geocode can move sites near the 50-mile line, e.g. Fayetteville).

| | Count |
|---|---|
| NC establishments | 14,225 (402 with a ZIP that doesn't match a Census ZIP area) |
| Zone 1, any size | 3,553 |
| **Zone 1, 20–249 staff** | **2,089** (Wake 991, Durham 250, Alamance 116, Johnston 103, Orange 83, Cumberland 83, Chatham 61, Lee 56, Harnett 54…) |
| Zone 2, 100–249 staff | 1,552 |
| Zone 1, 250+ staff (adds to the largest-employer list) | 290 |

What the 2,089 Zone 1 mid-size rows are:
- **By industry:** retail 496, manufacturing 291, construction 259, transport and warehousing 217, health care and social 196, wholesale 133, admin services 107, hotels and food 105, others under 50 each. Finance (2), professional services (31) and information (13) barely appear, as expected.
- **Chain branches: about 906** are sites of a company with 3+ sites in Zone 1 (Food Lion 131, Harris Teeter 94, Greystar 27, Lowe's 24, Target 16…). Flu-clinic decisions for these are usually made at headquarters. **Owner decision (D20):** chain stores are skipped, which removes 440 retail sites from 31 chains; companies with a pharmacy at any location are suppressed outright. UPS is suppressed too (8 Zone 1 mid-size sites, including Marken). The other non-retail multi-site employers (Duke Energy, Sodexo…) stay in, one lead per staffed location.
- **Construction: 259.** Many are project offices or crews that move between job sites. **Owner decision (D21):** only fixed offices or yards with 20+ staff based there.
- **Excluded or other segment: 163** (nursing homes 135 → senior living segment; hospitals 13; social assistance 13; staffing 2).
- **Government sites: 148** (`establishment_type` 2 = state, 3 = local). Useful for the municipalities segment.
- **Local, fixed-site, non-chain, non-excluded, non-construction: about 795** (Wake 346, Durham 105, Alamance 60, Johnston 38, Lee 30). This is the core mid-size list, e.g. Americold (Benson), Americhem (Liberty), Liquidia (Morrisville), Hilton Garden Inn Crabtree.

Headcount is the site's 2025 annual average, reported by the employer to OSHA. The agent still checks that the site is open and the company isn't excluded; per-site headcounts are spot-checked in the Phase 0 test set.

## 2. Free email-check tiers (for D16)

| Service | Free allowance (as found) | Condition | Status |
|---|---|---|---|
| ZeroBounce | 100 verifications/month | Sign up with a **business email domain** (a vaxonus.com address qualifies); buying any credits ends the free status | **Confirmed 2026-12-15:** 100 credits on the account |
| Hunter | 50 credits/month (a verification = 0.5 credit, so about 100 checks; shared with email searches) | Free account | **Confirmed 2026-12-15** from the account API; resets on the 15th |
| Verifalia | 25 credits/day | Free account | Official page. **Skipped for now** (sign-up failed, 2026-12-15) |
| Reoon | 20/day (about 600/month) + 100 instant credits | Free account | **Confirmed 2026-12-15** from the account API |

That totals roughly **800–1,500 free checks a month**, well above the need. About 180 orgs/month × the inferred emails of Tier A primary and secondary contacts is a few hundred at most. The agent uses services in a fixed order and keeps a per-service monthly counter (D16).

## 3. What this changes

1. **Mid-size businesses (first in the owner's order):** the owner has no library card, so Data Axle via NC LIVE is out (2026-12-15), and AccessNC is non-commercial only. The new primary list is **OSHA ITA data** (1d): free, per-site headcount, but mainly for industrial, warehouse, construction, retail and health-care sites. **Office-type** mid-size businesses come from chamber directories (1b) plus per-company research, with Form 5500 (1e) to confirm size. Those rows give lower confidence.
2. **One manual download by the owner:** the yearly OSHA ITA file, saved to Drive (osha.gov blocks the cloud container). EDDIE is not used; public schools come from NCES CCD (D22).
3. **Senior living** is the best-covered segment (beds + administrator names), and **private schools** come with the administrator's name and email. These two will have the highest confidence and the fastest research.
4. **Largest-employer** rows need a per-site step: the state list names the employer, and the agent then finds each site in the zone and its local headcount.
