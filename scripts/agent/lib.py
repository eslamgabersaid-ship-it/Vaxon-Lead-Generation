"""Shared helpers for the lead agent's scripts: config loading, distance, zone,
size band, IDs. Standard library only."""
import csv, hashlib, json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARY = (35.7915, -78.7811)  # Cary, NC 27511 (docs/02-requirements.md §2)


def path(*p):
    return os.path.join(ROOT, *p)


def load_json(rel):
    with open(path(rel), encoding="utf-8") as f:
        return json.load(f)


def save_json(rel, data):
    tmp = path(rel) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path(rel))


def miles(a, b=CARY):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(h))


def zone_for(dist_miles, state="NC"):
    """Zone by distance only (staff minimum is checked separately)."""
    if state and state.upper() != "NC":
        return "Out of area"
    if dist_miles is None:
        return ""
    if dist_miles <= 50:
        return "Zone 1"
    if dist_miles <= 200:
        return "Zone 2"
    return "Out of area"


def min_staff(zone):
    return {"Zone 1": 20, "Zone 2": 100}.get(zone)


def size_band(staff):
    if staff is None or staff == "":
        return ""
    staff = int(float(staff))
    for lo, hi, label in load_json("config/scoring.json")["size_bands"]:
        if staff >= lo and (hi is None or staff <= hi):
            return label
    return ""


def business_size_class(staff):
    if staff is None or staff == "":
        return ""
    staff = int(float(staff))
    return "Large employer" if staff >= 250 else ("Mid-size" if staff >= 20 else "")


_ZIPS = None


def zip_info(z):
    """ZIP centre, county and miles from Cary, from data/geo/nc_zip_centres.csv."""
    global _ZIPS
    if _ZIPS is None:
        with open(path("data/geo/nc_zip_centres.csv"), encoding="utf-8") as f:
            _ZIPS = {r["zip"]: r for r in csv.DictReader(f)}
    z = (z or "").strip()[:5].zfill(5)
    r = _ZIPS.get(z)
    if not r:
        return None
    return {"zip": z, "county": r["county"], "lat": float(r["lat"]), "lon": float(r["lon"]),
            "miles_from_cary": float(r["miles_from_cary"])}


def h8(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:8]


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())).strip()


def org_id(domain="", name="", street="", zip_code=""):
    """Same scheme as the Brevo import (org_ + 8 hex of sha1). A single-site org
    keys on its domain; a site of a multi-site org keys on domain + street + ZIP,
    so each site gets its own row (D22)."""
    key = (domain or "").lower().strip()
    site = norm(street) + "|" + (zip_code or "")[:5]
    if street:
        key = (key or norm(name)) + "|" + site
    return "org_" + h8(key or norm(name))


def contact_id(org, role, full_name=""):
    return "c_" + h8(f"{org}|{role}|{norm(full_name)}")
