"""Collects jobs and writes ../data/jobs.json, ../data/sources.json and ../data/agencies.json.

Run:  python collect.py
"""
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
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


def load_yaml(name):
    return yaml.safe_load((HERE / name).read_text(encoding="utf-8")) or []


def norm_url(u):
    p = urlparse(u.strip())
    query = [(k, v) for k, v in parse_qsl(p.query) if not re.match(r"utm_|ref$|source$", k)]
    return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), "", urlencode(query), ""))


def make_id(url):
    return hashlib.sha1(norm_url(url).encode()).hexdigest()[:12]


def name_key(j):
    """Company and title, used to spot the same job on two sites (not when the company is unknown)."""
    if j["company"] in ("Unknown", "Not stated"):
        return ""
    return f"{j['company']}|{j['title']}".lower()


# ---- Collecting ----

def tasks(cfg, catalog, agencies, meta, t):
    src = cfg["sources"]
    out = [(a["name"], "careers", lambda a=a: sources.careers(a)) for a in agencies if a.get("careers") or a.get("board")]
    watched = {a["board"] for a in agencies if a.get("board")}
    boards = [(k, v) for k, v in meta.get("boards", {}).items() if k not in watched]
    boards.sort(key=lambda kv: kv[1].get("last_found", ""), reverse=True)
    out += [(v["company"], "board", lambda k=k, c=v["company"]: sources.board(k, c))
            for k, v in boards[: src.get("max_discovered_boards", 40)]]
    if src.get("wordpress_jobs"):
        out.append(("WordPress Jobs", "auto", sources.wordpress_jobs))
    out += [("We Work Remotely", "auto", lambda f=f: sources.wwr(f)) for f in src.get("wwr_feeds", [])]
    out += [("Himalayas", "auto", lambda q=q: sources.himalayas(q, src.get("himalayas_country", ""), src.get("himalayas_pages", 1)))
            for q in src.get("himalayas_queries", [])]
    if src.get("jobicy_tags"):
        out.append(("Jobicy", "auto", lambda: sources.jobicy(src["jobicy_tags"])))
    if src.get("working_nomads"):
        out.append(("Working Nomads", "auto", sources.working_nomads))
    if src.get("remote_ok"):
        out.append(("Remote OK", "auto", sources.remote_ok))
    if os.getenv("REED_API_KEY"):
        out += [("Reed", "auto", lambda q=q: sources.reed(q)) for q in src.get("reed_queries", [])]
    last = meta.get("remotive_at")  # Remotive asks for only a few requests a day
    if src.get("remotive") and (not last or t - parse(last) >= timedelta(hours=6)):
        out.append(("Remotive", "auto", lambda: sources.remotive(src.get("remotive_searches", []))))
    return out


def collect(cfg, catalog, agencies, meta, t):
    found, report = [], {}
    for name, kind, task in tasks(cfg, catalog, agencies, meta, t):
        entry = report.setdefault(name, {"name": name, "kind": kind, "ok": 0, "failed": 0, "listings": 0,
                                         "checked_at": t.strftime(FMT)})
        try:
            got = task()
            found += got
            entry["ok"] += 1
            entry["listings"] += len(got)
            if got and got[0].get("ats"):
                entry["ats"] = got[0]["ats"]
            if name == "Remotive":
                meta["remotive_at"] = t.strftime(FMT)
        except Exception as e:  # one broken source must not stop the others
            entry["failed"] += 1
            entry["last_error"] = type(e).__name__
            print(f"{name}: skipped ({type(e).__name__})")  # the type only, never URLs or keys
    return found, list(report.values())


def remember_boards(found, report, agencies, meta, t):
    """Employer job boards linked from listings get checked directly from then on."""
    boards = meta.setdefault("boards", {})
    watched = {a["board"] for a in agencies if a.get("board")}
    for r in found:
        for key in r.get("boards", []):
            if key in watched:
                continue
            entry = boards.setdefault(key, {"company": r["company"], "first_found": t.strftime(FMT), "fails": 0})
            entry["last_found"] = t.strftime(FMT)
    failed = {s["name"] for s in report if s["kind"] == "board" and s["failed"] and not s["ok"]}
    for key, entry in list(boards.items()):
        if entry["company"] in failed:
            entry["fails"] = entry.get("fails", 0) + 1
        elif any(s["name"] == entry["company"] and s["ok"] for s in report):
            entry["fails"] = 0
        if entry.get("fails", 0) >= 3:
            del boards[key]  # board gone or wrong
    if len(boards) > 200:
        keep = sorted(boards.items(), key=lambda kv: kv[1].get("last_found", ""), reverse=True)[:200]
        meta["boards"] = dict(keep)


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
                r["first_seen_date"] = True
    for name in known:
        known[name] = known[name][-1000:]


