"""Decides which jobs to keep, and labels them."""
import re

PLATFORM = ("wordpress", "woocommerce", "shopify", "elementor", "divi")


def has(text, term):
    return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text) is not None


def any_of(text, terms):
    return any(has(text, t) for t in terms)


def title_ok(title, cfg):
    """WordPress, Shopify, PHP, frontend or plain web developer titles only."""
    t = title.lower()
    if any_of(t, cfg["title_exclude"]):
        return False
    if any_of(t, cfg["core_titles"]):
        return any_of(t, cfg["role_words"])
    return any_of(t, cfg["general_titles"]) and not any_of(t, cfg["general_exclude"])


def keep_title(job, cfg):
    if job.get("wordpress_board"):  # every listing there is WordPress work
        return not any_of(job["title"].lower(), cfg["title_exclude"])
    return title_ok(job["title"], cfg)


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
    """Jobs based in Nigeria (usually paid in naira) and jobs only for other regions are skipped.
    A Nigeria mention is fine when the job is open internationally (for example "EMEA, incl. Nigeria")."""
    head = (job["title"] + " " + job["location"]).lower()
    if any_of(head, ["nigeria", "lagos", "abuja"]):
        return not any_of(head, INTERNATIONAL + ["emea", "africa", "europe", "united states", "united kingdom", "usa", "uk"])
    return any_of(head, OTHER_PLACES) and not any_of(head, GOOD_PLACES + INTERNATIONAL)


# Pay in these is fine ("foreign currency"). Anything else, such as naira or rupees, is skipped.
STRONG = (("GBP", r"£|GBP"), ("EUR", r"€|EUR"), ("AUD", r"AUD|A\$"), ("CAD", r"CAD|C\$"), ("CHF", r"CHF"),
          ("NZD", r"NZD"), ("SGD", r"SGD"), ("AED", r"AED"), ("SEK", r"SEK"), ("NOK", r"NOK"), ("DKK", r"DKK"),
          ("USD", r"\$|USD"))
WEAK = r"₦|₹|₱|NGN|INR|PKR|ZAR|BRL|R\$|KES|GHS|EGP|PHP\s?\d|IDR|BDT|VND"


def currency(job):
    """The pay currency (USD, GBP, EUR, AUD, CAD and so on), OTHER for local currencies, or None when no pay is listed."""
    pay = job.get("pay") or ""
    if not pay:  # only trust amounts written in the description, not stray words
        pay = " ".join(re.findall(r"(?:₦|₹|₱|NGN|INR|AUD|CAD|CHF|NZD|SGD|AED|A\$|C\$|£|€|\$|USD|GBP|EUR)\s?\d[\d,.]*k?", job["text"]))
    if re.search(WEAK, pay):
        return "OTHER"
    for code, pattern in STRONG:
        if re.search(pattern, pay):
            return code
    return "OTHER" if job.get("pay") and re.search(r"\b[A-Z]{3}\b", pay) else None


# Words that mean people outside the US, UK and Europe can apply
INTERNATIONAL = ["worldwide", "anywhere", "global", "globally", "international", "any country", "all countries",
                 "any location", "location independent", "work from anywhere"]
OPEN_REGIONS = ["emea", "africa", "nigeria", "gmt+1", "utc+1", "wat"]
RESTRICTED_TEXT = (
    r"\b(?:us|u\.s\.|usa|united states|uk|united kingdom|eu|canada|canadian|american|british)[ -]"
    r"(?:only|based|residents?|citizens?(?:hip)?)\b"
    r"|must (?:be )?(?:based|located|resid(?:e|ing)|liv(?:e|ing)) in"
    r"|(?:currently )?resid(?:e|ing|ents?) (?:in|of) the (?:us|u\.s\.|united states|uk|united kingdom)"
    r"|within the (?:us|u\.s\.|usa|united states|uk|united kingdom|continental us)\b"
    r"|right to work in|authori[sz]ed to work|work authori[sz]ation|eligible to work in|legally (?:able|eligible) to work"
    r"|security clearance|public trust|\bus citizen|u\.s\. citizen|citizenship (?:is )?required|green card"
    r"|(?:only )?open (?:only )?to (?:candidates|applicants|people|those|contractors|residents)"
    r" (?:who are )?(?:based |located |living |residing )?in (?!any\b|all\b|most\b)"
    r"|(?:based|located|living) in (?:latin america|latam|south america|the americas|north america|canada|australia|india|the philippines)"
    r"|no (?:visa )?sponsorship.{0,40}(?:us|uk)\b|not open to (?:international|candidates outside)"
)


