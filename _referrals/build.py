#!/usr/bin/env python3
"""Build the coach referral pages: go/<slug>/index.html for each active coach in
_referrals/coaches.json, plus go/how-it-works/ (the coach explainer).

  python _referrals/build.py            build
  python _referrals/build.py --release  also fail if placeholders or the test coach remain

Each coach page logs the click to the existing dt-visits tracker, shows the coach's
WeTravel code, and sends the player to the trip page. Never hand-edit go/: rebuild.
"""
import html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GO = ROOT / "go"
CFG = json.loads((ROOT / "_referrals" / "coaches.json").read_text(encoding="utf-8"))
RESERVED = {"how-it-works"}
STYLE = """
:root{--ink:#0b2131;--soft:#4b5b68;--line:#d9e0e7;--bg:#f5f7fb;--accent:#4256d6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:38rem;margin:0 auto;padding:2.5rem 1.25rem 4rem}
h1{font-size:1.7rem;line-height:1.25;margin:.2rem 0 .6rem}
h2{font-size:1.15rem;margin:1.6rem 0 .3rem}
.eyebrow{color:var(--soft);font-size:.9rem;letter-spacing:.04em;text-transform:uppercase}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:1.25rem;margin:1.1rem 0}
.card h2{margin-top:0}
.soft{color:var(--soft)}
.code{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:.6rem 0 .2rem}
.code code{font-size:1.4rem;font-weight:700;letter-spacing:.06em;background:#eef1f6;padding:.35rem .8rem;border-radius:9px}
button,a.btn{appearance:none;border:0;border-radius:9px;padding:.85rem 1.2rem;font:600 1rem/1 inherit;cursor:pointer;text-decoration:none;display:inline-block}
.primary{background:var(--accent);color:#fff}
.secondary{background:#fff;color:var(--accent);border:1px solid var(--accent)}
.big{display:block;text-align:center;margin-top:1rem}
footer{margin-top:2rem;color:var(--soft);font-size:.9rem}
ol,ul{padding-left:1.2rem}li{margin:.3rem 0}
.todo{background:#fff4d6;border-radius:5px;padding:0 .25rem}
@media print{body{background:#fff}main{padding:0}.card{border:0;padding:0}}
"""


def esc(s):
    return html.escape(str(s), quote=True)


def head(title):
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta name="robots" content="noindex, nofollow">\n'
            '<link rel="icon" href="/favicon.ico" sizes="any">\n'
            f'<title>{esc(title)}</title>\n<style>{STYLE}</style>\n')


JS = r"""
(function(){
var C=__DATA__;
var L=location,S=null,SS=null;try{S=window.localStorage;SS=window.sessionStorage;}catch(e){}
if(/[?&]notrack\b/.test(L.search)&&S){S.setItem("dt_notrack","1");}
var skip=(S&&S.getItem("dt_notrack")==="1")||navigator.webdriver;
var local=/^(localhost|127\.)/.test(L.hostname);
function rid(){return Math.random().toString(36).slice(2,10)+Date.now().toString(36).slice(-4);}
var sid=(SS&&SS.getItem("dt_sid"))||rid();if(SS){SS.setItem("dt_sid",sid);}
var vid=(S&&S.getItem("dt_vid"))||rid();if(S){S.setItem("dt_vid",vid);}
function send(ev,label){
  var b={ev:ev,sid:sid,vid:vid,visits:+(S&&S.getItem("dt_visits"))||1,host:L.hostname,path:L.pathname,title:document.title,ref:document.referrer,
    utm:{source:"coach",medium:"referral",campaign:C.trip,content:C.slug},label:label||""};
  var d=JSON.stringify(b);
  if(local){console.log("[referral beacon]",d);window.__beacons=(window.__beacons||[]).concat([b]);return;}
  if(skip)return;
  try{if(navigator.sendBeacon&&navigator.sendBeacon(C.beacon,new Blob([d],{type:"text/plain"})))return;}catch(e){}
  try{fetch(C.beacon,{method:"POST",body:d,keepalive:true,headers:{"content-type":"text/plain"}});}catch(e){}
}
function copy(){try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(C.code);return true;}}catch(e){}return false;}
send("pv");
var go=document.getElementById("go"),cp=document.getElementById("copy"),msg=document.getElementById("copied");
go.addEventListener("click",function(){copy();send("cta","coach:"+C.slug+" opened the trip page");});
cp.addEventListener("click",function(){msg.textContent=copy()?"Copied.":"Select the code and copy it.";});
if(C.auto){send("cta","coach:"+C.slug+" opened the trip page (auto)");setTimeout(function(){L.replace(C.url);},400);}
})();
"""


