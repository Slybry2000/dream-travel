"""Coach-facing pages for the referral program: the sharing kit (go/<slug>/share/) and the application page (go/apply/).
Imported by build.py. Nothing here is sent anywhere: the pages only open the visitor's own email app or Gmail."""
import json

KIT_JS = r"""
(function(){
var C=__DATA__;
var $=function(id){return document.getElementById(id);};
var enc=encodeURIComponent;
var DISC="Full disclosure: I get paid a referral fee from Dream Travel if you book through my link.";
var edited={email:false,post:false,news:false};
function emailText(){
  var their=$("their").value.trim(),me=$("me").value.trim();
  return "Hi"+(their?" "+their:"")+",\n\nI wanted to tell you about a pickleball trip I think you would enjoy: "+C.title+", "+C.dates+". It is an all-inclusive week of hosted pickleball in Crete, run by Dream Travel.\n\nThe details are here: "+C.link+"\n\nPlease open that page and fill in your name and email there before you book. That is how Dream Travel knows I sent you. "+DISC+"\n\nIf you have questions about the trip itself, Dream Travel can answer them.\n\n"+me;
}
function postText(){return "Paid referral: I earn a fee from Dream Travel if you book through my link. Pickleball in Crete, "+C.dates+", a hosted week run by Dream Travel. Details (fill in the short form there before you book): "+C.link;}
function newsText(){return "Paid referral: I earn a fee from Dream Travel if you book through my link. A trip for pickleball players: "+C.title+", "+C.dates+", a hosted week in Crete from Dream Travel. See the trip, and fill in the short form on the page before you book: "+C.link;}
var SUBJECT="A pickleball week in Crete (a note from "+C.first+")";
function refresh(){
  if(!edited.email)$("msg").value=emailText();
  if(!edited.post)$("post").value=postText();
  if(!edited.news)$("news").value=newsText();
  var to=$("to").value.trim(),body=$("msg").value;
  $("mailapp").href="mailto:"+enc(to)+"?subject="+enc(SUBJECT)+"&body="+enc(body);
  $("gmail").href="https://mail.google.com/mail/?view=cm&fs=1&to="+enc(to)+"&su="+enc(SUBJECT)+"&body="+enc(body);
}
$("me").value=C.first;
$("msg").addEventListener("input",function(){edited.email=true;});
$("post").addEventListener("input",function(){edited.post=true;});
$("news").addEventListener("input",function(){edited.news=true;});
["to","their","me","msg","post","news"].forEach(function(id){$(id).addEventListener("input",refresh);});
function needTo(ev){var ok=/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test($("to").value.trim());$("err").textContent=ok?"":"Add their email address first.";if(!ok){ev.preventDefault();$("to").focus();}}
$("gmail").addEventListener("click",needTo);$("mailapp").addEventListener("click",needTo);
function copyFrom(btn,text,done){btn.addEventListener("click",function(){var t=typeof text==="function"?text():text;
  var ok=function(){done.textContent="Copied.";setTimeout(function(){done.textContent="";},2500);};
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(ok,function(){});
  else{var ta=document.createElement("textarea");ta.value=t;document.body.appendChild(ta);ta.select();try{document.execCommand("copy");ok();}catch(e){}document.body.removeChild(ta);}});}
copyFrom($("c-link"),C.link,$("d-link"));
copyFrom($("c-email"),function(){return "Subject: "+SUBJECT+"\n\n"+$("msg").value;},$("d-email"));
copyFrom($("c-post"),function(){return $("post").value;},$("d-post"));
copyFrom($("c-news"),function(){return $("news").value;},$("d-news"));
$("f").addEventListener("submit",function(e){e.preventDefault();});
refresh();
})();
"""

EXTRA_CSS = """
<style>
label{display:block;font-weight:600;margin:1rem 0 .3rem}
input[type=email],input[type=text],textarea{width:100%;padding:.7rem .8rem;border:1px solid var(--line);border-radius:9px;font:inherit;background:#fff;color:var(--ink)}
textarea{min-height:9rem;resize:vertical}
.row{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1rem;align-items:center}
.hint{font-weight:400;color:var(--soft);font-size:.9rem}
.rule{background:#fff4d6;border-radius:10px;padding:.9rem 1.1rem;margin:1rem 0}
.kv{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:.4rem 0}
.kv code{background:#eef1f6;padding:.3rem .6rem;border-radius:7px;overflow-wrap:anywhere}
.err{color:#a12a2a;min-height:1.2em;font-size:.92rem}
.inline{display:inline-block;font-weight:400;margin:.2rem .8rem .2rem 0}
</style>
"""

