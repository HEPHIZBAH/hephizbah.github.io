# My Job Finder

A private dashboard of remote web developer jobs, at
https://hephizbah.github.io/landing-pages/personaljobsearch/

The page is public to anyone with the link, but it isn't linked from the portfolio and asks search engines not to list it. It never shows your phone number, email or CV.

## How it works

1. Every 3 hours, GitHub runs `finder/collect.py` (schedule: `.github/workflows/update-jobs.yml` at the top of the repository).
2. It reads free job feeds and agency careers pages, keeps remote jobs that match your skills, and saves them to `data/jobs.json` and `data/agencies.json`.
3. The page reads those files. **Refresh** shows the newest list. It doesn't start a new search.

## Version 1 has

- Numbered job links, newest first, with keyword buttons (WordPress, Elementor, Divi, PHP, Laravel, React, Shopify, Webflow, WooCommerce, SEO, Maintenance, Contract)
- Search, a who-can-apply filter (OPEN, CHECK, RESTRICTED), best-match sorting and Hide opened
- NEW badges, pay where listed (USD, GBP or EUR only) and a match score
- Save jobs with ☆ (kept in this browser)
- Agencies tab: a watchlist plus agencies spotted in job ads
- Google tab: ready-made searches for jobs from the past week and for new agencies
- Sources: Remotive, We Work Remotely, Himalayas, Jobicy, Remote OK and agency careers pages

## Version 1 doesn't have

- Applying for jobs, or contacting agencies
- LinkedIn, Indeed or Google results inside the page (Google is links only)
- Adzuna (its free plan allows only 25 test calls)
- WhatsApp, Telegram or email alerts
- A Run now button (use Actions > Update job finder > Run workflow)
- Saved jobs across devices, or notes on jobs
- AI matching against your CV

## Changing things

- `finder/config.yaml`: job titles, skill points, minimum score, keyword buttons, sources
- `finder/agencies.yaml`: the agency watchlist. Only add a careers link after opening it yourself.

After editing on GitHub, commit. The next update uses the new settings.

## If the page says Delayed or Not updating

Open the repository's **Actions** tab and the latest **Update job finder** run. A source named after `skipped` failed this time; the others still ran. If every source fails, the run turns red and the page keeps the last good list.
