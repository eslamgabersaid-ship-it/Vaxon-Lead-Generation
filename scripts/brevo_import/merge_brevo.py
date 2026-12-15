"""Merge the Brevo prospects workbook into Organizations and Contacts rows
for the VaxOn Lead Database. Usage: python3 -I build.py <xlsx> <outdir>"""
import sys, re, json, hashlib, collections
import openpyxl

src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True)
TODAY = "2026-12-15"

PERSONAL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com", "me.com",
            "cox.net", "earthlink.net", "adelphia.net", "triad.rr.com", "suddenlink.net", "att.net",
            "bellsouth.net", "comcast.net", "msn.com", "live.com", "blueyonder.co.uk", "mac.com"}
ROLE_LOCAL = {"hr", "info", "benefits", "careers", "jobs", "admin", "office", "contact", "humanresources", "payroll"}

# Known names for domains that appear without a company name.
KNOWN = {
    "wcpss.net": ("Wake County Public School System", "K-12 Education", "Public School District"),
    "dpsnc.net": ("Durham Public Schools", "K-12 Education", "Public School District"),
    "gcsnc.com": ("Guilford County Schools", "K-12 Education", "Public School District"),
    "chccs.k12.nc.us": ("Chapel Hill-Carrboro City Schools", "K-12 Education", "Public School District"),
    "ccs.k12.nc.us": ("Cumberland County Schools", "K-12 Education", "Public School District"),
    "marlboro.k12.sc.us": ("Marlboro County School District (SC)", "K-12 Education", "Public School District"),
    "chesterbrookacademy.com": ("Chesterbrook Academy", "K-12 Education", "Private School"),
    "da.org": ("Durham Academy", "K-12 Education", "Private School"),
    "cristoreyrt.org": ("Cristo Rey Research Triangle High School", "K-12 Education", "Private School"),
    "cghsnc.org": ("Cardinal Gibbons High School", "K-12 Education", "Private School"),
    "exploris.org": ("Exploris School", "K-12 Education", "Charter School"),
    "tmsapcs.org": ("Torchlight / TMSA public charter school (check)", "K-12 Education", "Charter School"),
    "ncsu.edu": ("North Carolina State University", "Higher Education", "Public University"),
    "unc.edu": ("University of North Carolina at Chapel Hill", "Higher Education", "Public University"),
    "email.unc.edu": ("University of North Carolina at Chapel Hill", "Higher Education", "Public University"),
    "kenan-flagler.unc.edu": ("University of North Carolina at Chapel Hill", "Higher Education", "Public University"),
    "duke.edu": ("Duke University", "Higher Education", "Private University/College"),
    "ecu.edu": ("East Carolina University", "Higher Education", "Public University"),
    "uncg.edu": ("University of North Carolina at Greensboro", "Higher Education", "Public University"),
    "uncp.edu": ("University of North Carolina at Pembroke", "Higher Education", "Public University"),
    "uncfsu.edu": ("Fayetteville State University", "Higher Education", "Public University"),
    "nccu.edu": ("North Carolina Central University", "Higher Education", "Public University"),
    "wssu.edu": ("Winston-Salem State University", "Higher Education", "Public University"),
    "charlotte.edu": ("UNC Charlotte", "Higher Education", "Public University"),
    "northcarolina.edu": ("University of North Carolina System Office", "Higher Education", "Public University"),
    "wfu.edu": ("Wake Forest University", "Higher Education", "Private University/College"),
    "elon.edu": ("Elon University", "Higher Education", "Private University/College"),
    "meredith.edu": ("Meredith College", "Higher Education", "Private University/College"),
    "peace.edu": ("William Peace University", "Higher Education", "Private University/College"),
    "shawu.edu": ("Shaw University", "Higher Education", "Private University/College"),
    "methodist.edu": ("Methodist University", "Higher Education", "Private University/College"),
    "queens.edu": ("Queens University of Charlotte", "Higher Education", "Private University/College"),
    "guilford.edu": ("Guilford College", "Higher Education", "Private University/College"),
    "greensboro.edu": ("Greensboro College", "Higher Education", "Private University/College"),
    "jcsu.edu": ("Johnson C. Smith University", "Higher Education", "Private University/College"),
    "waketech.edu": ("Wake Technical Community College", "Higher Education", "Community College"),
    "cpcc.edu": ("Central Piedmont Community College", "Higher Education", "Community College"),
    "carteret.edu": ("Carteret Community College", "Higher Education", "Community College"),
    "cravencc.edu": ("Craven Community College", "Higher Education", "Community College"),
    "faytechcc.edu": ("Fayetteville Technical Community College", "Higher Education", "Community College"),
    "vgcc.edu": ("Vance-Granville Community College", "Higher Education", "Community College"),
    "wilsoncc.edu": ("Wilson Community College", "Higher Education", "Community College"),
    "forsythtech.edu": ("Forsyth Technical Community College", "Higher Education", "Community College"),
    "gtcc.edu": ("Guilford Technical Community College", "Higher Education", "Community College"),
    "mycomputercareer.edu": ("MyComputerCareer", "Higher Education", "Technical/Other"),
    "st-annes.ox.ac.uk": ("St Anne's College, Oxford (UK)", "Higher Education", "Private University/College"),
    "wake.gov": ("Wake County", "Government", "County"),
    "dconc.gov": ("Durham County Government", "Government", "County"),
    "guilfordcountync.gov": ("Guilford County", "Government", "County"),
    "cumberlandcountync.gov": ("Cumberland County, NC", "Government", "County"),
    "raleighnc.gov": ("City of Raleigh", "Government", "Municipality (city/town)"),
    "greensboro-nc.gov": ("City of Greensboro", "Government", "Municipality (city/town)"),
    "apexnc.org": ("Town of Apex", "Government", "Municipality (city/town)"),
    "enfieldnc.org": ("Town of Enfield", "Government", "Municipality (city/town)"),
    "wilsonnc.org": ("City of Wilson", "Government", "Municipality (city/town)"),
    "ncdoj.gov": ("NC Department of Justice", "Government", "State Agency"),
    "rdu.com": ("Raleigh-Durham Airport Authority", "Government", "Public Authority (transit, water, airport, housing)"),
    "guc.com": ("Greenville Utilities Commission", "Government", "Public Authority (transit, water, airport, housing)"),
    "rti.org": ("RTI International", None, None),
    "forestduke.org": ("The Forest at Duke", "Senior Living", "CCRC (continuing care community)"),
}
DOMAIN_NAMES = {
 "abraauto.com":"ABRA Auto Body","adams-electric.com":"Adams Electric","agcarolina.com":"AgCarolina Farm Credit",
 "albemarle.com":"Albemarle Corporation","arc3gases.com":"Arc3 Gases","barings.com":"Barings","bofa.com":"Bank of America",
 "bradyservices.com":"Brady Services","brightplastics.com":"Bright Plastics","buildwithbmc.com":"BMC (Builders FirstSource)",
 "cardinalcivil.com":"Cardinal Civil Contracting","carolinasmallbusiness.org":"Carolina Small Business Development Fund",
 "carquest.com":"Carquest Auto Parts","carrierenterprise.com":"Carrier Enterprise","caseyauto.com":"Casey Auto Group",
 "cbcare.com":"CB Care (check)","collins.com":"Collins Aerospace","commwellhealth.org":"CommWell Health",
 "compass-usa.com":"Compass Group USA","cornerstone-bb.com":"Cornerstone Building Brands","curatedevents.com":"Curated Events",
 "dhgriffin.com":"D.H. Griffin Companies","dragonflypondworks.com":"Dragonfly Pond Works","ecolab.com":"Ecolab",
 "fockegso.com":"Focke & Co. (Greensboro)","forestduke.org":"The Forest at Duke","garrisevans.com":"Garris Evans Lumber",
 "gilbarco.com":"Gilbarco Veeder-Root","hendrickauto.com":"Hendrick Automotive Group","hisshosushi.com":"Hissho Sushi",
 "honeywell.com":"Honeywell","ipsadhesives.com":"IPS Adhesives","jdavisarchitects.com":"JDavis Architects",
 "jeldwen.com":"JELD-WEN","kao.com":"Kao (Kao USA / Kao Specialties)","kayser-roth.com":"Kayser-Roth",
 "kingmachinemolds.com":"King Machine & Molds","lcamerica.com":"Lindsay/LC America (check)","madisoncapgroup.com":"Madison Capital Group",
 "mediusa.com":"medi USA","meduitrcm.com":"Meduit RCM","mindpathcare.com":"Mindpath Care Centers",
 "nationalgypsum.com":"National Gypsum","neighborhealthcenter.org":"Neighborhood Health Center",
 "netfoundry.io":"NetFoundry","onepeloton.com":"Peloton (Precor)","pairwise.com":"Pairwise","parker.com":"Parker Hannifin",
 "parkinc.com":"Park Inc. (check)","paymentus.com":"Paymentus","piedmontaviation.com":"Piedmont Aviation Services",
 "precor.com":"Precor","prescientco.com":"Prescient Co.","regoproducts.com":"RegO Products","trianglebrick.com":"Triangle Brick",
 "uscargosystems.com":"US Cargo Systems","vfc.com":"VF Corporation","wirebond.com":"Wire Bond","xpo.com":"XPO",
 "ymcasenc.org":"YMCA of Southeastern NC","ziehl-abegg.us":"Ziehl-Abegg USA","zink.com":"Zink (check)",
 "capitalcitysurgery.com":"Capital City Surgery Center","dsnc.net":"dsnc.net (school, check name)",
}
FLAG_WORDS = [
    (r"health|care\.com|ortho|medical|surgery|novant|commwell|mindpath|bayada|embassyhealthcare", "Check: may be a health system or care provider (excluded type)"),
    (r"ymca|habitat|southlight|telamon|miraclefeet|clearinghouse|carolinasmallbusiness|workplaceoptions", "Check: may be a non-profit (excluded type)"),
    (r"spectraforce|selectgroup|grahamjobs|hylaine|moonlighting|iisfirst|promantus", "Check: may be a staffing agency (excluded type)"),
]

