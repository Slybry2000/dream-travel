#!/usr/bin/env node
/**
 * Newsletter members: apply the adds and removes Bryan asks for on the Wayfile "Newsletter and blog" page.
 *
 * Asks Wayfile (/ingest/audience-actions) what is waiting, does each one in MailerLite, reports the result back, and then
 * refreshes the page's snapshot (dt-audience-export.js) so the list updates.
 *   add     puts the address in the ADULTS group. Refuses (and says so) when the person unsubscribed or bounced before:
 *           we never re-subscribe someone who opted out.
 *   remove  takes the address out of the ADULTS group only. The contact stays in MailerLite (follow-ups, other groups).
 * Nothing is deleted and nothing is emailed.
 *
 *   node scripts/dt-audience-actions.js           apply what is waiting
 *   node scripts/dt-audience-actions.js --dry     show what is waiting, change nothing
 *
 * Runs every minute from cron (flock). Env as dt-audience-export.js. Never prints a key.
 */
"use strict";
const path = require("path");
const https = require("https");

const ROOT = path.resolve(__dirname, "..");
require("./lib/env").loadEnvFile(ROOT);

const DRY = process.argv.includes("--dry");
const GROUP = process.env.MAILERLITE_NEWSLETTER_GROUP_ID || "185005597926622807";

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

const ml = (method, p, body) => call(method, "connect.mailerlite.com", "/api" + p, {
  Authorization: `Bearer ${process.env.MAILERLITE_API_KEY || ""}`, Accept: "application/json", "Content-Type": "application/json",
}, body === undefined ? undefined : JSON.stringify(body));

function wayfile(method, suffix, body) {
  const url = (process.env.WAYFILE_INGEST_URL || "").replace(/\/ingest\/[a-z-]+\/?$/, "/ingest/audience-actions") + (suffix || "");
  const key = process.env.WAYFILE_INGEST_KEY || "";
  if (!/^https:\/\/.+\/ingest\/audience-actions/.test(url) || !key) throw new Error("WAYFILE_INGEST_URL / WAYFILE_INGEST_KEY are not set");
  const u = new URL(url);
  return call(method, u.hostname, u.pathname, { "Content-Type": "application/json", "x-ingest-key": key }, body === undefined ? undefined : JSON.stringify(body));
}

/** Returns a note on success; throws an Error whose message is shown to Bryan on failure. */
async function apply(a) {
  const email = String(a.email || "").trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) throw new Error("That is not a valid email address.");
  const found = await ml("GET", `/subscribers/${encodeURIComponent(email)}?include=groups`);
  const sub = found.status === 200 ? found.json.data : null;
  if (found.status !== 200 && found.status !== 404) throw new Error(`MailerLite looked up the address and answered ${found.status}.`);

  if (a.action === "add") {
    if (sub && sub.status && sub.status !== "active" && sub.status !== "unconfirmed") {
      throw new Error(`They are marked "${sub.status}" in MailerLite (they unsubscribed or bounced earlier), so we cannot add them back.`);
    }
    if (sub && (sub.groups || []).some((g) => String(g.id) === GROUP) && sub.status === "active") return "They were already on the list.";
    const r = await ml("POST", "/subscribers", { email, fields: sub ? {} : { planner_source: "added-by-hand" }, groups: [GROUP] });
    if (r.status !== 200 && r.status !== 201) throw new Error(`MailerLite refused it (${r.status}).`);
    return "Added.";
  }
  if (a.action === "remove") {
    if (!sub || !(sub.groups || []).some((g) => String(g.id) === GROUP)) return "They were not on the list.";
    const r = await ml("DELETE", `/subscribers/${sub.id}/groups/${GROUP}`);
    if (r.status !== 200 && r.status !== 204 && r.status !== 404) throw new Error(`MailerLite refused it (${r.status}).`);
    return "Removed from the list.";
  }
  throw new Error("Unknown request.");
}

async function main() {
  const list = await wayfile("GET", "");
  if (list.status !== 200) throw new Error(`Wayfile answered ${list.status} when asked what is waiting`);
  const actions = list.json.actions || [];
  if (!actions.length) return;
  if (DRY) { for (const a of actions) console.log("waiting:", a.action, a.email.replace(/^(.).*(@.*)$/, "$1***$2")); return; }
  for (const a of actions) {
    let status = "done", note = "";
    try { note = await apply(a); } catch (e) { status = "failed"; note = e.message; }
    const r = await wayfile("POST", "/" + encodeURIComponent(a.id), { status, note });
    if (r.status !== 200) throw new Error(`Wayfile would not take the result (${r.status})`);
    console.log(`${new Date().toISOString()} ${a.action} ${status}: ${note}`);
  }
  await require("./dt-audience-export").main(); // refresh the page's numbers right away
}

if (require.main === module) {
  main().catch((e) => { console.error(`${new Date().toISOString()} audience actions failed: ${e.message}`); process.exit(1); });
}
module.exports = { apply };
