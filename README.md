# hephizbah.github.io

Portfolio of **Joy Udoh**, Senior Web Developer. Live at https://hephizbah.github.io/

Plain HTML, CSS and JavaScript with no build step and no dependencies, hosted on GitHub Pages.

## What is where

| Path | What it is |
| --- | --- |
| `index.html` | Home page: intro, selected work, experience, stack, contact |
| `work/` | Every project, filterable by employer and platform, with a detail panel per site. Data lives in `assets/js/projects.js` |
| `wordpress/` | WordPress lab. Opens a live WordPress dashboard through WordPress Playground |
| `wordpress/src/themes/joy-studio/` | Joy Studio block theme |
| `wordpress/src/plugins/joy-site-care/` | Site Care Toolkit plugin |
| `wordpress/src/plugins/joy-projects/` | Project Showcase plugin |
| `wordpress/downloads/` | Installable zips of the theme and plugins |
| `wordpress/blueprint.json` | Playground blueprint (dashboard). `blueprint-site.json` opens the front end instead |
| `landing-pages/` | Six landing page templates and a gallery page |
| `assets/` | Shared CSS, JS, self-hosted fonts and images |

## Updating

**Add a project:** add an object to `assets/js/projects.js` and a screenshot to `assets/img/work/` (WebP, 1200px wide works well). If the site has a full-page screenshot, set `full` and it will scroll on hover.

**Mark a site offline:** set `status: 'offline'`. The card keeps the screenshot and drops the link.

**Change the WordPress lab:** edit files under `wordpress/src/`, then regenerate `blueprint.json`, `blueprint-site.json` and the zips with `python3 tools/build_wp.py`. The blueprint writes every theme and plugin file directly, so it does not depend on any other host.

## Credits

Fonts are self-hosted under the SIL Open Font License: Bricolage Grotesque and Public Sans for the main site, and the families listed in each landing template. Client sites are shown as examples of my work and belong to their owners. Brands in the landing templates and the WordPress demo are fictional.
