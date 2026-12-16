# My Job Finder

A private dashboard of remote web developer jobs, at
https://hephizbah.github.io/landing-pages/personaljobsearch/

The page is public to anyone with the link, but it isn't linked from the portfolio and asks search engines not to list it. It never shows your phone number, email or CV.

## How it works

1. **Refresh** on the page starts `finder/collect.py` on GitHub (workflow `.github/workflows/update-jobs.yml`) and shows the new list when it finishes, usually in 2 to 3 minutes. This needs a fine-grained GitHub key with **Actions: Read and write** on this repository only, pasted once per device under **Search settings**; it's kept in that browser only. Without a key, Refresh just reloads the last list. Refresh also starts the agency check. There are no timers: searches run only when you press Refresh (or **Run workflow** under Actions).
2. It reads the job boards that allow automatic collection, agency careers pages and employer job boards, keeps remote jobs in your five skill groups (WordPress; Shopify and Webflow; email templates, landing pages and funnels; frontend and web; hosting, cPanel and domains) posted in the last 30 days, skips jobs based in Nigeria or paid in naira or other local currencies, labels who can apply, and saves them to `data/jobs.json`, `data/sources.json` and `data/agencies.json`.
3. The page reads those files.

## Tabs

- **Jobs:** collected vacancies only, numbered. By default it shows only jobs **open to you**: every job except ones limited to named countries, citizens, security clearance or "right to work in". Each card shows:
  - **Who can apply:** Worldwide, Africa / EMEA, Nigeria eligible, Unclear (the ad doesn't say) or Limited to named countries, with the ad's own words or location the label rests on. A job is never labelled worldwide or Nigeria eligible without that evidence.
  - Pay (or "Pay in USD mentioned, amount not stated"), job type (full-time, part-time, contract, freelance), seniority, categories (WordPress, Frontend & web, Email & funnels, Hosting & website management, Agency & white-label, Technical SEO), and markets.
  - **Link check:** each Refresh opens up to 80 job links (newest first, each at most once every 20 hours). *Link checked* means the page opened and doesn't say it's filled. *Needs checking* means the site blocked or didn't answer the check, or doesn't allow automatic checks, so open it yourself. *Expired* means the page is gone or says the job is filled or closed; expired jobs are hidden unless you choose to see them. Himalayas jobs are checked with Himalayas' own job status address.
  - **Match score and reasons:** a simple score out of 100 (title match, skills in the ad, who can apply, pay stated), with the reasons listed under "why this job".
  - Posted and collected dates, the source, and "also on" when the same job is on two sites.

  Filters: a search box (title, company, location), who can apply, category, job type (or part-time, contract and freelance together), seniority, pay stated or not, market, posted within 24 hours, 3, 7, 14 or 30 days, link check, skills, newest or best match first, and grouping by source. *Clear filters* puts them back to the defaults. After a Refresh, the summary says how many jobs are new, how many duplicates were merged, how many links still need checking by hand and how many closed jobs were hidden.
- **Search the web:** Google `site:` links (and the site's own search for Indeed, LinkedIn and Upwork) for every source, past week by default. US and UK job sites, whose remote jobs are almost always for people living there, are hidden unless you tick *Include US and UK job sites*. Links are built from the skills and market you pick. These are links, not vacancies, and are never counted.
- **Sources:** every source, how it's read, and what happened at its last check.
- **Saved:** jobs you starred, kept in this browser.

## Sources (`finder/sources.yaml`)

- **Collected automatically:** WordPress Jobs, We Work Remotely, Remotive, Himalayas, Remote OK, Working Nomads, plus Jobicy as an extra.
- **Himalayas** asks only for jobs open to people living in Nigeria (worldwide jobs included), two pages per search. Himalayas jobs that close are removed at the next search.
- **Reed:** UK jobs, so search links only now. To turn its free API back on, add `reed_queries` in `config.yaml` and a `REED_API_KEY` secret.
- **Employer job boards:** Greenhouse, Lever, Ashby, Workable and SmartRecruiters are read for agencies in `finder/agencies.yaml`, and for any company whose board link turns up in a collected job. Those are remembered and checked each run.
- **Search links only:** the rest, including LinkedIn, Upwork, Contra, Indeed and Glassdoor, which don't allow automatic collection.

Dates: job boards give a posting date. Careers pages don't, so a job there counts from when it first appears and is shown as "First seen". Himalayas dates a listing by its last update, which is usually the posting date.

## Not included

- Applying for jobs, or contacting agencies
- Reading LinkedIn, Indeed or Google results automatically
- Alerts by WhatsApp, Telegram or email

## Changing things

- `finder/config.yaml`: wanted and unwanted job titles, how many days to keep, skill filters, feed settings
- `finder/sources.yaml`: the source list, its search domains and site search links
- `finder/agencies.yaml`: the agency watchlist. Only add a careers link after opening it yourself.

After editing on GitHub, commit. The next update uses the new settings.

## If the page says Delayed or Not updating

Open the repository's **Actions** tab and the latest **Update job finder** run. A source named after `skipped` failed this time; the others still ran. If every source fails, the run turns red and the page keeps the last good list.

# Agency Finder

A separate page, `agencies.html` (switch between the two with **Jobs | Agencies** at the top of either page).

**Stage 1 (live):** overview, a directory of 40 starting agencies (20 US, 20 UK) with search, country, category and specialisation filters, cards or a table, details, add, edit and delete, saved agencies, backup and restore (JSON), and CSV export.

- **Your data stays in this browser** (keys starting `af1:`). It isn't synced to other devices and is never saved to GitHub. Use Settings > Download backup to keep a copy or move it.
- **The 40 starting agencies are research targets.** Their categories and specialisations are suggestions until checked. Careers pages, contacts and locations are left empty rather than guessed; each card has a Google link to find them.
- Code: `agency/agency-data.js` (the 40 agencies and lists), `agency/agency-storage.js`, `agency/agency-search.js`, `agency/agencies.js`, `agency/agencies.css`.

**Stage 2 (live):** an agency check (`finder/agency_monitor.py`, `.github/workflows/agency-monitor.yml`, started alongside the Job Finder's Refresh) opens each agency's website if robots.txt allows, confirms the agency's name appears there, looks for a careers page (linked from the homepage, or at a common address such as /careers, kept only if it loads and talks about jobs), and reads it: through an employer job board's public feed where there is one, otherwise the job links on the page. It also matches jobs the Job Finder collected from these agencies. Results go to `data/agency-status.json`.

The Vacancies tab keeps three kinds apart: **Collected automatically**, **Added by you** (saved in your browser and included in backups), and **Search shortcuts** (seven Google `site:` searches per agency plus any of 15 role titles, never counted as vacancies). A job that disappears from a careers page is marked "No longer listed" and dropped after 30 days. A job whose own page says it's filled or closed is skipped, and listings posted more than 120 days ago are dropped. Agencies you add in the browser aren't part of the daily check.

**Stage 3 (live):** the Opportunities tab tracks possible business separately from vacancies.

- **Your pipeline:** opportunities you add, as either a *Developer partnership* (no job ad: an agency that might outsource work to you) or *Advertised contract work* (needs a link to the ad). Each has a type (white-label, subcontracting, overflow, maintenance contract, Elementor builds, PHP troubleshooting, migrations and more), technologies, description, value, status (New prospect to Won, Lost or Not suitable), next action and date. Overdue next actions are flagged. Saved in your browser and included in backups.
- **Potential agency clients:** every agency, sorted by evidence the daily check read from its own homepage: whether the site runs on WordPress, which tools it mentions, and services such as white-label work, care plans, freelancers, agency partnerships, outsourcing or migrations. These signals never mark an agency as hiring. Each has Google searches of its own site for the same signals.
- **Find more:** Google searches for agencies that outsource WordPress work, for anywhere, the US or the UK.

**Stage 4 (live):** the Outreach tab. Nothing is ever sent from the page.

- **Contacts:** agency, person, job title, email, LinkedIn, contact page, method, date first contacted, message sent, reply date and notes, follow-up date and count, and status (13 statuses, from Not contacted to Partnership established). Filters: contacted this week, awaiting response, follow-up due, interested, and no response after 14 days. "Log a follow-up sent" and "Mark as replied" update the dates for you. Each agency's outreach status follows its latest contact, and the Overview counts follow-ups due and positive responses from these records.
- **Email templates** (`agency/agency-templates.js`): applying for a role, a white-label or partnership pitch, maintenance and overflow support, a polite follow-up, and a short LinkedIn note. They fill in the contact's first name, the agency, the role, your name and portfolio link. Copy them, or open them as a draft in your own email app. "I've sent this" updates the contact.
- Contacts stay in this browser, are never published, and are included in backups. Settings > Export outreach (CSV) gives a spreadsheet copy.

**Stage 5 (live):** a reminder on the Overview when you have your own work here but no recent backup; restore shows what a backup holds before replacing anything; a "What's saved where" table in Settings; CSV exports for agencies, outreach and opportunities; a vacancy you added that the daily check later collects is shown and counted once; adding the same contact twice asks first; the daily check pauses between sites.

**Bulk upload (live):** Settings > *Add many agencies at once* takes a CSV or JSON file of any size (tested with 1,000 rows).

- An agency already in your list (same website, ignoring `www.` and http/https) is never added twice, and duplicates inside the file count once. Rows without a usable website are skipped and listed by row number.
- Columns: `name`, `website` (required), `country`, `location`, `category`, `specialisations` (separate with `;`), `careersUrl`, `contactUrl`, `linkedinUrl`, `notes`. Common alternatives ("Agency name", "URL", "Services") work too. JSON can be a list or `{"agencies": [...]}`. *Download a CSV template* gives the layout.
- Imported categories are marked "suggested" until you check them, since AI-made lists can be wrong.
- **Shared list** (`data/agency-list.json`): *Download the shared list*, then upload it to `landing-pages/personaljobsearch/data/` on GitHub. Agencies in it are added to every browser that opens the page and are part of the agency check. It holds public business details only (no notes or outreach).
- **Long lists:** each agency check covers up to 150 agencies, six sites at a time, starting with ones never checked and then the ones checked longest ago. Others keep their last result, so 1,000 agencies are covered after about 7 refreshes.
- The directory shows 60 agencies at a time (*Show 60 more*), and the country filter lists every country in your list.

## Acceptance tests (14 Dec 2026)

| # | Spec test | Result |
|---|---|---|
| 1 | Existing Job Finder still works | Pass. Only change: the Jobs / Agencies switch |
| 2 | Agency Finder opens through its own link | Pass |
| 3 | All 40 seed records load | Pass (20 US, 20 UK) |
| 4 | All agency domains checked | Pass. 36 opened; Freshy, CreativeWeb and ClarityDX refuse automatic checks; Atomic Smash blocked the check |
| 5 | Unverified links not marked verified | Pass. Names confirmed on each site; moved sites flagged |
| 6-8 | Country, category and keyword filters | Pass |
| 9-10 | Google and careers links | Pass. Careers links only when the page loaded |
| 11 | Vacancies distinct from search shortcuts | Pass |
| 12 | Duplicate vacancies handled | Pass |
| 13-14 | Save, add and edit agencies | Pass |
| 15-16 | Outreach persists; follow-up dates | Pass |
| 17 | Export and import | Pass |
| 18 | Mobile layout | Pass at 390px |
| 19 | No private keys exposed | Pass. The only key (Reed, optional) lives in GitHub Secrets |
| 20 | Nothing existing broken | Pass |

Checks: 131 browser checks across the five stages and 45 Python tests (`python -m unittest test_finder test_agency_monitor` in `finder/`).
