# Step 10 results: dry-run accuracy test (2026-12-16)

The agent ran on the 30 test organizations in **dry-run mode**: no Sheet writes, no Telegram messages, no mailbox checks, no Hunter searches. Inputs: `candidates.json` only. Each org was researched by the `researcher` sub-agent, checked by the main agent (geocode, free email checks, zone rules, scoring), then re-checked by the `verifier`, which got the claims only. Raw outputs were kept outside the repo; they contain the same public contact data as the Sheet will.

## Pass bar

| Measure | Pass bar | Result | |
|---|---|---|---|
| Fit agreement with the key | ≥ 80% | **25 / 30 = 83%** | ✅ |
| Correct Primary DM (19 orgs the key expects Qualified) | ≥ 70% | **18 / 19 = 95%** (14 matched the key as built, plus 4 verified names the key didn't have; see below) | ✅ |
| No fabricated facts | none | **None found.** No made-up person, email or source reached a Verified row. 6 weak or stale contacts were caught and marked Failed by the verifier. | ✅ (owner spot-check still applies) |
| Verifier catch rate (planted claims) | — | **8 / 8 wrong claims caught, 4 / 4 correct claims kept** | ✅ |

## Fit: the 5 misses

| Org | Agent | Key | Why | Fix |
|---|---|---|---|---|
| T18 Ravenscroft, T19 Raleigh Charter | Needs review | Qualified | The researcher wasn't sure whether a 501(c)(3) school counts as an excluded non-profit | **Fixed (D34):** private and charter schools, public schools, colleges and government are eligible segments, never excluded as non-profits |
| T21 Campbell University | Needs review | Qualified | No staff count opened (a stats site was bot-walled), and the address lookup failed (PO-box ZIP) | **Fixed:** `geo.py` now falls back to the town centre; researcher told to use IPEDS / College Navigator staff counts |
| T26 Johnston County Schools (district office) | Needs review | Qualified | No published head count for the central office | **Owner decision** (below) |
| T01 HexaTech | Needs review | Qualified | Exactly 20 staff in OSHA (hours suggest ~17 FTE); "borderline → Needs review" is the written rule | Key now accepts Needs review too |

All 13 trap cases were handled correctly: excluded types (home health, Duke health system, non-profit Habitat, staffing agency, non-profit senior home), the wrong ZIP (Staples moved to Mecklenburg / Zone 2), the telecommuter row, the mailbox address, the Pepsi plant kept as its own site, and the bot-walled Ravenscroft site skipped without bypassing it.

## Primary DM

- **Matched the key (14):** e.g. Rebecca Bottorff (Bandwidth), Pamela Davis Galloway (Meredith), Courtney Jones (Chatham County), Dr. David Pearce (Johnston County Schools), Carmen Argiros (Sunrise of Raleigh), Jessica Gonzalez (CCCC), Trent Elmore (Campbell), Lisa Huddleston (Raleigh Charter), Derrick Willard (Ravenscroft), Eric Cruse (Baker Thermal), John Goehrke (HexaTech), and correctly empty for Moen and McCorkle.
- **Better than the key (4), each verified:** David Hacker, HR Director, Town of Morrisville (published on the town's HR page, which blocked Claude when building the key; the key wrongly said the post was vacant). Alison Cleveland, principal, Green Hope High (2 sources). Jennifer Petty, Senior Director of HR, Lilly Durham site (2026 conference bio). Milagros Salinas, SVP People and Culture, Pepsi Bottling Ventures (company leadership page, 2 sources). The key is updated.
- **Missed (1):** T29 Highfield Nursing: the administrator (Donald G Brown) is in the DHSR nursing-facility list, which the researcher didn't check. **Fixed (D34):** the DHSR lists are now named as the first source for senior-living administrators.

## What the verifier caught in the real run

- BCBSNC is a **not-for-profit** corporation (owner decision below).
- Lilly runs **LillyDirect Pharmacy** (owner decision below).
- Imported Brevo contact Jillian McDermott (Bandwidth): no current source → Failed (correct: never trust the import alone).
- A Ravenscroft nurse who had left (now at UNCG) → Failed.
- "In-house" vaccination status corrected to "None found" where only a student health center existed (D32 applied).
- A Morrisville head count quoted from a search snippet that is no longer on the page → corrected. **Fixed (D34):** snippet-only facts must be labelled `Search result`.
- Missing disqualify reason (Town of Bunn) and missing county/zone (Campbell) filled in.

## Usage (for the run budget)

| | Per org | 27 orgs |
|---|---|---|
| Researcher | ~51,000 tokens, ~22 tool calls, ~2 minutes | ~1.37 M tokens |
| Verifier | ~15,000 tokens | ~0.41 M tokens |
| Total (sub-agents) | **~66,000 tokens** | ~1.78 M tokens |

**The account hit its 5-hour usage limit partway through verification** (after all research, along with the day's other work in this session); it reset and the run resumed with nothing lost, which also tested the safe-stop design. A live run of 15 orgs would use about 1 M sub-agent tokens on the current model, which is likely too much for one 5-hour window on a shared plan. See the owner decision below.

## Re-check with Sonnet sub-agents and 10 orgs per run (D35, 2026-12-16)

Same 30 orgs, same dry-run rules, with the D34/D35 fixes in place and the `researcher` and `verifier` on Sonnet. The main agent now decides fit with `scripts/agent/fit.py`, and verifier fit corrections are applied as in a live run.

| Measure | Pass bar | Larger model (first run) | Sonnet |
|---|---|---|---|
| Fit agreement | ≥ 80% | 83% (25/30) | **90% (27/30)** |
| Correct Primary DM | ≥ 70% | 95% (18/19) | **100% (19/19)**, incl. Highfield's administrator (fixed source) |
| Fabricated facts | none | none | **none** |
| Verifier: planted errors caught / correct kept | — | 8/8, 4/4 | **7/8, 4/4** (missed the stale Chatham County HR name that still shows in search snippets) |
| Researcher tokens per org | — | ~51,000 | **~39,000** |
| Verifier tokens per org | — | ~15,000 | **~10,000** |
| Time per org (research) | — | ~2 min | **~55 s** |
| Usage limit hit? | — | yes | **no** |

Fit misses with Sonnet:
- **T13 BCBSNC "telecommuters"**: Sonnet treated the 4,804-telecommuter OSHA row as a site and the verifier didn't catch it. Fixed in the researcher instructions: rows that aren't a workplace (telecommuters, remote staff, mailbox suites) are `no_staff_on_site`.
- **T23 Morrisville**: the verifier removed the 231-staff figure (search snippet no longer on the page), so the row went to Needs review: correct behaviour under the source rules; the key's Qualified needs a live staff source.
- **T24 Chatham County**: no county head count opened (county site blocks the container) → Needs review.

Other observations: Sonnet researchers were more cautious (more Needs review on their own), which `fit.py` now overrides with the written rules; the Sonnet verifier was stricter on dates (it failed the Green Hope principal as "2022 article", while the larger model found the 2025 article). Contacts never went wrong in a way that would reach the owner.
