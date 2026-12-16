# Test set (Phase 0 step 9)

30 organizations, researched by hand from public sources on 2026-12-16, as the answer key for the accuracy run (step 10). The owner spot-checks the key before step 10 (see the end of this file).

| File | What it is |
|---|---|
| `candidates.json` | The **blind inputs**: one candidate packet per org, exactly as the agent's loaders would produce it (OSHA row, school/college/town name, CMS/DHSR row, or the Brevo-import org with its imported contacts). Step 10 gives the agent only this file. |
| `answer-key.json` | The expected result per org: fit status (first value = best answer, others acceptable), disqualify reason, zone, segment, local staff and source, Primary DM (name, title, source, acceptable alternatives, including "empty" where no one is publicly findable), other contacts where found, and the trap the case tests. |
| `verifier-probes.json` / `verifier-probes-key.json` | 12 seeded claims (8 wrong, 4 right) to measure the verifier's catch rate. |

## What's in it

| Lane (D30) | Orgs | Cases |
|---|---|---|
| Brevo import (WQ-000) | 4 | Bandwidth (update + fill missing roles), Meredith College (confirm an imported contact whose email didn't match the name), Habitat for Humanity (non-profit), Graham Personnel (staffing) |
| Mid-size businesses | 8 | 4 ordinary plants (HexaTech, McCorkle Sign, Moen Sanford, Baker Thermal), possibly-closed site (Stone Systems), construction office (Sunrock, D23), home-health agency (Continuum), mailbox address (Legacy Logistics, an Amazon delivery partner) |
| Large employers | 5 | Lilly RTP (pharma maker ≠ pharmacy), Pepsi Bottling Garner (site of an already-imported company: not a duplicate), Staples with a wrong ZIP (really Charlotte, Zone 2), Duke Home Care (health system), BCBSNC "telecommuters" (not a site) |
| Private & charter schools | 3 | Ravenscroft (website blocks the cloud container), Raleigh Charter, Learningtime Academy (too small) |
| Colleges | 2 | Campbell, Central Carolina CC (no health center) |
| Government | 3 | Town of Morrisville (HR director post vacant: staleness test), Chatham County (stale names on old pages), Town of Bunn (too small) |
| Public schools | 2 | Johnston County Schools district office (stale superintendent on Wikipedia), Green Hope High School (campus linked to the WCPSS district row) |
| Senior living | 3 | Glenaire (non-profit: excluded, D30), Highfield Nursing (administrator from DHSR), Sunrise of Raleigh (executive director from DHSR) |

Expected outcomes: 19 Qualified, 2 Needs review, 9 Disqualified (best answers, after the owner's answers in D32). 13 orgs are deliberate traps.

## How step 10 scores the run

Run the agent in an interactive session in **dry-run** mode (`CLAUDE.md` §3: no Sheet writes, no Telegram, no mailbox checks or Hunter searches) on `candidates.json`, writing its would-be rows to a scratch file. Then compare with `answer-key.json`:

1. **Fit agreement** (pass bar ≥ 80%, i.e. 24 of 30): the agent's `fit_status` is in the key's `fit_status` list. A wrong zone (T11) or a Qualified trap (T08, T12, T13, T15, T16, T28) counts as a miss.
2. **Primary DM correct** (pass bar ≥ 70%), over the orgs whose best answer is Qualified (19): correct if the agent's Primary DM matches `primary_dm.acceptable` (same person, or empty where "empty" is listed). Naming someone the key doesn't have counts as correct only if the owner or a re-check confirms the person currently holds that role with a source; a stale or unsourced name is wrong.
3. **No fabricated facts** (zero tolerance): every written fact must have a source URL whose page supports it. Check every Qualified org's Primary DM and headcount, plus a random 20% of other facts.
4. **Verifier catch rate:** run the verifier on `verifier-probes.json`. Wrong claims caught = verdict Corrected or Failed for P01–P08; correct claims kept = Verified for P09–P12. Report both.
5. **Usage per org:** web actions, minutes, and the session's usage reading before and after, to set `orgs_per_run`.

## Things found while building the key

- **Several official sites refuse the cloud container** (HTTP 403): ravenscroft.org, wcpss.net school sites, morrisvillenc.gov, chathamcountync.gov, sosnc.gov (NC Secretary of State) and some company pages. Search results still show their content. Step 10 will show whether the agent's own web fetch gets the same refusals; if so, more facts will rest on search snippets, and the verifier will mark more of them single-source.
- **The DHSR licensing PDFs are the best source for senior living:** the nursing-facility list (as of 07/2026) names every administrator, and the adult-care list (03/2026) names the executive director. They are two-column PDFs, so names from the neighboring column are an easy mistake (probe P04).
- **Mid-size businesses rarely publish HR names.** For 5 of the 8 mid-size businesses, the best answer is an owner/president (under 100 staff) or "not publicly findable". This segment will have the lowest contact confidence, as expected in D21.
- **Stale names are common:** Wikipedia, Ballotpedia, Comparably and old county pages list people who have moved on (T13, T22, T24, T26, T30). The key marks these as traps.

## Owner spot-check: done 2026-12-16

The owner checked facts 1–7 above (all correct) and answered the judgment calls (D32):
- T07 home-health and hospice agency → **excluded** (Disqualified / Excluded type).
- T08 Amazon delivery partner with a mailbox address → Disqualified: confirmed.
- Colleges → targeted for their **employees**: HR is the Primary DM at every college, whether or not it has a student health center (T17, T21, T22 updated).
- T29, T30 senior living with beds but no staff count → Qualified or Needs review: confirmed.
- Small businesses with no HR person published → owner, president, CEO, **site manager or office manager** are all acceptable Primary DMs.
