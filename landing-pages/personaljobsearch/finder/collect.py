"""Collects jobs and writes ../data/jobs.json and ../data/agencies.json.

Run:  python collect.py
"""
import hashlib
import json
import os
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
    if src.get("wordpress_jobs"):
        out.append(("WordPress Jobs", sources.wordpress_jobs))
    if src.get("working_nomads"):
        out.append(("Working Nomads", sources.working_nomads))
    if os.getenv("REED_API_KEY"):
        out += [("Reed", lambda q=q: sources.reed(q)) for q in src.get("reed_queries", [])]
    if src.get("remote_ok"):
        out.append(("Remote OK", sources.remote_ok))
    # Remotive asks for only a few requests a day
    last = meta.get("remotive_at")
    if src.get("remotive") and (not last or t - parse(last) >= timedelta(hours=6)):
        out.append(("Remotive", sources.remotive))
    return out


BOARDS = {"WordPress Jobs", "We Work Remotely", "Working Nomads", "Himalayas", "Jobicy", "Remote OK", "Remotive", "Reed"}


def collect(cfg, agencies, meta, t):
    found, report = [], {}
    for name, task in tasks(cfg, agencies, meta, t):
        entry = report.setdefault(name, {"name": name, "kind": "board" if name in BOARDS else "careers",
                                         "ok": 0, "failed": 0, "listings": 0, "checked_at": t.strftime(FMT)})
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


def date_undated(found, meta, t):
    """Careers pages give no dates. A listing that appears on a page we already
    know counts as posted now; everything on a page's first check counts as old."""
    known = meta.setdefault("undated_seen", {})
    first_time = {r["source"] for r in found if not r["posted"] and r["source"] not in known}
    for r in found:
        if r["posted"]:
            continue
        ids = known.setdefault(r["source"], [])
        rid = make_id(r["url"]) if r["url"] else ""
        if rid and rid not in ids:
            ids.append(rid)
            if r["source"] not in first_time:
                r["posted"] = t.strftime(FMT)
    for name in known:
        known[name] = known[name][-1000:]


def name_key(j):
    """Company and title, used to spot the same job on two sites (not when the company is unknown)."""
    if j["company"] in ("Unknown", "Not stated"):
        return ""
    return f"{j['company']}|{j['title']}".lower()


def merge(old_jobs, found, cfg, t):
    """Adds new matches, keeps the earliest posting date, and drops anything
    posted more than max_age_hours ago."""
    stamp = t.strftime(FMT)
    for j in old_jobs:  # older versions saved dates in another format
        if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", j.get("posted") or ""):
            j["posted"] = ""
    jobs = {j["id"]: j for j in old_jobs}
    by_name = {name_key(j): j["id"] for j in old_jobs if name_key(j)}
    for raw in found:
        j = matcher.evaluate(raw, cfg)
        if not j or not j["url"].startswith("http"):
            continue
        jid = make_id(j["url"])
        name = name_key(j)
        jid = jid if jid in jobs else by_name.get(name, jid) if name else jid
        if jid in jobs:
            old = jobs[jid]
            j["posted"] = min(x for x in (j["posted"], old.get("posted")) if x) if (j["posted"] or old.get("posted")) else ""
            old.update(j, last_seen=stamp)
        else:
            jobs[jid] = dict(j, id=jid, first_seen=stamp, last_seen=stamp)
            if name:
                by_name[name] = jid
    limit = timedelta(hours=cfg["max_age_hours"])
    keep = [j for j in jobs.values()
            if j.get("posted") and t - parse(j["posted"]) <= limit and matcher.keep_title(j, cfg)]
    keep.sort(key=lambda j: j["posted"], reverse=True)
    return keep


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

    date_undated(found, meta, t)
    jobs = merge(old.get("jobs", []), found, cfg, t)

    # sources skipped this time (Remotive is checked every 6 hours) keep their last report
    names = {a["name"] for a in agencies} | BOARDS
    earlier = {s["name"]: s for s in meta.get("sources", []) if s["name"] in names}
    earlier.update({s["name"]: s for s in report})
    on_page = {}
    for j in jobs:
        on_page[j["source"]] = on_page.get(j["source"], 0) + 1
    for s in earlier.values():
        s["on_page"] = on_page.get(s["name"], 0)
        s.setdefault("kind", "board" if s["name"] in BOARDS else "careers")

    meta.update(generated_at=t.strftime(FMT), listings_checked=len(found), matches=len(jobs),
                max_age_hours=cfg["max_age_hours"], sources=list(earlier.values()))
    for gone in ("new_today",):
        meta.pop(gone, None)
    write("jobs.json", {"meta": meta, "jobs": jobs})
    write("agencies.json", agency_data(agencies, jobs, read("agencies.json", {}), t))
    failed = [s["name"] for s in report if s["failed"] and not s["ok"]]
    print(f"Checked {len(found)} listings: {len(jobs)} posted in the last {cfg['max_age_hours']} hours."
          + (f" Failed: {', '.join(failed)}." if failed else ""))


if __name__ == "__main__":
    run()
