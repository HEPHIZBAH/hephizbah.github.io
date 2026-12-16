"""One function per job source. Each returns a list of raw job dicts."""
import email.utils
import html
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import requests

UA = {"User-Agent": "JoyJobFinder/2.0 (personal job dashboard; +https://hephizbah.github.io)"}


def get(url, **params):
    """GET with a timeout, retrying busy or failing servers a couple of times."""
    for attempt in range(3):
        r = requests.get(url, params=params or None, headers=UA, timeout=25)
        if r.status_code != 429 and r.status_code < 500:
            break
        wait = r.headers.get("Retry-After", "")
        time.sleep(min(int(wait) if wait.isdigit() else 5 * (attempt + 1), 30))
    r.raise_for_status()
    return r


def clean(s):
    s = html.unescape(s or "")
    s = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", " ", s)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def when(value):
    """Any date format the feeds use, as a UTC timestamp, or '' if unknown."""
    if value in (None, ""):
        return ""
    try:
        if re.fullmatch(r"\d\d/\d\d/\d{4}", str(value).strip()):  # Reed: 14/12/2026
            d = datetime.strptime(str(value).strip(), "%d/%m/%Y").replace(tzinfo=timezone.utc)
        elif isinstance(value, (int, float)) or str(value).isdigit():
            v = float(value)
            d = datetime.fromtimestamp(v / 1000 if v > 1e12 else v, timezone.utc)
        else:
            s = str(value).strip()
            try:
                d = datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T", 1))
            except ValueError:
                d = email.utils.parsedate_to_datetime(s)
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError, OverflowError, OSError):
        return ""


def money(cur, low, high, period=""):
    if not low and not high:
        return ""
    nums = "–".join(f"{int(n):,}" for n in (low, high) if n)
    return f"{cur or ''} {nums}{' / ' + period if period and period not in ('annual', 'yearly') else ''}".strip()


BOARD_LINKS = {
    "greenhouse": r"(?:boards|job-boards)\.greenhouse\.io/(?!embed\b)([\w-]+)",
    "lever": r"jobs\.lever\.co/([\w-]+)",
    "ashby": r"jobs\.ashbyhq\.com/([\w-]+)",
    "workable": r"apply\.workable\.com/(?!api\b|j\b)([\w-]+)",
    "smartrecruiters": r"jobs\.smartrecruiters\.com/(?!oneclick-ui\b)([\w-]+)",
}


def board_links(*texts):
    """Employer job boards linked from a listing, as 'kind:slug'."""
    found = []
    for text in texts:
        for kind, pattern in BOARD_LINKS.items():
            for slug in re.findall(pattern, text or "", re.I):
                key = f"{kind}:{slug.lower()}"
                if key not in found:
                    found.append(key)
    return found


def job(title, company, url, location="", text="", remote=False, pay="", type="", source="", source_url="", posted=""):
    if isinstance(type, list):
        type = ", ".join(type)
    return {"boards": board_links(url, text),"title": clean(title), "company": clean(company) or "Unknown", "url": url or "",
            "location": clean(location), "text": clean(text), "remote": remote, "pay": pay or "",
            "type": clean(type), "source": source, "source_url": source_url, "posted": posted}


# ---- Remote job boards ----

def remotive(searches=()):
    """Remotive's software category plus a search per skill (Remotive asks for only a few requests a day)."""
    seen, items = set(), []
    for params in [{"category": "software-dev"}] + [{"search": q} for q in searches]:
        for j in get("https://remotive.com/api/remote-jobs", **params).json().get("jobs", []):
            if j.get("url") not in seen:
                seen.add(j.get("url"))
                items.append(j)
    return [job(j["title"], j["company_name"], j["url"], j.get("candidate_required_location"), j.get("description"),
                True, j.get("salary"), j.get("job_type"), "Remotive", "https://remotive.com",
                when(j.get("publication_date"))) for j in items]


def wwr(feed):
    out = []
    for item in ET.fromstring(get(feed).content).iter("item"):
        company, _, title = item.findtext("title", "").partition(": ")
        out.append(job(title or company, company, item.findtext("link"), item.findtext("region"),
                       item.findtext("description"), True, type=item.findtext("type"), source="We Work Remotely",
                       source_url="https://weworkremotely.com", posted=when(item.findtext("pubDate"))))
    return out


def himalayas(query, country="", pages=1):
    """Himalayas search. With a country, only jobs open to people living there (worldwide jobs included)."""
    items = []
    for page in range(1, pages + 1):
        params = {"q": query, "sort": "recent", "page": page}
        if country:
            params["country"] = country
        got = get("https://himalayas.app/jobs/api/search", **params).json().get("jobs", [])
        items += got
        if len(got) < 20:
            break
    return [job(j["title"], j.get("companyName"), j.get("applicationLink"),
                ", ".join(j.get("locationRestrictions") or []) or "Worldwide", j.get("description") or j.get("excerpt"),
                True, money(j.get("currency"), j.get("minSalary"), j.get("maxSalary"), j.get("salaryPeriod")),
                j.get("employmentType"), "Himalayas", "https://himalayas.app", when(j.get("pubDate")))
            for j in items]


