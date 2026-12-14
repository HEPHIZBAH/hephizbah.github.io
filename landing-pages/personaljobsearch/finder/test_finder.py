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


def raw(title="WordPress Developer", loc="Worldwide", text="WordPress PHP remote", pay="", url="https://x.test/1",
        company="Acme", type=""):
    return sources.job(title, company, url, loc, text, False, pay, type, "Test", "https://x.test")


class Rules(unittest.TestCase):
    def check(self, **kw):
        return matcher.evaluate(raw(**kw), CFG)

    def test_worldwide_is_open(self):
        self.assertEqual(self.check()["label"], "OPEN")

    def test_us_only_is_restricted(self):
        self.assertEqual(self.check(loc="US only")["label"], "RESTRICTED")

    def test_unclear_is_check(self):
        self.assertEqual(self.check(loc="")["label"], "CHECK")

    def test_nigeria_and_other_regions_skipped(self):
        self.assertIsNone(self.check(loc="Lagos, Nigeria"))
        self.assertIsNone(self.check(loc="India"))

    def test_other_currencies_skipped(self):
        self.assertIsNone(self.check(pay="₦500,000"))
        self.assertIsNone(self.check(pay="AUD 90,000"))
        self.assertEqual(self.check(pay="USD 60,000")["pay"], "USD 60,000")

    def test_no_pay_is_labelled(self):
        self.assertEqual(self.check()["pay"], "PAY NOT LISTED")

    def test_hybrid_and_unrelated_skipped(self):
        self.assertIsNone(self.check(text="WordPress PHP. This is a hybrid role, some remote days"))
        self.assertIsNone(self.check(title="Marketing Manager"))

    def test_skill_counts_once(self):
        once = self.check(text="WordPress remote")["score"]
        many = self.check(text="WordPress WordPress WordPress remote")["score"]
        self.assertEqual(once, many)

    def test_other_stacks_skipped(self):
        self.assertIsNone(self.check(title="Senior .NET Developer", text="React JavaScript remote"))
        self.assertIsNone(self.check(title="Java Developer"))
        self.assertIsNotNone(self.check(title="JavaScript Developer"))

    def test_keyword_buttons(self):
        tags = self.check(text="Elementor and WooCommerce, remote", type="Contract")["tags"]
        self.assertEqual(tags, ["WordPress", "Elementor", "WooCommerce", "Contract"])


class Updates(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(collect, "DATA", Path(self.dir.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_no_repeats_and_dates_kept(self):
        t = collect.now()
        jobs = [raw(url="https://x.test/1?utm_source=a"), raw(url="https://x.test/1")]
        first, added = collect.merge([], jobs, CFG, t)
        self.assertEqual((len(first), added), (1, 1))
        later = t + timedelta(hours=3)
        second, added = collect.merge(first, [raw(url="https://other.test/9")], CFG, later)
        self.assertEqual((len(second), added), (1, 0))  # same company and title from another site
        self.assertEqual(second[0]["first_seen"], first[0]["first_seen"])

    def test_old_and_vanished_jobs_dropped(self):
        t = collect.now()
        first, _ = collect.merge([], [raw()], CFG, t)
        kept, _ = collect.merge(first, [], CFG, t + timedelta(days=2))
        gone, _ = collect.merge(first, [], CFG, t + timedelta(days=4))
        self.assertEqual((len(kept), len(gone)), (1, 0))

    def test_failed_sources_keep_old_data(self):
        with mock.patch.object(collect, "collect", return_value=([], [])):
            with self.assertRaises(SystemExit):
                collect.run()
        self.assertFalse((Path(self.dir.name) / "jobs.json").exists())

    def test_full_run_writes_files(self):
        found = [raw(url=f"https://x.test/{i}", title=f"Shopify Developer {i}",
                     company="Bright Digital Agency" if i == 0 else "Acme") for i in range(5)]
        with mock.patch.object(collect, "collect", return_value=(found, [{"name": "Test", "ok": 1, "failed": 0}])):
            collect.run()
        data = collect.read("jobs.json", {})
        self.assertEqual(len(data["jobs"]), 5)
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
                                  "currency": "USD", "pubDate": 1765000000}]}):
            j = sources.himalayas("wordpress")[0]
        self.assertEqual((j["location"], j["pay"]), ("Worldwide", "USD 50,000–70,000"))

    def test_remote_ok_skips_notice(self):
        with self.fake([{"legal": "notice"}, {"position": "WordPress Developer", "company": "B",
                                              "url": "https://r.test/1", "tags": ["php"]}]):
            self.assertEqual(len(sources.remote_ok()), 1)

    def test_jobicy(self):
        with self.fake({"jobs": [{"jobTitle": "Shopify Developer", "companyName": "C", "url": "https://j.test/1",
                                  "jobGeo": "USA", "jobType": ["Full-Time"]}]}):
            self.assertEqual(sources.jobicy("shopify")[0]["type"], "Full-Time")

    def test_wwr(self):
        rss = b"<rss><channel><item><title>Acme: Web Developer</title><link>https://w.test/1</link></item></channel></rss>"
        with self.fake(content=rss):
            self.assertEqual(sources.wwr("feed")[0]["company"], "Acme")


if __name__ == "__main__":
    unittest.main()
