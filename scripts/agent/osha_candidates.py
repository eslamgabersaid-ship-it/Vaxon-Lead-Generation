"""List OSHA ITA candidate sites for one county, with the D21-D23 rules applied.

Usage:
  python3 scripts/agent/osha_candidates.py --county Wake --size mid [--offset 0] [--limit 15]
  python3 scripts/agent/osha_candidates.py --county Wake --size large
  python3 scripts/agent/osha_candidates.py --county Wake --gov        # state/local government sites
  python3 scripts/agent/osha_candidates.py --county Wake --size mid --summary
  python3 scripts/agent/osha_candidates.py --county Alamance --size mid --zone "Zone 2"

Reads data/osha/ita_300a_2025_nc.csv and data/geo/nc_zip_centres.csv. Prints JSON:
{"county", "size", "total", "offset", "next_offset", "candidates": [...], "dropped": {reason: count}}

Order is stable (local staff high → low, then establishment_ID), so `offset` is the
Work Queue cursor (`osha:<offset>`). The zone/distance here come from the ZIP centre:
the researcher still geocodes the real address, and a site near a zone line can move.

Rules applied (each dropped row is counted under its reason):
- D22: retail (NAICS 44-45) with 3+ NC sites of the same company; pharmacy chains;
  UPS and Marken; known competitors (config/suppression-patterns.json).
- Excluded NAICS (hospitals, social assistance, religious/non-profit, staffing, pharmacies).
- Other-segment NAICS (nursing homes, schools, public administration) are left for their own units.
- Government sites (establishment_type 2/3) only with --gov.
- Size: mid = 20-249 in Zone 1, 100-249 in Zone 2; large = 250+.
Construction (NAICS 23) rows stay in, flagged `d23_check` (fixed office/yard check, D23).
NAICS 621 rows are flagged `health_system_check`.
"""
import argparse, collections, csv, json, re, sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402


def company_key(r):
    c = (r["company_name"] or r["establishment_name"]).upper()
    c = re.sub(r"[^A-Z ]", " ", c)
    w = [x for x in c.split() if x not in ("THE", "INC", "LLC", "CO", "CORP", "CORPORATION", "COMPANY")]
    return " ".join(w[:2])


def sub_segment(naics, table):
    best = ""
    for p in table:
        if p.startswith("_") or not p:
            continue
        if naics.startswith(p) and len(p) > len(best):
            best = p
    return table[best] if best else table[""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--county", required=True)
    ap.add_argument("--size", choices=["mid", "large", "all"], default="mid")
    ap.add_argument("--gov", action="store_true")
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--zone", choices=["Zone 1", "Zone 2"], help="only sites in this zone (by ZIP centre); use it for counties that straddle 50 miles")
    ap.add_argument("--summary", action="store_true", help="counts only, no candidate list")
    a = ap.parse_args()

    sup = lib.load_json("config/suppression-patterns.json")
    seg = lib.load_json("config/segments.json")["naics_to_sub_segment"]
    blocks = []
    for k in ("pharmacy_chains", "owner_request", "competitors"):
        for p in sup[k]["patterns"]:
            blocks.append((re.compile(p, re.I), k, sup[k]["disqualify_reason"]))
    excl = sup["excluded_naics_prefixes"]
    other = sup["other_segment_naics_prefixes"]

    with open(lib.path("data/osha/ita_300a_2025_nc.csv"), encoding="utf-8", errors="replace") as f:
        rows = [r for r in csv.DictReader(f) if r["state"].strip().upper() == "NC"]
    chain_count = collections.Counter(company_key(r) for r in rows)
    county = a.county.strip().lower().replace(" county", "")

    dropped = collections.Counter()
    out = []
    for r in rows:
        zi = lib.zip_info(r["zip_code"])
        if not zi or zi["county"].lower() != county:
            continue
        naics = (r["naics_code"] or "").strip()
        staff = int(float(r["annual_average_employees"] or 0))
        dist = zi["miles_from_cary"]
        zone = lib.zone_for(dist)
        name_blob = f'{r["company_name"]} {r["establishment_name"]}'
        etype = (r["establishment_type"] or "").strip()
        is_gov = etype in ("2", "3")

        hit = next(((k, why) for rx, k, why in blocks if rx.search(name_blob)), None)
        if hit:
            dropped[f"suppressed: {hit[0]}"] += 1
            continue
        ex = next((v for p, v in excl.items() if naics.startswith(p)), None)
        if ex:
            dropped[f"excluded NAICS: {ex}"] += 1
            continue
        if a.gov != is_gov:
            dropped["government site (use --gov)" if is_gov else "not government"] += 1
            continue
        if not a.gov:
            oth = next((v for p, v in other.items() if naics.startswith(p)), None)
            if oth:
                dropped[f"other segment: {oth.split(':')[0]}"] += 1
                continue
            if naics[:2] in ("44", "45") and chain_count[company_key(r)] >= 3:
                dropped["retail chain with 3+ NC sites (D22)"] += 1
                continue
        if zone == "Out of area":
            dropped["out of area"] += 1
            continue
        if a.zone and zone != a.zone:
            dropped[f"not in {a.zone}"] += 1
            continue
        minimum = lib.min_staff(zone)
        if a.size == "mid" and not (minimum <= staff <= 249):
            dropped["size outside mid-size band for its zone"] += 1
            continue
        if a.size == "large" and staff < 250:
            dropped["under 250 staff"] += 1
            continue
        if a.size == "all" and staff < minimum:
            dropped["below zone minimum"] += 1
            continue
        flags = []
        if naics.startswith("23"):
            flags.append("d23_check: construction, confirm a fixed office/yard with staff based there")
        if naics.startswith("621"):
            flags.append("health_system_check: excluded if part of a hospital or health system")
        if chain_count[company_key(r)] >= 2:
            flags.append(f"multi_site: {chain_count[company_key(r)]} NC sites in OSHA data; confirm this site has its own staff (D22)")
        if zone == "Zone 1" and dist > 45 or zone == "Zone 2" and dist > 195:
            flags.append("near_zone_line: geocode the real address before deciding the zone")
        out.append({
            "establishment_id": r["establishment_ID"],
            "establishment_name": r["establishment_name"],
            "company_name": r["company_name"],
            "street_address": r["street_address"],
            "city": r["city"],
            "zip": zi["zip"],
            "county": zi["county"],
            "naics_code": naics,
            "industry_description": r["industry_description"],
            "sub_segment": "Other Business" if a.gov else sub_segment(naics, seg),
            "establishment_type": {"1": "private", "2": "state government", "3": "local government"}.get(etype, etype),
            "local_staff": staff,
            "local_size_band": lib.size_band(staff),
            "business_size_class": lib.business_size_class(staff),
            "zip_centre_miles": dist,
            "zone_by_zip": zone,
            "staff_source": f"OSHA ITA 2025 Form 300A, annual average employees at the site (establishment {r['establishment_ID']})",
            "flags": flags,
        })
    out.sort(key=lambda c: (-c["local_staff"], int(c["establishment_id"]) if c["establishment_id"].isdigit() else 0))
    res = {"county": a.county, "size": "gov" if a.gov else a.size, "total": len(out), "offset": a.offset,
           "dropped": dict(dropped.most_common())}
    if not a.summary:
        page = out[a.offset:a.offset + a.limit]
        res["candidates"] = page
        res["next_offset"] = a.offset + len(page)
        res["exhausted"] = res["next_offset"] >= len(out)
    json.dump(res, sys.stdout, indent=1, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
