#!/usr/bin/env node
/**
 * Dream Travel newsletter audience -> Wayfile "Newsletter and blog" page.
 *
 * Reads the mailing list READ-ONLY from MailerLite (the ADULTS group and the "Trips newsletter" campaigns) and POSTs one
 * snapshot to Wayfile (/ingest/audience): member counts, newest members, and every newsletter issue (draft or sent) with its
 * numbers. Never sends, edits or deletes anything in MailerLite.
 *
 *   node scripts/dt-audience-export.js            send a snapshot
 *   node scripts/dt-audience-export.js --dry      print what would be sent (no email addresses), send nothing
 *
 * Lives on the server in "Portfolio Marketing OS/scripts/" (it uses that folder's .env). Env: MAILERLITE_API_KEY, WAYFILE_INGEST_URL
 * (the questionnaire URL is fine; the path is swapped), WAYFILE_INGEST_KEY. Optional: MAILERLITE_NEWSLETTER_GROUP_ID.
 * Never prints a key. Exits non-zero on failure (cron logs it); the next run simply tries again.
 */
"use strict";
const path = require("path");
const https = require("https");

const ROOT = path.resolve(__dirname, "..");
require("./lib/env").loadEnvFile(ROOT);

const DRY = process.argv.includes("--dry");
const GROUP = process.env.MAILERLITE_NEWSLETTER_GROUP_ID || "185005597926622807";
const ISSUE_PREFIX = /^Trips newsletter/i;
const DAY = 24 * 3600 * 1000;

function call(method, host, pathname, headers, body) {
  return new Promise((resolve, reject) => {
    const req = https.request({ hostname: host, path: pathname, method, headers: Object.assign({ "Content-Length": Buffer.byteLength(body || "") }, headers || {}), timeout: 25000 }, (res) => {
      let d = "";
      res.on("data", (c) => { d += c; });
      res.on("end", () => { let json; try { json = d ? JSON.parse(d) : {}; } catch (_) { json = { raw: d.slice(0, 200) }; } resolve({ status: res.statusCode, json }); });
    });
    req.on("timeout", () => req.destroy(new Error("timeout")));
    req.on("error", reject);
    if (body) req.write(body);
    req.end();
  });
}

async function ml(p) {
  const key = process.env.MAILERLITE_API_KEY;
  if (!key) throw new Error("MAILERLITE_API_KEY is not set");
  const r = await call("GET", "connect.mailerlite.com", "/api" + p, { Authorization: `Bearer ${key}`, Accept: "application/json" });
  if (r.status !== 200) throw new Error(`MailerLite ${p.split("?")[0]} returned ${r.status}`);
  return r.json;
}

// MailerLite dates look like "2026-12-01 13:42:56" (account time; close enough to UTC for week/month counts).
const toMs = (s) => (s ? Date.parse(String(s).replace(" ", "T") + (/[zZ]|[+-]\d\d:?\d\d$/.test(String(s)) ? "" : "Z")) : NaN);
const toIso = (s) => { const t = toMs(s); return Number.isFinite(t) ? new Date(t).toISOString() : null; };

function sourceLabel(f) {
  const s = String((f && f.planner_source) || "");
  if (/^newsletter-popup/.test(s)) return "Website popup";
  if (/planning/.test(s)) return "Trip planner";
  if (s === "added-by-hand") return "Added by hand";
  return "Older list / other";
}

async function allSubscribers(status) {
  const out = [];
  let cursor = "";
  for (let i = 0; i < 40; i++) {
    const j = await ml(`/groups/${GROUP}/subscribers?limit=100&filter%5Bstatus%5D=${status}${cursor ? "&cursor=" + encodeURIComponent(cursor) : ""}`);
    out.push(...(j.data || []));
    cursor = j.meta && j.meta.next_cursor;
    if (!cursor) break;
  }
  return out;
}

/** The first Monday of the month at 14:00 UTC that is still in the future (the day the monthly draft is built). */
function nextRun(now) {
  for (let m = 0; m < 3; m++) {
    const d = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + m, 1, 14, 0, 0));
    while (d.getUTCDay() !== 1) d.setUTCDate(d.getUTCDate() + 1);
    if (d.getTime() > now.getTime()) return d.toISOString();
  }
  return null;
}

