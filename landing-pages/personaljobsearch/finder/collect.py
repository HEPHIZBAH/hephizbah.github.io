"""Collects jobs and writes ../data/jobs.json and ../data/agencies.json.

Run:  python collect.py
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import yaml

import matcher
import sources

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
FMT = "%Y-%m-%dT%H:%M:%SZ"
AGENCY_WORDS = r"\bagency\b|digital marketing|marketing studio|creative studio|web design studio|design agency"
NOT_AGENCY = r"recruit|staffing|talent|headhunt"


def now():
    return datetime.now(timezone.utc)


def parse(s):
    return datetime.strptime(s, FMT).replace(tzinfo=timezone.utc)


def read(name, default):
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write(name, data):
    (DATA / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def norm_url(u):
    p = urlparse(u.strip())
    query = [(k, v) for k, v in parse_qsl(p.query) if not re.match(r"utm_|ref$|source$", k)]
    return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), "", urlencode(query), ""))


def make_id(url):
    return hashlib.sha1(norm_url(url).encode()).hexdigest()[:12]


def tasks(cfg, agencies, meta, t):
    src = cfg["sources"]
    out = [(a["name"], lambda a=a: sources.careers(a)) for a in agencies if a.get("careers") or a.get("board")]
    out += [("We Work Remotely", lambda f=f: sources.wwr(f)) for f in src.get("wwr_feeds", [])]
    out += [("Himalayas", lambda q=q: sources.himalayas(q)) for q in src.get("himalayas_queries", [])]
    if src.get("jobicy_tags"):
        out.append(("Jobicy", lambda: sources.jobicy(src["jobicy_tags"])))
    if src.get("remote_ok"):
        out.append(("Remote OK", sources.remote_ok))
    # Remotive asks for only a few requests a day
    last = meta.get("remotive_at")
    if src.get("remotive") and (not last or t - parse(last) >= timedelta(hours=6)):
        out.append(("Remotive", sources.remotive))
    return out


def collect(cfg, agencies, meta, t):
    found, report = [], {}
    for name, task in tasks(cfg, agencies, meta, t):
        entry = report.setdefault(name, {"name": name, "ok": 0, "failed": 0, "listings": 0})
        try:
            got = task()
            found += got
            entry["ok"] += 1
            entry["listings"] += len(got)
            if name == "Remotive":
                meta["remotive_at"] = t.strftime(FMT)
        except Exception as e:  # one broken source must not stop the others
            entry["failed"] += 1
            print(f"{name}: skipped ({type(e).__name__})")  # the type only, never URLs or keys
    return found, list(report.values())


def merge(old_jobs, found, cfg, t):
    """Keeps first-seen dates, adds new matches, and drops old or vanished jobs."""
    stamp = t.strftime(FMT)
    jobs = {j["id"]: j for j in old_jobs}
    by_name = {f"{j['company']}|{j['title']}".lower(): j["id"] for j in old_jobs}
    added = 0
    for raw in found:
        j = matcher.evaluate(raw, cfg)
        if not j or not j["url"].startswith("http"):
            continue
        jid = make_id(j["url"])
        name = f"{j['company']}|{j['title']}".lower()
        jid = jid if jid in jobs else by_name.get(name, jid)
        if jid in jobs:
            first = jobs[jid]["first_seen"]
            jobs[jid].update(j, first_seen=first, last_seen=stamp)
        else:
            jobs[jid] = dict(j, id=jid, first_seen=stamp, last_seen=stamp)
            by_name[name] = jid
            added += 1
    keep = []
    for j in jobs.values():
        if not matcher.title_ok(j["title"], cfg):
            continue  # settings changed since it was found
        if t - parse(j["first_seen"]) > timedelta(days=cfg["keep_days"]):
            continue
        if t - parse(j["last_seen"]) > timedelta(days=3):
            continue  # no longer listed by its source
        keep.append(j)
    keep.sort(key=lambda j: (j["first_seen"], j["score"]), reverse=True)
    return keep[: cfg["max_jobs"]], added


def agency_data(agencies, jobs, old, t):
    watch = [{k: a.get(k, "") for k in ("name", "country", "category", "website", "careers")} for a in agencies]
    known = {a["name"].lower() for a in agencies}
    found = {a["name"].lower(): a for a in old.get("found", [])}
    for j in jobs:
        hint = j["company"] + " " + j["summary"]
        if not re.search(AGENCY_WORDS, hint, re.I) or re.search(NOT_AGENCY, hint, re.I):
            continue
        key = j["company"].lower()
        if key not in known and key not in found:
            found[key] = {"name": j["company"], "job_title": j["title"], "job_url": j["url"],
                          "first_seen": t.strftime(FMT)}
    found = sorted(found.values(), key=lambda a: a["first_seen"], reverse=True)[:300]
    return {"generated_at": t.strftime(FMT), "watchlist": watch, "found": found}


def run():
    cfg = yaml.safe_load((HERE / "config.yaml").read_text(encoding="utf-8"))
    agencies = yaml.safe_load((HERE / "agencies.yaml").read_text(encoding="utf-8")) or []
    old = read("jobs.json", {})
    meta = dict(old.get("meta") or {})
    t = now()

    found, report = collect(cfg, agencies, meta, t)
    if not found:
        # keep the last good data; the failed run shows up in GitHub Actions
        sys.exit("No listings from any source. Kept the previous data.")

    jobs, added = merge(old.get("jobs", []), found, cfg, t)
    day_ago = t - timedelta(hours=24)
    meta.update(generated_at=t.strftime(FMT), listings_checked=len(found), matches=len(jobs),
                new_today=sum(parse(j["first_seen"]) >= day_ago for j in jobs), sources=report)
    write("jobs.json", {"meta": meta, "jobs": jobs})
    write("agencies.json", agency_data(agencies, jobs, read("agencies.json", {}), t))
    failed = [s["name"] for s in report if s["failed"]]
    print(f"Checked {len(found)} listings: {len(jobs)} matches, {added} new."
          + (f" Skipped: {', '.join(failed)}." if failed else ""))


if __name__ == "__main__":
    run()
