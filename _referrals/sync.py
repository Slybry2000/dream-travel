#!/usr/bin/env python3
"""Keep the public coach link pages in step with the coaches approved in Wayfile.

Runs on the server every few minutes. Asks Wayfile (/ingest/referral-coaches) who is approved, compares with
_referrals/coaches.json on the live site, and when they differ: rebuilds go/ with build.py, commits and pushes to main.
Nothing else is ever touched, and nothing is pushed when nothing changed.

  python3 _referrals/sync.py                 sync for real
  python3 _referrals/sync.py --dry           say what would change, change nothing
  --from-file FILE   read the approved list from a JSON file instead of Wayfile (testing)
  --remote URL       the repo to push to (default: the site repo over ssh)
  --force            allow removing more than 2 coaches at once

Safety: a failed or odd answer from Wayfile never changes anything. Removing many coaches at once needs --force.
"""
import json, os, re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

REMOTE = os.environ.get("REFERRAL_SYNC_REMOTE", "git@github.com:Slybry2000/dream-travel.git")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{1,40}")


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def approved_from_wayfile():
    base = os.environ.get("WAYFILE_INGEST_URL", "")
    key = os.environ.get("WAYFILE_INGEST_KEY", "")
    if not base.startswith("https://") or not key:
        sys.exit("WAYFILE_INGEST_URL / WAYFILE_INGEST_KEY are not set")
    url = base.rsplit("/ingest/", 1)[0] + "/ingest/referral-coaches"
    req = urllib.request.Request(url, headers={"x-ingest-key": key, "user-agent": "dt-referral-sync/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def clean(answer):
    """The approved coaches as [{slug, name, active}], or exit when the answer does not look right."""
    rows = answer.get("coaches") if isinstance(answer, dict) else None
    if not isinstance(rows, list):
        sys.exit("Unexpected answer from Wayfile; changing nothing.")
    out, seen = [], set()
    for x in rows:
        slug = str(x.get("slug", ""))
        name = re.sub(r"\s+", " ", str(x.get("name", ""))).strip()[:80]
        if not SLUG.fullmatch(slug) or slug in seen:
            sys.exit(f"Odd coach link name {slug!r}; changing nothing.")
        seen.add(slug)
        out.append({"slug": slug, "name": name, "active": True})
    return out


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


def main():
    wanted = clean(json.loads(Path(arg("--from-file")).read_text()) if arg("--from-file") else approved_from_wayfile())
    remote = arg("--remote", REMOTE)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "site"
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "main", remote, str(repo)], check=True)
        cfg_path = repo / "_referrals" / "coaches.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        have = {c["slug"]: c.get("name", "") for c in cfg.get("coaches", []) if c.get("active", True)}
        want = {c["slug"]: c["name"] for c in wanted}
        added, removed = sorted(set(want) - set(have)), sorted(set(have) - set(want))
        renamed = sorted(s for s in set(want) & set(have) if want[s] != have[s])
        if not (added or removed or renamed):
            print("in step: nothing to publish")
            return
        if len(removed) > 2 and "--force" not in sys.argv:
            sys.exit(f"Would remove {len(removed)} coach pages at once ({', '.join(removed)}); not doing that without --force.")
        say = "; ".join(x for x in (f"add {', '.join(added)}" if added else "", f"remove {', '.join(removed)}" if removed else "",
                                    f"rename {', '.join(renamed)}" if renamed else "") if x)
        if "--dry" in sys.argv:
            print("would publish:", say)
            return
        cfg["coaches"] = wanted
        cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(repo / "_referrals" / "build.py")], cwd=repo, check=True)
        git(repo, "add", "_referrals/coaches.json", "go")
        git(repo, "-c", "user.name=Dream Travel", "-c", "user.email=noreply@dream-travel.net", "commit", "-q", "-m",
            f"Referral pages: sync approved coaches ({say})")
        git(repo, "push", "-q", "origin", "HEAD:main")
        print("published:", say)


if __name__ == "__main__":
    main()
