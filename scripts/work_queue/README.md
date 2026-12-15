# Work queue helpers

`build_zones.py <data_dir>` works out which NC counties fall in Zone 1 (≤ 50 mi from Cary 27511) and Zone 2 (50–200 mi), and counts OSHA ITA candidate sites per county after the D22 rules (no retail chains with 3+ sites, no pharmacy chains, no UPS) and the excluded types.

`<data_dir>` must hold these files (none are committed):
- `ita.csv`: OSHA ITA Form 300A summary data (the owner saves it to Drive each year)
- `2020_Gaz_zcta_national.txt` and `2020_Gaz_counties_national.txt`: Census 2020 Gazetteer files
- `rel.txt`: Census `tab20_zcta520_county20_natl.txt`

It writes `queue.json` in `<data_dir>`. The committed result is `config/zones.json`.
