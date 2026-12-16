"""Checks the agency checker with made-up pages. Run: python -m unittest -v test_agency_monitor"""
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import agency_monitor as m
import sources

NOW = m.now()
HOME = """<html><head><title>Bright Agency | WordPress websites</title>
<meta name="description" content="A Bristol WordPress agency."></head><body>
<a href="/services/web-design/">Web Design</a><a href="/blog/we-are-hiring-tips/">Blog</a>
<a href="/careers/">Careers</a></body></html>"""
CAREERS = """<html><body><h1>Join us</h1><a href="/services/seo/">SEO</a>
<a href="/careers/senior-wordpress-developer/">Senior WordPress Developer</a>
<a href="/careers/account-manager/">Account Manager</a>
<a href="/careers/">Careers</a></body></html>"""


def resp(text, url):
    return mock.Mock(text=text, url=url, status_code=200)


class Names(unittest.TestCase):
    def test_name_checks(self):
        self.assertTrue(m.name_matches("Human Made", "Human Made: Enterprise WordPress"))
        self.assertTrue(m.name_matches("HUEMOR", "Huemor | Web Design Agency"))
        self.assertTrue(m.name_matches("10 Degrees", "10 Degrees - WordPress Agency Newcastle"))
        self.assertTrue(m.name_matches("Atomic Smash", "", "", "", "https://atomicsmash.co.uk/"))
        self.assertFalse(m.name_matches("10up", "Fueled | Digital Product Agency", "", "", "https://fueled.com/"))

    def test_seed_is_read_from_the_page_data(self):
        seed = m.load_seed()
        self.assertEqual(len(seed), 40)
        self.assertEqual(seed[0]["name"], "rtCamp")


class Careers(unittest.TestCase):
    def test_finds_linked_careers_page_and_reads_roles(self):
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(m, "try_page", return_value=(True, "https://bright.test/careers/")), \
             mock.patch.object(m, "filled", return_value=False), \
             mock.patch.object(sources, "get", side_effect=[resp(HOME, "https://bright.test/"),
                                                             resp(CAREERS, "https://bright.test/careers/")]):
            res, found = m.check_agency({"name": "Bright Agency", "website": "https://bright.test/"}, NOW)
        self.assertTrue(res["site_ok"] and res["name_confirmed"])
        self.assertEqual((res["careers_url"], res["careers_found"]), ("https://bright.test/careers/", "linked from the homepage"))
        self.assertEqual([f["title"] for f in found], ["Senior WordPress Developer", "Account Manager"])  # menu links ignored
        self.assertEqual(res["hiring_status"], "Hiring a WordPress or web role")
        self.assertEqual(m.keywords("Senior WordPress Developer"), ["WordPress"])

    def test_no_careers_page_leaves_it_empty(self):
        home = "<html><title>Quiet Agency</title><a href='/about/'>About</a></html>"
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(m, "try_page", return_value=(False, "")), \
             mock.patch.object(sources, "get", return_value=resp(home, "https://quiet.test/")):
            res, found = m.check_agency({"name": "Quiet Agency", "website": "https://quiet.test/"}, NOW)
        self.assertEqual((res["careers_url"], res["hiring_status"], found), ("", "No careers page found", []))

    def test_robots_refusal_is_respected(self):
        with mock.patch.object(sources, "allowed", return_value=False), mock.patch.object(sources, "get") as get:
            res, _ = m.check_agency({"name": "Private", "website": "https://private.test/"}, NOW)
        get.assert_not_called()
        self.assertIn("robots.txt", res["note"])

    def test_employer_job_board_is_read_through_its_feed(self):
        page = "<a href='https://jobs.lever.co/bright/123'>WordPress Developer</a>"
        board = [sources.job("WordPress Developer", "Bright", "https://jobs.lever.co/bright/123", posted="2026-12-14T10:00:00Z")]
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(sources, "get", return_value=resp(page, "https://bright.test/careers/")), \
             mock.patch.dict(sources.BOARDS, {"lever": lambda slug, name, url: board}):
            found, how = m.read_careers({"name": "Bright"}, "https://bright.test/careers/")
        self.assertEqual((how, found[0]["sourceType"], found[0]["datePosted"]), ("lever", "Lever", "2026-12-14T10:00:00Z"))

    def test_website_that_moved_is_reported(self):
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(m, "try_page", return_value=(False, "")), \
             mock.patch.object(sources, "get", return_value=resp("<title>Fueled</title>", "https://fueled.com/")):
            res, _ = m.check_agency({"name": "10up", "website": "https://10up.com/"}, NOW)
        self.assertFalse(res["name_confirmed"])
        self.assertIn("fueled.com", res["note"])


