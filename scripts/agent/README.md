# Lead agent helper scripts

Small, standard-library Python scripts the agent runs (see `CLAUDE.md` §2). Run from the repo root.

| Script | What it does | Network | Costs |
|---|---|---|---|
| `osha_candidates.py` | Candidate sites for one county from `data/osha/ita_300a_2025_nc.csv`, with the D21–D23 rules (retail chains, pharmacy chains, UPS/Marken, competitors, excluded NAICS, other-segment NAICS, size by zone). Stable order, `--offset` = Work Queue cursor | none | free |
| `geo.py` | US Census geocoder → lat/long, county, miles from Cary, zone; ZIP-centre fallback from `data/geo/nc_zip_centres.csv` | geocoding.geo.census.gov | free |
| `email_check.py` | `free`: syntax, MX (DNS over HTTPS), role address, personal domain. `mailbox`: one free-tier check (Reoon → ZeroBounce → Hunter) with the D16 policy and counters in `config/run-budget.json`. `balances`, `rollover` | DNS-over-HTTPS, the three services | `mailbox` uses 1 free credit (Hunter 0.5) |
| `score.py` | Fit score, contact/org confidence, tier from `config/scoring.json` | none | free |
| `zone2_units.py` | Zone 2 Work Queue rows from `config/zones.json` (monthly maintenance) | none | free |
| `telegram_send.py` | Sends a text file to the owner through the lead bot (`--dry-run` to test) | api.telegram.org | free |
| `lib.py` | Shared: config loading, distance, zones, size bands, IDs | — | — |

Keys: ZeroBounce and Reoon take the key in the URL, so `email_check.py` builds those URLs itself and never prints them or the raw error. Hunter's key is added by the cloud proxy. The Telegram token and chat ID are read only by `telegram_send.py`.

`data/geo/nc_zip_centres.csv` (806 NC ZIP areas: county with the largest land share, centre point, miles from Cary 27511) was built from the Census 2020 Gazetteer ZCTA file and the ZCTA-county relationship file, the same method as `scripts/work_queue/build_zones.py`.

Tested 2026-12-15 (no credits used): candidate counts match the Work Queue notes (Wake 651 vs 655, Durham 171 vs 172, Alamance 76 vs 74; small differences come from the competitor patterns and the other-segment NAICS split); geocoder exact and fallback; free email checks; D16 refusals; mailbox `--dry-run`; live balances; score example; Zone 2 rows (574, as D28); Telegram `--dry-run`.
