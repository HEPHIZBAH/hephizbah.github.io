# My Job Finder

A private dashboard of remote web developer jobs, at
https://hephizbah.github.io/landing-pages/personaljobsearch/

The page is public to anyone with the link, but it isn't linked from the portfolio and asks search engines not to list it. It never shows your phone number, email or CV.

## How it works

1. Every 3 hours, GitHub runs `finder/collect.py` (schedule: `.github/workflows/update-jobs.yml` at the top of the repository).
2. It reads free job feeds and agency careers pages, keeps remote jobs that match your skills, and saves them to `data/jobs.json` and `data/agencies.json`.
3. The page reads those files. **Refresh** shows the newest list. It doesn't start a new search.

## What it shows

- Only WordPress, Shopify and web developer jobs (no React, Laravel, full-stack or junior roles)
- Only jobs posted in the last 24 hours (`max_age_hours` in `finder/config.yaml`)
- Buttons: WordPress, Shopify, Hosting & DNS, Part-time & contract, plus an "open to applicants anywhere" filter
- A Sources tab listing every job board and careers page checked, and whether the last check worked
- Save jobs with ☆ (kept in this browser)

Careers pages don't show dates, so a job there counts as posted when it first appears on the page.
Himalayas dates a listing by its last update, which is usually, but not always, the posting date.

## Sources

Read automatically: WordPress Jobs (jobs.wordpress.net), We Work Remotely, Working Nomads, Himalayas, Jobicy, Remote OK, Remotive, the agency careers pages in `finder/agencies.yaml`, and Reed once a key is added.

**Turning on Reed:** sign up for a free key at https://www.reed.co.uk/developers/jobseeker, then add it on GitHub under Settings > Secrets and variables > Actions as `REED_API_KEY`.

LinkedIn, Indeed, Glassdoor and similar sites don't allow automatic collection. The Sources tab has Google links for them instead.

## Not included

- Applying for jobs, or contacting agencies
- LinkedIn, Indeed or Google results inside the page (Google is links only)
- Alerts by WhatsApp, Telegram or email

## Changing things

- `finder/config.yaml`: wanted and unwanted job titles, how recent a job must be, buttons, sources
- `finder/agencies.yaml`: the agency watchlist. Only add a careers link after opening it yourself.

After editing on GitHub, commit. The next update uses the new settings.

## If the page says Delayed or Not updating

Open the repository's **Actions** tab and the latest **Update job finder** run. A source named after `skipped` failed this time; the others still ran. If every source fails, the run turns red and the page keeps the last good list.