class Signals(unittest.TestCase):
    def test_homepage_signals(self):
        html = ("<html><head><meta name='generator' content='WordPress 6.7'><link href='/wp-content/themes/x/style.css'></head>"
                "<body>We build WordPress and WooCommerce sites with Elementor. White-label development for agencies. "
                "Website care plans from £99. Shopify too.</body></html>")
        s = m.signals(html)
        self.assertTrue(s["wordpress_site"])
        self.assertEqual(s["tech"], ["WordPress", "Elementor", "WooCommerce", "Shopify"])
        self.assertEqual(s["services"], ["White-label work", "Maintenance or care plans", "Partners with agencies"])

    def test_no_signals_on_a_plain_page(self):
        s = m.signals("<html><body>We are a creative studio in Leeds.</body></html>")
        self.assertEqual(s, {"wordpress_site": False, "tech": [], "services": []})

    def test_signals_saved_with_the_check(self):
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(m, "try_page", return_value=(False, "")), \
             mock.patch.object(sources, "get", return_value=resp("<title>Bright</title><p>WordPress maintenance plans</p>", "https://bright.test/")):
            res, _ = m.check_agency({"name": "Bright", "website": "https://bright.test/"}, NOW)
        self.assertEqual(res["signals"]["services"], ["Maintenance or care plans"])
        self.assertEqual(res["hiring_status"], "No careers page found")  # signals never change the hiring status


class Titles(unittest.TestCase):
    def test_tidy_titles(self):
        for raw, want in [("Mid-level WordPress Developer More Info", "Mid-level WordPress Developer"),
                          ("Digital designer Digital designer", "Digital designer"),
                          ("Open Web Developer (AI-Led) Full Time", "Web Developer (AI-Led)"),
                          ("Senior Project Manager ↗", "Senior Project Manager"),
                          ("Senior Project Manager Project Management ↗", "Senior Project Manager"),
                          ("Head of Design", "Head of Design"),
                          ("WordPress Developer", "WordPress Developer")]:
            self.assertEqual(m.tidy_title(raw), want)

    def test_filled_roles_skipped(self):
        def page(url, **kw):
            text = "<p>This opportunity is now filled.</p>" if "account" in url else "<p>Apply now</p>"
            return mock.Mock(text=text, status_code=200)
        with mock.patch.object(sources, "allowed", return_value=True), \
             mock.patch.object(sources, "get", return_value=resp(CAREERS, "https://bright.test/careers/")), \
             mock.patch.object(m.requests, "get", side_effect=page):
            found, how = m.read_careers({"name": "Bright Agency"}, "https://bright.test/careers/")
        self.assertEqual([f["title"] for f in found], ["Senior WordPress Developer"])

    def test_portfolio_page_is_not_a_careers_page(self):
        home = "<a href='/portfolio/job-board-direct/'>Job Board Direct</a>"
        with mock.patch.object(m, "try_page", return_value=(False, "")):
            self.assertEqual(m.find_careers("https://cude.test/", home), ("", ""))