def h(s):
    return hashlib.sha1(s.encode()).hexdigest()[:8]

def clean(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()

def fmt_phone(p):
    d = re.sub(r"\D", "", p)
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    if len(d) != 10 or p.strip().startswith("+") and not p.strip().startswith("+1"):
        return None
    return f"({d[:3]}) {d[3:6]}-{d[6:]}"

def tab_rows(name):
    ws = wb[name]
    rows = [[clean(c) for c in r] for r in ws.iter_rows(values_only=True)]
    return [r for r in rows if any(r)]

people = {}   # key -> dict
order = []

def get(key):
    if key not in people:
        people[key] = {"tabs": [], "flags": set(), "phones": [], "mobiles": set()}
        order.append(key)
    return people[key]

def add(email, first, last, tab, **kw):
    email = email.lower().strip()
    key = email or f"{first} {last}|{kw.get('company','')}".lower()
    p = get(key)
    p["email"] = email
    if tab not in p["tabs"]:
        p["tabs"].append(tab)
    for k in ("first", "last"):
        v = first if k == "first" else last
        if v and not p.get(k):
            p[k] = v
    for k, v in kw.items():
        if k == "phones":
            p["phones"] += [x for x in v if x]
        elif k == "mobiles":
            p["mobiles"] |= {re.sub(r"\D", "", x)[-10:] for x in v if x}
        elif v and not p.get(k):
            p[k] = v

# Priority order: richest sources first, so their names and titles win.
for r in tab_rows("Fiverr Last Contacts")[1:]:
    r += [""] * 11
    add(r[0], r[4], r[5], "Fiverr Last Contacts", title=r[7], company=r[8], company_domain=r[9].lower(),
        city=r[10], linkedin=r[6], phones=[r[3]], fiverr_result=f"{r[1]} / {r[2]}".strip(" /"))
for r in tab_rows("Seamless AI")[1:]:
    r += [""] * 17
    add(r[3], r[0], r[1], "Seamless AI", title=r[2], company=r[4], linkedin=r[5],
        phones=[r[9], r[10]], mobiles=[r[15], r[16], r[11]])
for r in tab_rows("HR Managers")[1:]:
    r += [""] * 8
    if r[1]:
        add(r[1], r[2], r[3], "HR Managers", phones=[r[5]], tab_title_group="HR Director/Manager")
for r in tab_rows("School Principals")[1:]:
    r += [""] * 8
    if r[1]:
        add(r[1], r[2], r[3], "School Principals", phones=[r[5]], tab_title_group="Principal/Head of School")
for r in tab_rows("Sheet2"):
    r += [""] * 3
    if r[2]:
        add(r[2], r[0], r[1], "Sheet2", tab_title_group="Principal/Head of School")

# Company names per domain, from the rows that carry one.
dom_names = collections.defaultdict(collections.Counter)
for p in people.values():
    d = p["email"].split("@")[-1] if p["email"] else ""
    if p.get("company"):
        for dd in {d, p.get("company_domain", "")} - {""}:
            if dd not in PERSONAL:
                dom_names[dd][p["company"].rstrip(" ,.")] += 1

def org_domain(p):
    d = p["email"].split("@")[-1] if p["email"] else ""
    if not d or d in PERSONAL:
        d = p.get("company_domain", "") or ""
    return d

def classify(dom):
    if dom in KNOWN:
        name, seg, sub = KNOWN[dom]
        if seg:
            return seg, sub
    if ".k12." in dom:
        return "K-12 Education", None
    if dom.endswith(".edu") or ".ac.uk" in dom:
        return "Higher Education", None
    if dom.endswith(".gov") or re.search(r"(countync|^cityof|^townof)", dom):
        return "Government", None
    return "Business", None

TITLE_RULES = [
    (r"chief|chro|vp|vice president|director|head of", "Primary DM", "HR Director/Manager"),
    (r"principal|head of school", "Primary DM", "Principal/Head of School"),
    (r"wellness|well-being", "Influencer", "Wellness"),
    (r"occupational|ehs|safety", "Influencer", "Occupational Health"),
    (r"procurement|purchasing|vendor", "Influencer", "Procurement"),
    (r"benefit", "Secondary DM", "Benefits"),
    (r"recruit|talent|payroll|hris|systems|project|marketing|it ", "", "Other"),
    (r"hr|human resource|people|personnel", "Secondary DM", "HR Director/Manager"),
]

def role_for(p):
    t = (p.get("title") or "").lower()
    if t:
        for pat, role, grp in TITLE_RULES:
            if re.search(pat, t):
                return role, grp
        return "", "Other"
    g = p.get("tab_title_group")
    if g == "Principal/Head of School":
        return "Primary DM", g
    if g == "HR Director/Manager":
        return "Secondary DM", g
    return "", ""

orgs = {}
contacts = []
for key in order:
    p = people[key]
    dom = org_domain(p)
    flags = set()
    if dom in KNOWN:
        oname = KNOWN[dom][0]
    elif dom_names.get(dom):
        oname = dom_names[dom].most_common(1)[0][0]
    elif dom in DOMAIN_NAMES:
        oname = DOMAIN_NAMES[dom]
        if "(check)" in oname:
            flags.add("Org name from email domain, check it")
    elif p.get("company"):
        oname = p["company"]
    elif dom:
        oname = dom
        flags.add("Org name taken from email domain")
    else:
        oname = "(unknown organization)"
    oname = oname.rstrip(" ,.")
    seg, sub = classify(dom)
    if seg == "Business" and set(p["tabs"]) <= {"School Principals", "Sheet2"}:
        seg = "K-12 Education"
    oid = "org_" + h(oname.lower() if dom in KNOWN else (dom or oname.lower()))
    o = orgs.setdefault(oid, {"org_id": oid, "org_name": oname, "segment": seg, "sub_segment": sub or "",
                              "website": dom, "city": "", "tabs": set(), "flags": set()})
    o["tabs"] |= set(p["tabs"])
    city = p.get("city", "")
    if city and not o["city"]:
        o["city"] = city.replace(", North Carolina, United States", "").replace(", United States", "")
    if city and "North Carolina" not in city and "Area" not in city and "Metro" not in city:
        o["flags"].add("Check: city outside NC (" + city + ")")
    if re.search(r"\.(uk)$|\.sc\.us$", dom):
        o["flags"].add("Check: outside NC")
    for pat, msg in FLAG_WORDS:
        if re.search(pat, dom + " " + oname.lower()):
            o["flags"].add(msg)
    o["flags"] |= {f for f in flags}

    email = p["email"]
    edom = email.split("@")[-1] if email else ""
    cflags = []
    if edom in PERSONAL:
        cflags.append("Personal email in Brevo sheet not imported")
        email = ""
    local = email.split("@")[0] if email else ""
    first, last = p.get("first", ""), p.get("last", "")
    if email and first and last:
        lk = re.sub(r"[^a-z]", "", local)
        if re.sub(r"[^a-z]", "", last.lower())[:4] not in lk and re.sub(r"[^a-z]", "", first.lower())[:4] not in lk:
            cflags.append("Name does not match email")
    # Phones: work numbers only; drop mobiles and non-US numbers.
    phone = ""
    for ph in p["phones"]:
        digits = re.sub(r"\D", "", ph)[-10:]
        if digits in p["mobiles"]:
            continue
        f = fmt_phone(ph)
        if f:
            phone = f
            break
        cflags.append("Non-US phone in source not imported")
    if p["mobiles"]:
        cflags.append("Mobile number in source not imported")
    role, grp = role_for(p)
    if "School Principals" in p["tabs"] or "Sheet2" in p["tabs"]:
        if seg == "K-12 Education" and KNOWN.get(dom, (0, 0, ""))[2] == "Public School District":
            cflags.append("School campus unknown: listed as a principal in this district")
    status = "Not found"
    if email:
        status = "From prior list (unverified)"
    mailbox, mb_src = "Not checked", ""
    if p.get("fiverr_result", "").startswith("Safe to Send") and email:
        mailbox, mb_src = "Deliverable", "Fiverr list check (date unknown)"
    name = " ".join(x for x in (first, last) if x)
    li_q = "+".join(re.sub(r"[^\w\-]", "", w) for w in f"{name} {oname}".split() if w)
    contacts.append({
        "contact_id": "c_" + h(key), "org_id": oid, "org_name": oname, "role": role,
        "full_name": name, "first_name": first, "last_name": last, "job_title": p.get("title", ""),
        "title_group": grp, "role_source_count": 0, "newest_source_date": "", "role_confirmed": "Unconfirmed",
        "email": email, "email_type": ("Role address" if local in ROLE_LOCAL else "Named") if email else "",
        "email_status": status, "mailbox_check": mailbox, "mailbox_checked_at": "", "mailbox_check_source": mb_src,
        "email_pattern_basis": "", "email_check": "", "phone": phone, "phone_ext": "",
        "phone_type": "", "phone_source_url": "Brevo sheet" if phone else "",
        "source_url": p.get("linkedin", ""),
        "linkedin_search_url": f"https://www.linkedin.com/search/results/people/?keywords={li_q}" if name else "",
        "confidence_score": "", "verification_status": "Unverified", "verifier_note": "",
        "review_status": "Pending", "owner_notes": "", "do_not_contact": False,
        "previously_contacted": "Yes", "prior_source": "Brevo: " + ", ".join(p["tabs"]),
        "import_flags": "; ".join(dict.fromkeys(cflags)),
        "created_at": TODAY, "updated_at": TODAY, "last_verified_at": "",
    })

ROLE_ORDER = {"Primary DM": 0, "Secondary DM": 1, "Influencer": 2, "": 3}
SEG_ORDER = {"Business": 0, "K-12 Education": 1, "Higher Education": 2, "Senior Living": 3, "Government": 4}
contacts.sort(key=lambda c: (c["org_name"].lower(), ROLE_ORDER[c["role"]], c["last_name"].lower(), c["first_name"].lower()))
org_list = sorted(orgs.values(), key=lambda o: (SEG_ORDER[o["segment"]], o["org_name"].lower()))
for o in org_list:
    o["flags"] = "; ".join(sorted(o["flags"]))
    o["tabs"] = "Brevo: " + ", ".join(sorted(o["tabs"]))
json.dump({"orgs": org_list, "contacts": contacts}, open(f"{out}/merged.json", "w"), indent=1, default=list)
print("contacts", len(contacts), "orgs", len(org_list))
print(collections.Counter(o["segment"] for o in org_list))
print(collections.Counter(c["role"] for c in contacts))
print("personal", sum("Personal" in c["import_flags"] for c in contacts),
      "mismatch", sum("Name does not" in c["import_flags"] for c in contacts),
      "no email", sum(not c["email"] for c in contacts),
      "deliverable", sum(c["mailbox_check"] == "Deliverable" for c in contacts),
      "phone", sum(bool(c["phone"]) for c in contacts))
print("org flags", collections.Counter(f for o in org_list for f in o["flags"].split("; ") if f).most_common())
