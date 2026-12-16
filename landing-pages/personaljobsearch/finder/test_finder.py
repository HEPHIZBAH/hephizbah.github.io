"""Checks the matching rules with made-up jobs. Run: python -m unittest -v test_finder"""
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import yaml

import collect
import matcher
import sources

CFG = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text(encoding="utf-8"))
NOW = collect.now()


def ago(hours):
    return (NOW - timedelta(hours=hours)).strftime(collect.FMT)


def raw(title="WordPress Developer", loc="Worldwide", text="WordPress and cPanel, remote", pay="",
        url="https://x.test/1", company="Acme", type="", posted=None, source="Test"):
    return sources.job(title, company, url, loc, text, False, pay, type, source, "https://x.test",
                       ago(2) if posted is None else posted)


class Titles(unittest.TestCase):
    def check(self, **kw):
        return matcher.evaluate(raw(**kw), CFG)

    def test_wanted_titles(self):
        for title in ["WordPress Developer", "Senior WordPress Engineer", "Shopify Developer", "Web Developer",
                      "Senior Website Developer", "Full Stack WordPress Developer", "PHP Developer",
                      "Frontend Developer", "Front-End Developer", "Elementor Expert", "Website Support Specialist",
                      "Webflow Developer", "HTML Email Developer", "Email Developer", "Klaviyo Email Specialist",
                      "Landing Page Developer", "Funnel Builder", "GoHighLevel Expert", "cPanel Administrator",
                      "Web Designer", "Website Manager", "Web Developer (AI-Led)"]:
            self.assertIsNotNone(self.check(title=title), title)

    def test_unwanted_titles(self):
        for title in ["React Developer", "WordPress / React Developer", "Full Stack Web Developer",
                      "Laravel Developer", "Senior .NET Developer", "Java Developer",
                      "Junior WordPress Developer", "Marketing Manager", "Software Engineer",
                      "Ecommerce Manager (Shopify, US Consulting Firm)", "Drupal Web Developer",
                      "Magento Developer", "Email Marketing Manager"]:
            self.assertIsNone(self.check(title=title), title)

    def test_plain_web_developer_needs_web_skills(self):
        self.assertIsNone(self.check(title="Web Developer", text="Remote, building internal tools"))
        self.assertIsNotNone(self.check(title="Web Developer", text="Remote. We build sites on WordPress"))

    def test_other_cms_skipped(self):
        self.assertIsNone(self.check(title="Web Developer", text="Remote. Drupal 10, PHP, HTML and CSS."))
        self.assertIsNotNone(self.check(title="Web Developer", text="Remote. Drupal and WordPress sites, PHP."))

    def test_frontend_built_on_react_skipped(self):
        self.assertIsNone(self.check(title="Frontend Developer", text="React, TypeScript, CSS. Remote."))
        self.assertIsNotNone(self.check(title="Frontend Developer", text="HTML, CSS and JavaScript for our WordPress sites. Remote."))
        self.assertIsNotNone(self.check(title="PHP Developer", text="PHP and MySQL, remote"))


