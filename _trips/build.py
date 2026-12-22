"""Build the Dream Travel trips library from _trips/data/*.json.

    python _trips/build.py

Every destination page is rebuilt from whatever trips are tagged with that country, so a
new trip shows up everywhere by itself.

Trips built in WeTravel link straight to their WeTravel itinerary: Rene edits there and
the change is live at once, with no second copy to go stale. Only a trip with no WeTravel
"source" (written by hand), or one marked "host_copy": true, gets its own page here.

The library overview and its country pages are PUBLIC: the homepage orbit links to them
and search engines may index them. Hand-made trip pages stay link-only (noindex, random key).
Output (generated, safe to delete and rebuild):

    trips/<trip>-<key>/index.html                   hand-made trips only (share this link)
    trips/<library key>/index.html                  every trip (public, linked from the homepage)
    trips/<library key>/<country>/index.html        one destination's trips as cards
    trips/trips.json                                feed for embed.js, "listed": true trips only

Only trips with "status": "published" are built. Set "draft" to take one offline.
A trip's key lives in its JSON; change it to kill an old link.
Destination intros and hero photos can be set in _trips/destinations.json.

Source lives in _trips/ because GitHub Pages (Jekyll) never publishes folders that
start with an underscore, so the data files cannot leak the private links.
"""
import html
import json
import re
import secrets
import shutil
from datetime import datetime
from pathlib import Path

SRC = Path(__file__).resolve().parent            # _trips/: data + config, never published
OUT = SRC.parent / "trips"                         # trips/: the pages GitHub Pages serves
SITE = "https://adults.dream-travel.net"
BASE = "/trips"
VERSION = datetime.now().strftime("%Y%m%d%H%M")
esc = html.escape


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def safe(fragment):
    """Imported itinerary HTML is Rene's own copy, but strip anything executable."""
    fragment = re.sub(r"<(script|style|iframe)\b.*?</\1>", "", fragment or "", flags=re.S | re.I)
    return re.sub(r"\s+on\w+=(\"[^\"]*\"|'[^']*')", "", fragment)


def img_url(ref):
    return f"{BASE}/{ref['src']}" if ref else ""


def focal(ref):
    return f"object-position:{ref.get('x', 50)}% {ref.get('y', 50)}%" if ref else ""


def new_key():
    return "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(7))


def config():
    cfg_path = SRC / "config.json"
    return json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}


def library_key():
    """The address of the all-trips listing, created once and kept."""
    cfg_path = SRC / "config.json"
    cfg = config()
    if not cfg.get("library_key"):
        cfg["library_key"] = "library-" + new_key()
        cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return cfg["library_key"]