def himalayas_status(url):
    """Himalayas' own answer for one job: 200 open, 410 closed, 404 not found, or None when it isn't a Himalayas job or can't be reached."""
    m = re.search(r"himalayas\.app/companies/([^/]+)/jobs/([^/?#]+)", url or "")
    if not m:
        return None
    try:
        return requests.get(f"https://himalayas.app/jobs/api/companies/{m[1]}/jobs/{m[2]}", headers=UA, timeout=20).status_code
    except requests.RequestException:
        return None


def jobicy(tags):
    try:
        data = get("https://jobicy.com/api/jobs", count=100, tag=tags).json()
    except (requests.RequestException, ValueError):
        data = get("https://jobicy.com/api/v2/remote-jobs", count=50, tag=tags.split(",")[0]).json()
    items = data.get("jobs", []) if isinstance(data, dict) else data
    return [job(j["jobTitle"], j.get("companyName"), j.get("url"), j.get("jobGeo"),
                j.get("jobDescription") or j.get("jobExcerpt"), True,
                money(j.get("salaryCurrency"), j.get("salaryMin") or j.get("annualSalaryMin"),
                      j.get("salaryMax") or j.get("annualSalaryMax"), j.get("salaryPeriod")),
                j.get("jobType"), "Jobicy", "https://jobicy.com", when(j.get("pubDate"))) for j in items]


def remote_ok():
    out = []
    for j in get("https://remoteok.com/api").json():
        if not isinstance(j, dict) or not j.get("position"):
            continue  # the first item is the site's legal notice
        text = (j.get("description") or "") + " " + " ".join(j.get("tags") or [])
        out.append(job(j["position"], j.get("company"), j.get("url"), j.get("location"), text, True,
                       money("USD", j.get("salary_min"), j.get("salary_max")), source="Remote OK",
                       source_url="https://remoteok.com", posted=when(j.get("date"))))
    return out


WP_SKIP = {"writing", "design", "translation", "marketing"}
CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"


def wordpress_jobs():
    """The official WordPress.org job board. Every listing is WordPress work."""
    out = []
    for item in ET.fromstring(get("https://jobs.wordpress.net/feed/").content).iter("item"):
        cats = {c.text.strip().lower() for c in item.findall("category") if c.text}
        if cats and cats <= WP_SKIP:
            continue
        text = item.findtext(CONTENT) or item.findtext("description") or ""
        j = job(item.findtext("title"), "Not stated", item.findtext("link"), text=text,
                remote=bool(re.search(r"(?i)\banywhere\b", clean(text))), source="WordPress Jobs",
                source_url="https://jobs.wordpress.net", posted=when(item.findtext("pubDate")))
        j["wordpress_board"] = True
        out.append(j)
    return out


def working_nomads():
    data = get("https://workingnomads.com/api/exposed_jobs/").json()
    return [job(j["title"], j.get("company_name"), j.get("url"), j.get("location"),
                (j.get("description") or "") + " " + (j.get("tags") or ""), True, source="Working Nomads",
                source_url="https://www.workingnomads.com", posted=when(j.get("pub_date")))
            for j in data if (j.get("category_name") or "").lower() in ("development", "")]


def reed(keywords):
    """UK jobs through Reed's official API. Needs a free key in the REED_API_KEY secret."""
    key = os.getenv("REED_API_KEY")
    if not key:
        return []
    r = requests.get("https://www.reed.co.uk/api/1.0/search", params={"keywords": keywords, "resultsToTake": 100},
                     auth=(key, ""), headers=UA, timeout=25)
    r.raise_for_status()
    out = []
    for j in r.json().get("results", []):
        if not j.get("jobUrl"):
            continue
        out.append(job(j.get("jobTitle"), j.get("employerName"), j["jobUrl"],
                       f"{j.get('locationName') or ''}, UK".strip(", "), j.get("jobDescription"), False,
                       money(j.get("currency") or "GBP", j.get("minimumSalary"), j.get("maximumSalary")),
                       source="Reed", source_url="https://www.reed.co.uk", posted=when(j.get("date"))))
    return out


# ---- Company job boards and careers pages ----

def greenhouse(name, company, careers):
    data = get(f"https://boards-api.greenhouse.io/v1/boards/{name}/jobs", content="true").json()
    return tag("greenhouse", [job(j["title"], company, j["absolute_url"], (j.get("location") or {}).get("name"),
                                  j.get("content"), source=company, source_url=careers,
                                  posted=when(j.get("first_published"))) for j in data["jobs"]])