class Rules(unittest.TestCase):
    def check(self, **kw):
        return matcher.evaluate(raw(**kw), CFG)

    def test_labels(self):
        self.assertEqual(self.check()["label"], "OPEN")
        self.assertEqual(self.check(loc="US only")["label"], "RESTRICTED")
        self.assertEqual(self.check(loc="")["label"], "CHECK")

    def test_who_can_apply(self):
        for loc in ["Anywhere in the World", "EMEA", "Africa", "Remote (Global)", "International"]:
            self.assertEqual(self.check(loc=loc)["label"], "OPEN", loc)
        for loc in ["United States", "Austin, TX", "Spain", "United Kingdom", "USA Only"]:
            self.assertEqual(self.check(loc=loc)["label"], "RESTRICTED", loc)
        for text in ["WordPress, remote. U.S. citizenship required.", "WordPress, remote. Must be based in the UK.",
                     "WordPress, remote. You must have the right to work in the UK.",
                     "WordPress, remote. Requires a Public Trust background check.",
                     "WordPress, remote contractor role open to people based in Latin America."]:
            self.assertEqual(self.check(loc="", text=text)["label"], "RESTRICTED", text)
        self.assertEqual(self.check(loc="", text="WordPress. Remote, work from anywhere.")["label"], "OPEN")
        self.assertEqual(self.check(loc="", text="WordPress, remote. Open to applicants in any country.")["label"], "OPEN")

    def test_eligibility_details_and_evidence(self):
        j = self.check(loc="Worldwide")
        self.assertEqual((j["eligibility"], j["evidence"]), ("worldwide", 'Location: "Worldwide"'))
        self.assertEqual(self.check(loc="EMEA")["eligibility"], "africa")
        self.assertEqual(self.check(loc="Remote (Nigeria, Kenya, Ghana)")["eligibility"], "nigeria")
        j = self.check(loc="", text="WordPress, remote. We welcome applicants from Nigeria and Ghana.")
        self.assertEqual(j["eligibility"], "nigeria")
        self.assertIn("Nigeria and Ghana", j["evidence"])
        j = self.check(loc="", text="WordPress, remote. You must be based in the UK.")
        self.assertEqual(j["eligibility"], "restricted")
        self.assertIn("must be based in the UK", j["evidence"])
        self.assertEqual(self.check(loc="")["eligibility"], "unclear")

    def test_categories_and_reasons(self):
        j = self.check(title="HTML Email Developer", text="Remote. Build Klaviyo and Mailchimp email templates in HTML and CSS.")
        self.assertIn("Email & funnels", j["categories"])
        self.assertTrue(any("Email & funnels" in r for r in j["match_reasons"]))
        j = self.check(title="Technical SEO Specialist", text="Remote. Core Web Vitals, schema markup and GTM on WordPress sites.")
        self.assertEqual(j["categories"][:2], ["WordPress", "Technical SEO"])
        j = self.check(title="White-label WordPress Developer", text="Remote. Overflow work for partner agencies.")
        self.assertIn("Agency & white-label", j["categories"])
        self.assertIn("Hosting & website management",
                      self.check(title="cPanel Administrator", text="Remote. cPanel, WHM, DNS and migrations for WordPress sites.")["categories"])
        self.assertGreater(self.check()["match_score"], self.check(loc="")["match_score"])

    def test_employment_and_seniority(self):
        self.assertEqual(self.check(type="Full Time")["employment"], "Full-time")
        self.assertEqual(self.check(type="Contractor")["employment"], "Contract")
        self.assertEqual(self.check(text="WordPress, remote, part-time, 20 hours a week")["employment"], "Part-time")
        self.assertEqual(self.check()["employment"], "Unclear")
        self.assertEqual(self.check(title="Senior WordPress Developer")["seniority"], "Senior")
        self.assertEqual(self.check(title="Lead Frontend Developer", text="Remote. HTML, CSS, WordPress.")["seniority"], "Lead")
        self.assertEqual(self.check()["seniority"], "Unclear")

    def test_pay_confidence(self):
        self.assertEqual((self.check(pay="USD 60,000")["pay_confidence"], self.check(pay="USD 60,000")["currency"]), ("stated", "USD"))
        self.assertEqual(self.check(text="WordPress, remote, $40/hour")["pay_confidence"], "mentioned in the ad")
        self.assertEqual(self.check()["pay_confidence"], "not stated")

    def test_nigeria_and_other_regions_skipped(self):
        self.assertIsNone(self.check(loc="Lagos, Nigeria"))
        self.assertIsNone(self.check(loc="India"))
        self.assertIsNone(self.check(loc="Latin America"))
        self.assertEqual(self.check(loc="EMEA, including Nigeria")["label"], "OPEN")

    def test_currencies(self):
        self.assertIsNone(self.check(pay="₦500,000"))
        self.assertIsNone(self.check(pay="INR 900,000"))
        self.assertEqual(self.check(pay="AUD 90,000")["pay"], "AUD 90,000")
        self.assertEqual(self.check(pay="£40,000")["pay"], "£40,000")
        self.assertEqual(self.check(pay="USD 60,000")["pay"], "USD 60,000")
        self.assertEqual(self.check()["pay"], "PAY NOT LISTED")

    def test_hybrid_skipped(self):
        self.assertIsNone(self.check(text="WordPress. This is a hybrid role, some remote days"))

    def test_skills_and_contract(self):
        j = self.check(title="WordPress Developer", text="WooCommerce sites, custom plugins, DNS and hosting, remote", type="Part-time")
        self.assertEqual(j["skills"], ["WordPress Developer", "WooCommerce", "Plugin Development", "Hosting & DNS"])
        self.assertTrue(j["contract"])

    def test_markets(self):
        self.assertEqual(self.check(loc="Worldwide")["markets"], ["Worldwide"])
        self.assertEqual(self.check(loc="Austin, TX")["markets"], ["US"])
        self.assertEqual(self.check(loc="London, UK")["markets"], ["UK"])
        self.assertEqual(self.check(loc="US or UK")["markets"], ["US", "UK"])
        self.assertEqual(self.check(loc="")["markets"], ["Unclear"])


