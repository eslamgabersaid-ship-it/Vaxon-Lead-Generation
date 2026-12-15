"""Build the VaxOn Lead Database workbook from merged.json.
Usage: python3 -I make_xlsx.py <merged.json> <out.xlsx> <layout.json>"""
import sys, json
import openpyxl

d = json.load(open(sys.argv[1]))
TODAY = "2026-12-15"
RUN = "run_20261215_brevo_import"
WQ = "WQ-000"

ORG_COLS = ["org_id", "org_name", "parent_org_id", "segment", "sub_segment", "business_size_class", "naics_code",
            "site_type", "website", "phone_main", "street_address", "city", "county", "zip", "latitude", "longitude",
            "distance_miles", "zone", "local_staff", "local_size_band", "staff_source", "population_served",
            "vaccination_service_status", "current_provider", "service_evidence_url", "service_evidence_date",
            "signals", "fit_status", "disqualify_reason", "fit_score", "confidence_score", "tier", "score_rationale",
            "contacts_found", "missing_roles", "verification_status", "verifier_note", "review_status", "owner_notes",
            "previously_contacted", "prior_source", "import_flags", "discovery_source", "work_unit_id",
            "created_at", "updated_at", "last_verified_at", "last_run_id"]
CON_COLS = ["contact_id", "org_id", "org_name", "role", "full_name", "first_name", "last_name", "job_title",
            "title_group", "role_source_count", "newest_source_date", "role_confirmed", "email", "email_type",
            "email_status", "mailbox_check", "mailbox_checked_at", "mailbox_check_source", "email_pattern_basis",
            "email_check", "phone", "phone_ext", "phone_type", "phone_source_url", "source_url", "linkedin_search_url",
            "confidence_score", "verification_status", "verifier_note", "review_status", "owner_notes",
            "do_not_contact", "previously_contacted", "prior_source", "import_flags", "created_at", "updated_at",
            "last_verified_at"]
EVI_COLS = ["evidence_id", "entity_type", "entity_id", "field", "value", "source_url", "quote", "source_type",
            "retrieved_at", "run_id"]
APP_COLS = ["approved_at", "org_id", "org_name", "segment", "sub_segment", "city", "county", "zone", "local_staff",
            "tier", "vaccination_service_status", "current_provider", "primary_name", "primary_title",
            "primary_email", "primary_phone", "secondary_name", "secondary_title", "secondary_email",
            "influencer_name", "influencer_title", "influencer_email", "owner_notes", "exported_to_outreach_at"]
WQ_COLS = ["work_unit_id", "priority", "zone", "segment", "business_size_class", "county", "source", "status",
           "orgs_found", "orgs_qualified", "cursor", "started_at", "finished_at", "notes"]
SUP_COLS = ["value", "type", "reason", "added_by", "added_at"]
RUN_COLS = ["run_id", "started_at", "finished_at", "work_unit_id", "orgs_processed", "qualified", "contacts_found",
            "verified", "corrected", "failed", "errors", "stopped_reason", "notes"]

