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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit

ROOT = Path(__file__).resolve().parent.parent
GO = ROOT / "go"
CFG = json.loads((ROOT / "_referrals" / "coaches.json").read_text(encoding="utf-8"))
RESERVED = {"how-it-works", "apply"}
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
    return (head("How the Dream Travel referral program works") + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; coach referral program</div>\n'
        '<h1>How the referral program works</h1>\n'
        f'<p class="soft">For pickleball coaches who tell their own players about {esc(t["title"])} ({esc(t["dates"])}), and earn a referral when those players book.</p>\n'
        '<h2>1. Apply</h2>\n<p><a href="/go/apply/">Tell us a little about you</a>. We read every application. If it is a fit, we send you your personal link and code, and a sharing kit.</p>\n'
        '<h2>2. Share it directly</h2>\n<p>Your kit has ready-to-send messages: an email you can open in your own Gmail or email app, a social post, and a note for your newsletter. Each one says you are paid, as the law asks.</p>\n'
        '<h2>3. Players book with your code</h2>\n<p>They open your link, tap the button, and type your code in the &ldquo;Discount code&rdquo; box at checkout. That is how we know they came from you.</p>\n'
        '<h2>What you earn</h2>\n'
        f'<p><strong>{esc(CFG["referral_amount"])}</strong> for each traveler who books with your code. It is paid only if the trip actually goes. '
        f'Exactly when it is paid, and the full terms, are in the program terms {todo("[PLACEHOLDER: terms pending attorney review]")}.</p>\n'
        '<h2>The fine print, in plain words</h2>\n<ul>'
        '<li><strong>Direct referrals only.</strong> It counts when you tell a player yourself and they book with your code. If you pass the trip to another coach and that coach invites their players, those bookings do not count for you.</li>'
        '<li><strong>Trips players can join on their own.</strong> It applies to trips where individuals sign up without a pro, like this one. If you want to bring a group of your own, that is a different arrangement; <a href="/pickleball/coach/">apply to be a pro</a>.</li>'
        '<li>Always say you are paid when you share. The messages in your kit already do.</li>'
        '<li>Credit goes to the code typed at checkout. One code per booking.</li>'
        '<li>Your own booking does not count.</li>'
        '<li>A booking that is cancelled and refunded does not count.</li>'
        '<li>If a player forgets the code, tell us within 14 days of their booking and we will check and credit you.</li>'
        '<li>Share your code with your own players only, not on public coupon sites. It has a limit on how many times it can be used.</li></ul>\n'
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
        (GO / c["slug"] / "share").mkdir(exist_ok=True)
        (GO / c["slug"] / "share" / "index.html").write_text(kit.toolkit_page(c, CFG, head, esc), encoding="utf-8")
    (GO / "apply").mkdir(exist_ok=True)
    (GO / "apply" / "index.html").write_text(kit.apply_page(CFG, head, esc), encoding="utf-8")
    (GO / "how-it-works").mkdir(exist_ok=True)
    (GO / "how-it-works" / "index.html").write_text(page, encoding="utf-8")
    print(f"built {len(coaches)} coach page(s) + how-it-works")
    if "PLACEHOLDER" in page:
        print("NOTE: explainer still has PLACEHOLDER text. Not ready to publish.")


if __name__ == "__main__":
    main()