def check_link(url, robots):
    """(status, note) for one job link: verified, needs_checking or expired. A site that blocks
    automatic checks is never treated as expired."""
    if "himalayas.app/" in url:
        code = sources.himalayas_status(url)
        if code == 200:
            return "verified", "Himalayas says the job is open."
        if code == 410:
            return "expired", "Himalayas says the job has closed."
        if code == 404:
            return "expired", "Himalayas no longer lists the job."
        return "needs_checking", "Himalayas didn't answer."
    host = urlparse(url).netloc
    if host not in robots:
        robots[host] = sources.allowed(url)
    if not robots[host]:
        return "needs_checking", "The site doesn't allow automatic checks. Open it to confirm."
    try:
        r = sources.requests.get(url, headers=sources.UA, timeout=20)
    except sources.requests.RequestException as e:
        return "needs_checking", f"Couldn't open the page ({type(e).__name__})."
    if r.status_code in (404, 410):
        return "expired", f"The page is gone (HTTP {r.status_code})."
    if r.status_code != 200:
        return "needs_checking", f"The site blocked or didn't answer the check (HTTP {r.status_code})."
    if re.search(sources.FILLED, sources.clean(r.text)[:40000]):
        return "expired", "The page says the job is filled or closed."
    return "verified", "The application page opened and doesn't say the job has closed."


def verify_links(jobs, t, limit=80, recheck_hours=20):
    """Checks each job's link (newest first, up to `limit` a run) and records the result and its history.
    Himalayas 404s are only trusted when most Himalayas checks don't come back 404 (the address format may change)."""
    stamp = t.strftime(FMT)
    due = [j for j in jobs if j.get("verification") != "expired" and
           (not j.get("last_checked") or t - parse(j["last_checked"]) >= timedelta(hours=recheck_hours))][:limit]
    robots = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda j: check_link(j["url"], robots), due))
    him = [(j, r) for j, r in zip(due, results) if "himalayas.app/" in j["url"]]
    if him and sum(r[1] == "Himalayas no longer lists the job." for _, r in him) > len(him) / 2:
        results = [("needs_checking", "Himalayas check unclear.") if r[1] == "Himalayas no longer lists the job." else r
                   for j, r in zip(due, results)]
    for j, (status, note) in zip(due, results):
        if j.get("verification") != status:
            j.setdefault("status_history", []).append({"status": status, "at": stamp})
            j["status_history"] = j["status_history"][-10:]
        j.update(verification=status, verification_note=note, last_checked=stamp)
        if status == "verified":
            j["last_active"] = stamp
        if status == "expired":
            print(f"Closed: {j['title']} ({j['company']}) - {note}")
    return jobs


def merge(old_jobs, found, cfg, t):
    """Adds new matches, merges the same job from different sites, keeps the
    earliest date and drops anything posted more than max_age_days ago."""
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
        if jid not in jobs and name in by_name:
            jid = by_name[name]
        if jid in jobs:
            old = jobs[jid]
            if old["source"] != j["source"]:  # the same job, listed on another site
                also = old.setdefault("also_on", [])
                if j["source"] not in also:
                    also.append(j["source"])
                old["last_seen"] = stamp
                continue
            if j["posted"] and (not old.get("posted") or j["posted"] < old["posted"]):
                posted, dated = j["posted"], j["dated"]
            else:  # keep the earliest date we have
                posted, dated = old.get("posted", ""), old.get("dated", True)
            old.update(j, posted=posted, dated=dated, last_seen=stamp)
        else:
            jobs[jid] = dict(j, id=jid, first_seen=stamp, last_seen=stamp)
            if name:
                by_name[name] = jid
    limit = timedelta(days=cfg["max_age_days"])
    keep = [j for j in jobs.values()
            if j.get("posted") and t - parse(j["posted"]) <= limit and matcher.keep_title(j, cfg)]
    keep.sort(key=lambda j: j["posted"], reverse=True)
    return keep