def load():
    trips = []
    for p in sorted((SRC / "data").glob("*.json")):
        t = json.loads(p.read_text(encoding="utf-8"))
        if not t.get("key"):              # first build: give the trip its private link
            t["key"] = new_key()
            p.write_text(json.dumps(t, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if t.get("status", "published") != "published":
            continue
        t["country_slug"] = slugify(t.get("country") or "elsewhere")
        t["category"] = t.get("category") or "Wellness"
        t["category_slug"] = slugify(t["category"])
        t["hosted"] = t.get("host_copy") or not t.get("source")
        t["url"] = f"{BASE}/{t['slug']}-{t['key']}/" if t["hosted"] else t["source"]
        trips.append(t)
    trips.sort(key=lambda t: (t.get("sort", 100), t["title"]))
    extra = SRC / "destinations.json"
    dests = json.loads(extra.read_text(encoding="utf-8")) if extra.exists() else {}
    return trips, dests


def duration(t):
    return f"{t['days']} Days" if t.get("days") else "Custom length"


def overnights_line(t):
    return ", ".join(f"{o['place'].split(',')[0]} ({o['nights']})" for o in t.get("overnights", []))


# --- shared chrome -----------------------------------------------------------------

def head(title, description, image="", extra="", public=False):
    robots = "index, follow" if public else "noindex, nofollow, noarchive"
    og = f'<meta property="og:image" content="{SITE}{esc(image)}">' if image else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="robots" content="{robots}">
  <meta name="referrer" content="strict-origin">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  {og}
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="32x32" href="/images/favicon-32.png">
  <link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&family=Poppins:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{BASE}/trips.css?v={VERSION}">
  {extra}
  <script defer src="https://dt-visits.pages.dev/t.js"></script>
</head>"""


def site_header():
    return f"""  <header class="tl-header">
    <a class="tl-brand" href="/" aria-label="Dream Travel home"><img src="/images/logo-header-2x.webp" alt="" width="75" height="64"><span>Dream Travel</span></a>
    <nav class="tl-header__nav" aria-label="Primary"><a class="nav-pb" href="/pickleball/">Pickleball</a><a href="/wellness/">Wellness</a><a href="/art-culture/">Art &amp; Culture</a><a class="nav-join" href="{BASE}/{library_key()}/#join">Join a trip</a><a href="{BASE}/{library_key()}/#ideas">Trip ideas</a><a href="/home.html#hosting">Hosting</a><a href="/about.html">About us</a><a href="/home.html#plan">Contact</a></nav>
    <a class="tl-button tl-button--small" href="/planning/">Talk with Rene</a>
  </header>"""


def site_footer():
    return """  <footer class="tl-footer">
    <div><a class="tl-brand" href="/"><img src="/images/logo-footer-2x.webp" alt="" width="56" height="48"><span>Dream Travel</span></a><p>Hosted. Private. Custom.</p></div>
    <div class="tl-footer__contact"><a href="mailto:go@dream-travel.net">go@dream-travel.net</a><a href="tel:+15712068949">571 206 8949</a></div>
    <p class="tl-footer__small">&copy; 2026 Dream Travel International Corp. Trip ideas are starting points. Final details are confirmed with your group.</p>
  </footer>"""


def card(t):
    tags = "".join(f"<span>{esc(x)}</span>" for x in [t["category"]] + t.get("tags", []))
    nights = overnights_line(t)
    return f"""      <article class="tl-card">
        <a class="tl-card__media" href="{t['url']}" target="_blank" rel="noopener"><img src="{img_url(t.get('hero'))}" alt="" loading="lazy" style="{focal(t.get('hero'))}"><span class="tl-card__badge">{esc(duration(t))}</span><span class="tl-ribbon tl-ribbon--sample" aria-label="Sample trip"><b>Sample trip</b></span></a>
        <div class="tl-card__body">
          <h3><a href="{t['url']}" target="_blank" rel="noopener">{esc(t['title'])}</a></h3>
          <p class="tl-card__meta"><b>Location(s):</b> {esc(', '.join(t.get('locations', [])[:4]) or t.get('country', ''))}</p>
          {f'<p class="tl-card__tags">{tags}</p>' if tags else ''}
          {f'<p class="tl-card__meta"><b>Overnights:</b> {esc(nights)}</p>' if nights else ''}
          <a class="tl-button tl-button--line" href="{t['url']}" target="_blank" rel="noopener">See itinerary</a>
        </div>
      </article>"""


# --- itinerary page ------------------------------------------------------------------

def itinerary(t):
    secs = t["sections"]
    nav = [("overview", "Overview")] + ([("map", "Map")] if t.get("pins") else []) + \
          [(s["id"], s["title"]) for s in secs] + [("about", "About Dream Travel")]
    nav_html = "".join(f'<a href="#{i}">{esc(label)}</a>' for i, label in nav)
    toc = "".join(f'<li><a href="#{i}">{esc(label)}</a></li>' for i, label in nav[1:])

    facts = [("Length", f"{t['days']} days, {t['nights']} nights" if t.get("days") else "Custom"),
             ("Destination", t.get("country", "")),
             ("Places", ", ".join(t.get("locations", []))),
             ("Overnights", overnights_line(t)),
             ("Group size", "From eight travelers")]
    facts_html = "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in facts if v)

    def panel(sid, title, image, body, dark_title=True):
        return f"""    <section class="tl-row" id="{sid}">
      <div class="tl-row__media">{f'<img src="{img_url(image)}" alt="" loading="lazy" style="{focal(image)}">' if image else ''}<h2>{esc(title)}</h2></div>
      <div class="tl-row__text">{body}</div>
    </section>"""

    rows = []
    for s in secs:
        gallery = "".join(
            f'<figure><img src="{img_url(g)}" alt="{esc(g.get("caption", ""))}" loading="lazy">'
            f'{f"<figcaption>{esc(g["caption"])}</figcaption>" if g.get("caption") else ""}</figure>'
            for g in s.get("gallery", []))
        body = (f'<p class="tl-kicker">{esc(s["subtitle"])}</p>' if s.get("subtitle") else "") + \
               f'<div class="tl-prose">{safe(s["html"])}</div>' + \
               (f'<div class="tl-gallery">{gallery}</div>' if gallery else "")
        rows.append(panel(s["id"], s["title"], s.get("image"), body))

    pins = t.get("pins", [])
    map_row = ""
    if pins:
        items = "".join(f'<li><b>{chr(65 + i)}.</b> {esc(p["name"])}<small>{esc(p["address"])}</small></li>'
                        for i, p in enumerate(pins))
        map_row = f"""    <section class="tl-row" id="map">
      <div class="tl-row__media tl-row__media--map"><div class="tl-map" data-pins='{esc(json.dumps(pins))}'></div></div>
      <div class="tl-row__text"><p class="tl-kicker">Map</p><ol class="tl-pins">{items}</ol></div>
    </section>"""

    about = f"""    <section class="tl-row tl-row--about" id="about">
      <div class="tl-row__media"><img src="/images/hero-background-r2-1280w.webp" alt="" loading="lazy"><h2>About Dream Travel</h2></div>
      <div class="tl-row__text">
        <p class="tl-kicker">Why travel with us</p>
        <div class="tl-prose">
          <p>Dream Travel builds private journeys for groups that already know each other: clubs, congregations, alumni circles, studios and friends. René Piard founded the company to make travel personal, with an <em>à la carte</em> approach that shapes each trip around the people going.</p>
          <p>Every program here is a starting point. Dates, pace, hotels and activities are adjusted with your group before anything is confirmed.</p>
          <p><strong>René Piard</strong>, Founder &amp; Chief Travel Officer<br><a href="mailto:go@dream-travel.net">go@dream-travel.net</a> &middot; <a href="tel:+15712068949">571 206 8949</a></p>
        </div>
        <div class="tl-cta"><a class="tl-button" href="/planning/">Plan this trip for your group</a></div>
      </div>
    </section>"""

    hero = t.get("hero")
    leaflet = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">'
               '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" defer></script>') if pins else ""
    return f"""{head(f"{t['title']} | Dream Travel", t.get('summary') or t.get('tagline', ''), img_url(hero), leaflet)}
<body class="tl-itinerary">
  <header class="tl-bar">
    <a class="tl-bar__logo" href="/" aria-label="Dream Travel home"><img src="/images/logo-header-2x.webp" alt="" width="75" height="64"></a>
    <nav class="tl-bar__nav" aria-label="Itinerary sections"><a href="#top" class="tl-bar__title">{esc(t['title'])}</a>{nav_html}</nav>
    <div class="tl-bar__actions">
      <button type="button" class="tl-icon" onclick="window.print()" aria-label="Print or save as PDF" title="Print or save as PDF"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9V3h12v6M6 18H4a1 1 0 0 1-1-1v-6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v6a1 1 0 0 1-1 1h-2M6 14h12v7H6z"/></svg></button>
      <a class="tl-button tl-button--small" href="/planning/">Plan this trip</a>
    </div>
  </header>
  <main id="top">
    <section class="tl-row tl-row--hero">
      <div class="tl-row__media"><img src="{img_url(hero)}" alt="" style="{focal(hero)}"><h1>{esc(t['title'])}</h1></div>
      <div class="tl-row__text" id="overview">
        <p class="tl-crumbs">{esc(t.get('country', ''))}</p>
        <p class="tl-kicker">Overview</p>
        <p class="tl-lede">{esc(t.get('summary', ''))}</p>
        <dl class="tl-facts">{facts_html}</dl>
        <ol class="tl-toc">{toc}</ol>
      </div>
    </section>
{map_row}
{chr(10).join(rows)}
{about}
  </main>
{site_footer()}
  <script src="{BASE}/trips.js?v={VERSION}" defer></script>
  <script src="/journey-path.js?v=1" data-page="trips" defer></script>
  <script src="/newsletter-popup.js" defer></script>
</body>
</html>
"""


# --- listing pages -------------------------------------------------------------------

LOOP = ('<svg class="tl-loop" viewBox="0 0 460 130" aria-hidden="true">'
        '<path d="M25 76C56 111 355 126 427 78C468 50 413 13 259 11C109 9 12 31 25 76Z"></path>'
        '<path d="M39 84C111 120 352 117 420 68"></path></svg>')


def split_hero(kicker, lead, script, lede, slides):
    """Top of every listing page: forest text panel left, rotating photos right."""
    slides = list(dict.fromkeys(slides)) or ["/images/hero-background-r2-1920w.webp"]
    imgs = "".join(f'<img src="{esc(src)}" alt=""{" class=" + chr(34) + "is-active" + chr(34) if i == 0 else " loading=" + chr(34) + "lazy" + chr(34)} data-hero-slide>'
                   for i, src in enumerate(slides))
    return f"""    <section class="tl-split">
      <div class="tl-split__media">{imgs}</div>
      <div class="tl-split__text">
        <p class="tl-split__kicker">{kicker}</p>
        <h1><span>{lead}</span> <em>{script}{LOOP}</em></h1>
        <p class="tl-split__lede">{lede}</p>
        <div class="tl-split__buttons"><a class="tl-button" href="#trips">See the trips</a><a class="tl-button tl-button--ghost" href="/planning/">Talk about a custom trip</a></div>
      </div>
    </section>"""


IDEAS_HEAD = """<div class="tl-ideas-head" id="ideas"><h2>Trip ideas</h2>
      <p class="tl-ideas-head__note"><b class="tl-ideas-head__icon" aria-hidden="true">i</b><span><strong>These are samples only.</strong> They are starting points with no dates or prices, not booked trips. Tell us your group and we shape one around you.</span></p></div>"""

# Pickleball samples are being developed with clubs and partners (Rene's wording, 2026-12-08).
IDEAS_HEAD_PICKLEBALL = """<div class="tl-ideas-head" id="ideas"><h2>Trip ideas</h2>
      <p class="tl-ideas-head__note"><b class="tl-ideas-head__icon" aria-hidden="true">i</b><span><strong>Our sample itineraries</strong> showcase the experiences we are developing in collaboration with local pickleball clubs and destination partners. These programs can be customized to meet the interests, preferences, and needs of your group. Dates and prices are set with your group.</span></p></div>"""


def ideas_head(cat=None):
    return IDEAS_HEAD_PICKLEBALL if cat == "pickleball" else IDEAS_HEAD


LIVE = []   # trips with real dates and prices; filled in main()


def live_card(t, dep):
    out = dep.get("sold_out")
    book = dep.get("book_url")
    if out:
        badge = '<span class="tl-ribbon tl-ribbon--out"><b>Sold out</b></span>'
        button = '<a class="tl-button tl-button--line" href="/planning/">Ask about the next trip</a>'
    elif book:
        badge = '<span class="tl-ribbon tl-ribbon--open"><b>Booking open</b></span>'
        button = f'<a class="tl-button" href="{book}" target="_blank" rel="noopener">Book this trip</a>'
    elif dep.get("coming_soon"):   # dates set, not open for booking yet: no WeTravel link, just talk to Rene
        badge = '<span class="tl-ribbon tl-ribbon--soon"><b>Coming soon</b></span>'
        button = '<a class="tl-button tl-button--line" href="/planning/">Ask Rene to hold a spot</a>'
    else:   # dates set, but no bookable WeTravel departure yet
        badge = '<span class="tl-ribbon tl-ribbon--soon"><b>Opening soon</b></span>'
        button = f'<a class="tl-button tl-button--line" href="{dep.get("reserve_url") or "/planning/"}" target="_blank" rel="noopener">Reserve your spot</a>'
    link = book or ("/planning/" if dep.get("coming_soon") else t["url"])
    return f"""      <article class="tl-card tl-card--live{' tl-card--out' if out else ''}">
        <a class="tl-card__media" href="{link}" target="_blank" rel="noopener"><img src="{img_url(t.get('hero'))}" alt="" loading="lazy" style="{focal(t.get('hero'))}">{badge}</a>
        <div class="tl-card__body">
          <h3><a href="{link}" target="_blank" rel="noopener">{esc(t['title'])}</a></h3>
          <p class="tl-card__price">{esc(dep['price'])} <small>per person</small></p>
          <ul class="tl-card__dates"><li>{esc(dep['dates'])}</li></ul>
          <p class="tl-card__meta">{esc(duration(t))} &middot; {esc(', '.join(t.get('locations', [])[:3]) or t.get('country', ''))}</p>
          {button}
        </div>
      </article>"""


def live_section(cat=None, country=None):
    """"Join a trip": one card per dated departure. Kept apart from the trip ideas below."""
    pick = [(t, d) for t in LIVE for d in t["live"] if (not cat or t["category_slug"] == cat) and (not country or t["country_slug"] == country)]
    if not pick:
        return ""
    pick.sort(key=lambda td: (bool(td[1].get("sold_out")), not td[1].get("book_url")))   # bookable first, sold out last
    cards = "\n".join(live_card(t, d) for t, d in pick)
    return f"""    <section class="tl-live" id="join"><div class="tl-grid-head"><h2>Join a trip</h2><p>Real dates and prices. Each date is its own trip.</p></div><div class="tl-grid">
{cards}
    </div></section>"""


CATEGORIES = {}   # category slug -> (name, trips); filled in main() before any page is written


def tabs(lib, by_country, cat=None, country=None):
    """Two rows. Type of trip first (All trips, Wellness, Art & Culture...), then the countries that have trips
    of that type. Choosing a country keeps the type: on Art & Culture, France opens /art-culture/france/ (Bryan,
    2026-10-23: switching countries must not drop the type filter)."""
    def link(href, label, on):
        return f'<a href="{href}"{" aria-current=" + chr(34) + "page" + chr(34) if on else ""}>{esc(label)}</a>'
    def has(c, k):
        return any(t["country_slug"] == k for t in CATEGORIES[c][1])
    # Row 1: types. From a country page, a type keeps the country when that pairing has trips.
    kinds = link(f"{lib}/{country}/" if country and not cat else f"{lib}/", "All trips", cat is None)
    for s, (n, _) in CATEGORIES.items():
        href = f"{lib}/{s}/{country}/" if country and has(s, country) else f"{lib}/{s}/"
        kinds += link(href, n, s == cat)
    # Row 2: countries, limited to the chosen type.
    places = [(k, n) for k, (n, _) in by_country.items() if not cat or has(cat, k)]
    base = f"{lib}/{cat}/" if cat else f"{lib}/"
    row2 = link(base, "All countries", country is None) + "".join(link(f"{base}{k}/", n, k == country) for k, n in places)
    return ('    <div class="tl-filter">'
            '<nav class="tl-tabs tl-tabs--kinds" aria-label="Trip ideas by type">' + kinds + "</nav>"
            '<nav class="tl-tabs tl-tabs--places" aria-label="Trip ideas by destination">' + row2 + "</nav>"
            "<button type=\"button\" class=\"tl-more\" onclick=\"var f=this.parentNode;f.classList.toggle('is-open');this.textContent=f.classList.contains('is-open')?'Fewer countries':'More countries'\">More countries</button></div>")


CTA = """    <section class="tl-cta"><p><strong>Don't see your trip?</strong> Most of what we run is built from scratch around your group.</p><a class="tl-button" href="/planning/">Talk with Rene</a></section>"""


CTA_PICKLEBALL = """    <section class="tl-cta"><p><strong>Don't see a destination you like?</strong> Tell us where you'd like to play pickleball and we will plan it with you.</p><a class="tl-button" href="/planning/">Tell us where</a></section>"""


def cta_for(cat):
    return CTA_PICKLEBALL if cat == "pickleball" else CTA


def mini_card(t):
    """Small photo-and-title card for the "More trip ideas" strip."""
    return (f'      <a class="tl-mini" href="{t["url"]}" target="_blank" rel="noopener"><img src="{img_url(t.get("hero"))}" alt="" loading="lazy" style="{focal(t.get("hero"))}">'
            f'<span><small>{esc(t.get("country", ""))} &middot; {esc(duration(t))}</small>{esc(t["title"])}</span></a>')


def destination(slug, name, trips, meta, lib, by_country, cat=None):
    # Hero photos: "country_heroes" in config.json (paths under trips/), else the trips' cover photos.
    slides = [f"{BASE}/{src}" for src in config().get("country_heroes", {}).get(slug, [])] or \
             [img_url(t.get("hero")) for t in trips if t.get("hero")]
    if meta.get("hero"):
        slides.insert(0, meta["hero"])
    if cat:   # a type page shows its own trips' photos (a Portugal beach is wrong for Portugal art trips)
        slides = [img_url(t.get("hero")) for t in trips if t.get("hero")] or slides
    intro = meta.get("intro") or [
        f"Trip ideas for private groups traveling to {name}. Each one is a starting point, with no dates or prices: "
        "we shape the dates, pace, hotels and activities around your group."]
    cards = "\n".join(card(t) for t in trips)
    # "More sample trips": up to 6 trips from the other countries, taken in turn so every country shows.
    pools = [[t for t in ts if not cat or t["category_slug"] == cat] for s, (_, ts) in by_country.items() if s != slug]
    pools = [p for p in pools if p]
    more = []
    while pools and len(more) < 6:
        for pool in pools:
            if pool and len(more) < 6:
                more.append(pool.pop(0))
        pools = [pool for pool in pools if pool]
    more_html = (f"""    <section class="tl-strip"><div class="tl-grid-head"><h2>More trip ideas</h2><a href="{lib}/{cat + '/' if cat else ''}">See all &rarr;</a></div><div class="tl-strip__row">
{chr(10).join(mini_card(t) for t in more)}
    </div></section>
""" if more else "")
    count = f"{len(trips)} trip idea{'s' if len(trips) != 1 else ''}"
    title = f"{CATEGORIES[cat][0]} trips to {name}" if cat else f"{name} Group Trips"
    kicker = f"{CATEGORIES[cat][0]} trips to" if cat else "Group trips to"
    return f"""{head(f"{title} | Dream Travel", intro[0], slides[0], public=True)}
<body class="tl-dest">
{site_header()}
  <main>
{split_hero(count, kicker, esc(name), esc(intro[0]), slides)}
{live_section(cat=cat, country=slug)}
    {ideas_head(cat)}
{tabs(lib, by_country, cat, slug)}
    <section class="tl-grid-wrap" id="trips"><div class="tl-grid">
{cards}
    </div></section>
{more_html}{cta_for(cat)}
  </main>
{site_footer()}
  <script src="{BASE}/trips.js?v={VERSION}" defer></script>
  <script src="/journey-path.js?v=1" data-page="trips" defer></script>
  <script src="/newsletter-popup.js" defer></script>
</body>
</html>
"""


def category(slug, name, trips, lib, by_country):
    """One type of trip (Wellness, Art & Culture...) across every country."""
    slides = [img_url(t.get("hero")) for t in trips if t.get("hero")]
    lede = (f"{name} trip ideas for private groups. Each one is a starting point, with no dates or prices: "
            "we shape the dates, pace, hotels and activities around your group.")
    count = f"{len(trips)} trip idea{'s' if len(trips) != 1 else ''}"
    cards = "\n".join(card(t) for t in trips)
    return f"""{head(f"{name} Group Trips | Dream Travel", lede, slides[0] if slides else "", public=True)}
<body class="tl-dest">
{site_header()}
  <main>
{split_hero(count, "Group trips for", esc(name), esc(lede), slides)}
{live_section(cat=slug)}
    {ideas_head(slug)}
{tabs(lib, by_country, slug)}
    <section class="tl-grid-wrap" id="trips"><div class="tl-grid">
{cards}
    </div></section>
{cta_for(slug)}
  </main>
{site_footer()}
  <script src="{BASE}/trips.js?v={VERSION}" defer></script>
  <script src="/journey-path.js?v=1" data-page="trips" defer></script>
  <script src="/newsletter-popup.js" defer></script>
</body>
</html>
"""


def kind_tile(slug, name, trips, lib):
    """Big photo tile on the all-trips page: the main way in, one per type of trip."""
    hero = next((t.get("hero") for t in trips if t.get("hero")), None)
    countries = sorted({t.get("country") or "Elsewhere" for t in trips})
    return (f'      <a class="tl-kind" href="{lib}/{slug}/"><img src="{img_url(hero)}" alt="" loading="lazy" style="{focal(hero)}">'
            f'<span><small>{len(trips)} trip idea{"s" if len(trips) != 1 else ""} &middot; {esc(", ".join(countries))}</small>{esc(name)} &rarr;</span></a>')


def library(by_country, dests, lib):
    # Grouped by type of trip; each card still names its country, and the tabs filter by either.
    blocks = []
    for slug, (name, trips) in CATEGORIES.items():
        cards = "\n".join(card(t) for t in sorted(trips, key=lambda t: (t["country_slug"], t.get("sort", 100), t["title"])))
        blocks.append(f"""    <section class="tl-grid-wrap"><div class="tl-grid-head"><h2><a href="{lib}/{slug}/">{esc(name)}</a></h2><a href="{lib}/{slug}/">{len(trips)} trip{'s' if len(trips) != 1 else ''} &rarr;</a></div><div class="tl-grid">
{cards}
    </div></section>""")
    # Hero slideshow: "hero_rotation" in config.json (paths under trips/), else every trip's cover photo.
    slides = [f"{BASE}/{src}" for src in config().get("hero_rotation", [])] or \
             [img_url(t.get("hero")) for _, ts in by_country.values() for t in ts if t.get("hero")]
    total = sum(len(ts) for _, ts in by_country.values())
    lede = ("Trips with dates are open for booking just below. The ideas after that are starting points, not booked departures: pick one close to what your people want "
            "and we will shape it from there, or tell us where you want to go and we will build it.")
    return f"""{head("Group Trips | Dream Travel", "Open trips to join, plus trip ideas for private group travel with Dream Travel.", slides[0] if slides else "", public=True)}
<body class="tl-dest">
{site_header()}
  <main>
{split_hero(f"{total} trip ideas &middot; {len(by_country)} countries", "Where will", "your group go?", lede, slides)}
{live_section()}
    {IDEAS_HEAD}
{tabs(lib, by_country)}
    <div id="trips"></div>
{chr(10).join(blocks)}
{CTA}
  </main>
{site_footer()}
  <script src="{BASE}/trips.js?v={VERSION}" defer></script>
  <script src="/journey-path.js?v=1" data-page="trips" defer></script>
  <script src="/newsletter-popup.js" defer></script>
</body>
</html>
"""


def main():
    trips, dests = load()
    all_trips = trips
    LIVE[:] = [t for t in trips if t.get("live")]
    lib_dir = OUT / library_key()
    lib = f"{BASE}/{lib_dir.name}"
    # Wipe previously generated pages so a removed, drafted or re-keyed trip disappears too.
    for d in OUT.iterdir():
        if d.is_dir() and (d / "index.html").exists() and d.name != "images":
            shutil.rmtree(d)
    (OUT / "index.html").unlink(missing_ok=True)   # there is deliberately no public /trips/ page

    by_country = {}
    for t in trips:
        by_country.setdefault(t["country_slug"], (t.get("country") or "Elsewhere", []))[1].append(t)
        if t["hosted"]:
            out = OUT / f"{t['slug']}-{t['key']}" / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(itinerary(t), encoding="utf-8")

    CATEGORIES.clear()
    for t in trips:
        CATEGORIES.setdefault(t["category_slug"], (t["category"], []))[1].append(t)
    for slug, (name, group) in CATEGORIES.items():
        (lib_dir / slug).mkdir(parents=True, exist_ok=True)
        (lib_dir / slug / "index.html").write_text(category(slug, name, group, lib, by_country), encoding="utf-8")

    for cslug, (cname, cgroup) in CATEGORIES.items():
        for slug, (name, group) in by_country.items():
            pair = [t for t in group if t["category_slug"] == cslug]
            if pair:
                (lib_dir / cslug / slug).mkdir(parents=True, exist_ok=True)
                (lib_dir / cslug / slug / "index.html").write_text(destination(slug, name, pair, dests.get(slug, {}), lib, by_country, cslug), encoding="utf-8")

    for slug, (name, group) in by_country.items():
        (lib_dir / slug).mkdir(parents=True, exist_ok=True)
        (lib_dir / slug / "index.html").write_text(destination(slug, name, group, dests.get(slug, {}), lib, by_country), encoding="utf-8")
    (lib_dir / "index.html").write_text(library(by_country, dests, lib), encoding="utf-8")

    feed = [{"title": t["title"], "url": SITE + t["url"] if t["hosted"] else t["url"], "country": t.get("country"), "country_slug": t["country_slug"], "category": t["category"],
             "days": t.get("days"), "duration": duration(t), "image": SITE + img_url(t.get("hero")),
             "locations": t.get("locations", []), "tags": t.get("tags", []), "overnights": overnights_line(t),
             "summary": t.get("summary", "")} for t in all_trips if t.get("listed")]
    (OUT / "trips.json").write_text(json.dumps({"updated": VERSION, "trips": feed}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built {len(trips)} trip(s). Links:")
    for t in trips:
        print(f"  {t['title']}: {SITE + t['url'] if t['hosted'] else t['url'] + '  (WeTravel)'}")
    print(f"  All trips (public): {SITE}{lib}/")


if __name__ == "__main__":
    main()