APPLY_JS = r"""
(function(){
var $=function(id){return document.getElementById(id);};
var enc=encodeURIComponent;
function val(id){return ($(id).value||"").trim();}
function how(){return Array.prototype.map.call(document.querySelectorAll("input[name=how]:checked"),function(x){return x.value;}).join(", ")||"(not said)";}
function body(){
  return "Referral program application\n\nName: "+val("name")+"\nEmail: "+val("email")+"\nPhone: "+val("phone")+"\nClub, studio or program: "+val("club")+"\nCity and state: "+val("city")+
  "\nAbout how many players I would tell: "+val("n")+"\nHow I would share: "+how()+"\nAnything else: "+val("more")+
  "\n\nI understand this is only for my own players and contacts, that I must say I am paid when I share the link, and that I will introduce other coaches or organizers to Rene instead of passing on my link.";
}
var SUBJECT="Referral program application";
function refresh(){var b=body();
  $("mailapp").href="mailto:go@dream-travel.net?subject="+enc(SUBJECT)+"&body="+enc(b);
  $("gmail").href="https://mail.google.com/mail/?view=cm&fs=1&to=go@dream-travel.net&su="+enc(SUBJECT)+"&body="+enc(b);}
function ok(){return val("name")&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val("email"))&&$("agree").checked;}
function need(ev){if(!ok()){ev.preventDefault();$("err").textContent="Please add your name and email, and tick the box.";}else{$("err").textContent="";$("done").hidden=false;}}
Array.prototype.forEach.call(document.querySelectorAll("input,textarea"),function(e){e.addEventListener("input",refresh);e.addEventListener("change",refresh);});
$("gmail").addEventListener("click",need);$("mailapp").addEventListener("click",need);
$("f").addEventListener("submit",function(e){e.preventDefault();});
$("copy").addEventListener("click",function(){if(!ok()){$("err").textContent="Please add your name and email, and tick the box.";return;}
  var t="To: go@dream-travel.net\nSubject: "+SUBJECT+"\n\n"+body();
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(t).then(function(){$("done").hidden=false;$("err").textContent="";});});
refresh();
})();
"""


def toolkit_page(c, CFG, head, esc):
    t = CFG["trip"]
    first = (c.get("name") or "").strip().split(" ")[0]
    link = f"https://adults.dream-travel.net/go/{c['slug']}/"
    data = {"title": t["title"], "dates": t["dates"], "link": link, "first": first}
    js = KIT_JS.replace("__DATA__", json.dumps(data))
    thanks = f", {esc(first)}" if first else ""
    return (head("Your sharing kit | Dream Travel") + EXTRA_CSS + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; your sharing kit</div>\n'
        f'<h1>Thanks for sharing the Crete trip{thanks}</h1>\n'
        f'<p class="soft">{esc(t["title"])}<br>{esc(t["dates"])} &middot; {esc(t["price"])}</p>\n'
        '<div class="card"><h2>Your personal link</h2>\n'
        f'<div class="kv"><strong>Link</strong> <code>{esc(link)}</code> <button type="button" class="secondary" id="c-link">Copy link</button><span class="soft" id="d-link"></span></div>\n'
        '<p class="soft">Players open your link, fill in a short form with their name and email, and then see the trip. That form is how you get credit, so ask them to do it before they book.</p></div>\n'
        '<div class="rule"><strong>Two rules.</strong> Share it directly with your own players and contacts, one to one or to your own list. '
        'If another coach or organizer would like to take part, introduce them to Rene instead of passing on your link. '
        'And always say you are paid when you share it; the messages below already do.</div>\n'
        '<div class="card"><h2>Email a player</h2>\n<form id="f" autocomplete="off" novalidate>\n'
        '<label for="to">Their email address</label><input id="to" type="email" inputmode="email" placeholder="name@example.com">\n'
        '<label for="their">Their first name <span class="hint">(optional)</span></label><input id="their" type="text">\n'
        '<label for="me">Your first name</label><input id="me" type="text">\n'
        '<label for="msg">The email <span class="hint">(change anything you like, but keep the line that says you are paid)</span></label><textarea id="msg"></textarea>\n'
        '<div class="row"><a class="btn primary" id="gmail" href="#" target="_blank" rel="noopener">Open in Gmail</a>'
        '<a class="btn secondary" id="mailapp" href="#">Open in my email app</a>'
        '<button type="button" class="secondary" id="c-email">Copy the email</button><span class="soft" id="d-email" role="status"></span></div>\n'
        '<div class="err" id="err" role="alert"></div></form>\n'
        '<p class="soft">It opens in your own email, so you send it from your own address. Nothing you type here is sent to us or stored.</p></div>\n'
        '<div class="card"><h2>A post for social media</h2><textarea id="post"></textarea>'
        '<div class="row"><button type="button" class="secondary" id="c-post">Copy the post</button><span class="soft" id="d-post" role="status"></span></div></div>\n'
        '<div class="card"><h2>A note for your newsletter or club page</h2><textarea id="news"></textarea>'
        '<div class="row"><button type="button" class="secondary" id="c-news">Copy the note</button><span class="soft" id="d-news" role="status"></span></div></div>\n'
        '<footer>Questions? Write Rene at rene.piard@dream-travel.net. <a href="/go/how-it-works/">How the program works</a>.</footer>\n'
        f'</main>\n<script>{js}</script>\n</body>\n</html>\n')


