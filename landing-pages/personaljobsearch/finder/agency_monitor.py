"""Agency Finder: checks the agencies in agency/agency-data.js and the shared list data/agency-list.json.

For each agency it:
  1. opens the website (if robots.txt allows) and confirms the agency's name appears there;
  2. looks for a careers page linked from the homepage, then at a few common addresses
     (/careers, /jobs ...), and only keeps one that loads and talks about jobs;
  3. reads that careers page: an employer job board (Greenhouse, Lever, Ashby, Workable,
     SmartRecruiters) through its public feed, otherwise the job links on the page;
  4. adds jobs the Job Finder already collected from that agency.

Writes ../data/agency-status.json. Nothing is guessed: anything not found stays empty.
Agencies you add or upload in the browser are checked once they're in the shared list.
Each run checks up to MAX_PER_RUN agencies (never-checked ones first, then the longest ago),
so a long list is covered over several runs. Earlier results are kept for the rest.

Run:  python agency_monitor.py
"""
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

import sources

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "data" / "agency-status.json"
JOBS = ROOT / "data" / "jobs.json"
SEED_FILE = ROOT / "agency" / "agency-data.js"
SHARED_FILE = ROOT / "data" / "agency-list.json"
MAX_PER_RUN = 150  # agencies checked per run; the rest keep their last result
WORKERS = 6        # websites checked side by side (each is a different agency's site)
FMT = "%Y-%m-%dT%H:%M:%SZ"
KEEP_GONE_DAYS = 30
MAX_POSTED_DAYS = 120  # a listing posted longer ago than this is a standing pool or a forgotten ad, not a live opening
MAX_PAGE_CHECKS = 15   # job pages opened per agency to see whether a role is filled
FILLED = (r"(?i)(?:position|role|job|vacancy|opportunity) (?:is |has been )?(?:now )?(?:filled|closed)"
          r"|(?:is|has been) now filled|no longer (?:accepting|available|open)|applications (?:are |have )?(?:now )?closed"
          r"|this (?:job|position|role|vacancy) (?:has )?(?:closed|expired)")
PAUSE_SECONDS = 1.5  # between agencies, to be gentle on their sites

CAREERS_WORDS = r"\bcareers?\b|\bjobs?\b|join[- ]?(?:us|the[- ]team|our[- ]team)|work[- ](?:with|for)[- ]us|vacanc|we'?re[- ]hiring|open[- ]roles|opportunities"
COMMON_PATHS = ["/careers/", "/jobs/", "/join-us/", "/work-with-us/", "/careers", "/jobs"]
JOB_PAGE_WORDS = r"(?i)career|vacanc|open (?:roles|positions)|job|join (?:us|the team|our team)|hiring|apply"
JOB_LINK = r"(?i)/(?:jobs?|careers?|vacanc\w*|positions?|roles?|openings?|apply|opportunit\w*)(?:/|-|$)|lever\.co|greenhouse\.io|workable\.com|ashbyhq\.com|smartrecruiters\.com|bamboohr\.com|recruitee\.com|teamtailor\.com|personio\.\w+|breezy\.hr|jobvite\.com"
JOB_NOUN = r"(?i)\b(?:developer|designer|engineer|specialist|manager|lead|executive|consultant|strategist|analyst|coordinator|director|officer|assistant|writer|editor|producer|technician|programmer|architect|intern|apprentice|head of|account)\b"

# The 15 roles from the spec, as keyword tags on each vacancy
ROLE_KEYWORDS = {
    "WordPress": r"wordpress|\bwp\b",
    "Elementor": r"elementor",
    "Divi": r"\bdivi\b",
    "WooCommerce": r"woocommerce",
    "PHP": r"\bphp\b",
    "Frontend": r"front[- ]?end",
    "Web Developer": r"web(?:site)? developer|web engineer",
    "Website Designer": r"web(?:site)? designer|web design",
    "Maintenance": r"maintenance|site care",
    "Support": r"support",
    "Plugin": r"plugin",
    "Technical SEO": r"\bseo\b",
}


def now():
    return datetime.now(timezone.utc)


def stamp(t):
    return t.strftime(FMT)


def parse(s):
    return datetime.strptime(s, FMT).replace(tzinfo=timezone.utc)


