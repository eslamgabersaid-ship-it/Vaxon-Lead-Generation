# Phase 0, step 3–4: Data source and free-tier check (2026-12-14)

Each source was opened from the cloud environment the agent will run in. **Tested** = downloaded or queried here. **Found** = confirmed from search results and official pages, not yet opened.

## 1. Results by segment (owner's work order)

| # | Segment | Source | Status | What it gives | Limits / notes |
|---|---|---|---|---|---|
| 1 | **Mid-size businesses** (20–249) | **Data Axle Reference Solutions** via NC LIVE (free with a NC public library card + PIN) | Found, **owner must test** | Business listings by county and industry (NAICS); Data Axle records usually include an employee count per location | Login is personal (library card), so the cloud agent **can't** use it. The owner exports lists by hand per county and size band (export caps per session apply), and the agent researches from those files. **Check its terms allow this business use before relying on it.** |
| 1b | Mid-size businesses (backup) | Chamber of commerce directories (e.g. Cary Chamber, ~1,200 members, by category) | Found | Names, addresses, phones, categories | No staff counts: headcount comes from the company site, job posts or LinkedIn company size (seen by hand), so more rows land in *Needs review* |
| 1c | — | NC Commerce AccessNC business search (Data Axle) | Found | Same Data Axle data | **50 records per search**; Commerce says it isn't official data. Useful only for spot checks |
| 2 | **Largest employers** (250+) | NC Commerce **QCEW Largest Employers** (d4.nccommerce.com) | **Tested:** works with browser automation; Wake County 2026 Q2 returned 25 rows (name, industry, public/private, employment range) | **Top 25 per county**, quarterly | Employment is **county-wide per employer, not per site** (e.g. Walmart "1000+" covers all Wake stores). Each site's local staff still needs research. Some entries are excluded types (hospitals, YMCA), which the rules filter out. |
| 3 | **Private schools** | NC Division of Non-Public Education **private school directory CSV** | **Tested:** 971 schools, updated Jan 2026 | Name, physical address, county, phone, **email, website, administrator name** | No enrollment/staff: use NCES Private School Survey (2023–24) or the school site |
| 3b | **Charter schools** | NCES Common Core of Data (CCD) 2025–26 | Found (data files listed) | All public incl. charter: address, district, enrollment, teacher FTE | No principal names: from the school website |
| 4 | **Colleges** | IPEDS (federal) HD2024 files | **Tested:** download available | Address, coordinates, type, enrollment and staff (other IPEDS files) | Annual |
| 5 | **Municipalities** | UNC School of Government municipal database ("Download Full Dataset", Excel) | Found | All ~540 NC municipalities | Staff counts: town budgets/websites, or the Census *Annual Survey of Public Employment* (to check) |
| 6 | **Public schools & districts** | NC DPI **EDDIE** directory | **Blocked for the agent:** Cloudflare bot check (the agent never bypasses these) | Principal names + emails, district contacts | **Owner exports the CSV once by hand** in a browser (EDDIE allows public CSV export). Backup: NCES CCD for schools and districts, with contacts from websites |
| 7 | **Senior living: assisted living / adult care homes** | NC DHHS DHSR **adult care home list (PDF, as of 03/2026)** | **Tested:** text extracts cleanly | Name, **licensed beds**, address, phone, **administrator name + title**, star rating | Monthly PDF; no spreadsheet version. Family care homes (2–6 beds) are listed separately and fall below the size threshold |
| 7b | **Senior living: nursing homes / skilled nursing** | **CMS Provider Data** (nursing homes, updated 2026-11-01) | **Tested:** NC query works through the free API | Name, address, phone, county, **certified beds, average residents/day**, ownership | No administrator name. **Don't use** the DHSR nursing home TXT: it's from **2021**. The current DHSR PDF has garbled text |
| — | All segments | **US Census Geocoder** | Found (official docs) | Address → coordinates, free, no key | Up to 10,000 addresses per batch |

## 2. Free email-check tiers (for D16)

| Service | Free allowance (as found) | Condition | Status |
|---|---|---|---|
| ZeroBounce | 100 verifications/month | Sign up with a **business email domain** (a vaxonus.com address qualifies); buying any credits ends the free status | Official pages |
| Hunter | 50 credits/month (a verification = 0.5 credit, so about 100 checks; shared with email searches) | Free account | Third-party pages; confirm at sign-up |
| Verifalia | 25 credits/day | Free account | Official page |
| Reoon | Up to 600/month (claimed) | Free account | Third-party; confirm at sign-up |

That totals roughly **800–1,500 free checks a month**, well above the need. About 180 orgs/month × the inferred emails of Tier A primary and secondary contacts is a few hundred at most. The agent uses services in a fixed order and keeps a per-service monthly counter (D16).

## 3. What this changes

1. **Mid-size businesses (first in the owner's order) have no free public list with per-site staff counts.** The best free option is Data Axle through the owner's library card, exported by hand. Without it, mid-size research relies on chamber directories plus per-company research, which is slower and gives lower confidence.
2. **Two one-time manual exports by the owner:** Data Axle lists (per county, repeated as needed) and the EDDIE public-school CSV. Each takes minutes. The agent can't do them: one needs a personal login, and the other has a bot wall.
3. **Senior living** is the best-covered segment (beds + administrator names), and **private schools** come with the administrator's name and email. These two will have the highest confidence and the fastest research.
4. **Largest-employer** rows need a per-site step: the state list names the employer, and the agent then finds each site in the zone and its local headcount.