async function issues() {
  const out = [];
  let cursor = "";
  for (let i = 0; i < 10; i++) {
    const j = await ml(`/campaigns?limit=100${cursor ? "&cursor=" + encodeURIComponent(cursor) : ""}`);
    for (const c of j.data || []) {
      if (!ISSUE_PREFIX.test(c.name || "")) continue;
      const e = (c.emails && c.emails[0]) || {};
      const st = c.stats || {};
      const status = c.status === "sent" ? "sent" : c.status === "draft" ? "draft" : "scheduled";
      out.push({
        id: String(c.id), subject: e.subject || c.name, status,
        date: toIso(c.finished_at || c.scheduled_for || c.created_at),
        sentTo: Number(st.sent || 0), opens: Number(st.opens_count || 0), clicks: Number(st.clicks_count || 0),
        openRate: Number(st.open_rate && st.open_rate.float) || 0, clickRate: Number(st.click_rate && st.click_rate.float) || 0,
        previewUrl: e.preview_url || "",
      });
    }
    cursor = j.meta && j.meta.next_cursor;
    if (!cursor) break;
  }
  out.sort((a, b) => String(b.date).localeCompare(String(a.date)));
  return out;
}

async function main() {
  const now = new Date();
  const active = await allSubscribers("active");
  const gone = await allSubscribers("unsubscribed");
  const joined = active.map((s) => ({ email: s.email, at: toMs(s.subscribed_at || s.created_at), source: sourceLabel(s.fields) })).filter((s) => Number.isFinite(s.at));
  joined.sort((a, b) => b.at - a.at);
  const bySource = {};
  for (const s of joined) bySource[s.source] = (bySource[s.source] || 0) + 1;
  const snapshot = {
    generatedAt: now.toISOString(),
    members: {
      total: active.length,
      thisWeek: joined.filter((s) => now - s.at < 7 * DAY).length,
      thisMonth: joined.filter((s) => now - s.at < 30 * DAY).length,
      unsubscribed: gone.length,
      bySource: Object.entries(bySource).map(([source, count]) => ({ source, count })).sort((a, b) => b.count - a.count),
      recent: joined.slice(0, 200).map((s) => ({ email: s.email, joinedAt: new Date(s.at).toISOString(), source: s.source })),
    },
    issues: await issues(),
    next: { runDate: nextRun(now), note: "A draft is built automatically on the first Monday of each month and emailed to you. It is sent only after you approve." },
  };
  if (DRY) {
    const m = snapshot.members;
    console.log(`dry run: ${m.total} members (${m.thisWeek} this week, ${m.thisMonth} this month, ${m.unsubscribed} unsubscribed); by source:`, JSON.stringify(m.bySource));
    console.log(`  ${snapshot.issues.length} issues:`, snapshot.issues.map((i) => `${i.status}: ${i.subject}`).join(" | ") || "(none)");
    console.log("  next run:", snapshot.next.runDate);
    return;
  }
  const url = (process.env.WAYFILE_INGEST_URL || "").replace(/\/ingest\/[a-z-]+\/?$/, "/ingest/audience");
  const key = process.env.WAYFILE_INGEST_KEY || "";
  if (!/^https:\/\/.+\/ingest\/audience$/.test(url) || !key) throw new Error("WAYFILE_INGEST_URL / WAYFILE_INGEST_KEY are not set");
  const u = new URL(url);
  const r = await call("POST", u.hostname, u.pathname, { "Content-Type": "application/json", "x-ingest-key": key }, JSON.stringify(snapshot));
  if (r.status !== 200) throw new Error(`Wayfile refused the snapshot (${r.status}): ${JSON.stringify(r.json).slice(0, 160)}`);
  console.log(`${now.toISOString()} sent: ${snapshot.members.total} members, ${snapshot.issues.length} issues`);
}

if (require.main === module) {
  main().catch((e) => { console.error(`${new Date().toISOString()} audience export failed: ${e.message}`); process.exit(1); });
}
module.exports = { nextRun, sourceLabel, main };
