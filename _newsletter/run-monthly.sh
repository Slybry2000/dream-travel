#!/bin/bash
# Monthly newsletter draft, run on the server (pm2 job "dt-newsletter", Mondays 14:00 UTC).
# Only acts on the first Monday of the month. Builds a MailerLite DRAFT and emails Bryan the preview.
# It never sends: sending happens only when Bryan says "send the newsletter" (build_issue.py --send).
# Set FORCE=1 to run on any day (for a test).
[ "${FORCE:-0}" = "1" ] || [ "$(date +%-d)" -le 7 ] || exit 0
BASE=/home/deploy/dt-newsletter
cd "$BASE/site" && git pull -q --ff-only
set -a; . "/home/deploy/Projects/Portfolio Marketing OS/.env"; set +a
export NEWSLETTER_STATE="$BASE/state.json" NEWSLETTER_OUT="$BASE/out" NEWSLETTER_DATA="$BASE/site/_trips/data"
mkdir -p "$BASE/out"
python3 "$BASE/build_issue.py" --draft --notify
