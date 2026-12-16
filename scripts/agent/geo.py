"""Geocode an address with the free US Census Geocoder and work out distance and zone.

Usage:
  python3 scripts/agent/geo.py "917 JR Industrial Dr, Sanford, NC 27330"
  python3 scripts/agent/geo.py --zip 27330            # ZIP-centre fallback, no network
If the address doesn't match, it falls back to the ZIP centre, then (PO-box-only ZIPs) to the
town centre from data/geo/nc_places.csv.

Prints JSON: {match: exact|approximate|none, matched_address, state, county, lat, lon,
distance_miles, zone, address_points}. `address_points` is the org-confidence address
part (config/scoring.json): exact 10, approximate (ZIP centre) 5, none 0.
Zone here is by distance only; the staff minimum (Zone 1: 20, Zone 2: 100) is checked separately.
"""
import json, os, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

URL = "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress"


def census(address):
    q = urllib.parse.urlencode({"address": address, "benchmark": "Public_AR_Current",
                                "vintage": "Current_Current", "layers": "Counties", "format": "json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(URL + "?" + q, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # network hiccup: retry with backoff
            err = type(e).__name__
            time.sleep(2 * (attempt + 1))
    return {"error": err}


def from_zip(z):
    zi = lib.zip_info(z)
    if not zi:
        return {"match": "none", "address_points": 0}
    return {"match": "approximate", "matched_address": f"ZIP {zi['zip']} centre", "state": "NC",
            "county": zi["county"], "lat": zi["lat"], "lon": zi["lon"],
            "distance_miles": round(zi["miles_from_cary"], 1), "zone": lib.zone_for(zi["miles_from_cary"]),
            "address_points": 5}


_PLACES = None


def from_place(city):
    """Town/CDP centre from data/geo/nc_places.csv (Census 2020 Gazetteer), for PO-box-only ZIPs."""
    global _PLACES
    import csv
    if _PLACES is None:
        with open(lib.path("data/geo/nc_places.csv"), encoding="utf-8") as f:
            _PLACES = {r["place"].lower(): r for r in csv.DictReader(f)}
    r = _PLACES.get((city or "").strip().lower())
    if not r:
        return None
    d = float(r["miles_from_cary"])
    return {"match": "approximate", "matched_address": f"{r['place']} {r['type']} centre", "state": "NC", "county": "",
            "lat": float(r["lat"]), "lon": float(r["lon"]), "distance_miles": d, "zone": lib.zone_for(d), "address_points": 5}


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    if args[0] == "--zip":
        print(json.dumps(from_zip(args[1])))
        return
    address = " ".join(args)
    j = census(address)
    m = (j.get("result") or {}).get("addressMatches") or []
    if not m:
        z = next((t for t in address.replace(",", " ").split()[::-1] if t[:5].isdigit() and len(t) >= 5), "")
        res = from_zip(z) if z else {"match": "none", "address_points": 0}
        how = "ZIP centre"
        if res.get("match") == "none":
            parts = [p.strip() for p in address.split(",")]
            city = parts[-2] if len(parts) >= 3 else (parts[0] if len(parts) == 1 else parts[-2])
            res = from_place(city) or res
            how = "town centre" if res.get("match") != "none" else "nothing"
        res["note"] = "No Census address match" + (f" ({j['error']})" if "error" in j else "") + f"; used {how}"
        print(json.dumps(res))
        return
    best = m[0]
    lat, lon = best["coordinates"]["y"], best["coordinates"]["x"]
    state = best.get("addressComponents", {}).get("state", "")
    counties = best.get("geographies", {}).get("Counties") or [{}]
    d = lib.miles((lat, lon))
    print(json.dumps({"match": "exact", "matched_address": best.get("matchedAddress"), "state": state,
                      "county": counties[0].get("BASENAME", ""), "lat": round(lat, 6), "lon": round(lon, 6),
                      "distance_miles": round(d, 1), "zone": lib.zone_for(d, state), "address_points": 10,
                      "other_matches": len(m) - 1}))


if __name__ == "__main__":
    main()
