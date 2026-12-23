/* Dream Travel newsletter popup.
   Everyone who has not signed up in this browser gets the newsletter ask and the "Get trip updates" tab,
   including people who arrived through one of our emails or texts. The "book your call with Rene" popup follows
   if they dismiss it and keep browsing. Only people who already signed up get the call popup and tab instead.
   Test the call version with ?call=1 on any page.
   Self-contained: injects its own styles, no other files needed.
   Add to any page with:  <script src="/newsletter-popup.js" defer></script>
   Test any time by opening a page with  ?newsletter=1  (ignores the "already seen" memory). */
(function () {
  "use strict";

  // Where signups are sent. Set to the live signup address when it exists.
  // Goes to Rene's MailerLite "ADULTS" group through the planner service.
  var ENDPOINT = window.DT_NEWSLETTER_ENDPOINT || "https://dream-travel-planner.perseidechocreations.workers.dev/api/newsletter";

  var SEEN_KEY = "dt_newsletter_v1";      // remembers close / signup
  var HIDE_DAYS_CLOSED = 14;              // after closing, wait this long
  var HIDE_DAYS_JOINED = 365;             // after signing up, effectively never again
  var DELAY_MS = 9000;                    // show after this long on the page
  var SCROLL_TRIGGER = 0.4;               // or after scrolling this far down

  var BOOK_URL = "/g/call";               // Rene's booking page (a short link that opens the calendar)
  var qs = new URLSearchParams(location.search);
  var forcedCall = qs.get("call") === "1";
  var forced = /[?&]newsletter=1\b/.test(location.search) || forcedCall;

  // Someone we have been in contact with: their visitor code is in the link they came from, or remembered from an earlier visit.
  // This only changes the wording of the call popup. It must not hide the newsletter ask: most of them never signed up.
  var known = forcedCall || (function () {
    try {
      var fresh = qs.get("dt_t") || qs.get("t");
      if (fresh && /^[0-9a-f]{16}$/.test(fresh)) return true;
      var saved = JSON.parse(localStorage.getItem("dt_visitor") || "null");
      return !!(saved && /^[0-9a-f]{16}$/.test(saved.id || "") && Date.now() - (saved.t || 0) < 90 * 24 * 3600 * 1000);
    } catch (e) { return false; }
  })();

  // Two separate memories: one for the newsletter ask, one for the "book a call" popup.
  var CALL_KEY = "dt_call_v1";
  function readKey(k) {
    try { return JSON.parse(localStorage.getItem(k) || "null") || {}; } catch (e) { return {}; }
  }
  function writeKey(k, o) { try { localStorage.setItem(k, JSON.stringify(o)); } catch (e) {} }
  function hasJoined() { return !!readKey(SEEN_KEY).joined; }

  // Who gets the call popup as their main popup: only people who already signed up for the newsletter (or ?call=1).
  // Everyone else gets the newsletter ask first, and the call popup only if they dismiss it and keep browsing (see below).
  var joinedAtLoad = hasJoined();
  var callMode = forcedCall || joinedAtLoad;
  var COPY_VARIANT = known ? "known" : joinedAtLoad ? "joined" : "visitor";

  function recentlyHandled() { return Date.now() < (readKey(callMode ? CALL_KEY : SEEN_KEY).until || 0); }
  function callHandled() { return Date.now() < (readKey(CALL_KEY).until || 0); }
  function remember(days, joined) {   // the newsletter ask was closed or answered
    var prev = readKey(SEEN_KEY);
    writeKey(SEEN_KEY, { until: Date.now() + days * 864e5, joined: !!joined || !!prev.joined, closedAt: joined ? prev.closedAt || 0 : Date.now() });
  }
  function rememberCall(days) { writeKey(CALL_KEY, { until: Date.now() + days * 864e5 }); }

  // Data-driven wait before the call popup follows a dismissed newsletter ask.
  // The site's own visit log (85 sessions, 30 Nov 2026) shows real visits are short: the middle of the genuinely engaged
  // visits was 9 seconds of active time and only 1 of 5 stayed past 30 seconds. A 60 second wait would almost never fire,
  // so this is 30 seconds. Revisit once the visit log has more engaged sessions (dt-visits /visits, "secs").
  var CALL_AFTER_DISMISS_MS = 30000;

  // The front page shows the trip pages inside itself; only the outer page gets a popup and tab.
  try { if (window.self !== window.top) return; } catch (e) { return; }

  // Don't interrupt the planning forms or the print/preview pages.
  if (/\/planning\//.test(location.pathname) || /\/(flyers|deck|print)/.test(location.pathname)) return;
  var autoShow = forced || !recentlyHandled();   // false = they already closed it: stay quiet, keep the small tab

  var CSS = [
    ".dtn-back{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(0,18,11,.58);opacity:0;transition:opacity .35s ease;-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px)}",
    ".dtn-back.dtn-on{opacity:1}",
    ".dtn-card{position:relative;display:flex;width:min(760px,100%);max-height:calc(100dvh - 40px);overflow:auto;background:#fcfcfc;color:#233744;border-radius:18px;box-shadow:0 30px 80px rgba(0,0,0,.45);transform:translateY(18px) scale(.98);transition:transform .45s cubic-bezier(.2,.8,.2,1);font-family:Poppins,system-ui,sans-serif}",
    ".dtn-on .dtn-card{transform:none}",
    ".dtn-pic{flex:0 0 42%;min-height:360px;background:#0b2a20 center/cover no-repeat}",
    ".dtn-body{flex:1;padding:38px 36px 32px}",
    ".dtn-kick{font-size:11px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;color:#b96d55;margin:0 0 12px}",
    ".dtn-h{font-family:Newsreader,Georgia,serif;font-weight:500;font-size:clamp(26px,3.2vw,34px);line-height:1.1;color:#00120b;margin:0 0 12px}",
    ".dtn-h em{font-style:italic}",
    ".dtn-p{font-size:15px;line-height:1.55;margin:0 0 20px;color:#233744}",
    ".dtn-form{display:flex;flex-direction:column;gap:10px;margin:0}",
    ".dtn-in{width:100%;padding:13px 15px;font:inherit;font-size:16px;border:1.5px solid rgba(0,18,11,.22);border-radius:10px;background:#fff;color:#00120b}",
    ".dtn-in:focus{outline:none;border-color:#0b2a20;box-shadow:0 0 0 3px rgba(149,205,184,.55)}",
    ".dtn-btn{padding:14px 18px;font:inherit;font-size:15px;font-weight:600;border:0;border-radius:10px;background:#0b2a20;color:#fff;cursor:pointer;transition:background .2s}",
    ".dtn-btn:hover{background:#13402f}",
    ".dtn-btn[disabled]{opacity:.6;cursor:wait}",
    ".dtn-fine{font-size:12px;line-height:1.45;color:#5b6b75;margin:12px 0 0}",
    ".dtn-err{color:#a3351d;font-size:13px;margin:2px 0 0;min-height:1px}",
    ".dtn-x{position:absolute;top:10px;right:10px;width:38px;height:38px;border:0;border-radius:50%;background:rgba(255,255,255,.92);color:#00120b;font-size:22px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,.18)}",
    ".dtn-x:hover{background:#fff}",
    ".dtn-no{display:inline-block;margin-top:10px;padding:6px 0;font:inherit;font-size:13px;color:#5b6b75;background:none;border:0;text-decoration:underline;cursor:pointer}",
    ".dtn-done{text-align:left}",
    ".dtn-link{display:block;text-align:center;text-decoration:none;color:#fff}",
    ".dtn-hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}",
    ".dtn-pill{position:fixed;right:16px;bottom:16px;z-index:2147482000;display:flex;align-items:center;gap:8px;padding:11px 16px;font:600 13px/1 Poppins,system-ui,sans-serif;color:#00120b;background:#fba676;border:0;border-radius:999px;box-shadow:0 6px 22px rgba(0,0,0,.3);cursor:pointer;opacity:0;transform:translateY(10px);transition:opacity .3s,transform .3s,background .2s}",
    ".dtn-pill.dtn-on{opacity:1;transform:none}",
    ".dtn-pill:hover{background:#ffb88f}",
    ".dtn-pill svg{width:16px;height:16px;flex:none}",
    "@media (max-width:640px){",
    " .dtn-pill{right:12px;bottom:56px;padding:10px 14px}",
    " .dtn-back{align-items:flex-end;padding:0}",
    " .dtn-card{flex-direction:column;border-radius:20px 20px 0 0;max-height:92dvh;transform:translateY(40px)}",
    " .dtn-pic{flex:0 0 130px;min-height:130px}",
    " .dtn-body{padding:24px 22px 26px}",
    "}",
    "@media (prefers-reduced-motion:reduce){.dtn-back,.dtn-card,.dtn-pill{transition:none}}"
  ].join("\n");

  var PHOTO = "/trips/images/po5-portugal-the-art-of-well-being/U0MMmpNJQgS4Q24OMbVV.webp";

  var isOpen = false, pill = null;

  function ensureStyle() {
    if (document.getElementById("dtn-style")) return;
    var st = document.createElement("style");
    st.id = "dtn-style";
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  // The small "Trip updates" tab: always there after the popup is closed, so people can still sign up later.
  function showPill() {
    if (pill || (!callMode && hasJoined())) return;
    ensureStyle();
    pill = document.createElement("button");
    pill.type = "button";
    pill.className = "dtn-pill";
    pill.setAttribute("aria-label", callMode ? "Book your call with Rene" : "Get trip updates by email");
    pill.innerHTML = callMode
      ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4"/></svg>Book a call with Rene'
      : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>Get trip updates';
    pill.addEventListener("click", function () { open(); });
    document.body.appendChild(pill);
    requestAnimationFrame(function () { requestAnimationFrame(function () { if (pill) pill.classList.add("dtn-on"); }); });
  }
  function hidePill() {
    if (!pill) return;
    var p = pill; pill = null;
    p.classList.remove("dtn-on");
    setTimeout(function () { if (p.parentNode) p.parentNode.removeChild(p); }, 320);
  }

  // The call popup: a thank-you and a way to book a call. Nothing is collected.
  function buildCall(variant) {
    variant = variant || COPY_VARIANT;
    ensureStyle();
    isOpen = true;
    hidePill();
    var back = document.createElement("div");
    back.className = "dtn-back";
    back.setAttribute("role", "dialog");
    back.setAttribute("aria-modal", "true");
    back.setAttribute("aria-labelledby", "dtn-title");
    back.innerHTML =
      '<div class="dtn-card">' +
        '<button class="dtn-x" type="button" aria-label="Close">&times;</button>' +
        '<div class="dtn-pic" style="background-image:url(\'' + PHOTO + '\')"></div>' +
        '<div class="dtn-body"><div class="dtn-main">' +
          '<p class="dtn-kick">Thank you for visiting</p>' +
          '<h2 class="dtn-h" id="dtn-title">Thanks for taking the time to visit. <em>Book your call with Rene.</em></h2>' +
          '<p class="dtn-p">' + (variant === "known"
            ? 'You have already been in touch with us, so the easiest next step is a short conversation.'
            : variant === "joined"
              ? 'You are on our list for trip updates. If a trip is on your mind, the easiest next step is a short conversation.'
              : 'If a trip is on your mind, the easiest next step is a short conversation.') +
            ' Tell Rene what you have in mind and a trip gets shaped around it. No pressure.</p>' +
          '<div class="dtn-form"><a class="dtn-btn dtn-link" href="' + BOOK_URL + '" target="_blank" rel="noopener">Book your call with Rene</a></div>' +
          '<button class="dtn-no" type="button">Maybe later</button>' +
        '</div></div>' +
      '</div>';
    document.body.appendChild(back);
    var lastFocus = document.activeElement;
    function close() {
      rememberCall(HIDE_DAYS_CLOSED);
      back.classList.remove("dtn-on");
      setTimeout(function () {
        if (back.parentNode) back.parentNode.removeChild(back);
        isOpen = false;
        showPill();
        document.removeEventListener("keydown", onKey);
        if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
      }, 380);
    }
    function onKey(e) {
      if (e.key === "Escape") close();
      if (e.key === "Tab") {
        var list = Array.prototype.filter.call(back.querySelectorAll("button, a"), function (n) { return n.offsetParent !== null; });
        if (!list.length) return;
        var first = list[0], last = list[list.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }
    document.addEventListener("keydown", onKey);
    back.querySelector(".dtn-x").addEventListener("click", close);
    back.querySelector(".dtn-no").addEventListener("click", close);
    back.addEventListener("click", function (e) { if (e.target === back) close(); });
    back.querySelector(".dtn-link").addEventListener("click", function () { rememberCall(HIDE_DAYS_CLOSED); });
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        back.classList.add("dtn-on");
        setTimeout(function () { try { back.querySelector(".dtn-link").focus({ preventScroll: true }); } catch (e) {} }, 420);
      });
    });
  }

  function build() {
    if (callMode) return buildCall();
    ensureStyle();
    isOpen = true;
    hidePill();

    var back = document.createElement("div");
    back.className = "dtn-back";
    back.setAttribute("role", "dialog");
    back.setAttribute("aria-modal", "true");
    back.setAttribute("aria-labelledby", "dtn-title");
    back.innerHTML =
      '<div class="dtn-card">' +
        '<button class="dtn-x" type="button" aria-label="Close">&times;</button>' +
        '<div class="dtn-pic" style="background-image:url(\'' + PHOTO + '\')"></div>' +
        '<div class="dtn-body">' +
          '<div class="dtn-main">' +
            '<p class="dtn-kick">Dream Travel updates</p>' +
            '<h2 class="dtn-h" id="dtn-title">Be first to hear about <em>new trips</em></h2>' +
            '<p class="dtn-p">Small-group pickleball, wellness, and art &amp; culture trips, hosted by people who have planned travel since 1993. We email when a new trip opens or a date is about to fill. No spam.</p>' +
            '<form class="dtn-form" novalidate>' +
              '<label class="dtn-hp" aria-hidden="true">Leave blank<input type="text" name="company" tabindex="-1" autocomplete="off"></label>' +
              '<input class="dtn-in" type="email" name="email" placeholder="Your email address" autocomplete="email" inputmode="email" required aria-label="Email address">' +
              '<button class="dtn-btn" type="submit">Send me trip updates</button>' +
              '<p class="dtn-err" role="alert"></p>' +
            '</form>' +
            '<p class="dtn-fine">You can unsubscribe with one click, any time.</p>' +
            '<button class="dtn-no" type="button">No thanks</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    document.body.appendChild(back);

    var lastFocus = document.activeElement;
    var main = back.querySelector(".dtn-main");
    var form = back.querySelector("form");
    var input = form.elements.email;
    var err = back.querySelector(".dtn-err");
    var btn = back.querySelector(".dtn-btn");

    function close(days, joined) {
      remember(days, joined);
      if (!joined) scheduleEscalation(CALL_AFTER_DISMISS_MS);   // dismissed, and still on the site: the call popup follows
      back.classList.remove("dtn-on");
      setTimeout(function () {
        if (back.parentNode) back.parentNode.removeChild(back);
        isOpen = false;
        showPill();
        document.removeEventListener("keydown", onKey);
        if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
      }, 380);
    }
    function onKey(e) {
      if (e.key === "Escape") close(HIDE_DAYS_CLOSED);
      if (e.key === "Tab") { // keep focus inside the popup
        var f = back.querySelectorAll("button, input:not(.dtn-hp input)");
        var list = Array.prototype.filter.call(f, function (n) { return n.offsetParent !== null && n.tabIndex !== -1; });
        if (!list.length) return;
        var first = list[0], last = list[list.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }
    document.addEventListener("keydown", onKey);

    back.querySelector(".dtn-x").addEventListener("click", function () { close(HIDE_DAYS_CLOSED); });
    back.querySelector(".dtn-no").addEventListener("click", function () { close(HIDE_DAYS_CLOSED); });
    back.addEventListener("click", function (e) { if (e.target === back) close(HIDE_DAYS_CLOSED); });

    function thanks() {
      main.className = "dtn-main dtn-done";
      main.innerHTML =
        '<p class="dtn-kick">You are on the list</p>' +
        '<h2 class="dtn-h" id="dtn-title">Thank you. <em>Watch your inbox.</em></h2>' +
        '<p class="dtn-p">We will email you when a new trip opens. Looking for something specific now? Rene is happy to talk it through.</p>' +
        '<button class="dtn-btn dtn-close2" type="button">Back to the trips</button>';
      main.querySelector(".dtn-close2").addEventListener("click", function () { close(HIDE_DAYS_JOINED, true); });
      main.querySelector(".dtn-close2").focus();
      remember(HIDE_DAYS_JOINED, true);
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      err.textContent = "";
      var email = (input.value || "").trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
        err.textContent = "Please enter a valid email address.";
        input.focus();
        return;
      }
      if (form.elements.company.value) { thanks(); return; } // bot filled the hidden box: pretend success

      btn.disabled = true;
      btn.textContent = "Sending...";

      var payload = {
        email: email,
        source: "newsletter-popup",
        page: location.pathname,
        audience: (function () { try { return new URLSearchParams(location.search).get("audience") || ""; } catch (x) { return ""; } })()
      };

      if (!ENDPOINT) { // no live address yet: keep it in this browser so nothing is silently lost in testing
        try {
          var q = JSON.parse(localStorage.getItem("dt_newsletter_pending") || "[]");
          q.push(payload);
          localStorage.setItem("dt_newsletter_pending", JSON.stringify(q));
        } catch (x) {}
        thanks();
        return;
      }

      fetch(ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) throw new Error("bad status " + r.status);
        thanks();
      }).catch(function () {
        btn.disabled = false;
        btn.textContent = "Send me trip updates";
        err.textContent = "That did not go through. Please try again in a moment.";
      });
    });

    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        back.classList.add("dtn-on");
        setTimeout(function () { try { input.focus({ preventScroll: true }); } catch (e) {} }, 420);
      });
    });
  }

  var autoDone = false;
  function open() { if (isOpen) return; build(); }
  function autoOpen() {
    if (autoDone || isOpen) return;
    autoDone = true;
    window.removeEventListener("scroll", onScroll);
    build();
  }
  function onScroll() {
    var h = document.documentElement.scrollHeight - window.innerHeight;
    if (h > 200 && window.scrollY / h > SCROLL_TRIGGER) autoOpen();
  }

  // Any link or button on the site can reopen it: <a href="#newsletter"> or <button data-newsletter-open>
  document.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target.closest('[data-newsletter-open], a[href="#newsletter"]') : null;
    if (!t) return;
    e.preventDefault();
    open();
  });
  window.dtNewsletterOpen = open;

  // Someone who dismissed the newsletter ask and is still on the site gets the call popup, once.
  var escTimer = null;
  function scheduleEscalation(ms) {
    if (callMode || callHandled() || escTimer) return;
    escTimer = setTimeout(function () {
      escTimer = null;
      if (callHandled()) return;
      if (isOpen) { scheduleEscalation(10000); return; }   // something is on screen: try again shortly
      buildCall();
    }, ms);
  }

  function start() {
    if (!callMode && !forced) {
      // They dismissed the newsletter ask on an earlier page or visit and came back: the call popup follows without waiting the full 30 s again.
      var ns = readKey(SEEN_KEY);
      if (ns.closedAt && !ns.joined && !callHandled()) {
        var since = Date.now() - ns.closedAt;
        scheduleEscalation(since >= CALL_AFTER_DISMISS_MS ? DELAY_MS : Math.max(3000, CALL_AFTER_DISMISS_MS - since));
      }
    }
    if (!autoShow) { setTimeout(showPill, 2500); return; }
    if (forced) { setTimeout(autoOpen, 600); return; }
    setTimeout(autoOpen, DELAY_MS);
    window.addEventListener("scroll", onScroll, { passive: true });
    // desktop: also when the mouse heads for the browser's top edge
    document.addEventListener("mouseout", function (e) {
      if (!e.relatedTarget && e.clientY <= 0 && window.innerWidth > 900) autoOpen();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