def coach_page(c):
    t = CFG["trip"]
    data = {"slug": c["slug"], "code": c["code"], "trip": t["id"], "url": t["url"],
            "beacon": CFG["beacon"], "auto": bool(CFG.get("auto_redirect"))}
    who = esc(c["name"]) if c.get("name") else "Your coach"
    js = JS.replace("__DATA__", json.dumps(data))
    return (head(f"{t['title']} | Dream Travel") + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; hosted pickleball trips</div>\n'
        f'<h1>{who} shared this trip with you</h1>\n'
        f'<p class="soft">{esc(t["title"])}<br>{esc(t["dates"])} &middot; {esc(t["price"])}</p>\n'
        '<div class="card">\n<h2>One thing to do when you book</h2>\n'
        '<p>At checkout there is a box called <strong>Discount code</strong>. Type this code into it, so your coach gets credit for sending you:</p>\n'
        f'<div class="code"><code>{esc(c["code"])}</code><button type="button" class="secondary" id="copy">Copy code</button><span class="soft" id="copied" role="status"></span></div>\n'
        '<p class="soft">Tapping the button below copies it for you. Your coach is paid a referral fee if you book with this code.</p>\n</div>\n'
        f'<a class="btn primary big" id="go" href="{esc(t["url"])}">See the trip and book</a>\n'
        '<footer>Questions? Reply to the note your coach sent you, or write Rene at rene.piard@dream-travel.net.</footer>\n'
        f'</main>\n<script>{js}</script>\n</body>\n</html>\n')


def explainer():
    t = CFG["trip"]

    def todo(s):
        return f'<span class="todo">{esc(s)}</span>'
    return (head("How your Dream Travel link works") + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; coach referral link</div>\n'
        '<h1>How your link works</h1>\n'
        f'<p class="soft">You have players who would love {esc(t["title"])} ({esc(t["dates"])}). Here is how to send them, and how you get credit.</p>\n'
        '<h2>What you get</h2>\n<ul><li>A <strong>personal link</strong> that opens a page with your name on it.</li>'
        '<li>A <strong>personal code</strong>, shown on that page. Your players type it into the &ldquo;Discount code&rdquo; box when they book.</li></ul>\n'
        '<h2>How to share it</h2>\n<ol><li>Send your link to your players: text, email, your group chat, your newsletter.</li>'
        '<li>They open it, see the trip, and tap <strong>See the trip and book</strong>. The page copies your code for them.</li>'
        '<li>At checkout they paste the code into <strong>Discount code</strong>. That is how we know they came from you.</li></ol>\n'
        '<p class="soft">An easy message to copy: &ldquo;I am going to Crete in May with Dream Travel and there are spots open. Details here: [your link]. Use my code at checkout. I get paid a referral fee if you book, so I earn from it.&rdquo;</p>\n'
        '<h2>What you earn</h2>\n'
        f'<p>{todo(CFG["referral_amount"])} for each booking made with your code {todo("[PLACEHOLDER: per booking or per traveler, Rene decides]")}. '
        f'Paid {todo("[PLACEHOLDER: when, Rene decides]")}.</p>\n'
        '<h2>The fine print, in plain words</h2>\n<ul>'
        '<li>Credit goes to the code typed at checkout. One code per booking.</li>'
        '<li>Your own booking does not count.</li>'
        '<li>A booking that is cancelled and refunded does not count.</li>'
        '<li>If a player forgets the code, tell us within 14 days of their booking and we will check and credit you.</li>'
        '<li>Always say you are paid when you share your link (the message above does). Please share your code with your players only, not on public coupon sites. It has a limit on how many times it can be used.</li></ul>\n'
        '<h2>Questions</h2>\n<p>Write Rene at rene.piard@dream-travel.net.</p>\n'
        '</main>\n</body>\n</html>\n')


def main():
    release = "--release" in sys.argv
    coaches = [c for c in CFG["coaches"] if c.get("active", True)]
    seen = set()
    for c in coaches:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", c["slug"]) or c["slug"] in RESERVED:
            sys.exit(f"bad slug: {c['slug']}")
        if c["slug"] in seen:
            sys.exit(f"duplicate slug: {c['slug']}")
        seen.add(c["slug"])
        if not re.fullmatch(r"[A-Z0-9-]{4,24}", c["code"]):
            sys.exit(f"code must be 4-24 chars of A-Z, 0-9, dash: {c['code']}")
    codes = [c["code"] for c in coaches]
    if len(set(codes)) != len(codes):
        sys.exit("duplicate code")
    page = explainer()
    if release and "PLACEHOLDER" in page:
        sys.exit("release blocked: placeholders remain (Rene's amount/terms)")
    if release and "test-coach" in seen:
        sys.exit("release blocked: remove the test-coach entry first")
    GO.mkdir(exist_ok=True)
    for d in GO.iterdir():  # drop pages for coaches that were removed or paused
        if d.is_dir() and d.name not in seen and d.name not in RESERVED:
            shutil.rmtree(d)
    for c in coaches:
        (GO / c["slug"]).mkdir(exist_ok=True)
        (GO / c["slug"] / "index.html").write_text(coach_page(c), encoding="utf-8")
    (GO / "how-it-works").mkdir(exist_ok=True)
    (GO / "how-it-works" / "index.html").write_text(page, encoding="utf-8")
    print(f"built {len(coaches)} coach page(s) + how-it-works")
    if "PLACEHOLDER" in page:
        print("NOTE: explainer still has PLACEHOLDER text. Not ready to publish.")


if __name__ == "__main__":
    main()
