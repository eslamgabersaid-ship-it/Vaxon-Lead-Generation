"""Send the lead digest to the owner on Telegram (D27). Send-only: this agent never reads Telegram.

Usage:
  python3 scripts/agent/telegram_send.py <text-file> [--dry-run]

Uses ONLY the lead bot: LEADS_TELEGRAM_BOT_TOKEN + TELEGRAM_OWNER_CHAT_ID.
Never TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID (those belong to the LinkedIn agent's bot, D1).
Plain text (no parse mode), split into 4,000-character parts. Prints only "sent <n> part(s)"
or a short error; never the token, chat ID or request URL.
"""
import json, os, sys, urllib.parse, urllib.request

LIMIT = 4000


def parts(text):
    out, cur = [], ""
    for line in text.splitlines(keepends=True):
        if len(cur) + len(line) > LIMIT and cur:
            out.append(cur)
            cur = ""
        cur += line[:LIMIT]
    if cur.strip():
        out.append(cur)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    text = open(sys.argv[1], encoding="utf-8").read().strip()
    msgs = parts(text)
    if "--dry-run" in sys.argv:
        print(f"dry run: would send {len(msgs)} part(s), {len(text)} characters")
        return
    token = os.environ.get("LEADS_TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_OWNER_CHAT_ID")
    if not token or not chat:
        print("error: LEADS_TELEGRAM_BOT_TOKEN or TELEGRAM_OWNER_CHAT_ID is not set")
        sys.exit(1)
    for i, m in enumerate(msgs, 1):
        data = urllib.parse.urlencode({"chat_id": chat, "text": m, "disable_web_page_preview": "true"}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data), timeout=30) as r:
                ok = json.loads(r.read()).get("ok")
        except urllib.error.HTTPError as e:
            print(f"error: Telegram HTTP {e.code} on part {i}")
            sys.exit(1)
        except Exception as e:
            print(f"error: {type(e).__name__} on part {i}")
            sys.exit(1)
        if not ok:
            print(f"error: Telegram refused part {i}")
            sys.exit(1)
    print(f"sent {len(msgs)} part(s)")


if __name__ == "__main__":
    main()