class Vacancies(unittest.TestCase):
    A = [{"id": "bright", "name": "Bright Agency", "country": "UK"}]
    RES = {"bright": {"site_ok": True, "careers_url": "https://bright.test/careers/"}}

    def job(self, title="WordPress Developer", url="https://bright.test/careers/wp/", src="Careers page"):
        return {"title": title, "applicationUrl": url, "sourceType": src, "jobType": "", "location": "", "datePosted": None}

    def test_first_seen_kept_and_gone_jobs_marked(self):
        first = m.merge_vacancies([], self.A, self.RES, {"bright": [self.job()]}, NOW)
        self.assertEqual((len(first), first[0]["status"], first[0]["keywords"]), (1, "Listed", ["WordPress"]))
        later = NOW + timedelta(days=1)
        again = m.merge_vacancies(first, self.A, self.RES, {"bright": [self.job()]}, later)
        self.assertEqual(again[0]["firstSeen"], first[0]["firstSeen"])
        gone = m.merge_vacancies(first, self.A, self.RES, {"bright": []}, later)
        self.assertEqual(gone[0]["status"], "No longer listed")
        dropped = m.merge_vacancies(first, self.A, self.RES, {"bright": []}, NOW + timedelta(days=31))
        self.assertEqual(dropped, [])

    def test_old_listings_dropped(self):
        old = dict(self.job(), datePosted="2023-03-03T00:00:00Z")
        self.assertEqual(m.merge_vacancies([], self.A, self.RES, {"bright": [old]}, NOW), [])
        kept = m.merge_vacancies([], self.A, self.RES, {"bright": [self.job()]}, NOW)
        stale = [dict(kept[0], datePosted="2023-03-03T00:00:00Z")]
        self.assertEqual(m.merge_vacancies(stale, self.A, self.RES, {"bright": []}, NOW), [])

    def test_failed_check_keeps_jobs_as_they_were(self):
        first = m.merge_vacancies([], self.A, self.RES, {"bright": [self.job()]}, NOW)
        kept = m.merge_vacancies(first, self.A, {"bright": {"site_ok": False}}, {"bright": []}, NOW + timedelta(days=1))
        self.assertEqual(kept[0]["status"], "Listed")

    def test_same_job_from_two_places_shown_once(self):
        both = [self.job(), self.job(url="https://weworkremotely.com/x", src="Job board (We Work Remotely)")]
        out = m.merge_vacancies([], self.A, self.RES, {"bright": both}, NOW)
        self.assertEqual((len(out), out[0]["alsoOn"]), (1, ["Job board (We Work Remotely)"]))

    def test_job_finder_jobs_matched_to_agencies(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "jobs.json"
            f.write_text(json.dumps({"jobs": [{"title": "Shopify Developer", "company": "Bright Agency Ltd", "url": "https://w.test/1", "source": "Himalayas"},
                                              {"title": "PHP Developer", "company": "Other Co", "url": "https://w.test/2", "source": "Jobicy"}]}))
            with mock.patch.object(m, "JOBS", f):
                got = m.from_job_finder(self.A)
        self.assertEqual([j["title"] for j in got["bright"]], ["Shopify Developer"])


class LongLists(unittest.TestCase):
    def test_shared_list_added_without_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "agency-list.json"
            f.write_text(json.dumps({"agencies": [
                {"id": "new-one", "name": "New One", "website": "https://newone.test/"},
                {"id": "rtcamp-copy", "name": "rtCamp again", "website": "https://www.rtcamp.com/"},
                {"id": "no-site", "name": "No Site"}]}))
            with mock.patch.object(m, "SHARED_FILE", f):
                got = m.load_shared(f)
                with mock.patch.object(m, "load_shared", return_value=got):
                    every = m.load_agencies()
        self.assertEqual([a["id"] for a in got], ["new-one", "rtcamp-copy"])
        self.assertEqual(len(every), 41)  # 40 starting agencies + the new one; the rtCamp copy is skipped
        self.assertEqual(every[-1]["id"], "new-one")

    def test_batches_start_with_never_checked(self):
        agencies = [{"id": f"a{i}"} for i in range(5)]
        previous = {"a0": {"checked_at": "2026-12-15T00:00:00Z"}, "a1": {"checked_at": "2026-12-10T00:00:00Z"},
                    "a2": {"checked_at": "2026-12-16T00:00:00Z"}}
        self.assertEqual([a["id"] for a in m.pick_batch(agencies, previous, 4)], ["a3", "a4", "a1", "a0"])

    def test_unchecked_agencies_keep_their_vacancies(self):
        A = [{"id": "bright", "name": "Bright Agency", "country": "UK"}]
        res = {"bright": {"site_ok": True, "careers_url": "https://bright.test/careers/"}}
        job = {"title": "WordPress Developer", "applicationUrl": "https://bright.test/careers/wp/", "sourceType": "Careers page",
               "jobType": "", "location": "", "datePosted": None}
        first = m.merge_vacancies([], A, res, {"bright": [job]}, NOW)
        later = m.merge_vacancies(first, A, res, {}, NOW + timedelta(days=1), checked=set())
        self.assertEqual(later[0]["status"], "Listed")
        removed = m.merge_vacancies(first, [], res, {}, NOW + timedelta(days=1), checked=set())
        self.assertEqual(removed, [])  # agency no longer in the list


class Runs(unittest.TestCase):
    def test_site_down_today_keeps_last_good_result(self):
        seed = [{"id": "bright", "name": "Bright", "website": "https://bright.test/", "country": "UK"}]
        good = {"checked_at": "2026-12-13T05:41:00Z", "site_ok": True, "name_confirmed": True, "careers_url": "https://bright.test/careers/",
                "careers_found": "linked from the homepage", "hiring_status": "Hiring a WordPress or web role", "listings": 1, "note": ""}
        old_vac = m.merge_vacancies([], seed, {"bright": good}, {"bright": [{"title": "WordPress Developer", "applicationUrl": "https://bright.test/careers/wp/",
                                     "sourceType": "Careers page", "jobType": "", "location": "", "datePosted": None}]}, NOW - timedelta(days=1))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "agency-status.json"
            out.write_text(json.dumps({"agencies": {"bright": good}, "vacancies": old_vac}))
            down = dict(good, site_ok=False, careers_url="", hiring_status="Couldn't check", checked_at=m.stamp(NOW))
            other = {"checked_at": m.stamp(NOW), "site_ok": True, "name_confirmed": True, "careers_url": "", "careers_found": "",
                     "hiring_status": "No careers page found", "listings": 0, "note": ""}
            seed2 = seed + [{"id": "other", "name": "Other", "website": "https://other.test/", "country": "US"}]
            with mock.patch.object(m, "OUT", out), mock.patch.object(m, "JOBS", Path(d) / "none.json"), \
                 mock.patch.object(m, "load_agencies", return_value=seed2), \
                 mock.patch.object(m, "check_agency", side_effect=lambda a, t: (down, []) if a["id"] == "bright" else (other, [])), \
                 mock.patch.object(m.time, "sleep") as pause:
                m.run()
            data = json.loads(out.read_text())
        self.assertEqual(data["agencies"]["bright"]["careers_url"], "https://bright.test/careers/")
        self.assertIn("showing the check from 2026-12-13", data["agencies"]["bright"]["note"])
        self.assertEqual(data["vacancies"][0]["status"], "Listed")  # not marked gone just because the site was down
        pause.assert_called_with(m.PAUSE_SECONDS)  # a pause after each agency's site


if __name__ == "__main__":
    unittest.main()
