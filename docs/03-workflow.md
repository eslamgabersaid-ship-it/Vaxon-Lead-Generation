# VaxOn Lead Generation Agent: Workflow (for approval)

**Status:** proposal, not built. Building starts only after the owner approves this document and `DECISIONS.md`.
**Scope:** lead generation only: find, qualify, identify the 3 contacts, verify, store. Outreach is out of scope (another agent will do it).

The five diagrams below cover the whole agent: the overall loop (1), one run (2), the qualification rules (3), the researcher (4) and the verifier (5). The run schedule is in §7. GitHub renders the diagrams; in other viewers, paste a diagram into mermaid.live.

---

## 1. The big picture

```mermaid
flowchart LR
    subgraph SETUP["One-time setup (Phase 0)"]
        S1[Owner's CRM sheet<br/>→ suppression list]
        S2[Free public lists<br/>NC employers, schools,<br/>colleges, senior living,<br/>municipalities]
        S3[Work queue:<br/>segment × county]
    end
    subgraph RUN["Each scheduled run (cloud routine)"]
        R1[Pick next work unit]
        R2[Researcher sub-agent<br/>find, qualify & categorize orgs,<br/>check current vaccination service,<br/>find 3 contacts]
        R3[Verifier sub-agent<br/>independent re-check]
        R4[Write to Google Sheet]
    end
    subgraph OWNER["Owner"]
        O1[Review 'Verified' view<br/>in the Sheet]
        O2[Approve / Reject / Correct]
    end
    OUT[(Approved leads tab<br/>→ used by the future<br/>outreach agent)]

    S1 --> S3
    S2 --> S3
    S3 --> R1 --> R2 --> R3 --> R4 --> O1 --> O2
    O2 -- approved --> OUT
    O2 -- rejected / corrected --> L[Learning log:<br/>rules & prompts tuned]
    L -.-> R2
    R4 --> D[Weekly Telegram digest]
```

## 2. One run, step by step

```mermaid
flowchart TD
    A([Routine starts on schedule]) --> B[Sync repo · read CLAUDE.md,<br/>config, state, work queue]
    B --> C{Usage guard:<br/>daily/weekly run budget left?}
    C -- no --> Z1([Log 'skipped' and stop])
    C -- yes --> D[Take next work unit<br/>e.g. 'Senior living – Wake County']
    D --> E[Load candidates from the<br/>unit's structured source]
    E --> F[Researcher sub-agent<br/>processes up to N orgs<br/>see §3 and §4]
    F --> G[Write rows to Sheet<br/>verification_status = unverified]
    G --> H[Verifier sub-agent<br/>re-checks every new row<br/>see §5]
    H --> I[Update Sheet:<br/>verified / corrected / failed]
    I --> J{Unit finished?}
    J -- no --> K[Save checkpoint<br/>resume next run]
    J -- yes --> M[Mark unit done]
    K --> N[Update state + run log<br/>commit & push]
    M --> N
    N --> O([End: short run report])
```

**Why the researcher and verifier share one run:** each run uses part of the Pro plan's limits, and those are shared with the LinkedIn and SEO agents. Running the verifier as a second sub-agent in the same run keeps it independent (separate context, no access to the researcher's reasoning) without using a second scheduled run.

## 3. Qualifying one organization

```mermaid
flowchart TD
    A[Candidate org] --> B[Normalize name + website domain]
    B --> C{Already in Sheet,<br/>owner's CRM or<br/>suppression list?}
    C -- yes --> X1[Skip · update last_seen]
    C -- no --> D{Excluded type?<br/>hospital · church · non-profit ·<br/>staffing agency · competitor}
    D -- yes --> X2[Disqualified + reason]
    D -- no --> E[Get the local site's address<br/>→ Census geocoder → lat/long]
    E --> F{In North Carolina?}
    F -- no --> X2
    F -- yes --> G[Straight-line distance to Cary 27511]
    G --> H{≤ 200 miles?}
    H -- no --> X2
    H -- yes --> I[Find LOCAL headcount<br/>at that site + source]
    I --> J{Zone 1 ≤ 50 mi<br/>and 20+ staff?}
    J -- yes --> Q[QUALIFIED]
    J -- no --> K{Zone 2 50–200 mi<br/>and 100+ staff?}
    K -- yes --> Q
    K -- no --> L{Headcount unknown<br/>or borderline?}
    L -- yes --> R[NEEDS REVIEW<br/>owner decides]
    L -- no --> X2
    Q --> CAT[Categorize: segment, sub-segment,<br/>size class, site type, parent org<br/>see 04-data-model.md §1]
    CAT --> SV[Go to §4a: current vaccination service check]
    SV --> P[Go to §4: find 3 contacts]
```