def load_seed(path=SEED_FILE):
    """The 40 starting agencies, read from the page's own data file so there's one list."""
    text = path.read_text(encoding="utf-8")
    found = re.search(r"SEED:\s*(\[.*\])\s*\n\s*\};", text, re.S)
    if not found:
        raise ValueError("Couldn't find the SEED list in agency-data.js")
    return json.loads(found.group(1))


def host(url):
    h = urlparse(url or "").hostname or ""
    return h.lower().removeprefix("www.")


def load_shared(path=SHARED_FILE):
    """Agencies added beyond the 40 starting ones (uploaded on the Agency Finder page). [] when there's no list."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = data.get("agencies", []) if isinstance(data, dict) else []
    return [r for r in rows if isinstance(r, dict) and r.get("id") and r.get("name") and str(r.get("website", "")).startswith("http")]


def load_agencies():
    """The starting agencies plus the shared list, each website once."""
    out, hosts, ids = [], set(), set()
    for a in load_seed() + load_shared():
        h = host(a.get("website"))
        if not h or h in hosts or a["id"] in ids:
            continue
        hosts.add(h); ids.add(a["id"])
        out.append(a)
    return out


def pick_batch(agencies, previous, limit=MAX_PER_RUN):
    """Never-checked agencies first (in list order), then the ones checked longest ago."""
    order = sorted(range(len(agencies)), key=lambda i: (agencies[i]["id"] in previous,
                                                        (previous.get(agencies[i]["id"]) or {}).get("checked_at", ""), i))
    return [agencies[i] for i in order[:limit]]


def compact(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


STOP = {"the", "agency", "digital", "design", "designers", "media", "studio", "studios", "group", "web", "and", "ltd", "inc"}


def name_matches(name, *texts):
    """True if the agency's name appears in the page title, description or the site's address."""
    blob = " ".join(t or "" for t in texts).lower()
    if compact(name) and compact(name) in compact(blob):
        return True
    words = [w for w in re.findall(r"[a-z0-9]+", name.lower()) if w not in STOP and len(w) > 1]
    return bool(words) and all(re.search(r"(?<![a-z0-9])" + re.escape(w), blob) for w in words)


def page_info(html):
    def meta(pattern):
        m = re.search(pattern, html, re.I | re.S)
        return sources.clean(m.group(1))[:300] if m else ""
    return {
        "title": meta(r"<title[^>]*>(.*?)</title>"),
        "description": meta(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)') or
                       meta(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']*)'),
        "site_name": meta(r'<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']*)'),
    }


def links(html, base):
    for href, label in re.findall(r'(?is)<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', html):
        url = urljoin(base, href.strip())
        if url.startswith("http"):
            yield url, sources.clean(label)


def same_site(a, b):
    host = lambda u: urlparse(u).hostname.replace("www.", "") if urlparse(u).hostname else ""
    return host(a) == host(b)


def find_careers(home_url, html):
    """A careers page linked from the homepage, or one at a common address. Only pages that load and mention jobs."""
    candidates = []
    for url, label in links(html, home_url):
        text = f"{label} {urlparse(url).path}"
        if not re.search(CAREERS_WORDS, text, re.I) or re.search(r"(?i)blog|news|case[- ]stud|/tag/|/category/|portfolio|/projects?/|/our-work/|/work/", url):
            continue
        on_board = bool(sources.board_links(url))
        if not (same_site(url, home_url) or on_board):
            continue
        score = (3 if re.fullmatch(r"(?i)careers?|jobs|join us|work with us|vacancies", label.strip()) else 1) + (2 if on_board else 0)
        candidates.append((score, url, "linked from the homepage"))
    seen = set()
    for _, url, how in sorted(candidates, key=lambda c: -c[0]):
        if url not in seen:
            seen.add(url)
            if sources.board_links(url):
                return url, how
            ok, _ = try_page(url)
            if ok:
                return url, how
    root = f"{urlparse(home_url).scheme}://{urlparse(home_url).netloc}"
    for path in COMMON_PATHS:
        url = root + path
        ok, final = try_page(url)
        if ok and same_site(final, home_url):
            return final, "found at a common address"
    return "", ""


def try_page(url):
    """(True, final address) when a page loads, is allowed by robots.txt and talks about jobs."""
    try:
        if not sources.allowed(url):
            return False, url
        r = requests.get(url, headers=sources.UA, timeout=20)
        if r.status_code != 200:
            return False, url
        return bool(re.search(JOB_PAGE_WORDS, sources.clean(r.text)[:20000])), r.url
    except requests.RequestException:
        return False, url


def tidy_title(label):
    """Job link text often carries button words or repeats itself: "WordPress developer WordPress developer More Info"."""
    t = re.sub(r"\s*[↗→›»]\s*", " ", label).strip()
    for _ in range(3):
        t = re.sub(r"(?i)^(open|new|now hiring|hiring)[:\s-]+|\s+(more info|read more|learn more|apply( now)?|view( job| role| details)?|find out more|details|full[- ]time|part[- ]time|remote|contract|freelance)$", "", t).strip(" -–|·")
    half = len(t) // 2
    if len(t) % 2 == 1 and t[:half] == t[half + 1:]:
        t = t[:half]
    # a department label after the title, e.g. "Senior Project Manager Project Management"
    dept = re.match(r"(?i)^(.*\b(?:developer|designer|engineer|specialist|manager|lead|executive|director|"
                    r"consultant|strategist|analyst|coordinator|officer|assistant|writer|editor|producer))\s+"
                    r"(project management|design|development|engineering|marketing|operations|sales|creative|"
                    r"strategy|technology|delivery|account management|client services)$", t)
    if dept:
        t = dept.group(1)
    return t


# What a homepage says about the agency's work. Evidence only: these never mean the agency is hiring.
TECH_SIGNALS = {
    "WordPress": r"\bwordpress\b", "Elementor": r"\belementor\b", "Divi": r"\bdivi\b", "WooCommerce": r"\bwoocommerce\b",
    "PHP": r"\bphp\b", "JavaScript": r"\bjavascript\b", "React": r"\breact(?:\.?js)?\b", "Shopify": r"\bshopify\b",
    "HTML/CSS": r"\bhtml5?\b|\bcss3?\b",
}
SERVICE_SIGNALS = {
    "White-label work": r"white[- ]label",
    "Maintenance or care plans": r"(?:maintenance|care|support)\s+(?:plans?|packages?|retainers?|contracts?)|website care",
    "Works with freelancers": r"\bfreelance(?:rs?)?\b",
    "Partners with agencies": r"agency partners?|partner(?:ing)? with agencies|for agencies|reseller",
    "Outsourcing": r"outsourc",
    "Website migrations": r"\bmigrat(?:e|ion|ions|ing)\b",
}


def signals(html):
    """Facts from the homepage: whether the site itself runs on WordPress, and what it mentions."""
    text = sources.clean(html).lower()
    return {
        "wordpress_site": bool(re.search(r"/wp-content/|/wp-includes/|<meta[^>]+generator[^>]+wordpress", html, re.I)),
        "tech": [k for k, p in TECH_SIGNALS.items() if re.search(p, text)],
        "services": [k for k, p in SERVICE_SIGNALS.items() if re.search(p, text)],
    }


def keywords(title):
    return [k for k, pattern in ROLE_KEYWORDS.items() if re.search(pattern, title, re.I)]


def read_careers(agency, careers_url):
    """Listings on a careers page: through an employer job board's public feed when it has one."""
    linked = sources.board_links(careers_url)
    html = ""
    if not linked:
        if not sources.allowed(careers_url):
            return [], "not allowed"
        html = sources.get(careers_url).text
        linked = sources.board_links(html)
    if linked:
        kind, slug = linked[0].split(":", 1)
        found = sources.BOARDS[kind](slug, agency["name"], careers_url)
        return [{"title": j["title"], "applicationUrl": j["url"], "jobType": j.get("type") or "",
                 "location": j.get("location") or "", "datePosted": j.get("posted") or None,
                 "sourceType": kind.capitalize() if kind != "smartrecruiters" else "SmartRecruiters"} for j in found], kind
    out, done, checks = [], set(), 0
    for url, label in links(html, careers_url):
        if url in done or url.rstrip("/") == careers_url.rstrip("/") or not (5 <= len(label) <= 100):
            continue
        if not re.search(JOB_LINK, url) or not re.search(JOB_NOUN, label):
            continue
        done.add(url)
        if checks < MAX_PAGE_CHECKS and same_site(url, careers_url):
            checks += 1
            if filled(url):
                continue
        out.append({"title": tidy_title(label), "applicationUrl": url, "jobType": "", "location": "", "datePosted": None,
                    "sourceType": "Careers page"})
        if len(out) >= 30:
            break
    return out, "careers page"


