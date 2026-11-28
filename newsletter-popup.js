/* Dream Travel newsletter popup.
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

  var forced = /[?&]newsletter=1\b/.test(location.search);

  function recentlyHandled() {
    try {
      var raw = localStorage.getItem(SEEN_KEY);
      if (!raw) return false;
      return Date.now() < JSON.parse(raw).until;
    } catch (e) { return false; }
  }
  function remember(days) {
    try { localStorage.setItem(SEEN_KEY, JSON.stringify({ until: Date.now() + days * 864e5 })); } catch (e) {}
  }

  // Don't interrupt the planning forms or the print/preview pages.
  if (/\/planning\//.test(location.pathname) || /\/(flyers|deck|print)/.test(location.pathname)) return;
  if (!forced && recentlyHandled()) return;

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
    ".dtn-hp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}",
    "@media (max-width:640px){",
    " .dtn-back{align-items:flex-end;padding:0}",
    " .dtn-card{flex-direction:column;border-radius:20px 20px 0 0;max-height:92dvh;transform:translateY(40px)}",
    " .dtn-pic{flex:0 0 130px;min-height:130px}",
    " .dtn-body{padding:24px 22px 26px}",
    "}",
    "@media (prefers-reduced-motion:reduce){.dtn-back,.dtn-card{transition:none}}"
  ].join("\n");

  var PHOTO = "/trips/images/po5-portugal-the-art-of-well-being/U0MMmpNJQgS4Q24OMbVV.webp";

  function build() {
    var style = document.createElement("style");
    style.textContent = CSS;
    document.head.appendChild(style);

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

    function close(days) {
      remember(days);
      back.classList.remove("dtn-on");
      setTimeout(function () {
        if (back.parentNode) back.parentNode.removeChild(back);
        if (style.parentNode) style.parentNode.removeChild(style);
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
      main.querySelector(".dtn-close2").addEventListener("click", function () { close(HIDE_DAYS_JOINED); });
      main.querySelector(".dtn-close2").focus();
      remember(HIDE_DAYS_JOINED);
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

  var shown = false;
  function show() {
    if (shown) return;
    shown = true;
    window.removeEventListener("scroll", onScroll);
    build();
  }
  function onScroll() {
    var h = document.documentElement.scrollHeight - window.innerHeight;
    if (h > 200 && window.scrollY / h > SCROLL_TRIGGER) show();
  }

  function start() {
    if (forced) { setTimeout(show, 600); return; }
    setTimeout(show, DELAY_MS);
    window.addEventListener("scroll", onScroll, { passive: true });
    // desktop: also when the mouse heads for the browser's top edge
    document.addEventListener("mouseout", function (e) {
      if (!e.relatedTarget && e.clientY <= 0 && window.innerWidth > 900) show();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
