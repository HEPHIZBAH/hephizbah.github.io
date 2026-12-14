"""Decides which jobs to keep, scores them and labels them."""
import re


def has(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def any_of(text, terms):
    return any(has(text, t) for t in terms)


def score(job, cfg):
    title = job["title"].lower()
    text = title + " " + job["text"].lower()
    total = 5 if any_of(title, cfg["titles"]) else 0
    for pts, words in cfg["points"].items():
        total += sum(int(pts) for w in words if has(text, w))
    return total


def is_remote(job):
    head = (job["title"] + " " + job["location"]).lower()
    body = job["text"].lower()
    if re.search(r"\bhybrid\b|\bon-?site\b|\bin-?office\b", head) or \
            re.search(r"not (a )?remote|no remote|hybrid (role|position)|(role|position) is hybrid", body):
        return False
    return bool(job.get("remote")) or bool(re.search(r"\bremote\b|work from anywhere|fully distributed", head + " " + body))


GOOD_PLACES = ["us", "usa", "u.s", "united states", "uk", "united kingdom", "europe", "european", "eu", "emea",
               "worldwide", "anywhere", "global", "germany", "france", "netherlands", "ireland", "spain",
               "italy", "portugal", "austria", "belgium", "finland", "americas", "north america"]
OTHER_PLACES = ["india", "pakistan", "philippines", "latam", "latin america", "brazil", "argentina", "australia",
                "canada", "apac", "asia", "bangladesh", "mexico", "kenya", "south africa", "colombia", "egypt"]


def wrong_place(job):
    head = (job["title"] + " " + job["location"]).lower()
    if any_of(head, ["nigeria", "lagos", "abuja"]):
        return True
    return any_of(head, OTHER_PLACES) and not any_of(head, GOOD_PLACES)


def currency(job):
    """USD, GBP, EUR, OTHER, or None when no pay is listed."""
    pay = job.get("pay") or ""
    if not pay:  # only trust amounts written in the description, not stray words
        pay = " ".join(re.findall(r"(?:₦|₹|NGN|INR|AUD|CAD|A\$|C\$|£|€|\$|USD|GBP|EUR)\s?\d[\d,.]*k?", job["text"]))
    if re.search(r"₦|₹|NGN|INR|PKR|AUD|CAD|A\$|C\$|ZAR|BRL|R\$", pay):
        return "OTHER"
    for code, pattern in (("GBP", r"£|GBP"), ("EUR", r"€|EUR"), ("USD", r"\$|USD")):
        if re.search(pattern, pay):
            return code
    return "OTHER" if job.get("pay") and re.search(r"\b[A-Z]{3}\b", pay) else None


def eligibility(job):
    loc = job["location"].lower()
    text = (job["title"] + " " + loc + " " + job["text"]).lower()
    if re.search(r"(us|u\.s\.|usa|uk|eu)[ -](only|based)|must (be )?(based|located|reside|live) in|"
                 r"right to work|authori[sz]ed to work|work authori[sz]ation", text):
        return "RESTRICTED"
    if any_of(loc, ["worldwide", "anywhere", "global"]) or re.search(r"work from anywhere|remote[ ,(-]+(worldwide|anywhere)", text):
        return "OPEN"
    if any_of(loc, GOOD_PLACES):
        return "RESTRICTED"  # names a country or region
    return "CHECK"


def title_ok(title, cfg):
    t = title.lower()
    return (any(w in t for w in cfg["title_must_contain"]) and not any_of(t, cfg.get("title_exclude", []))
            and not re.search(r"\bintern(ship)?\b", t))


def evaluate(job, cfg):
    """The job ready for the dashboard, or None to skip it."""
    if not title_ok(job["title"], cfg):
        return None
    if not is_remote(job) or wrong_place(job):
        return None
    cur = currency(job)
    pts = score(job, cfg)
    if cur == "OTHER" or pts < cfg["min_score"]:
        return None
    every = " ".join((job["title"], job["text"], job.get("type") or "")).lower()
    return {
        "title": job["title"], "company": job["company"], "url": job["url"],
        "location": job["location"] or "Remote", "type": job.get("type") or "Not stated",
        "pay": job.get("pay") or (f"{cur} (see listing)" if cur else "PAY NOT LISTED"),
        "label": eligibility(job), "score": pts,
        "tags": [k for k, words in cfg["keywords"].items() if any_of(every, words)],
        "summary": job["text"] if len(job["text"]) <= 240 else job["text"][:240].rsplit(" ", 1)[0] + "…",
        "source": job.get("source") or job["company"], "source_url": job.get("source_url") or "",
        "posted": job.get("posted") or "",
    }