def filled(url):
    """True when a job's own page says the role is filled or closed."""
    try:
        if not sources.allowed(url):
            return False
        r = requests.get(url, headers=sources.UA, timeout=20)
        return r.status_code in (404, 410) or bool(re.search(FILLED, sources.clean(r.text)[:30000]))
    except requests.RequestException:
        return False


def too_old(posted, t):
    try:
        return bool(posted) and t - parse(posted) > timedelta(days=MAX_POSTED_DAYS)
    except ValueError:
        return False


def vid(agency_id, url, title):
    key = url.split("?")[0].rstrip("/").lower() or f"{agency_id}|{title.lower()}"
    return hashlib.sha1(key.encode()).hexdigest()[:12]


def check_agency(agency, t):
    """Everything found about one agency. Raises nothing: problems are reported in the result."""
    result = {"checked_at": stamp(t), "site_ok": False, "name_confirmed": False, "careers_url": "", "careers_found": "",
              "hiring_status": "Not checked yet", "listings": 0, "note": ""}
    url = agency.get("website") or ""
    try:
        if not sources.allowed(url):
            result["note"] = "The website doesn't allow automatic checks (robots.txt). Check it yourself."
            return result, []
        r = sources.get(url)
        html = r.text
        info = page_info(html)
        result.update(site_ok=True, final_url=r.url, title=info["title"], description=info["description"], signals=signals(html))
        result["name_confirmed"] = name_matches(agency["name"], info["title"], info["description"], info["site_name"], r.url)
        if not same_site(r.url, url):
            result["note"] = f"The website now goes to {urlparse(r.url).hostname}."
        careers_url, how = find_careers(r.url, html)
        result.update(careers_url=careers_url, careers_found=how)
        if not careers_url:
            result["hiring_status"] = "No careers page found"
            return result, []
        found, how_read = read_careers(agency, careers_url)
        result["listings"] = len(found)
        result["read_with"] = how_read
        relevant = [f for f in found if keywords(f["title"])]
        result["hiring_status"] = ("Hiring a WordPress or web role" if relevant else
                                   "Hiring (other roles)" if found else "Careers page found, no roles detected")
        return result, found
    except requests.RequestException as e:
        result["note"] = f"Couldn't open the website ({type(e).__name__})."
        result["hiring_status"] = "Couldn't check"
        return result, []


