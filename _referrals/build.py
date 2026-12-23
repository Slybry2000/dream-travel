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
[hidden]{display:none!important}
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




COACH_JS = r"""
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
  if(local){window.__beacons=(window.__beacons||[]).concat([b]);return;}
  if(skip)return;
  try{if(navigator.sendBeacon&&navigator.sendBeacon(C.beacon,new Blob([d],{type:"text/plain"})))return;}catch(e){}
  try{fetch(C.beacon,{method:"POST",body:d,keepalive:true,headers:{"content-type":"text/plain"}});}catch(e){}
}
var $=function(id){return document.getElementById(id);};
var endpoint=C.endpoint;
if(local){var m=/[?&]endpoint=([^&]+)/.exec(L.search);if(m)endpoint=decodeURIComponent(m[1]);}
send("pv");
var form=$("f"),go=$("go"),err=$("err");
function leave(){L.href=C.url;}
if(!endpoint){ if(form)form.hidden=true; $("skip").hidden=true; go.hidden=false; }
else { go.hidden=true; }
go.addEventListener("click",function(){send("cta","coach:"+C.slug+" opened the trip page");});
$("skip").addEventListener("click",function(){send("cta","coach:"+C.slug+" skipped the form");});
if(form)form.addEventListener("submit",function(e){
  e.preventDefault();
  var name=$("name").value.trim(),email=$("email").value.trim();
  if(!name||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)){err.textContent="Please add your name and a valid email.";return;}
  err.textContent="";$("submit").disabled=true;$("submit").textContent="Saving...";
  var done=false;function finish(){if(done)return;done=true;send("cta","coach:"+C.slug+" form sent");leave();}
  var t=setTimeout(finish,4000);
  try{fetch(endpoint,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({kind:"referral_lead",coach:C.slug,name:name,email:email,page:L.pathname}),keepalive:true}).then(function(){clearTimeout(t);finish();},function(){clearTimeout(t);finish();});}catch(x){clearTimeout(t);finish();}
});
})();
"""


def coach_page(c):
    t = CFG["trip"]
    data = {"slug": c["slug"], "trip": t["id"], "url": t["url"], "beacon": CFG["beacon"], "endpoint": CFG.get("lead_endpoint", "")}
    who = esc(c["name"]) if c.get("name") else "Your coach"
    js = COACH_JS.replace("__DATA__", json.dumps(data))
    return (head(f"{t['title']} | Dream Travel") + kit.EXTRA_CSS + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; hosted pickleball trips</div>\n'
        f'<h1>{who} shared this trip with you</h1>\n'
        f'<p class="soft">{esc(t["title"])}<br>{esc(t["dates"])} &middot; {esc(t["price"])}</p>\n'
        f'<p><strong>{who} is paid a referral fee by Dream Travel if you book through this link.</strong></p>\n'
        '<form class="card" id="f" autocomplete="on" novalidate>\n<h2>I&rsquo;m interested</h2>\n'
        '<p>Add your name and email, then see the trip. This is how Dream Travel knows your coach sent you.</p>\n'
        '<label for="name">Your name</label><input id="name" name="name" type="text" autocomplete="name" required>\n'
        '<label for="email">Your email</label><input id="email" name="email" type="email" inputmode="email" autocomplete="email" required>\n'
        '<div class="err" id="err" role="alert"></div>\n'
        '<button type="submit" class="btn primary big" id="submit">Save and see the trip</button>\n'
        '<p class="soft">We use your name and email only to credit your coach and to follow up with you about this trip.</p>\n</form>\n'
        f'<a class="btn primary big" id="go" href="{esc(t["url"])}" hidden>See the trip and book</a>\n'
        f'<p class="soft" style="margin-top:1rem"><a id="skip" href="{esc(t["url"])}">Skip the form and just see the trip</a> (your coach will not be credited).</p>\n'
        '<footer>Questions? Write Rene at rene.piard@dream-travel.net.</footer>\n'
        f'</main>\n<script>{js}</script>\n</body>\n</html>\n')

def explainer():
    t = CFG["trip"]
    return (head("How the Dream Travel referral program works") + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; coach referral program</div>\n'
        '<h1>How the referral program works</h1>\n'
        f'<p class="soft">For pickleball coaches who tell their own players about {esc(t["title"])} ({esc(t["dates"])}), and earn a referral when those players book.</p>\n'
        '<h2>1. Apply</h2>\n<p><a href="/go/apply/">Tell us a little about you</a>. We read every application. If it is a fit, we send you your personal link and a sharing kit.</p>\n'
        '<h2>2. Share it directly</h2>\n<p>Your kit has ready-to-send messages: an email you can open in your own Gmail or email app, a social post, and a note for your newsletter. Each one says you are paid, as the law asks.</p>\n'
        '<h2>3. Players use your link</h2>\n<p>They open your link, add their name and email in a short form, and then see the trip and book. That form is how we know they came from you. There is no code to type and no discount; the trip costs the same for everyone.</p>\n'
        '<h2>What you earn</h2>\n'
        '<ul>'
        f'<li><strong>{esc(CFG["referral_amount"])}</strong> you refer who books through your link and completes the trip.</li>'
        '<li><strong>$500 per group</strong> when you introduce a new organizer who brings a group of 8&ndash;15 travelers. Larger groups are negotiable.</li>'
        '<li><strong>$50 per traveler</strong> when you introduce a partner who refers travelers to us. Your partner earns $100 per traveler.</li>'
        '<li><strong>From $100 per traveler</strong> when you organize your own group. The rate is agreed before the trip launches.</li></ul>\n'
        '<p>You are paid after the trip is completed. Amounts are in US dollars and are a guide: each arrangement is confirmed in a written agreement for that trip.</p>\n'
        '<h2>The fine print, in plain words</h2>\n<ul>'
        '<li><strong>Your link is for your own players.</strong> If you know another coach or organizer who would like to take part, introduce them to Rene instead of passing on your link. That is how we know the introduction came from you.</li>'
        '<li><strong>Two levels, no more.</strong> You can earn for travelers you refer and for partners you introduce, but not for anyone those partners introduce. If you take on more than one role, we agree the total in advance; fees do not add up automatically.</li>'
        '<li><strong>Trips players can join on their own.</strong> Your link is for trips where individuals sign up, like this one. If you want to bring a group of your own, write to Rene. If you want to coach on a trip, <a href="/pickleball/coach/">apply to be a pro</a>.</li>'
        '<li>Always say you are paid when you share. The messages in your kit already do.</li>'
        '<li>When the trip has run, we match the booking list to the people who filled in your form, by email. Your own booking does not count, and a booking that is cancelled and refunded does not count.</li>'
        '<li>If a player booked but skipped the form, tell us within 14 days of their booking. We check that they are on the traveler list and credit you if it holds up.</li>'
        '<li>Never share another coach&rsquo;s link as your own, and never post your link on public coupon or deal sites.</li></ul>\n'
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