def eligibility(job):
    """OPEN: people abroad can apply. RESTRICTED: limited to named countries. CHECK: the ad doesn't say."""
    loc = job["location"].lower()
    text = (job["title"] + " " + loc + " " + job["text"]).lower()
    if re.search(RESTRICTED_TEXT, text):
        return "RESTRICTED"
    if any_of(loc, INTERNATIONAL + OPEN_REGIONS) or any_of(text, ["any country", "all countries", "location independent"]) or re.search(
            r"work from anywhere|remote[ ,(-]+(?:worldwide|anywhere|global)|hire (?:from )?anywhere|"
            r"open to (?:candidates|applicants) (?:from )?(?:anywhere|worldwide|all over)", text):
        return "OPEN"
    if any_of(loc, GOOD_PLACES) or any_of(loc, OTHER_PLACES) or re.search(r",\s*[A-Z]{2}\b", job["location"]):
        return "RESTRICTED"  # names a country, region or US state
    return "CHECK"


US_STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC "
             "ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
UK_PLACES = ["uk", "united kingdom", "england", "scotland", "wales", "britain", "london", "manchester", "birmingham",
             "leeds", "bristol", "glasgow", "edinburgh", "belfast"]
EU_PLACES = ["europe", "european", "eu", "emea", "germany", "france", "netherlands", "ireland", "spain", "italy",
             "portugal", "austria", "belgium", "finland", "poland", "sweden", "denmark", "greece", "estonia"]


def markets(job, label):
    """Where the listing says the work is: US, UK, Europe, Worldwide, or Unclear."""
    raw = job["location"]
    loc = raw.lower()
    out = []
    if label == "OPEN" or any_of(loc, ["worldwide", "anywhere", "global"]):
        out.append("Worldwide")
    if any_of(loc, ["us", "usa", "u.s", "united states", "america", "americas", "north america"]) or \
            re.search(r",\s*(" + "|".join(US_STATES) + r")\b", raw):
        out.append("US")
    if any_of(loc, UK_PLACES):
        out.append("UK")
    if any_of(loc, EU_PLACES):
        out.append("Europe")
    return out or ["Unclear"]


def evaluate(job, cfg):
    """The job ready for the dashboard, or None to skip it."""
    if not keep_title(job, cfg):
        return None
    title = job["title"].lower()
    every = " ".join((job["title"], job["text"], job.get("type") or "")).lower()
    general = not job.get("wordpress_board") and not any_of(title, cfg["core_titles"])
    if general:
        if not any_of(every, cfg["general_must_mention"]):
            return None
        if any_of(every, cfg["frameworks"]) and not any_of(every, cfg["platform_words"]):
            return None  # e.g. a frontend job built around React
    if not is_remote(job) or wrong_place(job):
        return None
    cur = currency(job)
    if cur == "OTHER":
        return None
    label = eligibility(job)
    skills = [name for name, rule in cfg["skills"].items()
              if any_of(every, rule.get("any", [])) or any_of(title, rule.get("title", []))]
    return {
        "title": job["title"], "company": job["company"], "url": job["url"],
        "location": job["location"] or "Remote", "type": job.get("type") or "Not stated",
        "pay": job.get("pay") or (f"{cur} (see listing)" if cur else "PAY NOT LISTED"),
        "label": label, "markets": markets(job, label), "skills": skills,
        "contract": any_of(every, cfg["contract_words"]),
        "summary": job["text"] if len(job["text"]) <= 240 else job["text"][:240].rsplit(" ", 1)[0] + "…",
        "source": job.get("source") or job["company"], "source_url": job.get("source_url") or "",
        "ats": job.get("ats") or "",
        "posted": job.get("posted") or "", "dated": bool(job.get("posted")) and not job.get("first_seen_date"),
        "wordpress_board": bool(job.get("wordpress_board")),
    }
