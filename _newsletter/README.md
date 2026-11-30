# Dream Travel newsletter (automatic monthly draft, Bryan approves)

Runs on the server (pm2 job `dt-newsletter`, Mondays 14:00 UTC, acts only on the first Monday of the month):
1. `run-monthly.sh` pulls the site repo, then `build_issue.py --draft --notify`.
2. It features published trips no earlier issue has featured (max 6). Nothing new = no issue.
3. It saves a DRAFT campaign in MailerLite (audience: ADULTS group) and emails Bryan the preview.
4. Nothing is sent until Bryan says "send the newsletter". Then run `build_issue.py --send` on the server
   (sends the last draft, records its trips so they are not featured again).

Server files: /home/deploy/dt-newsletter/ (scripts, `site/` clone of this repo, `state.json`, `out/`).
Keys come from the PMOS .env on the server; nothing secret lives in this repo.
Test any day with `FORCE=1 ./run-monthly.sh` (makes a real draft and emails Bryan; still sends nothing to subscribers).
