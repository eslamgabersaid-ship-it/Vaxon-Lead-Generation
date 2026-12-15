"""Build the Zone 2 Work Queue rows from config/zones.json (D28), for the monthly
maintenance run to append once every Zone 1 unit is Done.

Usage: python3 scripts/agent/zone2_units.py --next-id 148 --next-priority 149 [--segments 7]
Prints JSON: {"header": [...], "rows": [[...], ...]} in the Work Queue's column order:
work_unit_id, priority, zone, segment, business_size_class, county, source, status,
orgs_found, orgs_qualified, cursor, started_at, finished_at, notes.

Order (D10, D28): the owner's segment order, then counties nearest to Cary first.
Business units carry the OSHA candidate count for Zone 2 sites (100+ staff) in `notes`.
"""
import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

HEADER = ["work_unit_id", "priority", "zone", "segment", "business_size_class", "county", "source", "status",
          "orgs_found", "orgs_qualified", "cursor", "started_at", "finished_at", "notes"]
# Same wording as the Zone 1 rows, so config/segments.json source prefixes match.
SEGMENTS = [
    ("Business", "Mid-size", "OSHA ITA 2025 (20–249) + chamber directories", "mid"),
    ("Business", "Large employer", "NC Commerce QCEW top 25 + OSHA ITA 250+", "large"),
    ("K-12 Education", "", "Private & charter: DNPE private school CSV + NCES CCD charters", None),
    ("Higher Education", "", "IPEDS + NC Community College System list", None),
    ("Government", "", "Municipalities & counties: UNC SOG municipal dataset", None),
    ("K-12 Education", "", "Public schools & districts: NCES CCD", None),
    ("Senior Living", "", "DHSR adult care list + CMS nursing homes", None),
]


def osha_count(county, size):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "osha_candidates.py")
    r = subprocess.run([sys.executable, script, "--county", county, "--size", size, "--zone", "Zone 2", "--summary"],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)["total"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--next-id", type=int, required=True, help="number of the first new WQ id (e.g. 148 → WQ-148)")
    ap.add_argument("--next-priority", type=int, required=True)
    a = ap.parse_args()
    counties = [c["county"] for c in lib.load_json("config/zones.json")["zone_2"]["counties"]]
    rows, n, p = [], a.next_id, a.next_priority
    for seg, size, source, osha in SEGMENTS:
        for c in counties:
            note = "Zone 2: sites 50–200 miles from Cary with 100+ local staff only."
            if osha:
                note += f" OSHA candidates (Zone 2): {osha_count(c, osha)}"
            rows.append([f"WQ-{n:03d}", str(p), "Zone 2", seg, size, c, source, "Pending", "", "", "", "", "", note])
            n += 1
            p += 1
    print(json.dumps({"header": HEADER, "rows": rows}, ensure_ascii=False))


if __name__ == "__main__":
    main()