def apply_page(CFG, head, esc):
    t = CFG["trip"]

    def box(v):
        return f'<label class="inline"><input type="checkbox" name="how" value="{esc(v)}"> {esc(v)}</label> '
    return (head("Apply to share a Dream Travel trip") + EXTRA_CSS + '</head>\n<body>\n<main>\n'
        '<div class="eyebrow">Dream Travel &middot; referral program</div>\n'
        '<h1>Apply to share a trip with your players</h1>\n'
        f'<p class="soft">For pickleball coaches who want to tell their own players about {esc(t["title"])} ({esc(t["dates"])}). '
        'Tell us a little about you. We read every application, and if it is a fit we send you your personal link and sharing kit. '
        'Would you rather lead a trip yourself? <a href="/pickleball/coach/">Apply to be a pro</a> instead.</p>\n'
        '<form class="card" id="f" autocomplete="off" novalidate>\n'
        '<label for="name">Your name</label><input id="name" type="text" required>\n'
        '<label for="email">Your email</label><input id="email" type="email" inputmode="email" required>\n'
        '<label for="phone">Phone <span class="hint">(optional)</span></label><input id="phone" type="text">\n'
        '<label for="club">Your club, studio or program</label><input id="club" type="text">\n'
        '<label for="city">City and state</label><input id="city" type="text">\n'
        '<label for="n">About how many players would you tell?</label><input id="n" type="text" placeholder="for example, 30">\n'
        '<label>How would you share it?</label><div>' + box("Email my players") + box("My newsletter") + box("Social media") + box("In person") + '</div>\n'
        '<label for="more">Anything else we should know? <span class="hint">(optional)</span></label><textarea id="more" style="min-height:5rem"></textarea>\n'
        '<label class="inline" style="display:block;margin-top:1rem"><input type="checkbox" id="agree"> I understand this is only for my own players and contacts, I must say I am paid when I share, and I will introduce other coaches or organizers to Rene instead of passing on my link.</label>\n'
        '<div class="row"><a class="btn primary" id="gmail" href="#" target="_blank" rel="noopener">Send in Gmail</a>'
        '<a class="btn secondary" id="mailapp" href="#">Send from my email app</a><button type="button" class="secondary" id="copy">Copy it instead</button></div>\n'
        '<div class="err" id="err" role="alert"></div>\n'
        '<p id="done" hidden><strong>Almost done.</strong> Press send in your email, and we will be in touch.</p>\n</form>\n'
        '<p class="soft">This opens an email to us from your own address. Nothing you type here is stored on this page. '
        '<a href="/go/how-it-works/">How the program works</a>.</p>\n'
        f'</main>\n<script>{APPLY_JS}</script>\n</body>\n</html>\n')
