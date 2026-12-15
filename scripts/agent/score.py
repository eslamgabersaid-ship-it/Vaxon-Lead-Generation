"""Compute fit score, contact and organization confidence, and tier (docs/04-data-model.md §3)
from config/scoring.json, so every run scores the same way.

Usage: python3 scripts/agent/score.py < org.json   (or a file path argument)

Input JSON:
{
  "org": {"local_staff": 180, "distance_miles": 12.3, "vaccination_service_status": "None found",
          "population_served": "", "signals": ["wellness program"], "fit_status": "Qualified"},
  "headcount_evidence": "public_list|registry|company_statement|indirect|none",
  "address_match": "exact|approximate|none",
  "contacts": [
    {"role": "Primary DM", "role_confirmed": "2+ sources", "email_status": "Published", "email_type": "Named",
     "mailbox_check": "Not checked", "email_check": "MX ok", "phone_type": "Main line only",
     "newest_source_date": "2026-10-01", "verification_status": "Verified"}
  ]
}
Output JSON: fit_score, fit_parts, contacts[{role, confidence_score, band}], confidence_score (org),
org_parts, tier, score_rationale.
"""
import datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

S = lib.load_json("config/scoring.json")


def band_points(value, bands, up_to=True):
    for limit, pts in bands:
        if (value <= limit) if up_to else (value >= limit):
            return pts
    return 0


def fit(o):
    f = S["fit_score"]
    staff = o.get("local_staff")
    p_staff = f["local_staff_band"]["points"].get(lib.size_band(staff), 0) if staff not in (None, "") else 0
    d = o.get("distance_miles")
    p_dist = band_points(float(d), f["distance"]["bands_miles"]) if d not in (None, "") else 0
    p_svc = f["vaccination_service_status"]["points"].get(o.get("vaccination_service_status") or "Not checked", 0)
    pop = o.get("population_served")
    pop = int(float(pop)) if pop not in (None, "") else 0
    p_pop = 0
    for at_least, pts in f["extra_population"]["bands"]:
        if pop >= at_least:
            p_pop = pts
    sig = o.get("signals") or []
    if isinstance(sig, str):
        sig = [s for s in sig.replace(";", ",").split(",") if s.strip()]
    p_sig = min(f["buying_signals"]["max"], f["buying_signals"]["per_signal"] * len(sig))
    parts = {"staff": p_staff, "distance": p_dist, "service": p_svc, "population": p_pop, "signals": p_sig}
    return sum(parts.values()), parts


def months_old(date_s, today):
    try:
        d = datetime.date.fromisoformat(str(date_s)[:10])
    except ValueError:
        return None
    return (today - d).days / 30.44


def contact_score(c, today):
    cc = S["contact_confidence"]
    if c.get("verification_status") == "Failed" or not c.get("full_name", "x"):
        return 0
    person = cc["person_role"]["points"].get(c.get("role_confirmed") or "Unconfirmed", 0)
    e = cc["email"]
    mb = c.get("mailbox_check") or "Not checked"
    status = c.get("email_status") or "Not found"
    if mb in e["mailbox_override"]:
        email = e["mailbox_override"][mb]
    elif c.get("email_check") in ("No MX", "Syntax error"):
        email = 0
    elif c.get("email_type") == "Role address":
        email = e["role_address"]
    else:
        email = e["by_status"].get(status, 0)
        if status.startswith("Pattern") and c.get("email_check") != "MX ok":
            email = 0
    phone = cc["phone"]["points"].get(c.get("phone_type") or "Not found", 0)
    m = months_old(c.get("newest_source_date"), today)
    fresh = cc["freshness"]["older_or_undated"] if m is None else band_points(m, cc["freshness"]["months"]) or cc["freshness"]["older_or_undated"]
    return person + email + phone + fresh


def band(score):
    b = S["contact_confidence"]["bands"]
    return "High" if score >= b["High"] else ("Medium" if score >= b["Medium"] else "Low")


def main():
    src = open(sys.argv[1], encoding="utf-8") if len(sys.argv) > 1 else sys.stdin
    j = json.load(src)
    today = datetime.date.today()
    o = j["org"]
    fit_score, fit_parts = fit(o)
    oc = S["org_confidence"]
    by_role = {}
    out_contacts = []
    for c in j.get("contacts", []):
        s = contact_score(c, today) if c.get("full_name", "x") else 0
        out_contacts.append({"role": c.get("role"), "confidence_score": s, "band": band(s)})
        by_role[c.get("role")] = max(s, by_role.get(c.get("role"), 0))
    contacts_part = 0.7 * sum(w * by_role.get(r, 0) for r, w in oc["contacts"]["role_weights"].items())
    head = oc["headcount_evidence"]["points"].get(j.get("headcount_evidence", "none"), 0)
    addr = oc["address"]["points"].get(j.get("address_match", "none"), 0)
    svc = 5 if (o.get("vaccination_service_status") or "Not checked") != "Not checked" else 0
    org_conf = round(contacts_part + head + addr + svc)
    t = S["tier"]
    if fit_score >= t["A"]["fit_min"] and org_conf >= t["A"]["org_confidence_min"]:
        tier = "A"
    elif fit_score >= t["B"]["fit_min"]:
        tier = "B"
    else:
        tier = "C"
    if o.get("fit_status") == "Disqualified":
        tier = ""
    rationale = (f"Fit {fit_score}: staff {fit_parts['staff']}, distance {fit_parts['distance']}, service {fit_parts['service']}, "
                 f"population {fit_parts['population']}, signals {fit_parts['signals']}. Confidence {org_conf}: contacts {round(contacts_part)}, "
                 f"headcount {head}, address {addr}, service check {svc}.")
    print(json.dumps({"fit_score": fit_score, "fit_parts": fit_parts, "contacts": out_contacts,
                      "confidence_score": org_conf, "org_parts": {"contacts": round(contacts_part, 1), "headcount": head,
                                                                  "address": addr, "service_checked": svc},
                      "tier": tier, "score_rationale": rationale}, ensure_ascii=False))


if __name__ == "__main__":
    main()