def lever(name, company, careers):
    out = []
    for j in get(f"https://api.lever.co/v0/postings/{name}", mode="json").json():
        cat, sal = j.get("categories") or {}, j.get("salaryRange") or {}
        out.append(job(j["text"], company, j["hostedUrl"], cat.get("location"), j.get("descriptionPlain"),
                       j.get("workplaceType") == "remote", money(sal.get("currency"), sal.get("min"), sal.get("max")),
                       cat.get("commitment"), company, careers, when(j.get("createdAt"))))
    return tag("lever", out)


def ashby(name, company, careers):
    data = get(f"https://api.ashbyhq.com/posting-api/job-board/{name}").json()
    return tag("ashby", [job(j["title"], company, j["jobUrl"], j.get("location"), j.get("descriptionPlain"),
                             bool(j.get("isRemote")), type=j.get("employmentType"), source=company,
                             source_url=careers, posted=when(j.get("publishedAt"))) for j in data["jobs"]])


def workable(name, company, careers):
    data = get(f"https://apply.workable.com/api/v1/widget/accounts/{name}", details="true").json()
    return tag("workable", [job(j["title"], company, j.get("url") or j.get("shortlink"),
                                ", ".join(x for x in (j.get("city"), j.get("country")) if x), j.get("description"),
                                bool(j.get("telecommuting")), type=j.get("employment_type"), source=company,
                                source_url=careers, posted=when(j.get("created_at") or j.get("published_on")))
                            for j in data["jobs"]])


def smartrecruiters(name, company, careers):
    data = get(f"https://api.smartrecruiters.com/v1/companies/{name}/postings", limit=100).json()
    out = []
    for j in data.get("content", []):
        loc = j.get("location") or {}
        where = ", ".join(x for x in (loc.get("city"), loc.get("country")) if x)
        out.append(job(j.get("name"), (j.get("company") or {}).get("name") or company,
                       f"https://jobs.smartrecruiters.com/{name}/{j.get('id')}", where,
                       " ".join(filter(None, [j.get("name"), where, "remote" if loc.get("remote") else ""])),
                       bool(loc.get("remote")), type=(j.get("typeOfEmployment") or {}).get("label"),
                       source=company, source_url=careers or f"https://jobs.smartrecruiters.com/{name}",
                       posted=when(j.get("releasedDate"))))
    return tag("smartrecruiters", out)


def tag(kind, jobs):
    for j in jobs:
        j["ats"] = kind
    return jobs


BOARDS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "workable": workable,
          "smartrecruiters": smartrecruiters}


def board(key, company):
    """Reads a discovered employer board, given as 'kind:slug'."""
    kind, slug = key.split(":", 1)
    return BOARDS[kind](slug, company, "")



# Words on a job page that mean the role has gone
FILLED = (r"(?i)(?:position|role|job|vacancy|opportunity|posting) (?:is |has been )?(?:now )?(?:filled|closed|expired)"
          r"|(?:is|has been) now filled|no longer (?:accepting|available|open|active)|applications (?:are |have )?(?:now )?closed"
          r"|this (?:job|position|role|vacancy|listing) (?:has )?(?:closed|expired|been removed)|job (?:not found|expired)")


def allowed(url):
    """Respect the site's robots.txt."""
    p = urlparse(url)
    rp = robotparser.RobotFileParser()
    try:
        r = requests.get(f"{p.scheme}://{p.netloc}/robots.txt", headers=UA, timeout=15)
        if r.status_code >= 500:
            return False
        rp.parse(r.text.splitlines() if r.ok else [])
    except requests.RequestException:
        return False
    return rp.can_fetch(UA["User-Agent"], url)


def careers(agency):
    """The agency's job board feed if it has one, otherwise job links read off its careers page."""
    name, url = agency["name"], agency.get("careers") or ""
    if agency.get("board"):
        kind, slug = agency["board"].split(":", 1)
        return BOARDS[kind](slug, name, url)
    if not url or not allowed(url):
        return []
    page = get(url).text
    linked = board_links(page)
    if linked:
        kind, slug = linked[0].split(":", 1)
        return BOARDS[kind](slug, name, url)
    out, done = [], set()
    for href, label in re.findall(r'(?is)<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page):
        link, title = urljoin(url, href), clean(label)
        title = re.sub(r"(?i)^(view|see|apply( now)?( for)?|read more( about)?)\s+|\s+(job role|role|position|job|→|›)$", "", title)
        if link in done or not link.startswith("http") or len(title) > 100:
            continue
        if not re.search(r"(?i)developer|engineer|wordpress|shopify|webflow", title) or not allowed(link):
            continue
        done.add(link)
        out.append(job(title, name, link, text=get(link).text[:200000], source=name, source_url=url))
        if len(done) >= 15:
            break
    return out