def from_job_finder(agencies):
    """Jobs the Job Finder collected whose company is one of these agencies."""
    try:
        jobs = json.loads(JOBS.read_text(encoding="utf-8")).get("jobs", [])
    except (OSError, ValueError):
        return {}
    out = {}
    for a in agencies:
        name = compact(a["name"])
        for j in jobs:
            company = compact(j.get("company"))
            if name and company and (company == name or company.startswith(name)):
                out.setdefault(a["id"], []).append({
                    "title": j["title"], "applicationUrl": j["url"], "jobType": j.get("type") or "",
                    "location": j.get("location") or "", "datePosted": j.get("posted") or None,
                    "sourceType": f"Job board ({j.get('source')})"})
    return out


def merge_vacancies(old, agencies, results, found_by_agency, t, checked=None):
    """Keeps first-seen dates, marks jobs that disappeared, and drops them after KEEP_GONE_DAYS.
    checked: ids of the agencies checked this run (None means all). Others keep their vacancies as they were."""
    known = {a["id"] for a in agencies}
    prev = {v["id"]: v for v in old}
    seen_titles = {}
    out = {}
    for a in agencies:
        res = results.get(a["id"], {})
        for f in found_by_agency.get(a["id"], []):
            title = sources.clean(f["title"])
            if too_old(f.get("datePosted"), t):
                continue
            name_key = f"{a['id']}|{title.lower()}"
            i = vid(a["id"], f["applicationUrl"], title)
            if i in out:
                continue
            if name_key in seen_titles:  # same job listed twice (e.g. careers page and a job board)
                other = out[seen_titles[name_key]]
                if f["sourceType"] not in other.setdefault("alsoOn", []) and f["sourceType"] != other["sourceType"]:
                    other["alsoOn"].append(f["sourceType"])
                continue
            p = prev.get(i, {})
            out[i] = {
                "id": i, "agencyId": a["id"], "title": title, "company": a["name"], "country": a.get("country", ""),
                "jobType": f.get("jobType") or "", "location": f.get("location") or "", "sourceType": f["sourceType"],
                "sourceUrl": res.get("careers_url") or f["applicationUrl"], "applicationUrl": f["applicationUrl"],
                "datePosted": f.get("datePosted") or p.get("datePosted"), "firstSeen": p.get("firstSeen", stamp(t)),
                "lastSeen": stamp(t), "lastChecked": stamp(t), "keywords": keywords(title), "status": "Listed",
                "collected": "automatic",
            }
            seen_titles[name_key] = i
    for i, p in prev.items():
        if i in out or too_old(p.get("datePosted"), t) or p.get("agencyId") not in known:
            continue
        if checked is not None and p["agencyId"] not in checked:
            out[i] = p  # not looked at this run
            continue
        res = results.get(p["agencyId"], {})
        checked_ok = bool(res.get("careers_url")) and res.get("site_ok") and not res.get("carried_over")
        if checked_ok:  # its page was read and the job wasn't there
            p = dict(p, status="No longer listed", lastChecked=stamp(t))
        if t - parse(p["lastSeen"]) <= timedelta(days=KEEP_GONE_DAYS):
            out[i] = p
    ordered = sorted(out.values(), key=lambda v: v["firstSeen"], reverse=True)  # newest first...
    return sorted(ordered, key=lambda v: v["status"] != "Listed")                   # ...listed before gone