LOOKUPS = {
    "segment": ["Business", "K-12 Education", "Higher Education", "Senior Living", "Government"],
    "sub_segment (Business)": ["Manufacturing", "Distribution & Warehousing", "Retail", "Technology & Software",
        "Life Sciences, Biotech & Pharma", "Professional Services", "Finance & Insurance", "Construction & Trades",
        "Automotive", "Hospitality & Food Service", "Transportation & Logistics", "Utilities & Energy",
        "Real Estate & Property Management", "Media & Telecom", "Other Business"],
    "sub_segment (K-12)": ["Public School", "Public School District", "Charter School", "Private School"],
    "sub_segment (Higher Ed)": ["Public University", "Private University/College", "Community College", "Technical/Other"],
    "sub_segment (Senior Living)": ["Independent Living", "Assisted Living (adult care home)", "Memory Care",
        "Skilled Nursing Facility", "CCRC (continuing care community)"],
    "sub_segment (Government)": ["Municipality (city/town)", "County", "State Agency", "Federal Agency Office",
        "Public Authority (transit, water, airport, housing)"],
    "business_size_class": ["Mid-size", "Large employer"],
    "site_type": ["Single site", "Headquarters", "Branch/Location", "School campus", "District office"],
    "zone": ["Zone 1", "Zone 2", "Out of area"],
    "local_size_band": ["20–49", "50–99", "100–249", "250–499", "500–999", "1,000+"],
    "vaccination_service_status": ["None found", "Competitor provider", "Health department", "Pharmacy partner",
        "In-house", "Past on-site clinic, provider unknown", "Not checked"],
    "fit_status": ["Qualified", "Needs review", "Disqualified"],
    "disqualify_reason": ["Out of NC", "Out of range", "Too small", "Excluded type", "Competitor",
        "Existing customer", "Duplicate", "Closed"],
    "tier": ["A", "B", "C"],
    "verification_status": ["Unverified", "Verified", "Corrected", "Failed"],
    "review_status": ["Pending", "Approved", "Rejected", "Corrected"],
    "role": ["Primary DM", "Secondary DM", "Influencer"],
    "title_group": ["HR Director/Manager", "Benefits", "Wellness", "Occupational Health", "CHRO",
        "Principal/Head of School", "School Nurse", "School Operations", "University Health Services",
        "Student Affairs", "Facility Administrator", "Senior Living Administrator", "Procurement", "Owner/GM", "Other"],
    "role_confirmed": ["2+ sources", "1 recent source (< 12 months)", "1 older/undated source", "Unconfirmed"],
    "email_type": ["Named", "Role address"],
    "email_status": ["Published", "Pattern inferred (confirmed pattern)", "Pattern guessed",
        "From prior list (unverified)", "Not found"],
    "mailbox_check": ["Not checked", "Deliverable", "Catch-all", "Undeliverable", "Bounced"],
    "email_check": ["MX ok", "No MX", "Syntax error"],
    "phone_type": ["Direct line", "Main line + extension", "Main line only", "Not found"],
    "previously_contacted": ["Yes", "No"],
    "work_queue_status": ["Pending", "In progress", "Done", "Paused"],
    "suppression_type": ["Domain", "Org name", "Email"],
    "suppression_reason": ["Competitor", "Existing customer", "Opted out", "Owner request"],
    "evidence_source_type": ["Org website", "Registry", "Public list", "News", "Directory", "Search result",
        "Competitor site", "Public record", "Prior list (Brevo)"],
    "stopped_reason": ["Done", "Org limit", "Usage limit", "Error"],
}

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Organizations"
ws.append(ORG_COLS)
for o in d["orgs"]:
    row = {c: "" for c in ORG_COLS}
    row.update(org_id=o["org_id"], org_name=o["org_name"], segment=o["segment"], sub_segment=o["sub_segment"],
               site_type="District office" if o["sub_segment"] == "Public School District" else "",
               website=o["website"], city=o["city"], vaccination_service_status="Not checked",
               fit_status="Needs review", verification_status="Unverified", review_status="Pending",
               previously_contacted="Yes", prior_source=o["tabs"], import_flags=o["flags"],
               discovery_source="Brevo sheet: Marketing Prospects (Brevo)", work_unit_id=WQ,
               created_at=TODAY, updated_at=TODAY, last_run_id=RUN)
    ws.append([row[c] for c in ORG_COLS])

ws = wb.create_sheet("Contacts")
ws.append(CON_COLS)
for c in d["contacts"]:
    c = dict(c)
    c["role_source_count"] = ""
    ws.append([c[k] for k in CON_COLS])

for title, cols in [("Evidence", EVI_COLS), ("Approved Leads", APP_COLS), ("Work Queue", WQ_COLS),
                    ("Suppression", SUP_COLS)]:
    ws = wb.create_sheet(title)
    ws.append(cols)
    if title == "Work Queue":
        ws.append([WQ, 1, "", "All", "", "", "Brevo sheet import (Marketing Prospects)", "Pending", None, None, "",
                   "", "", "Verify each imported org and contact, assign zone and fit, split school districts into "
                   "campuses, then research the missing roles."])

ws = wb.create_sheet("Lookups")
names = list(LOOKUPS)
ws.append(names)
for i in range(max(len(v) for v in LOOKUPS.values())):
    ws.append([LOOKUPS[n][i] if i < len(LOOKUPS[n]) else None for n in names])

ws = wb.create_sheet("Run Log")
ws.append(RUN_COLS)
ws.append([RUN, TODAY, TODAY, WQ, len(d["orgs"]), 0, len(d["contacts"]), 0, 0, 0, "", "Done",
           "Import of the owner's Brevo prospects sheet (5 tabs, de-duplicated by email). No web research; "
           "everything is Unverified and waits for the agent's verification run."])
wb.save(sys.argv[2])

layout = {"org_cols": ORG_COLS, "con_cols": CON_COLS, "evi_cols": EVI_COLS, "app_cols": APP_COLS,
          "wq_cols": WQ_COLS, "sup_cols": SUP_COLS, "run_cols": RUN_COLS, "lookups": names,
          "n_orgs": len(d["orgs"]), "n_contacts": len(d["contacts"])}
json.dump(layout, open(sys.argv[3], "w"), indent=1)
print(layout["n_orgs"], layout["n_contacts"])
