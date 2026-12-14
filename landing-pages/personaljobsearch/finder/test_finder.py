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
                      "Senior Website Developer", "Full Stack WordPress Developer"]:
            self.assertIsNotNone(self.check(title=title), title)

    def test_unwanted_titles(self):
        for title in ["React Developer", "WordPress / React Developer", "Full Stack Web Developer",
                      "Front-End Web Developer", "Laravel Developer", "Senior .NET Developer", "Java Developer",
                      "Junior WordPress Developer", "Marketing Manager", "Software Engineer"]:
            self.assertIsNone(self.check(title=title), title)

    def test_plain_web_developer_needs_wordpress_or_shopify(self):
        self.assertIsNone(self.check(title="Web Developer", text="Remote, building internal tools"))
        self.assertIsNotNone(self.check(title="Web Developer", text="Remote. We build sites on WordPress"))


class Rules(unittest.TestCase):
    def check(self, **kw):
        return matcher.evaluate(raw(**kw), CFG)

    def test_labels(self):
        self.assertEqual(self.check()["label"], "OPEN")
        self.assertEqual(self.check(loc="US only")["label"], "RESTRICTED")
        self.assertEqual(self.check(loc="")["label"], "CHECK")

    def test_nigeria_and_other_regions_skipped(self):
        self.assertIsNone(self.check(loc="Lagos, Nigeria"))
        self.assertIsNone(self.check(loc="India"))

    def test_currencies(self):
        self.assertIsNone(self.check(pay="₦500,000"))
        self.assertIsNone(self.check(pay="AUD 90,000"))
        self.assertEqual(self.check(pay="USD 60,000")["pay"], "USD 60,000")
        self.assertEqual(self.check()["pay"], "PAY NOT LISTED")

    def test_hybrid_skipped(self):
        self.assertIsNone(self.check(text="WordPress. This is a hybrid role, some remote days"))

    def test_keyword_buttons(self):
        tags = self.check(text="WooCommerce sites, DNS and hosting, remote", type="Part-time")["tags"]
        self.assertEqual(tags, ["WordPress", "Hosting & DNS", "Part-time & contract"])


class Dates(unittest.TestCase):
    def test_date_formats(self):
        self.assertEqual(sources.when("Mon, 14 Dec 2026 10:00:00 +0000"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("2026-12-14T11:00:00+01:00"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("2026-12-14 10:00:00"), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when(1797242400), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when(1797242400000), "2026-12-14T10:00:00Z")
        self.assertEqual(sources.when("not a date"), "")

    def test_only_last_24_hours(self):
        jobs = collect.merge([], [raw(url="https://x.test/new", posted=ago(5)),
                                  raw(url="https://x.test/old", title="Shopify Developer", posted=ago(30)),
                                  raw(url="https://x.test/undated", title="Web Developer", posted="")], CFG, NOW)
        self.assertEqual([j["url"] for j in jobs], ["https://x.test/new"])

    def test_keeps_earliest_date_and_no_repeats(self):
        first = collect.merge([], [raw(posted=ago(5))], CFG, NOW)
        again = collect.merge(first, [raw(posted=ago(1)), raw(url="https://other.test/9", posted=ago(1))], CFG, NOW)
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["posted"], ago(5))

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


class Runs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(collect, "DATA", Path(self.dir.name))
        self.patch.start()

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
        report = [{"name": "Himalayas", "kind": "board", "ok": 1, "failed": 0, "listings": 3}]
        with mock.patch.object(collect, "collect", return_value=(found, report)):
            collect.run()
        data = collect.read("jobs.json", {})
        self.assertEqual(len(data["jobs"]), 3)
        self.assertEqual(data["meta"]["sources"][0]["on_page"], 3)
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


if __name__ == "__main__":
    unittest.main()