def check_one(agency, t):
    res, listings = check_agency(agency, t)
    time.sleep(PAUSE_SECONDS)  # gentle on the agency's site before this worker moves on
    return res, listings


def run():
    t = now()
    agencies = load_agencies()
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    previous = old.get("agencies", {})
    batch = pick_batch(agencies, previous)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        done = list(pool.map(lambda a: check_one(a, t), batch))
    results = {a["id"]: previous[a["id"]] for a in agencies if a["id"] in previous}  # earlier results for the rest
    found = {}
    for a, (res, listings) in zip(batch, done):
        before = previous.get(a["id"])
        if not res["site_ok"] and before and before.get("site_ok"):
            # a site that didn't respond today keeps its last good result, clearly dated
            res = dict(before, carried_over=True,
                       note=f"Couldn't open the website today; showing the check from {before['checked_at'][:10]}.")
        results[a["id"]] = res
        found[a["id"]] = listings
        print(f"{a['name']}: {res['hiring_status']}" + (f" ({res['listings']} listings)" if res["listings"] else "")
              + (f" - {res['note']}" if res["note"] else ""))
    for aid, extra in from_job_finder(agencies).items():
        found.setdefault(aid, []).extend(extra)
    if batch and not any(results[a["id"]]["site_ok"] for a in batch):
        sys.exit("No agency website could be opened. Kept the previous results.")
    checked = {a["id"] for a in batch}
    vacancies = merge_vacancies(old.get("vacancies", []), agencies, results, found, t, checked)
    data = {
        "generated_at": stamp(t),
        "summary": {
            "agencies_total": len(agencies),
            "checked_this_run": len(batch),
            "never_checked": sum(1 for a in agencies if a["id"] not in results),
            "agencies_checked": sum(1 for r in results.values() if r["site_ok"]),
            "names_confirmed": sum(1 for r in results.values() if r["name_confirmed"]),
            "careers_pages": sum(1 for r in results.values() if r["careers_url"]),
            "vacancies_listed": sum(1 for v in vacancies if v["status"] == "Listed"),
        },
        "agencies": results,
        "vacancies": vacancies,
    }
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    s = data["summary"]
    print(f"Checked {len(batch)} of {len(agencies)} agencies this run ({s['never_checked']} never checked yet). "
          f"{s['agencies_checked']} websites opened, {s['names_confirmed']} names confirmed, "
          f"{s['careers_pages']} careers pages, {s['vacancies_listed']} vacancies listed.")


if __name__ == "__main__":
    run()
