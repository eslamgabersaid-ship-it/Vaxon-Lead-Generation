"""Email checks for the lead agent (D3, D15, D16, D25). Standard library only.

  python3 scripts/agent/email_check.py free dana.lee@acme.com [more...]
      Free checks, no credits: syntax, MX record (DNS over HTTPS), role address,
      personal domain. Prints one JSON line per email with `email_check`
      (MX ok / No MX / Syntax error), `email_type` (Named / Role address) and `personal`.

  python3 scripts/agent/email_check.py balances
      Live free-tier balances from each service's account API (costs no credits).

  python3 scripts/agent/email_check.py mailbox EMAIL --tier A --role "Primary DM" \
          --email-status "Pattern inferred (confirmed pattern)" [--dry-run]
      Mailbox check through the first service in config/run-budget.json `order` that
      still has free allowance (counters AND live balance). Refuses emails the D16
      policy doesn't allow. Updates the counters in config/run-budget.json. Prints
      {mailbox_check, mailbox_check_source, mailbox_checked_at, raw_status}.

  python3 scripts/agent/email_check.py rollover
      Resets counters whose day/month/Hunter period has ended (monthly maintenance
      runs this; `mailbox` also does it automatically).

Keys: ZeroBounce and Reoon keys are read from the environment and only ever put in
the request URL. Errors are printed WITHOUT the URL, so a key can't leak into logs.
Hunter's key is injected by the network proxy (a dummy bearer value is sent).
"""
import argparse, datetime, json, os, re, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

ET = ZoneInfo("America/New_York")
BUDGET = "config/run-budget.json"
PERSONAL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com", "me.com", "mac.com",
            "cox.net", "earthlink.net", "att.net", "bellsouth.net", "comcast.net", "msn.com", "live.com",
            "triad.rr.com", "nc.rr.com", "suddenlink.net", "protonmail.com", "proton.me", "ymail.com", "charter.net",
            "frontier.com", "windstream.net", "centurylink.net", "verizon.net", "embarqmail.com"}
ROLE_LOCAL = {"hr", "info", "benefits", "careers", "jobs", "admin", "office", "contact", "humanresources", "payroll",
              "office", "frontdesk", "reception", "hello", "help", "support", "sales", "admissions", "recruiting",
              "wellness", "safety", "purchasing", "procurement", "nurse", "principal", "webmaster", "mail"}
SYNTAX = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
ALLOWED_STATUS = {"Pattern inferred (confirmed pattern)", "Pattern guessed", "From prior list (unverified)"}
PRIORITY = [("A", "Primary DM"), ("A", "Secondary DM"), ("B", "Primary DM")]


def now():
    return datetime.datetime.now(ET)