Each site of a multi-location organization (e.g. a retail chain's Cary and Durham stores) is its own row, sized by its local staff, because each site is a potential clinic.

## 4a. Researcher: does the org already use a vaccination service?

```mermaid
flowchart TD
    A[Qualified org] --> B[Search the org's own site & news<br/>'flu shot clinic', 'vaccination clinic',<br/>'wellness day', 'benefits fair', newsletters]
    B --> C[Search competitor sites for the org's name<br/>client lists, testimonials, case studies]
    C --> D{Segment-specific checks}
    D -- Public schools/districts --> D1[Board minutes & county health dept<br/>school-located clinic pages]
    D -- Government --> D2[Public bids, RFPs & contract awards<br/>for vaccination / wellness services]
    D -- Senior living --> D3[Pharmacy partner named?<br/>long-term-care pharmacy]
    D -- Colleges --> D4[Student / employee health center<br/>offers flu & COVID shots?]
    D -- Business --> D5[Wellness program, occupational health<br/>job posts, benefits pages]
    D1 & D2 & D3 & D4 & D5 --> E{Evidence found?}
    E -- yes --> F[Set status: Competitor provider · Health department ·<br/>Pharmacy partner · In-house · Past on-site clinic<br/>+ provider name, URL, date, season]
    E -- no --> G[Set status: None found<br/>= no public evidence, not proof]
    F --> H[Feeds fit score & tier]
    G --> H
```

Search budget: at most 4 searches per org for this check, so it doesn't use up the run. The verifier re-checks any named provider against its evidence URL.

## 4. Researcher: finding the 3 contacts

```mermaid
flowchart TD
    A[Qualified org + segment] --> B[Load role map for the segment<br/>primary DM · secondary DM · influencer]
    B --> C[1. Org website:<br/>staff / leadership / contact pages]
    C --> D[2. Public registries & directories<br/>DHSR administrators, school directories,<br/>municipal HR pages]
    D --> E[3. Web search: news, press,<br/>board minutes, conference speakers]
    E --> F{Each role filled?}
    F -- no, after 3 sources --> G[Leave role empty<br/>+ LinkedIn search link<br/>for owner to check by hand]
    F -- yes --> H[Contact details]
    H --> I{Email published<br/>on an official page?}
    I -- yes --> J[email_status = published]
    I -- no --> K[Infer from the org's email pattern<br/>+ free MX/syntax check<br/>email_status = pattern_inferred]
    J --> L[Score org: fit + data confidence → tier A/B/C]
    K --> L
    G --> L
    L --> M[Write org + contacts + evidence<br/>every fact has source URL + quote]
```

Rules: no source, no fact. No personal emails or phones. No automated LinkedIn browsing. Never get around a CAPTCHA or login wall; skip the source and note it.

## 5. Verifier: the independent check

```mermaid
flowchart TD
    A[New 'unverified' row] --> B[Re-open each source URL itself]
    B --> C{Quote still on the page?}
    C -- no --> F1[failed: source changed / wrong]
    C -- yes --> D[Check: person ↔ title ↔ org ↔ site]
    D --> E[Check: address, NC, distance, zone]
    E --> G[Check: local headcount evidence<br/>meets the zone threshold]
    G --> H[Check: email domain = org domain,<br/>name fits pattern, not a personal address]
    H --> I{All checks pass?}
    I -- yes --> V[verified]
    I -- fixable --> CR[corrected + note of what changed]
    I -- no --> F2[failed + reason → back to queue once]
    V --> O[Shows in owner's<br/>'Ready for review' view]
    CR --> O
```

## 6. Owner review (in the Google Sheet)

1. **Once a week** (owner, 2026-12-14), after the Saturday digest: open the **Ready for review** filter view, which lists verified orgs with their 3 contacts, tier A first. About 45 orgs a week.
2. Set `review_status` = approved / rejected / corrected, and add a note if useful.
3. The next run reads the decisions. Approved rows are copied to the **Approved leads** tab (input for the future outreach agent), and rejection reasons go into the learning log, which feeds into the rules.

The owner reviews in the Sheet, so the agent doesn't need to read Telegram. That saves a lot of runs: the LinkedIn agent's hourly inbox check is the largest user of runs today.

## 7. Schedule and usage

**Constraint:** on Pro, scheduled runs use the **same 5-hour and weekly usage limits** as chat and the other two agents. The docs give no daily cap on the number of runs; how much work each run does is what matters. The LinkedIn and SEO agents already make about 17 scheduled runs a day, most of them light (the hourly Telegram inbox check).

**Proposal: few, small, night-time runs, measured before scaling up:**

| Routine | When (ET) | Work per run | Runs/week |
|---|---|---|---|
| `research-run` (researcher + verifier) | **Tue, Thu, Sat 2:00 AM** | 1 work unit, up to **15 orgs** (about 45 contacts) | 3 |
| `weekly-digest` | Folded into the Sat run | Telegram summary: new verified leads, items needing review, usage note | 0 extra |
| `monthly-maintenance` | 1st Sunday 2:00 AM | Re-check contacts > 90 days old (top tier first), pick up new public-list entries, read the owner's review decisions | ~0.25 |

- **Why 2:00 AM, Tue/Thu/Sat:** these runs stay out of the owner's working hours, the LinkedIn agent's 8 AM–8 PM inbox checks, and the SEO agent's Monday/Tuesday runs, so a research run never uses up a 5-hour window someone else needs.
- **Expected output:** about 45 orgs a week (about 180 a month), with about 3 contacts each, highest tier first.
- **Work order (owner, 2026-12-14), Zone 1 first, then Zone 2:** mid-size businesses → largest employers → private & charter schools → colleges → municipalities → public schools & districts → senior living. Within each segment, counties are taken nearest to Cary first (Wake, Durham, Orange, Chatham, Johnston, Harnett, Lee, Franklin, Granville, Nash…).
- **Mid-size businesses go first, so expect slower early runs.** No free list gives local staff counts for 20–249-person sites (the state lists cover mostly larger employers). Headcount comes from chamber directories, company sites and job posts, so more rows will land in *Needs review* during the first weeks. If 15 orgs per run turns out to be too many for this segment, the run stops at its usage guard and resumes next time.
- **Usage guard:** each run checks a run budget in `config/run-budget.json` and stops cleanly at its org limit. Work is saved after each org, so a run cut off by a usage limit resumes next time without losing anything.
- **Review after 2 weeks:** the owner checks claude.ai/settings/usage. If there's room, go to weekday runs (5/week) or 25 orgs per run. If it's tight, go to 2 runs/week. Only `config/run-budget.json` and the routine schedule change.
- **Moving one-off work out of the runs:** loading the big public lists (NC employer, school, college, senior-living and municipal lists) happens once in Phase 0, in an interactive session, so scheduled runs only research and verify.
