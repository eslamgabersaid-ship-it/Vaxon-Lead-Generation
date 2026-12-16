"""Decide fit_status and disqualify_reason from the facts, the same way every run
(CLAUDE.md §4.7 step 2, §5). The researcher's `suggested_fit` is advice only.

Usage: python3 scripts/agent/fit.py '<json>'   or   ... < facts.json
Input:  {"geo": <geo.py output>, "local_staff": 180 | null, "staff_source_kind": "public_list|registry|company_statement|indirect|none",
         "exclusion": {"excluded": bool, "type": "..."}, "is_open": true|false|null, "naics_code": "236220",
         "segment": "Business", "site_type": "District office"}
Output: {"fit_status", "disqualify_reason", "why"}
Rules, in order:
 1. excluded → Disqualified (Competitor for competitor/pharmacy; Too small for no_staff_on_site; else Excluded type)
 2. is_open false → Disqualified / Closed
 3. not NC → Out of NC; over 200 miles → Out of range; no location → Needs review
 4. staff unknown → Needs review; under the zone minimum → Disqualified / Too small
 5. is_open unknown (null) → Needs review
 6. construction (NAICS 23) without an office-staff source → Needs review (D23)
 7. staff exactly at the minimum from an indirect source → Needs review (borderline)
 8. otherwise Qualified.
A missing contact never changes the fit.
"""
import json, sys


def decide(f):
    g = f.get("geo") or {}
    ex = f.get("exclusion") or {}
    if ex.get("excluded"):
        t = ex.get("type", "")
        reason = "Competitor" if t in ("competitor", "pharmacy") else ("Too small" if t == "no_staff_on_site" else "Excluded type")
        return "Disqualified", reason, ex.get("why", t)
    if f.get("is_open") is False:
        return "Disqualified", "Closed", "site closed"
    if g.get("state") and g["state"] != "NC":
        return "Disqualified", "Out of NC", "outside North Carolina"
    zone = g.get("zone", "")
    if zone == "Out of area":
        return "Disqualified", "Out of range", "over 200 miles"
    if zone not in ("Zone 1", "Zone 2"):
        return "Needs review", "", "location not confirmed"
    staff = f.get("local_staff")
    minimum = 20 if zone == "Zone 1" else 100
    if staff in (None, ""):
        return "Needs review", "", "local staff unknown"
    staff = int(float(staff))
    if staff < minimum:
        return "Disqualified", "Too small", f"{staff} local staff < {minimum} ({zone})"
    if f.get("is_open") is None:
        return "Needs review", "", "open status not confirmed"
    if str(f.get("naics_code", "")).startswith("23") and f.get("staff_source_kind") in ("public_list", "none", None):
        return "Needs review", "", "D23: office staff not confirmed"
    if staff == minimum and f.get("staff_source_kind") == "indirect":
        return "Needs review", "", "borderline staff from an indirect source"
    return "Qualified", "", f"{zone}, {staff} local staff"


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
    s, r, why = decide(json.loads(src))
    print(json.dumps({"fit_status": s, "disqualify_reason": r, "why": why}))


if __name__ == "__main__":
    main()
