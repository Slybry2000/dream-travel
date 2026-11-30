"""Dream Travel newsletter: build the next issue from the trips on the site.

    python newsletter/build_issue.py                  # write a preview, nothing is sent anywhere
    python newsletter/build_issue.py --draft          # also save it as a DRAFT campaign in MailerLite
    python newsletter/build_issue.py --mark-sent      # after Bryan sends it: remember these trips as featured

It features every published trip that no earlier issue has featured (max 6, newest first).
If there is nothing new it stops with exit code 3 and builds nothing.

Never sends. A draft sits in MailerLite until a person sends it (see newsletter/README.md).
Needs MAILERLITE_API_KEY in the environment only for --draft; the key is never stored in this repo.
Client-named trips are status "draft" in _trips/data and are never featured.
"""
import argparse
import html
import json
import os
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "_trips" / "data"
OUT = HERE / "out"
STATE = Path(os.environ.get("NEWSLETTER_STATE") or HERE / "state.json")
SITE = "https://adults.dream-travel.net"
ADULTS_GROUP = os.environ.get("MAILERLITE_NEWSLETTER_GROUP_ID", "185005597926622807")
FROM_EMAIL, FROM_NAME, REPLY_TO = "rene.piard@dream-travel.net", "Rene Piard", "bryan@dream-travel.net"
MAX_TRIPS = 6
esc = html.escape


def tag(url):
    """Mark a link to our own site so the visitor tracker can say who clicked (MailerLite fills in the subscriber's email and name)."""
    if not url.startswith(SITE):
        return url                                     # WeTravel and other outside links stay untouched
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}utm_source=newsletter&utm_medium=email&utm_campaign=newsletter-{date.today():%Y-%m}&dt_e={{$email}}&dt_n={{$name}}"

FOREST, PEACH, PAPER, INK, TEXT, TERRA = "#0b2a20", "#fba676", "#fcfcfc", "#00120b", "#233744", "#b96d55"
SERIF = "Newsreader,Georgia,'Times New Roman',serif"
SANS = "Poppins,'Helvetica Neue',Arial,sans-serif"


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"issues": []}


def featured_slugs(state):
    return {s for i in state["issues"] for s in i["slugs"]}


def load_trips():
    trips = []
    for p in sorted(DATA.glob("*.json")):
        t = json.loads(p.read_text(encoding="utf-8"))
        if t.get("status", "published") != "published":
            continue                                   # client-named and unfinished trips stay out
        if not (t.get("hero") and t.get("title") and (t.get("source") or t.get("key"))):
            continue
        t["category"] = t.get("category") or "Wellness"
        # same rule as the website cards: a WeTravel trip links to its itinerary, a hand-made one to its page
        hosted = t.get("host_copy") or not t.get("source")
        t["url"] = f"{SITE}/trips/{t['slug']}-{t['key']}/" if hosted else t["source"]
        t["image"] = f"{SITE}/trips/{t['hero']['src']}"
        trips.append(t)
    return trips


def pick_new(trips, state):
    seen = featured_slugs(state)
    fresh = [t for t in trips if t["slug"] not in seen]
    fresh.sort(key=lambda t: t.get("updated_at", ""), reverse=True)
    return fresh[:MAX_TRIPS]


def short(text, n=170):
    text = " ".join((text or "").split())
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0].rstrip(",;:.") + "…"


def subject_for(trips):
    places = []
    for t in trips:
        c = (t.get("country") or "").strip()
        if c and c not in places:
            places.append(c)
    if len(places) >= 3:
        return f"New Dream Travel trips: {places[0]}, {places[1]} and more"
    if places:
        return "New Dream Travel trips: " + " & ".join(places)
    return "New trips from Dream Travel"


def card(t):
    meta = " · ".join(x for x in [t.get("category"), f"{t['days']} days" if t.get("days") else "", t.get("country")] if x)
    blurb = short(t.get("tagline") and f"{t['tagline']}. {t.get('summary', '')}" or t.get("summary", ""))
    return f"""
<tr><td style="padding:0 0 28px 0">
  <a href="{esc(tag(t['url']))}" style="text-decoration:none"><img src="{esc(t['image'])}" width="536" alt="{esc(t['title'])}" style="display:block;width:100%;max-width:536px;height:auto;border-radius:12px;border:0"></a>
  <div style="font:600 11px/1 {SANS};letter-spacing:.16em;text-transform:uppercase;color:{TERRA};padding:16px 0 8px">{esc(meta)}</div>
  <a href="{esc(tag(t['url']))}" style="font:500 24px/1.15 {SERIF};color:{INK};text-decoration:none">{esc(t['title'])}</a>
  <p style="margin:10px 0 14px;font:400 15px/1.55 {SANS};color:{TEXT}">{esc(blurb)}</p>
  <a href="{esc(tag(t['url']))}" style="display:inline-block;padding:11px 20px;font:600 14px/1 {SANS};color:{INK};background:{PEACH};border-radius:999px;text-decoration:none">See the itinerary</a>
</td></tr>"""