# ---- Publishing ----

def source_status(catalog, report, jobs, old_status, t):
    """The catalog with what happened at each source's last check. Search-link sources are never counted."""
    rep = {s["name"]: s for s in report}
    prev = {s["name"]: s for s in old_status.get("sources", [])}
    on_page = {}
    for j in jobs:
        for name in [j["source"]] + j.get("also_on", []):
            on_page[name] = on_page.get(name, 0) + 1
    rows = []
    for c in catalog:
        row = {k: c.get(k) for k in ("name", "website", "market", "type", "collection", "domains", "site_search", "note", "extra", "ats", "abroad")}
        if c["collection"] in ("auto", "key"):
            s = rep.get(c["name"])
            if s:
                row.update(ok=bool(s["ok"]), failed=bool(s["failed"] and not s["ok"]), listings=s["listings"],
                           checked_at=s["checked_at"], last_error=s.get("last_error", ""))
            elif prev.get(c["name"], {}).get("checked_at"):  # not checked this time (Remotive), keep the last result
                p = prev[c["name"]]
                row.update({k: p[k] for k in ("ok", "failed", "listings", "checked_at") if k in p})
            row["vacancies"] = on_page.get(c["name"], 0)
        elif c["collection"] == "ats":
            mine = [s for s in report if s.get("ats") == c.get("ats")]
            row.update(boards_read=sum(1 for s in mine if s["ok"]), listings=sum(s["listings"] for s in mine),
                       checked_at=t.strftime(FMT), vacancies=sum(1 for j in jobs if j.get("ats") == c.get("ats")))
        rows.append(row)
    careers = [{k: s.get(k) for k in ("name", "ok", "failed", "listings", "checked_at", "ats")}
               for s in report if s["kind"] in ("careers", "board")]
    for row in careers:
        row["vacancies"] = on_page.get(row["name"], 0)
    return {"generated_at": t.strftime(FMT), "sources": rows, "employer_pages": careers}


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
    cfg = load_yaml("config.yaml")
    catalog = load_yaml("sources.yaml")
    agencies = load_yaml("agencies.yaml")
    old = read("jobs.json", {})
    meta = dict(old.get("meta") or {})
    t = now()

    found, report = collect(cfg, catalog, agencies, meta, t)
    if not found:
        # keep the last good data; the failed run shows up in GitHub Actions
        sys.exit("No listings from any source. Kept the previous data.")

    remember_boards(found, report, agencies, meta, t)
    date_undated(found, meta, t)
    jobs = verify_links(merge(old.get("jobs", []), found, cfg, t), t)

    for gone in ("new_today", "sources", "max_age_hours", "matches"):
        meta.pop(gone, None)
    meta.update(generated_at=t.strftime(FMT), listings_checked=len(found), vacancies=len(jobs),
                open_to_you=sum(1 for j in jobs if j.get("label") != "RESTRICTED" and j.get("verification") != "expired"),
                new_this_run=sum(1 for j in jobs if j.get("first_seen") == t.strftime(FMT)),
                needs_checking=sum(1 for j in jobs if j.get("verification", "needs_checking") == "needs_checking"),
                expired=sum(1 for j in jobs if j.get("verification") == "expired"),
                duplicates_merged=sum(len(j.get("also_on", [])) for j in jobs), max_age_days=cfg["max_age_days"])
    write("jobs.json", {"meta": meta, "jobs": jobs})
    write("sources.json", source_status(catalog, report, jobs, read("sources.json", {}), t))
    write("agencies.json", agency_data(agencies, jobs, read("agencies.json", {}), t))
    failed = [s["name"] for s in report if s["failed"] and not s["ok"]]
    print(f"Checked {len(found)} listings: {len(jobs)} vacancies from the last {cfg['max_age_days']} days."
          + (f" Failed: {', '.join(failed)}." if failed else ""))


if __name__ == "__main__":
    run()
