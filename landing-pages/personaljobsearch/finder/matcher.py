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
    """Skips jobs based in a Nigerian city (local jobs, usually paid in naira) and jobs only for other regions.
    A remote job open to Nigeria (for example "Remote (Nigeria, Kenya, Ghana)" or "EMEA") is kept;
    the currency check then drops it if the pay is in naira."""
    head = (job["title"] + " " + job["location"]).lower()
    international = INTERNATIONAL + ["emea", "africa", "europe", "united states", "united kingdom", "usa", "uk"]
    if any_of(head, ["lagos", "abuja", "port harcourt", "ibadan", "onsite", "on-site"]) and any_of(head, ["nigeria", "lagos", "abuja"]):
        return not any_of(head, international)
    if any_of(head, ["nigeria", "africa", "emea"]):
        return False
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


OPEN_TEXT = (r"work from anywhere|remote[ ,(-]+(?:worldwide|anywhere|global)|hire (?:from )?anywhere|"
             r"open to (?:candidates|applicants) (?:from )?(?:anywhere|worldwide|all over)|any country|all countries|"
             r"location[- ]independent")


def snippet(text, m, width=70):
    """The words around a match, to show as evidence."""
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    out = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("…" if a else "") + out + ("…" if b < len(text) else "")


def eligibility_info(job):
    """(label, detail, evidence) about who can apply.
    label:  OPEN (people abroad can apply), RESTRICTED (named countries only) or CHECK (the ad doesn't say).
    detail: worldwide, africa, nigeria, restricted or unclear.
    evidence: the ad's own words (or the location field) the decision rests on."""
    loc_raw = job["location"] or ""
    loc = loc_raw.lower()
    raw = job["title"] + " | " + loc_raw + " | " + (job["text"] or "")
    text = raw.lower()
    m = re.search(RESTRICTED_TEXT, text)
    if m:
        return "RESTRICTED", "restricted", "Ad says: " + snippet(raw, m)
    if any_of(loc, ["nigeria"]):
        return "OPEN", "nigeria", f'Location: "{loc_raw}"'
    m = re.search(r"\bnigeria\b", text)
    if m and (any_of(loc, INTERNATIONAL + OPEN_REGIONS) or not loc):
        return "OPEN", "nigeria", "Ad says: " + snippet(raw, m)
    if any_of(loc, ["africa", "emea"]):
        return "OPEN", "africa", f'Location: "{loc_raw}"'
    if any_of(loc, INTERNATIONAL + OPEN_REGIONS):
        return "OPEN", "worldwide", f'Location: "{loc_raw}"'
    m = re.search(OPEN_TEXT, text)
    if m:
        return "OPEN", "worldwide", "Ad says: " + snippet(raw, m)
    if any_of(loc, GOOD_PLACES) or any_of(loc, OTHER_PLACES) or re.search(r",\s*[A-Z]{2}\b", loc_raw):
        return "RESTRICTED", "restricted", f'Location: "{loc_raw}"'  # names a country, region or US state
    return "CHECK", "unclear", (f'Location: "{loc_raw}". ' if loc_raw else "") + "The ad doesn't say who can apply."


def eligibility(job):
    return eligibility_info(job)[0]


def categories(job, cfg, every):
    """The spec's job categories this job fits, with the words that put it there."""
    title = job["title"].lower()
    out, why = [], []
    for name, rule in (cfg.get("categories") or {}).items():
        hit_t = [w for w in rule.get("title", []) if has(title, w)]
        hit_a = [w for w in rule.get("ad", []) if has(every, w)]
        if hit_t or (job.get("wordpress_board") and name == "WordPress") or len(set(hit_a)) >= rule.get("min_ad", 1):
            out.append(name)
            why.append(f"{name}: " + (f"title has \"{hit_t[0]}\"" if hit_t else "listed on a WordPress job board" if not hit_a
                                      else "ad mentions " + ", ".join(sorted(set(hit_a))[:4])))
    return out, why


def employment(job, every):
    t = ((job.get("type") or "") + " " + job["title"]).lower()
    for label, words in (("Freelance", ["freelance", "freelancer", "project-based", "per project"]),
                         ("Contract", ["contract", "contractor", "temporary", "temp"]),
                         ("Part-time", ["part-time", "part time", "parttime"]),
                         ("Full-time", ["full-time", "full time", "fulltime", "permanent"])):
        if any_of(t, words):
            return label
    for label, words in (("Part-time", ["part-time", "part time"]), ("Contract", ["contract role", "contract position", "independent contractor"]),
                         ("Freelance", ["freelance"]), ("Full-time", ["full-time", "full time"])):
        if any_of(every, words):
            return label
    return "Unclear"


def seniority(job):
    t = job["title"].lower()
    for label, words in (("Lead", ["lead", "principal", "head of", "staff", "architect"]), ("Senior", ["senior", "sr", "sr."]),
                         ("Mid-level", ["mid-level", "mid level", "intermediate", "mid"]), ("Junior", ["junior", "jr", "entry level", "entry-level"])):
        if any_of(t, words):
            return label
    return "Unclear"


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
    label, detail, evidence = eligibility_info(job)
    skills = [name for name, rule in cfg["skills"].items()
              if any_of(every, rule.get("any", [])) or any_of(title, rule.get("title", []))]
    cats, cat_why = categories(job, cfg, every)
    pay_stated = bool(job.get("pay"))
    # A simple, explainable score out of 100
    score = (45 if not general else 30) + min(len(skills), 5) * 5 + \
        {"nigeria": 20, "worldwide": 20, "africa": 18, "unclear": 8, "restricted": 0}[detail] + (5 if pay_stated or cur else 0)
    reasons = (["Title matches your skills directly" if not general else "General web title, and the ad mentions your tools"]
               + cat_why + ([f"Skills in the ad: {', '.join(skills[:6])}"] if skills else [])
               + [{"nigeria": "Says people in Nigeria can apply", "worldwide": "Open to applicants worldwide",
                   "africa": "Open to applicants in Africa / EMEA", "unclear": "Doesn't say who can apply",
                   "restricted": "Limited to named countries"}[detail]]
               + ([f"Pay in {cur}" + (" stated" if pay_stated else " mentioned in the ad")] if cur else ["Pay not stated"]))
    return {
        "title": job["title"], "company": job["company"], "url": job["url"],
        "location": job["location"] or "Remote", "type": job.get("type") or "Not stated",
        "pay": job.get("pay") or (f"{cur} (see listing)" if cur else "PAY NOT LISTED"),
        "label": label, "eligibility": detail, "evidence": evidence, "markets": markets(job, label), "skills": skills,
        "categories": cats, "employment": employment(job, every), "seniority": seniority(job),
        "currency": cur or "", "pay_confidence": "stated" if pay_stated else "mentioned in the ad" if cur else "not stated",
        "match_score": min(score, 100), "match_reasons": reasons,
        "contract": any_of(every, cfg["contract_words"]),
        "summary": job["text"] if len(job["text"]) <= 240 else job["text"][:240].rsplit(" ", 1)[0] + "…",
        "source": job.get("source") or job["company"], "source_url": job.get("source_url") or "",
        "ats": job.get("ats") or "",
        "posted": job.get("posted") or "", "dated": bool(job.get("posted")) and not job.get("first_seen_date"),
        "wordpress_board": bool(job.get("wordpress_board")),
    }