def get_json(url, headers=None, timeout=30):
    """GET JSON. Never lets the URL (which may hold a key) reach the output."""
    try:
        req = urllib.request.Request(url, headers=headers or {"User-Agent": "lead-agent"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"error": f"HTTP {e.code}"}
    except Exception as e:
        return 0, {"error": type(e).__name__}


# ---------- free checks ----------
def mx(domain):
    for base in ("https://cloudflare-dns.com/dns-query", "https://dns.google/resolve"):
        st, j = get_json(f"{base}?name={urllib.parse.quote(domain)}&type=MX", {"accept": "application/dns-json"})
        if st == 200 and "Status" in j:
            ans = [a for a in j.get("Answer", []) if a.get("type") == 15]
            return bool(ans) and not all(a.get("data", "").strip().endswith(" .") for a in ans)
    return None  # DNS not reachable: unknown


def free(email):
    email = (email or "").strip()
    res = {"email": email}
    if not SYNTAX.match(email):
        res.update(email_check="Syntax error", email_type="", personal=False)
        return res
    local, domain = email.lower().rsplit("@", 1)
    res["email_type"] = "Role address" if local in ROLE_LOCAL else "Named"
    res["personal"] = domain in PERSONAL
    has = mx(domain)
    res["email_check"] = "MX ok" if has else ("No MX" if has is False else "")
    if has is None:
        res["note"] = "DNS lookup failed; leave email_check blank and retry next run"
    if res["personal"]:
        res["note"] = "Personal email domain: never store it (data-model §2.2)"
    return res


# ---------- counters ----------
def rollover(b):
    s = b["email_checks"]["services"]
    t = now()
    day, month = t.strftime("%Y-%m-%d"), t.strftime("%Y-%m")
    r = s["reoon"]
    if r.get("day") != day:
        r["day"], r["used_today"] = day, 0
    if r.get("month") != month:
        r["month"], r["used_this_month"] = month, 0
    z = s["zerobounce"]
    if z.get("month") != month:
        z["month"], z["used_this_month"] = month, 0
    hnt = s["hunter"]
    rd = hnt.get("reset_day", 15)
    start = t.date().replace(day=rd) if t.day >= rd else (t.date().replace(day=1) - datetime.timedelta(days=1)).replace(day=rd)
    if hnt.get("period_start") != start.isoformat():
        hnt["period_start"], hnt["used_credits_this_period"] = start.isoformat(), 0
    return b


def balances():
    out = {}
    k = os.environ.get("REOON_API_KEY")
    if k:
        st, j = get_json("https://emailverifier.reoon.com/api/v1/check-account-balance/?" + urllib.parse.urlencode({"key": k}))
        out["reoon"] = {"daily": j.get("remaining_daily_credits"), "instant": j.get("remaining_instant_credits"),
                        "status": j.get("api_status", j.get("error"))}
    else:
        out["reoon"] = {"error": "REOON_API_KEY not set"}
    k = os.environ.get("ZEROBOUNCE_API_KEY")
    if k:
        st, j = get_json("https://api.zerobounce.net/v2/getcredits?" + urllib.parse.urlencode({"api_key": k}))
        try:
            out["zerobounce"] = {"credits": int(float(j.get("Credits")))}
        except (TypeError, ValueError):
            out["zerobounce"] = {"error": j.get("error", "unexpected reply")}
    else:
        out["zerobounce"] = {"error": "ZEROBOUNCE_API_KEY not set"}
    st, j = get_json("https://api.hunter.io/v2/account", {"Authorization": "Bearer proxy-injects-key"})
    c = ((j.get("data") or {}).get("requests") or {}).get("credits") or {}
    out["hunter"] = {"credits_remaining": c.get("available", c.get("remaining")), "used": c.get("used"),
                     "reset_date": (j.get("data") or {}).get("reset_date")} if c else {"error": j.get("error", f"HTTP {st}")}
    return out


def room(b, svc, live):
    s = b["email_checks"]["services"][svc]
    if svc == "reoon":
        lv = live.get("reoon", {})
        counter_ok = s["used_today"] < s["daily_limit"]
        live_ok = (lv.get("daily") or 0) > 0 or (lv.get("instant") or 0) > s.get("keep_instant_credits", 0)
        return counter_ok and live_ok
    if svc == "zerobounce":
        return s["used_this_month"] < s["monthly_limit"] and (live.get("zerobounce", {}).get("credits") or 0) > 0
    if svc == "hunter":
        left_counter = s["monthly_credits"] - s["used_credits_this_period"] - s["reserve_credits_for_search"]
        left_live = (live.get("hunter", {}).get("credits_remaining") or 0) - s["reserve_credits_for_search"]
        return left_counter >= 0.5 and left_live >= 0.5
    return False


# ---------- mailbox checks ----------
def call(svc, email):
    """Returns (mailbox_check, raw_status). mailbox_check is a Lookups value or '' (unknown)."""
    if svc == "reoon":
        k = os.environ["REOON_API_KEY"]
        st, j = get_json("https://emailverifier.reoon.com/api/v1/verify?" + urllib.parse.urlencode({"email": email, "key": k, "mode": "power"}), timeout=90)
        raw = j.get("status") or j.get("error") or f"HTTP {st}"
        safe = j.get("is_safe_to_send")
        if raw == "safe" or safe is True:
            return "Deliverable", raw
        if raw in ("invalid", "disabled", "spamtrap"):
            return "Undeliverable", raw
        if raw == "catch_all":
            return "Catch-all", raw
        return "", raw
    if svc == "zerobounce":
        k = os.environ["ZEROBOUNCE_API_KEY"]
        st, j = get_json("https://api.zerobounce.net/v2/validate?" + urllib.parse.urlencode({"api_key": k, "email": email, "ip_address": ""}), timeout=90)
        raw = j.get("status") or j.get("error") or f"HTTP {st}"
        return {"valid": "Deliverable", "invalid": "Undeliverable", "catch-all": "Catch-all",
                "spamtrap": "Undeliverable", "abuse": "Undeliverable", "do_not_mail": "Undeliverable"}.get(raw, ""), raw
    if svc == "hunter":
        for _ in range(3):
            st, j = get_json("https://api.hunter.io/v2/email-verifier?" + urllib.parse.urlencode({"email": email}),
                             {"Authorization": "Bearer proxy-injects-key"}, timeout=60)
            if st != 202:
                break
            time.sleep(10)
        d = j.get("data") or {}
        raw = d.get("status") or j.get("error") or f"HTTP {st}"
        return {"valid": "Deliverable", "invalid": "Undeliverable", "accept_all": "Catch-all"}.get(raw, ""), raw
    raise ValueError(svc)


def mailbox(a):
    if a.email_status not in ALLOWED_STATUS:
        return {"skipped": f"D16: only inferred or guessed emails are checked (email_status is '{a.email_status}')"}
    if (a.tier, a.role) not in PRIORITY:
        return {"skipped": "D16: only Tier A Primary/Secondary DM and Tier B Primary DM emails are checked"}
    f = free(a.email)
    if f.get("email_type") == "Role address" or f.get("personal") or f.get("email_check") != "MX ok":
        return {"skipped": "Role address, personal domain or no MX: no mailbox check", "free": f}
    b = rollover(lib.load_json(BUDGET))
    live = balances()
    for svc in b["email_checks"]["order"]:
        if not room(b, svc, live):
            continue
        if a.dry_run:
            return {"would_use": svc, "live": live}
        result, raw = call(svc, a.email)
        s = b["email_checks"]["services"][svc]
        if svc == "reoon":
            s["used_today"] += 1
            s["used_this_month"] += 1
        elif svc == "zerobounce":
            s["used_this_month"] += 1
        else:
            s["used_credits_this_period"] += 0.5
        lib.save_json(BUDGET, b)
        t = now().strftime("%Y-%m-%d")
        if not result:
            return {"mailbox_check": "Not checked", "mailbox_check_source": f"{svc} free tier: result '{raw}' (unknown)",
                    "mailbox_checked_at": t, "raw_status": raw, "service": svc}
        return {"mailbox_check": result, "mailbox_check_source": f"{svc} free tier ({raw})",
                "mailbox_checked_at": t, "raw_status": raw, "service": svc}
    lib.save_json(BUDGET, b)
    return {"mailbox_check": "Not checked", "skipped": "No free allowance left this period on any service (D16)", "live": live}


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("free"); p.add_argument("emails", nargs="+")
    sp.add_parser("balances")
    sp.add_parser("rollover")
    p = sp.add_parser("mailbox")
    p.add_argument("email"); p.add_argument("--tier", required=True); p.add_argument("--role", required=True)
    p.add_argument("--email-status", required=True); p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "free":
        for e in a.emails:
            print(json.dumps(free(e)))
    elif a.cmd == "balances":
        print(json.dumps(balances()))
    elif a.cmd == "rollover":
        b = rollover(lib.load_json(BUDGET))
        lib.save_json(BUDGET, b)
        print(json.dumps(b["email_checks"]["services"], indent=1))
    else:
        print(json.dumps(mailbox(a)))


if __name__ == "__main__":
    main()