class Dates(unittest.TestCase):
    def test_date_formats(self):
        self.assertEqual(sources.when("Mon, 14 Dec 2026 10:00:00 +0000"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("2026-12-14T11:00:00+01:00"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("2026-12-14 10:00:00"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when(1797242400), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when(1797242400000), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("not a date"), "")

    def test_only_last_30_days(self):
        jobs = collect.merge([], [raw(url="https://x.test/new", posted=ago(5)),
                                  raw(url="https://x.test/week", title="Shopify Developer", posted=ago(24 * 29)),
                                  raw(url="https://x.test/old", title="PHP Developer", posted=ago(24 * 31)),
                                  raw(url="https://x.test/undated", title="Web Developer", posted="")], CFG, NOW)
        self.assertEqual([j["url"] for j in jobs], ["https://x.test/new", "https://x.test/week"])

    def test_keeps_earliest_date_and_no_repeats(self):
        first = collect.merge([], [raw(posted=ago(5))], CFG, NOW)
        again = collect.merge(first, [raw(posted=ago(1)), raw(url="https://other.test/9", posted=ago(1))], CFG, NOW)
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["posted"], ago(5))

    def test_same_job_on_two_sites_shown_once(self):
        jobs = collect.merge([], [raw(url="https://a.test/1", source="Himalayas"),
                                  raw(url="https://b.test/2", source="Jobicy")], CFG, NOW)
        self.assertEqual(len(jobs), 1)
        self.assertEqual((jobs[0]["source"], jobs[0]["also_on"]), ("Himalayas", ["Jobicy"]))

    def test_careers_pages_without_dates(self):
        meta = {}
        old = [raw(url="https://a.test/1", posted="", source="Agency")]
        collect.date_undated(old, meta, NOW)
        self.assertEqual(old[0]["posted"], "")  # first check: treated as old
        later = NOW + timedelta(hours=3)
        again = [raw(url="https://a.test/1", posted="", source="Agency"),
                 raw(url="https://a.test/2", posted="", source="Agency")]
        collect.date_undated(again, meta, later)
        self.assertEqual([r["posted"] for r in again], ["", later.strftime(collect.FMT)])
        self.assertFalse(matcher.evaluate(again[1], CFG)["dated"])  # shown as "first seen", not "posted"


class Runs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(collect, "DATA", Path(self.dir.name))
        self.patch.start()
        self.links = mock.patch.object(collect, "check_link", return_value=("needs_checking", "not checked in tests"))
        self.links.start()
        self.addCleanup(self.links.stop)

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_failed_sources_keep_old_data(self):
        with mock.patch.object(collect, "collect", return_value=([], [])):
            with self.assertRaises(SystemExit):
                collect.run()
        self.assertFalse((Path(self.dir.name) / "jobs.json").exists())

    def test_full_run(self):
        found = [raw(url=f"https://x.test/{i}", title=f"Shopify Developer {i}", source="Himalayas",
                     company="Bright Digital Agency" if i == 0 else "Acme") for i in range(3)]
        report = [{"name": "Himalayas", "kind": "auto", "ok": 1, "failed": 0, "listings": 3, "checked_at": ago(0)}]
        with mock.patch.object(collect, "collect", return_value=(found, report)):
            collect.run()
        data = collect.read("jobs.json", {})
        self.assertEqual(len(data["jobs"]), 3)
        rows = {s["name"]: s for s in collect.read("sources.json", {})["sources"]}
        self.assertEqual(len([r for r in rows.values() if not r.get("extra")]), 41)
        self.assertFalse(rows["Indeed US"]["abroad"])  # local job sites are marked for the Search the web tab
        self.assertEqual(rows["Upwork"]["type"], "Freelance marketplace")
        self.assertEqual(rows["Himalayas"]["vacancies"], 3)
        self.assertNotIn("vacancies", rows["Indeed US"])  # search links are never counted
        self.assertEqual(rows["Indeed US"]["domains"], ["www.indeed.com"])
        self.assertEqual(collect.read("agencies.json", {})["found"][0]["name"], "Bright Digital Agency")


class Feeds(unittest.TestCase):
    """Reads made-up responses in each feed's format."""

    def fake(self, payload=None, content=b""):
        r = mock.Mock(content=content)
        r.json.return_value = payload
        return mock.patch.object(sources, "get", return_value=r)

    def test_himalayas(self):
        with self.fake({"jobs": [{"title": "Web Developer", "companyName": "A", "applicationLink": "https://h.test/1",
                                  "locationRestrictions": [], "minSalary": 50000, "maxSalary": 70000,
                                  "currency": "USD", "pubDate": 1797242400}]}):
            j = sources.himalayas("wordpress")[0]
        self.assertEqual((j["location"], j["pay"], j["posted"]), ("Worldwide", "USD 50,000–70,000", "2026-12-14T10:00:00Z"))

    def test_remote_ok_skips_notice(self):
        with self.fake([{"legal": "notice"}, {"position": "WordPress Developer", "company": "B",
                                              "url": "https://r.test/1", "date": "2026-12-14T10:00:00+00:00"}]):
            self.assertEqual(sources.remote_ok()[0]["posted"], "2026-12-14T10:00:00Z")

    def test_jobicy(self):
        with self.fake({"jobs": [{"jobTitle": "Shopify Developer", "companyName": "C", "url": "https://j.test/1",
                                  "jobGeo": "USA", "jobType": ["Full-Time"], "pubDate": "2026-12-14 10:00:00"}]}):
            self.assertEqual(sources.jobicy("shopify")[0]["type"], "Full-Time")

    def test_wwr(self):
        rss = (b"<rss><channel><item><title>Acme: Web Developer</title><link>https://w.test/1</link>"
               b"<pubDate>Mon, 14 Dec 2026 10:00:00 +0000</pubDate></item></channel></rss>")
        with self.fake(content=rss):
            self.assertEqual(sources.wwr("feed")[0]["posted"], "2026-12-14T10:00:00Z")


class Boards(unittest.TestCase):
    def test_boards_found_in_listings_are_remembered(self):
        r = raw(text='Apply at <a href="https://jobs.lever.co/brightco/abc">our site</a>, remote', company="BrightCo")
        self.assertEqual(r["boards"], ["lever:brightco"])
        meta = {}
        collect.remember_boards([r], [], [], meta, NOW)
        self.assertIn("lever:brightco", meta["boards"])
        names = [name for name, kind, _ in collect.tasks(CFG, [], [], meta, NOW) if kind == "board"]
        self.assertEqual(names, ["BrightCo"])

    def test_failing_board_dropped_after_three_tries(self):
        meta = {"boards": {"lever:gone": {"company": "Gone", "fails": 2, "last_found": ago(1)}}}
        collect.remember_boards([], [{"name": "Gone", "kind": "board", "ok": 0, "failed": 1}], [], meta, NOW)
        self.assertEqual(meta["boards"], {})

    def test_smartrecruiters(self):
        r = mock.Mock()
        r.json.return_value = {"content": [{"id": "77", "name": "WordPress Developer", "releasedDate": "2026-12-14T10:00:00.000Z",
                                             "location": {"city": "London", "country": "gb", "remote": True},
                                             "company": {"name": "Acme Ltd"}}]}
        with mock.patch.object(sources, "get", return_value=r):
            j = sources.board("smartrecruiters:acme", "Acme")[0]
        self.assertEqual((j["url"], j["ats"], j["posted"]), ("https://jobs.smartrecruiters.com/acme/77", "smartrecruiters", "2026-12-14T10:00:00Z"))


class NewSources(unittest.TestCase):
    def fake(self, payload=None, content=b""):
        r = mock.Mock(content=content)
        r.json.return_value = payload
        return mock.patch.object(sources, "get", return_value=r)

    def test_wordpress_jobs_board(self):
        rss = ("<rss xmlns:content='http://purl.org/rss/1.0/modules/content/'><channel>"
               "<item><title>Need help moving my site to new hosting</title><link>https://wp.test/1</link>"
               "<category>Migration</category><pubDate>Mon, 14 Dec 2026 10:00:00 +0000</pubDate>"
               "<content:encoded>Move a WooCommerce site and DNS. Work from anywhere.</content:encoded></item>"
               "<item><title>Blog writer</title><link>https://wp.test/2</link><category>Writing</category></item>"
               "<item><title>React developer for headless site</title><link>https://wp.test/3</link>"
               "<category>Development</category><content:encoded>Remote</content:encoded></item>"
               "</channel></rss>").encode()
        with self.fake(content=rss):
            got = sources.wordpress_jobs()
        self.assertEqual(len(got), 2)  # the writing job is skipped
        kept = [matcher.evaluate(g, CFG) for g in got]
        self.assertIsNotNone(kept[0])   # any WordPress job title is fine here...
        self.assertEqual(kept[0]["label"], "OPEN")
        self.assertIsNone(kept[1])      # ...except unwanted ones like React

    def test_unknown_company_not_merged(self):
        a = dict(raw(url="https://wp.test/1", company="Not stated"))
        b = dict(raw(url="https://wp.test/2", company="Not stated"))
        self.assertEqual(len(collect.merge([], [a, b], CFG, NOW)), 2)

    def test_working_nomads(self):
        with self.fake([{"title": "WordPress Developer", "company_name": "D", "url": "https://n.test/1",
                         "category_name": "Development", "tags": "wordpress,php", "location": "Anywhere",
                         "pub_date": "2026-12-14T05:00:00-05:00"},
                        {"title": "Sales Lead", "category_name": "Sales", "url": "https://n.test/2"}]):
            got = sources.working_nomads()
        self.assertEqual([g["posted"] for g in got], ["2026-12-14T10:00:00Z"])

    def test_reed(self):
        self.assertEqual(sources.when("14/12/2026"), "2026-12-14T00:00:00Z")
        r = mock.Mock()
        r.json.return_value = {"results": [{"jobTitle": "WordPress Developer", "employerName": "E", "locationName": "Leeds",
                                            "jobUrl": "https://reed.test/1", "date": "14/12/2026", "minimumSalary": 40000,
                                            "jobDescription": "WordPress, fully remote"}]}
        with mock.patch.dict("os.environ", {"REED_API_KEY": "k"}), mock.patch.object(sources.requests, "get", return_value=r):
            j = sources.reed("wordpress developer")[0]
        self.assertEqual((j["location"], j["pay"]), ("Leeds, UK", "GBP 40,000"))
        self.assertEqual(matcher.evaluate(j, CFG)["label"], "RESTRICTED")

    def test_himalayas_country_and_pages(self):
        page = {"jobs": [{"title": "WordPress Developer", "companyName": "H", "applicationLink": f"https://himalayas.app/companies/h/jobs/{i}",
                          "locationRestrictions": [], "description": "WordPress", "pubDate": 1797242400} for i in range(20)]}
        calls = []
        def fake(url, params=None, **kw):
            calls.append(params)
            r = mock.Mock(status_code=200)
            r.json.return_value = page if params["page"] == 1 else {"jobs": []}
            return r
        with mock.patch.object(sources.requests, "get", side_effect=fake):
            got = sources.himalayas("wordpress", "NG", 2)
        self.assertEqual((len(got), calls[0]["country"], [c["page"] for c in calls]), (20, "NG", [1, 2]))
        self.assertEqual(got[0]["location"], "Worldwide")

    def test_links_verified(self):
        jobs = [{"url": f"https://himalayas.app/companies/a/jobs/{k}", "title": k, "company": "A"} for k in ("x", "y", "z")]
        jobs += [{"url": "https://site.test/open", "title": "open", "company": "S"},
                 {"url": "https://site.test/filled", "title": "filled", "company": "S"},
                 {"url": "https://site.test/gone", "title": "gone", "company": "S"},
                 {"url": "https://blocked.test/1", "title": "blocked", "company": "B"}]
        codes = {"x": 410, "y": 200, "z": 404, "open": 200, "filled": 200, "gone": 404}
        def fake(url, **kw):
            if "blocked.test" in url:
                return mock.Mock(status_code=403, text="")
            k = url.rsplit("/", 1)[1]
            return mock.Mock(status_code=codes[k], text="<p>This position has been filled.</p>" if k == "filled" else "<p>Apply</p>")
        with mock.patch.object(sources.requests, "get", side_effect=fake), mock.patch.object(sources, "allowed", return_value=True):
            out = collect.verify_links([dict(j) for j in jobs], NOW)
        got = {j["title"]: j["verification"] for j in out}
        self.assertEqual(got, {"x": "expired", "y": "verified", "z": "expired", "open": "verified", "filled": "expired",
                               "gone": "expired", "blocked": "needs_checking"})  # a blocked site is never "expired"
        self.assertEqual(out[1]["status_history"][-1]["status"], "verified")
        with mock.patch.object(sources.requests, "get", side_effect=fake), mock.patch.object(sources, "allowed", return_value=False):
            self.assertEqual(collect.verify_links([dict(jobs[3])], NOW)[0]["verification"], "needs_checking")

    def test_himalayas_404s_not_trusted_when_most_fail(self):
        jobs = [{"url": f"https://himalayas.app/companies/a/jobs/{k}", "title": k, "company": "A"} for k in ("x", "y", "z")]
        codes = {"x": 410, "y": 404, "z": 404}
        with mock.patch.object(sources.requests, "get", side_effect=lambda url, **kw: mock.Mock(status_code=codes[url.rsplit("/", 1)[1]])):
            got = {j["title"]: j["verification"] for j in collect.verify_links(jobs, NOW)}
        self.assertEqual(got, {"x": "expired", "y": "needs_checking", "z": "needs_checking"})

if __name__ == "__main__":
    unittest.main()