def render(trips, subject):
    n = len(trips)
    pre = f"{n} new hosted group trip{'s' if n != 1 else ''}, planned by people who have done this since 1993."
    cards = "".join(card(t) for t in trips)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(subject)}</title></head>
<body style="margin:0;padding:0;background:#eef2f0">
<div style="display:none;max-height:0;overflow:hidden;opacity:0">{esc(pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef2f0"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;background:{PAPER};border-radius:16px;overflow:hidden">
  <tr><td style="background:{FOREST};padding:26px 32px">
    <div style="font:500 26px/1 {SERIF};color:#fff">Dream Travel</div>
    <div style="font:600 11px/1 {SANS};letter-spacing:.18em;text-transform:uppercase;color:{PEACH};padding-top:8px">Hosted group trips</div>
  </td></tr>
  <tr><td style="padding:34px 32px 6px">
    <h1 style="margin:0 0 12px;font:500 30px/1.1 {SERIF};color:{INK}">{'A new trip is open' if n == 1 else 'New trips are open'}</h1>
    <p style="margin:0 0 26px;font:400 15px/1.6 {SANS};color:{TEXT}">Here is what we have added lately. Small groups, real local hosts, and an itinerary you can read before you decide anything.</p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0">{cards}</table>
  </td></tr>
  <tr><td style="padding:6px 32px 34px">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef6f2;border-radius:12px"><tr><td style="padding:22px 24px">
      <div style="font:500 20px/1.2 {SERIF};color:{INK};padding-bottom:6px">Want something for your own group?</div>
      <p style="margin:0 0 14px;font:400 14px/1.55 {SANS};color:{TEXT}">Tell Rene where you want to go and who is coming. He will shape a trip around it.</p>
      <a href="{esc(tag(SITE + '/planning/'))}" style="display:inline-block;padding:11px 20px;font:600 14px/1 {SANS};color:#fff;background:{FOREST};border-radius:999px;text-decoration:none">Plan a trip with Rene</a>
    </td></tr></table>
  </td></tr>
  <tr><td style="padding:0 32px 30px;font:400 12px/1.6 {SANS};color:#5b6b75">
    You are getting this because you asked for Dream Travel trip updates on our website.<br>
    <a href="{{$unsubscribe}}" style="color:#5b6b75">Unsubscribe</a> any time, one click.
  </td></tr>
</table>
</td></tr></table>
</body></html>"""


def ml(path, body=None, method=None):
    key = os.environ.get("MAILERLITE_API_KEY")
    if not key:
        sys.exit("MAILERLITE_API_KEY is not set (run this on the server that holds it).")
    req = urllib.request.Request(
        "https://connect.mailerlite.com/api" + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method or ("POST" if body is not None else "GET"),
        headers={"Authorization": f"Bearer {key}", "Accept": "application/json", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def make_draft(subject, body_html, slugs):
    name = f"Trips newsletter {date.today().isoformat()}"
    res = ml("/campaigns", {
        "name": name, "type": "regular", "groups": [ADULTS_GROUP],
        "emails": [{"subject": subject, "from_name": FROM_NAME, "from": FROM_EMAIL, "reply_to": REPLY_TO, "content": body_html}],
    })
    cid = res["data"]["id"]
    # remember which trips this draft holds, so --mark-sent knows what to record
    OUT.mkdir(exist_ok=True)
    (OUT / "last-draft.json").write_text(json.dumps({"campaign_id": cid, "name": name, "subject": subject, "slugs": slugs}, indent=2), encoding="utf-8")
    return cid, name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", action="store_true", help="save as a draft campaign in MailerLite (never sends)")
    ap.add_argument("--mark-sent", action="store_true", help="record the last draft's trips as featured")
    a = ap.parse_args()

    state = load_state()
    if a.mark_sent:
        last = json.loads((OUT / "last-draft.json").read_text(encoding="utf-8"))
        state["issues"].append({"date": date.today().isoformat(), "slugs": last["slugs"], "campaign_id": last["campaign_id"], "subject": last["subject"]})
        STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")
        print("recorded", len(last["slugs"]), "trips as featured")
        return

    trips = pick_new(load_trips(), state)
    if not trips:
        print("Nothing new to feature. No issue built.")
        sys.exit(3)
    subject = subject_for(trips)
    body = render(trips, subject)
    OUT.mkdir(exist_ok=True)
    (OUT / "preview.html").write_text(body, encoding="utf-8")
    print(f"Subject: {subject}\nTrips ({len(trips)}):")
    for t in trips:
        print("  -", t["title"])
    print("Preview:", OUT / "preview.html")
    if a.draft:
        cid, name = make_draft(subject, body, [t["slug"] for t in trips])
        print(f"Draft saved in MailerLite: {name} (id {cid}). NOT sent.")


if __name__ == "__main__":
    main()
