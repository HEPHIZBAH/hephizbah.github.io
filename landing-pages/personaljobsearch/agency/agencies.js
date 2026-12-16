/* Agency Finder: page logic.
 * Stage 1: overview, directory, details, add and edit, saved, settings.
 * Stage 2: results of the agency check (data/agency-status.json), the Vacancies tab with three separate kinds:
 *   collected automatically, added by you, and search shortcuts (links only, never counted).
 */
(() => {
  "use strict";
  const D = window.AF_DATA, S = window.AFStore, F = window.AFSearch, I = window.AFImport;
  const RAW = "https://raw.githubusercontent.com/HEPHIZBAH/hephizbah.github.io/HEAD/landing-pages/personaljobsearch/data/";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isUrl = (u) => /^https?:\/\/[^\s.]+\.[^\s]+$/i.test(u || "");
  const safe = (u) => (isUrl(u) ? esc(u) : "#");
  const ext = (u, text, title) => `<a href="${safe(u)}" target="_blank" rel="noopener noreferrer"${title ? ` title="${esc(title)}"` : ""}>${esc(text)}</a>`;
  const COUNTRY = { US: "United States", UK: "United Kingdom", Other: "Other" };
  const PAGE = 60;  // agencies shown at a time in the directory
  const POSITIVE = ["Responded", "Interested", "Opportunity discussed", "Partnership established"];
  const ROLE_TAGS = ["WordPress", "Elementor", "Divi", "WooCommerce", "PHP", "Frontend", "Web Developer", "Website Designer", "Maintenance", "Support", "Plugin", "Technical SEO"];
  const day = 864e5;

  const canSave = S.available();
  let agencies = S.loadAgencies();
  let manual = S.loadVacancies();
  let check = null;  // data/agency-status.json, from the agency check
  const ui = S.get("ui", {});
  const state = { tab: ui.tab || "overview", q: "", country: ui.country || "", category: ui.category || "", spec: ui.spec || "",
    hiring: "", savedOnly: false, view: ui.view || "cards", limit: PAGE,
    kind: ui.kind || "collected", vCountry: "", vRole: "", vMine: true, vGone: false, sCountry: "", sRole: "", sQ: "" };
  let current = null, currentVac = null;

  const persist = () => { if (!S.saveAgencies(agencies)) toast("Couldn't save. This browser isn't allowing storage."); };
  const persistVac = () => { if (!S.saveVacancies(manual)) toast("Couldn't save. This browser isn't allowing storage."); };
  const keepUi = () => S.set("ui", { tab: state.tab, country: state.country, category: state.category, spec: state.spec, view: state.view, kind: state.kind });
  function toast(msg) {
    const t = $("toast"); t.textContent = msg; t.hidden = false;
    clearTimeout(toast.timer); toast.timer = setTimeout(() => { t.hidden = true; }, 3200);
  }
  const byId = (id) => agencies.find((a) => a.id === id);
  function ago(iso) {
    if (!iso) return "";
    const mins = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
    if (mins < 60) return mins <= 1 ? "just now" : mins + " min ago";
    const h = Math.round(mins / 60);
    return h < 48 ? h + (h === 1 ? " hour ago" : " hours ago") : Math.round(h / 24) + " days ago";
  }
  const dateOnly = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "");

  // ---- What the agency check found, merged with your own record (your entries always win) ----
  const auto = (a) => (check && check.agencies && check.agencies[a.id]) || null;
  function careersOf(a) {
    if (isUrl(a.careersUrl)) return { url: a.careersUrl, how: "" };
    const r = auto(a);
    return r && isUrl(r.careers_url) ? { url: r.careers_url, how: "found automatically (" + r.careers_found + ")" } : null;
  }
  function hiringOf(a) {
    const r = auto(a);
    if (r && r.hiring_status) return r.hiring_status;
    return a.hiringStatus || "Not checked yet";
  }
  const collected = () => (check && Array.isArray(check.vacancies) ? check.vacancies : []);
  const allVacancies = () => collected().concat(manual);
  const isMine = (v) => (v.keywords || []).length > 0;
  const normUrl = (u) => String(u || "").toLowerCase().replace(/[?#].*$/, "").replace(/\/+$/, "");
  /* A vacancy you added that the agency check has since collected too: shown once, counted once */
  const alsoCollected = (v) => v.collected === "manual" && collected().some((c) => normUrl(c.applicationUrl) === normUrl(v.applicationUrl) ||
    (c.agencyId === v.agencyId && c.title.toLowerCase() === String(v.title).toLowerCase()));
  const isNew = (v) => v.status !== "No longer listed" && !alsoCollected(v) && Date.now() - new Date(v.firstSeen) <= 7 * day;

  // ---- Loading the agency check ----
  async function fetchJson(base, name) {
    const r = await fetch(base + name + "?t=" + Date.now(), { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }
  async function loadCheck() {
    const got = await Promise.allSettled([fetchJson("data/", "agency-status.json"), fetchJson(RAW, "agency-status.json")]);
    const ok = got.filter((g) => g.status === "fulfilled").map((g) => g.value);
    check = ok.sort((a, b) => String(b.generated_at || "").localeCompare(String(a.generated_at || "")))[0] || null;
    render();
  }

  // ---- Overview ----
  function renderOverview() {
    const n = (f) => agencies.filter(f).length;
    const cards = [
      [agencies.length, "Total agencies"],
      [n((a) => a.country === "US"), "US agencies"],
      [n((a) => a.country === "UK"), "UK agencies"],
      [new Set(agencies.map((a) => a.country).filter(Boolean)).size, "Countries"],
      [n((a) => careersOf(a)), "Careers pages available"],
      [check || manual.length ? allVacancies().filter((v) => isNew(v) && isMine(v)).length : "—", "New developer vacancies", check ? "Web and WordPress roles first seen in the last 7 days" : "Waiting for the first agency check"],
      [n((a) => a.outreachStatus === "Ready to contact"), "Agencies to contact"],
      [outreach ? outreach.dueCount() : 0, "Follow-ups due", "From your outreach contacts"],
      [n((a) => POSITIVE.includes(a.outreachStatus)), "Positive responses"],
    ];
    $("stats").innerHTML = cards.map(([v, l, s]) => `<div class="stat"><b>${esc(v)}</b><span>${esc(l)}</span>${s ? `<small>${esc(s)}</small>` : ""}</div>`).join("");
    const byYou = n((a) => a.verified);
    $("checkState").textContent = check
      ? `Agency check, last run ${ago(check.generated_at)}: ${check.summary.agencies_checked} websites opened, ${check.summary.names_confirmed} agency names confirmed on their own site, ${check.summary.careers_pages} careers pages found.${check.summary.never_checked ? ` ${check.summary.never_checked} of ${check.summary.agencies_total} agencies haven't been checked yet; each Refresh checks up to 150.` : ""} You've checked ${byYou} yourself.`
      : `The agency check hasn't run yet, so nothing has been confirmed automatically. You've checked ${byYou} of ${agencies.length} agencies yourself.`;
  }

  // ---- Directory ----
  function hiringMatch(a) {
    const h = hiringOf(a);
    switch (state.hiring) {
      case "wp": return h === "Hiring a WordPress or web role";
      case "any": return /^Hiring/.test(h);
      case "careers": return !!careersOf(a);
      case "none": return h === "No careers page found";
      case "unchecked": return !auto(a) && !a.verified;
      default: return true;
    }
  }
  function matches(a) {
    const q = state.q.trim().toLowerCase();
    return (!state.country || a.country === state.country) && (!state.category || a.category === state.category) &&
      (!state.spec || (a.specialisations || []).includes(state.spec)) && (!state.savedOnly || a.saved) && hiringMatch(a) &&
      (!q || [a.name, a.website, a.category, a.location, a.notes, (a.specialisations || []).join(" ")].join(" ").toLowerCase().includes(q));
  }

  function badges(a) {
    const r = auto(a), h = hiringOf(a), out = [];
    if (a.verified) out.push(`<span class="b ok">Checked by you${a.lastChecked ? " " + esc(dateOnly(a.lastChecked)) : ""}</span>`);
    if (r && r.name_confirmed) out.push(`<span class="b ok" title="The agency's name appears on its website">Website confirmed</span>`);
    else if (r && r.site_ok) out.push(`<span class="b warn" title="${esc(r.note || "The name wasn't found on the page")}">Website needs a look</span>`);
    out.push(`<span class="b${/^Hiring a/.test(h) ? " ok" : /Couldn't/.test(h) ? " warn" : ""}">${esc(h)}</span>`);
    return out.join("");
  }
  function careersLink(a) {
    const c = careersOf(a);
    return c ? ext(c.url, "Careers page", c.how || "") : ext(F.findCareers(a), "Find careers page");
  }
  const saveBtn = (a) => `<button class="save" type="button" data-save="${esc(a.id)}" aria-pressed="${!!a.saved}" aria-label="${a.saved ? "Remove from saved" : "Save"}: ${esc(a.name)}">${a.saved ? "★" : "☆"}</button>`;

  function card(a) {
    const host = F.host(a.website);
    const tags = (a.specialisations || []).map((s) => `<span class="b info">${esc(s)}</span>`).join("");
    const cat = a.category ? esc(a.category) + (a.suggested && !a.verified ? " (suggested)" : "") : "Not categorised";
    const open = collected().filter((v) => v.agencyId === a.id && v.status === "Listed").length;
    return `<li class="card">
      <div class="card-head"><div><h3 class="name">${esc(a.name)}</h3>
        <div class="meta">${esc(COUNTRY[a.country] || a.country || "")} · ${cat}</div></div>${saveBtn(a)}</div>
      <div class="meta">${host ? ext(a.website, host) : ext(F.findWebsite(a.name), "Find website")}</div>
      ${tags ? `<div class="tags">${tags}</div>` : ""}
      <div class="tags">${badges(a)}${open ? `<span class="b info">${open} ${open === 1 ? "vacancy" : "vacancies"} listed</span>` : ""}${a.outreachStatus && a.outreachStatus !== "Not contacted" ? `<span class="b warn">${esc(a.outreachStatus)}</span>` : ""}</div>
      <div class="actions">${careersLink(a)}${ext(F.siteSearch(a, "WordPress developer"), "Search their site")}
        <button class="linkbtn" type="button" data-details="${esc(a.id)}">Details</button></div>
    </li>`;
  }

  function table(list) {
    return `<div class="table-wrap"><table>
      <thead><tr><th scope="col">Agency</th><th scope="col">Country</th><th scope="col">Category</th><th scope="col">Specialisations</th><th scope="col">Careers</th><th scope="col">Status</th><th scope="col"><span class="sr">Actions</span></th></tr></thead>
      <tbody>${list.map((a) => `<tr>
        <td><span class="name">${esc(a.name)}</span><br>${F.host(a.website) ? ext(a.website, F.host(a.website)) : ""}</td>
        <td>${esc(a.country)}</td>
        <td>${esc(a.category || "—")}${a.category && a.suggested && !a.verified ? "<br><small>suggested</small>" : ""}</td>
        <td>${esc((a.specialisations || []).join(", ") || "—")}</td>
        <td>${careersLink(a)}</td>
        <td><div class="tags">${badges(a)}</div></td>
        <td>${saveBtn(a)} <button class="linkbtn" type="button" data-details="${esc(a.id)}">Details</button></td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  function countryOptions() {
    const sel = $("fCountry"), have = [...new Set(agencies.map((a) => a.country).filter(Boolean))];
    have.sort((a, b) => (a === "US" ? -2 : a === "UK" ? -1 : 0) - (b === "US" ? -2 : b === "UK" ? -1 : 0) || a.localeCompare(b));
    const want = ["", ...have].join("|");
    if (sel.dataset.have === want) return;
    sel.innerHTML = `<option value="">All countries</option>` + have.map((c) => `<option value="${esc(c)}">${esc(COUNTRY[c] || c)} (${agencies.filter((a) => a.country === c).length})</option>`).join("");
    sel.dataset.have = want;
    sel.value = have.includes(state.country) ? state.country : "";
  }
  function renderDirectory() {
    countryOptions();
    const list = agencies.filter(matches).sort((a, b) => a.name.localeCompare(b.name));
    $("dirCount").textContent = `Showing ${list.length} of ${agencies.length} agencies`;
    document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.view === state.view));
    if (!list.length) {
      $("dirList").innerHTML = `<ul class="grid"><li class="empty">No agencies match these filters. <button class="linkbtn" type="button" data-reset>Reset filters</button></li></ul>`;
      return;
    }
    const shown = list.slice(0, state.limit);
    const more = list.length > shown.length
      ? `<p class="more"><button class="btn ghost" type="button" data-more>Show ${Math.min(PAGE, list.length - shown.length)} more</button> <span class="meta">${shown.length} of ${list.length} shown</span></p>` : "";
    $("dirList").innerHTML = (state.view === "table" ? table(shown) : `<ul class="grid">${shown.map(card).join("")}</ul>`) + more;
  }

  // ---- Vacancies ----
  function vacCard(v) {
    const a = byId(v.agencyId);
    const kind = v.collected === "manual" ? `<span class="b info">Added by you</span>` : `<span class="b ok">Collected automatically</span>`;
    const gone = v.status === "No longer listed";
    const when = [v.datePosted ? "Posted " + dateOnly(v.datePosted) : "", v.collected === "manual" ? "Added " + ago(v.firstSeen) : "First seen " + ago(v.firstSeen),
      gone ? "No longer listed (checked " + ago(v.lastChecked) + ")" : ""].filter(Boolean).join(" · ");
    const src = v.collected === "manual" ? "" : `Source: ${ext(v.sourceUrl, v.sourceType)}${(v.alsoOn || []).length ? " · also on " + esc(v.alsoOn.join(", ")) : ""}`;
    return `<li class="card vac${gone ? " gone" : ""}">
      <div class="tags">${kind}${gone ? '<span class="b warn">No longer listed</span>' : isNew(v) ? '<span class="b info">New</span>' : ""}${alsoCollected(v) ? '<span class="b ok">Also collected automatically</span>' : ""}</div>
      <a class="title" href="${safe(v.applicationUrl)}" target="_blank" rel="noopener noreferrer">${esc(v.title)}</a>
      <div class="meta">${[a ? a.name : v.company, COUNTRY[v.country] || v.country, v.jobType && v.jobType !== "Not stated" ? v.jobType : "", v.location].filter(Boolean).map(esc).join(" · ")}</div>
      ${(v.keywords || []).length ? `<div class="tags">${v.keywords.map((k) => `<span class="b">${esc(k)}</span>`).join("")}</div>` : ""}
      <div class="meta">${esc(when)}</div>
      ${src ? `<div class="meta">${src}</div>` : ""}
      ${v.notes ? `<div class="meta">${esc(v.notes)}</div>` : ""}
      ${v.collected === "manual" ? `<div class="actions"><button class="linkbtn" type="button" data-editvac="${esc(v.id)}">Edit</button></div>` : ""}
    </li>`;
  }

  const NOTES = {
    collected: "Real vacancies the agency check read from agency careers pages and job boards, plus jobs the Job Finder collected from these agencies. Each links to the original ad.",
    manual: "Vacancies you found and added yourself. Saved in this browser only.",
    search: "Search shortcuts open Google in a new tab. They are not vacancies and aren't counted anywhere.",
  };

  function renderVacancies() {
    document.querySelectorAll("[data-kind]").forEach((b) => {
      const n = b.dataset.kind === "collected" ? collected().filter((v) => v.status === "Listed").length : b.dataset.kind === "manual" ? manual.length : null;
      b.setAttribute("aria-pressed", b.dataset.kind === state.kind);
      b.textContent = { collected: "Collected automatically", manual: "Added by you", search: "Search shortcuts" }[b.dataset.kind] + (n !== null ? ` (${n})` : "");
    });
    $("kindNote").textContent = NOTES[state.kind];
    const searching = state.kind === "search";
    $("vacTools").hidden = searching; $("searchTools").hidden = !searching;
    $("vMineWrap").hidden = state.kind !== "collected"; $("vGoneWrap").hidden = state.kind !== "collected";
    $("addVacancy").hidden = state.kind !== "manual";
    $("vacState").textContent = check
      ? `Last agency check ${ago(check.generated_at)} · ${check.summary.careers_pages} careers pages read · ${check.summary.vacancies_listed} vacancies listed. A new check runs each time you press Refresh on the Job Finder.`
      : "The agency check hasn't run yet. Once it does, vacancies it finds appear under \"Collected automatically\".";
    if (searching) return renderShortcuts();

    const pool = state.kind === "collected" ? collected() : manual;
    const list = pool.filter((v) => (!state.vCountry || v.country === state.vCountry) &&
      (!state.vRole || (v.keywords || []).includes(state.vRole)) &&
      (state.kind !== "collected" || !state.vMine || isMine(v)) &&
      (state.kind !== "collected" || state.vGone || v.status !== "No longer listed"))
      .sort((a, b) => String(b.firstSeen).localeCompare(String(a.firstSeen)));
    $("vacCount").textContent = pool.length ? `Showing ${list.length} of ${pool.length}` : "";
    const empty = state.kind === "manual" ? "You haven't added any vacancies. Use \"+ Add a vacancy\" when you find one."
      : !check ? "Nothing collected yet. The first agency check will fill this in."
      : pool.length ? "Nothing matches these filters." : "The agency check hasn't found vacancies at these agencies yet. Try the search shortcuts.";
    $("vacList").innerHTML = `<ul class="grid">${list.length ? list.map(vacCard).join("") : `<li class="empty">${esc(empty)}</li>`}</ul>`;
  }

  function renderShortcuts() {
    const q = state.sQ.trim().toLowerCase();
    const list = agencies.filter((a) => F.host(a.website) && (!state.sCountry || a.country === state.sCountry) && (!q || a.name.toLowerCase().includes(q)))
      .sort((a, b) => a.name.localeCompare(b.name));
    $("vacCount").textContent = `${list.length} ${list.length === 1 ? "agency" : "agencies"} · ${list.length * (7 + (state.sRole ? 1 : 0))} search links`;
    $("vacList").innerHTML = list.length ? `<ul class="shortcuts">${list.map((a) => {
      const c = careersOf(a);
      return `<li><span class="name">${esc(a.name)}</span> <span class="meta">${esc(F.host(a.website))} · ${esc(a.country)}</span>
        <div class="links">${c ? ext(c.url, "Careers page ↗") : ""}${F.standard(a).map(([label, url]) => ext(url, label, "Google: site:" + F.host(a.website))).join("")}${state.sRole ? ext(F.role(a, state.sRole), `"${state.sRole}"`) : ""}</div></li>`;
    }).join("")}</ul>` : `<ul class="grid"><li class="empty">No agencies match.</li></ul>`;
  }

  // ---- Saved and settings ----
  function renderSaved() {
    const list = agencies.filter((a) => a.saved).sort((a, b) => a.name.localeCompare(b.name));
    $("savedCount").textContent = list.length ? `${list.length} saved ${list.length === 1 ? "agency" : "agencies"}` : "";
    $("savedList").innerHTML = list.length ? list.map(card).join("") : `<li class="empty">No saved agencies yet. Tap ☆ on an agency to keep it here.</li>`;
  }
  function yourData() {
    return {
      edited: agencies.filter((a) => a.verified || a.notes || a.source === "added" || a.source === "imported" || (a.outreachStatus && a.outreachStatus !== "Not contacted")).length,
      saved: agencies.filter((a) => a.saved).length, added: agencies.filter((a) => a.source === "added").length,
      imported: agencies.filter((a) => a.source === "imported").length, shared: agencies.filter((a) => a.source === "shared").length,
      vacancies: manual.length, opportunities: S.loadOpportunities().length, contacts: outreach ? outreach.all().length : 0,
    };
  }
  function renderSettings() {
    const last = S.get("lastBackup", null);
    $("lastBackup").textContent = last ? "Last backup downloaded " + new Date(last).toLocaleString() + "." : "No backup downloaded from this browser yet.";
    const y = yourData();
    const rows = [
      ["The 40 starting agencies", "The page itself (agency/agency-data.js)", agencies.filter((a) => a.source === "seed").length + ", plus your edits"],
      ["Your edits, saved and added agencies", "This browser only", `${y.edited} edited · ${y.saved} saved · ${y.added} added`],
      ["Uploaded agencies", "This browser only, until you publish the shared list", y.imported],
      ["Shared list (data/agency-list.json)", "Published on your site; added to every browser and checked automatically", y.shared + " from the shared list"],
      ["Vacancies you added", "This browser only", y.vacancies],
      ["Opportunities", "This browser only", y.opportunities],
      ["Outreach contacts and messages", "This browser only, never published", y.contacts],
      ["Template name, link and follow-up days", "This browser only", "Your settings"],
      ["Agency check results and collected vacancies", "Published on your site (data/agency-status.json)", check ? "Last run " + ago(check.generated_at) : "Not run yet"],
    ];
    const notShared = agencies.filter((a) => (a.source === "imported" || a.source === "added") && a.website && !sharedHosts.has(I.host(a.website))).length;
    $("sharedState").textContent = notShared
      ? `${notShared} uploaded or added ${notShared === 1 ? "agency isn't" : "agencies aren't"} in the shared list yet, so the agency check doesn't look at them.`
      : "Every agency you uploaded or added is in the shared list.";
    $("uploadLink").href = I.UPLOAD_URL;
    $("storageRows").innerHTML = rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("");
    const has = y.edited + y.saved + y.vacancies + y.opportunities + y.contacts > 0;
    const stale = !last || Date.now() - new Date(last) > 14 * day;
    $("backupNudge").hidden = !(has && stale);
    $("backupNudgeText").textContent = last
      ? `Your last backup was ${ago(last)}. Your work here lives only in this browser, so download a fresh copy.`
      : "You've added your own work here, but haven't downloaded a backup yet. It lives only in this browser.";
  }
  let opps = null, outreach = null;  // Stages 3 and 4, set up at the start
  function render() {
    renderOverview(); renderDirectory(); renderVacancies();
    if (opps) opps.render();
    if (outreach) outreach.render();
    renderSaved(); renderSettings();
  }

  // ---- Details ----
  function openDetails(id) {
    const a = byId(id); if (!a) return;
    current = a;
    const r = auto(a), c = careersOf(a);
    const row = (label, value) => `<dt>${esc(label)}</dt><dd>${value || "<span class='meta'>Not known yet</span>"}</dd>`;
    const vacs = allVacancies().filter((v) => v.agencyId === a.id);
    const autoBox = r ? `<div class="auto"><strong>Agency check, ${esc(ago(r.checked_at))}</strong><ul>
        <li>Website ${r.site_ok ? "opened" : "couldn't be opened"}${r.final_url && F.host(r.final_url) !== F.host(a.website) ? " (now at " + esc(F.host(r.final_url)) + ")" : ""}</li>
        ${r.site_ok ? `<li>Agency name ${r.name_confirmed ? "found on the site" : "not found on the homepage, so take a look"}</li>` : ""}
        ${r.title ? `<li>Page title: "${esc(r.title)}"</li>` : ""}
        <li>${r.careers_url ? "Careers page " + esc(r.careers_found) + ": " + ext(r.careers_url, F.host(r.careers_url) + new URL(r.careers_url).pathname) : "No careers page found"}</li>
        ${r.careers_url ? `<li>${esc(r.listings)} job ${r.listings === 1 ? "listing" : "listings"} read${r.read_with ? " (" + esc(r.read_with) + ")" : ""}</li>` : ""}
        ${r.note ? `<li>${esc(r.note)}</li>` : ""}</ul></div>`
      : `<div class="auto">Not checked automatically yet.${a.source === "added" ? " Agencies you add aren't part of the agency check, because they live only in your browser." : ""}</div>`;
    $("dTitle").textContent = a.name;
    $("dBody").innerHTML = `${a.suggested && !a.verified ? `<p class="notice">Starting record: the category, specialisations and WordPress relevance are suggestions. Check them on the agency's website, then edit and tick "I've checked these details".</p>` : ""}
      ${autoBox}
      <dl class="fields">
        ${row("Website", isUrl(a.website) ? ext(a.website, a.website) : "")}
        ${row("Country", esc(COUNTRY[a.country] || a.country))}
        ${row("Location", esc(a.location))}
        ${row("Category", esc(a.category))}
        ${row("Specialisations", esc((a.specialisations || []).join(", ")))}
        ${row("WordPress relevance", esc(a.wordpressRelevance))}
        ${row("Careers page", c ? ext(c.url, c.url) + (c.how ? ` <span class="meta">(${esc(c.how)})</span>` : "") : ext(F.findCareers(a), "Search Google for it"))}
        ${row("Contact page", isUrl(a.contactUrl) ? ext(a.contactUrl, a.contactUrl) : "")}
        ${row("Recruitment email", a.recruitmentEmail ? `<a href="mailto:${esc(a.recruitmentEmail)}">${esc(a.recruitmentEmail)}</a>` : "")}
        ${row("LinkedIn", isUrl(a.linkedinUrl) ? ext(a.linkedinUrl, "LinkedIn page") : "")}
        ${row("Hiring status", esc(hiringOf(a)))}
        ${row("Checked by you", a.verified ? "Yes" + (a.lastChecked ? ", " + esc(dateOnly(a.lastChecked)) : "") : "No")}
        ${row("Outreach status", esc(a.outreachStatus))}
        ${row("Notes", esc(a.notes).replace(/\n/g, "<br>"))}
        ${row("Added", a.source === "seed" ? "Starting list" : "Added by you")}
      </dl>
      <h3 class="name" style="font-size:16px;margin-top:14px">Vacancies</h3>
      ${vacs.length ? `<ul class="mini">${vacs.map((v) => `<li>${ext(v.applicationUrl, v.title)} <span class="meta">· ${v.collected === "manual" ? "added by you" : "collected automatically"}${v.status === "No longer listed" ? " · no longer listed" : ""}</span></li>`).join("")}</ul>` : `<p class="meta">None found yet.</p>`}
      <h3 class="name" style="font-size:16px;margin-top:14px">Outreach</h3>
      ${outreach && outreach.forAgency(a.id).length ? `<ul class="mini">${outreach.forAgency(a.id).map((r) => `<li>${esc(r.contactName || "Contact")}${r.contactTitle ? ", " + esc(r.contactTitle) : ""} · ${esc(r.status)}${r.followUpDate ? `<span class="meta"> · follow up ${esc(r.followUpDate)}</span>` : ""}</li>`).join("")}</ul>` : `<p class="meta">No contacts yet.</p>`}
      <button class="btn small ghost" type="button" data-addcontact="${esc(a.id)}">+ Add a contact</button>
      <h3 class="name" style="font-size:16px;margin-top:14px">Opportunities</h3>
      ${opps && opps.forAgency(a.id).length ? `<ul class="mini">${opps.forAgency(a.id).map((o) => `<li>${esc(o.type)} · ${esc(o.status)}<span class="meta"> · ${esc(o.category)}</span></li>`).join("")}</ul>` : `<p class="meta">None in your pipeline.</p>`}
      ${r && r.signals && (r.signals.wordpress_site || r.signals.services.length) ? `<p class="meta">Homepage signals: ${esc([r.signals.wordpress_site ? "site runs on WordPress" : ""].concat(r.signals.services.map((s) => s.toLowerCase())).filter(Boolean).join(", "))}.</p>` : ""}
      <h3 class="name" style="font-size:16px;margin-top:14px">Search shortcuts</h3>
      <div class="actions" style="margin-top:4px">${F.standard(a).map(([label, url]) => ext(url, label)).join("")}</div>`;
    $("details").showModal();
  }

  // ---- Add and edit agencies ----
  function fillSelect(el, values, keepFirst) {
    const first = keepFirst ? el.options[0].outerHTML : "";
    el.innerHTML = first + values.map((v) => `<option>${esc(v)}</option>`).join("");
  }
  function openEditor(a) {
    current = a || null;
    const f = $("form"); f.reset(); $("formError").textContent = "";
    $("eTitle").textContent = a ? "Edit " + a.name : "Add an agency";
    const v = a || { country: "US", wordpressRelevance: "Unknown", hiringStatus: "Not checked yet", outreachStatus: "Not contacted", specialisations: [] };
    ["name", "website", "country", "location", "category", "wordpressRelevance", "careersUrl", "contactUrl",
      "recruitmentEmail", "linkedinUrl", "hiringStatus", "outreachStatus", "notes"].forEach((k) => { f.elements[k].value = v[k] || (k === "category" ? "" : f.elements[k].value); });
    f.elements.verified.checked = !!v.verified;
    f.querySelectorAll("input[name=spec]").forEach((c) => { c.checked = (v.specialisations || []).includes(c.value); });
    $("details").close(); $("editor").showModal(); f.elements.name.focus();
  }
  const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "agency";

  function saveForm(e) {
    e.preventDefault();
    const f = $("form"), val = (k) => f.elements[k].value.trim();
    const err = (m, k) => { $("formError").textContent = m; if (k) f.elements[k].focus(); };
    if (!val("name")) return err("Add the agency's name.", "name");
    if (!isUrl(val("website"))) return err("Add the official website, starting with https://", "website");
    for (const k of ["careersUrl", "contactUrl", "linkedinUrl"]) if (val(k) && !isUrl(val(k))) return err("Links must start with https:// (or http://).", k);
    if (val("recruitmentEmail") && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val("recruitmentEmail"))) return err("That email address doesn't look right.", "recruitmentEmail");
    const host = F.host(val("website"));
    const clash = agencies.find((x) => x !== current && F.host(x.website) === host);
    if (clash) return err(`${clash.name} already uses ${host}.`, "website");
    const verified = f.elements.verified.checked;
    const data = {
      name: val("name"), website: val("website"), country: val("country"), location: val("location"), category: val("category"),
      specialisations: [...f.querySelectorAll("input[name=spec]:checked")].map((c) => c.value),
      wordpressRelevance: val("wordpressRelevance"), careersUrl: val("careersUrl"), contactUrl: val("contactUrl"),
      recruitmentEmail: val("recruitmentEmail"), linkedinUrl: val("linkedinUrl"), hiringStatus: val("hiringStatus"),
      outreachStatus: val("outreachStatus"), notes: val("notes"), verified,
    };
    if (current) {
      if (verified && !current.verified) data.lastChecked = new Date().toISOString();
      if (verified) data.suggested = false;
      Object.assign(current, data); toast(`Saved changes to ${data.name}.`);
    } else {
      let id = slug(data.name), n = 2;
      while (byId(id)) id = slug(data.name) + "-" + n++;
      agencies.push(Object.assign({ id, saved: false, source: "added", suggested: false, lastChecked: verified ? new Date().toISOString() : null }, data));
      toast(`Added ${data.name}.`);
    }
    persist(); $("editor").close(); render();
  }
  function remove() {
    const a = current; if (!a) return;
    if (!confirm(`Delete ${a.name}? This can't be undone, unless you restore a backup.`)) return;
    agencies = agencies.filter((x) => x !== a);
    S.remember(a.id);  // so a starting or shared agency you deleted doesn't come back
    persist(); $("details").close(); toast(`Deleted ${a.name}.`); render();
  }

  // ---- Add and edit vacancies you found ----
  function openVacancy(v) {
    currentVac = v || null;
    const f = $("vForm"); f.reset(); $("vError").textContent = "";
    f.elements.agencyId.innerHTML = agencies.slice().sort((a, b) => a.name.localeCompare(b.name)).map((a) => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join("");
    $("vTitle").textContent = v ? "Edit vacancy" : "Add a vacancy";
    $("vDelete").hidden = !v;
    if (v) {
      ["agencyId", "title", "applicationUrl", "jobType", "notes"].forEach((k) => { f.elements[k].value = v[k] || f.elements[k].value; });
      f.elements.datePosted.value = v.datePosted ? v.datePosted.slice(0, 10) : "";
    }
    $("vEditor").showModal(); f.elements.title.focus();
  }
  function tagsFor(title) {
    const t = title.toLowerCase(), out = [];
    const rules = { WordPress: /wordpress|\bwp\b/, Elementor: /elementor/, Divi: /\bdivi\b/, WooCommerce: /woocommerce/, PHP: /\bphp\b/,
      Frontend: /front[- ]?end/, "Web Developer": /web(site)? developer|web engineer/, "Website Designer": /web(site)? designer|web design/,
      Maintenance: /maintenance|site care/, Support: /support/, Plugin: /plugin/, "Technical SEO": /\bseo\b/ };
    Object.entries(rules).forEach(([k, re]) => { if (re.test(t)) out.push(k); });
    return out;
  }
  function saveVacancy(e) {
    e.preventDefault();
    const f = $("vForm"), val = (k) => f.elements[k].value.trim();
    const err = (m, k) => { $("vError").textContent = m; if (k) f.elements[k].focus(); };
    if (!val("title")) return err("Add the job title.", "title");
    if (!isUrl(val("applicationUrl"))) return err("Add the link to the job ad, starting with https://", "applicationUrl");
    const a = byId(val("agencyId"));
    const others = allVacancies().filter((x) => x !== currentVac);
    const sameUrl = others.find((x) => normUrl(x.applicationUrl) === normUrl(val("applicationUrl")));
    if (sameUrl) return err(`Already listed: "${sameUrl.title}" (${sameUrl.collected === "manual" ? "added by you" : "collected automatically"}).`, "applicationUrl");
    const sameTitle = others.find((x) => x.agencyId === a.id && x.title.toLowerCase() === val("title").toLowerCase() && x.status !== "No longer listed");
    if (sameTitle) return err(`${a.name} already has "${sameTitle.title}" listed.`, "title");
    const data = { agencyId: a.id, company: a.name, country: a.country, title: val("title"), applicationUrl: val("applicationUrl"),
      sourceUrl: val("applicationUrl"), sourceType: "Added by you", jobType: val("jobType"),
      datePosted: val("datePosted") ? val("datePosted") + "T00:00:00Z" : null, notes: val("notes"), keywords: tagsFor(val("title")) };
    if (currentVac) Object.assign(currentVac, data);
    else manual.push(Object.assign({ id: "m" + Date.now().toString(36), firstSeen: new Date().toISOString(), lastChecked: null, status: "Listed", collected: "manual" }, data));
    persistVac(); $("vEditor").close(); toast(currentVac ? "Vacancy updated." : "Vacancy added."); render();
  }
  function deleteVacancy() {
    if (!currentVac || !confirm(`Delete "${currentVac.title}"?`)) return;
    manual = manual.filter((x) => x !== currentVac);
    persistVac(); $("vEditor").close(); toast("Vacancy deleted."); render();
  }

  // ---- Settings ----
  function download(name, text, type) {
    const url = URL.createObjectURL(new Blob([text], { type }));
    const link = Object.assign(document.createElement("a"), { href: url, download: name });
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const today = () => new Date().toISOString().slice(0, 10);

  // ---- Tabs ----
  function showTab(tab) {
    if (!$(tab)) tab = "overview";
    state.tab = tab; keepUi();
    document.querySelectorAll(".tab").forEach((b) => {
      const on = b.dataset.tab === tab;
      b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1;
      $(b.dataset.tab).hidden = !on;
    });
  }

  // ---- Events ----
  document.querySelector(".tabs").addEventListener("click", (e) => { const b = e.target.closest(".tab"); if (b) showTab(b.dataset.tab); });
  document.querySelector(".tabs").addEventListener("keydown", (e) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const tabs = [...document.querySelectorAll(".tab")];
    const i = (tabs.findIndex((t) => t.dataset.tab === state.tab) + (e.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length;
    showTab(tabs[i].dataset.tab); tabs[i].focus();
  });
  document.addEventListener("click", (e) => {
    const t = e.target;
    const go = t.closest("[data-goto]"); if (go) showTab(go.dataset.goto);
    const sv = t.closest("[data-save]");
    if (sv) { const a = byId(sv.dataset.save); if (a) { a.saved = !a.saved; persist(); render(); toast(a.saved ? `Saved ${a.name}.` : `Removed ${a.name} from saved.`); } }
    const dt = t.closest("[data-details]"); if (dt) openDetails(dt.dataset.details);
    if (t.closest("[data-action=add]")) openEditor(null);
    if (t.closest("[data-reset]")) resetFilters();
    if (t.closest("[data-more]")) { state.limit += PAGE; renderDirectory(); }
    const cl = t.closest("[data-close]"); if (cl) cl.closest("dialog").close();
    const vw = t.closest("[data-view]"); if (vw) { state.view = vw.dataset.view; keepUi(); renderDirectory(); }
    const kd = t.closest("[data-kind]"); if (kd) { state.kind = kd.dataset.kind; keepUi(); renderVacancies(); }
    const ev = t.closest("[data-editvac]"); if (ev) openVacancy(manual.find((x) => x.id === ev.dataset.editvac));
  });
  function resetFilters() {
    Object.assign(state, { q: "", country: "", category: "", spec: "", hiring: "", savedOnly: false });
    ["q", "fCountry", "fCategory", "fSpec", "fHiring"].forEach((id) => { $(id).value = ""; }); $("fSaved").checked = false;
    keepUi(); renderDirectory();
  }
  const on = (id, ev, fn) => $(id).addEventListener(ev, fn);
  on("q", "input", (e) => { state.q = e.target.value; state.limit = PAGE; renderDirectory(); });
  on("fCountry", "change", (e) => { state.country = e.target.value; keepUi(); state.limit = PAGE; renderDirectory(); });
  on("fCategory", "change", (e) => { state.category = e.target.value; keepUi(); state.limit = PAGE; renderDirectory(); });
  on("fSpec", "change", (e) => { state.spec = e.target.value; keepUi(); state.limit = PAGE; renderDirectory(); });
  on("fHiring", "change", (e) => { state.hiring = e.target.value; state.limit = PAGE; renderDirectory(); });
  on("fSaved", "change", (e) => { state.savedOnly = e.target.checked; state.limit = PAGE; renderDirectory(); });
  on("resetFilters", "click", resetFilters);
  on("dEdit", "click", () => openEditor(current));
  on("dDelete", "click", remove);
  on("form", "submit", saveForm);
  on("vCountry", "change", (e) => { state.vCountry = e.target.value; renderVacancies(); });
  on("vRole", "change", (e) => { state.vRole = e.target.value; renderVacancies(); });
  on("vMine", "change", (e) => { state.vMine = e.target.checked; renderVacancies(); });
  on("vGone", "change", (e) => { state.vGone = e.target.checked; renderVacancies(); });
  on("sCountry", "change", (e) => { state.sCountry = e.target.value; renderVacancies(); });
  on("sRole", "change", (e) => { state.sRole = e.target.value; renderVacancies(); });
  on("sQ", "input", (e) => { state.sQ = e.target.value; renderVacancies(); });
  on("addVacancy", "click", () => openVacancy(null));
  on("vForm", "submit", saveVacancy);
  on("vDelete", "click", deleteVacancy);

  function backupNow() {
    download(`agency-finder-backup-${today()}.json`, JSON.stringify(S.backup(), null, 1), "application/json");
    S.set("lastBackup", new Date().toISOString()); renderSettings(); toast("Backup downloaded. Keep the file somewhere safe.");
  }
  on("backup", "click", backupNow);
  document.addEventListener("click", (e) => { if (e.target.closest("[data-backup]")) backupNow(); });
  on("csvOpps", "click", () => {
    const rows = S.loadOpportunities().map((o) => Object.assign({}, o, { agencyName: (byId(o.agencyId) || {}).name || o.agencyName,
      technologies: (o.technologies || []).join("; ") }));
    download(`opportunities-${today()}.csv`, S.csv(rows, ["agencyName", "category", "type", "status", "technologies", "description", "sourceUrl",
      "dateDiscovered", "estimatedValue", "nextAction", "nextActionDate", "notes"]), "text/csv");
  });
  on("csv", "click", () => download(`agencies-${today()}.csv`, S.csv(agencies), "text/csv"));
  on("csvOutreach", "click", () => {
    const rows = outreach.all().map((r) => Object.assign({}, r, { agencyName: (byId(r.agencyId) || {}).name || r.agencyName }));
    download(`outreach-${today()}.csv`, S.csv(rows, S.OUTREACH_COLS), "text/csv");
  });
  on("restoreBtn", "click", () => $("restoreFile").click());
  on("restoreFile", "change", async (e) => {
    const file = e.target.files[0]; e.target.value = "";
    if (!file) return;
    let obj;
    try { obj = JSON.parse(await file.text()); } catch (err) { toast("That file isn't a readable backup."); return; }
    const d = (obj && obj.data) || {}, n = (k) => (Array.isArray(d[k]) ? d[k].length : 0);
    const when = obj && obj.exported_at ? " from " + new Date(obj.exported_at).toLocaleString() : "";
    if (!confirm(`This backup${when} has ${n("agencies")} agencies, ${n("vacancies")} vacancies you added, ${n("opportunities")} opportunities and ${n("outreach")} outreach contacts.\n\nReplace everything in this browser with it?`)) return;
    const problem = S.restore(obj);
    if (problem) { toast(problem); return; }
    agencies = S.loadAgencies(); manual = S.loadVacancies(); opps.reload(); outreach.reload(); render(); toast("Backup restored.");
  });
  on("reset", "click", () => {
    if (!confirm("Reset to the original 40 agencies? Your edits, saved and added agencies will be removed. Vacancies, opportunities and outreach contacts stay.")) return;
    agencies = S.reset(); outreach.resync(); render(); toast("Reset to the original 40 agencies.");
  });

  // ---- Adding many agencies from a file ----
  on("importBtn", "click", () => $("importFile").click());
  on("importTemplate", "click", () => download("agencies-template.csv", I.TEMPLATE, "text/csv"));
  on("importFile", "change", async (e) => {
    const file = e.target.files[0]; e.target.value = "";
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) { $("importResult").textContent = "That file is over 10 MB. Split it into smaller files."; return; }
    const { rows, error } = I.parse(await file.text(), file.name);
    if (error) { $("importResult").textContent = error; return; }
    const p = I.plan(rows, agencies, D, "imported");
    const text = I.summary(p, rows.length);
    if (!p.add.length) { $("importResult").textContent = text + " Nothing was added."; return; }
    if (!confirm(text + "\n\nAdd them to your list? Nothing already in it is changed.")) { $("importResult").textContent = "Upload cancelled. Nothing was added."; return; }
    agencies.push(...p.add);
    persist(); outreach.resync(); render();
    $("importResult").textContent = text.replace(" to add", " added") + " Download a backup to keep them safe, and publish the shared list to include them in the agency check.";
    toast(`Added ${p.add.length} ${p.add.length === 1 ? "agency" : "agencies"}.`);
  });
  on("sharedDownload", "click", () => {
    download("agency-list.json", JSON.stringify(I.shared(agencies), null, 1), "application/json");
    toast("Saved agency-list.json. Upload it to the data folder on GitHub.");
  });
  let sharedHosts = new Set();  // websites in the published shared list
  async function loadShared() {
    try {
      const got = await Promise.allSettled([fetchJson("data/", "agency-list.json"), fetchJson(RAW, "agency-list.json")]);
      const ok = got.filter((g) => g.status === "fulfilled").map((g) => g.value);
      const data = ok.sort((a, b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")))[0];
      sharedHosts = new Set(((data && data.agencies) || []).map((a) => I.host(a.website)).filter(Boolean));
      const added = I.mergeShared(agencies, data, S.get("deleted", []), D);
      if (added) persist();
      if (added) outreach.resync();
      render();
    } catch (err) { /* no shared list yet */ }
  }

  // ---- Start ----
  fillSelect($("fCategory"), D.CATEGORIES, true);
  fillSelect($("fSpec"), D.SPECIALISATIONS, true);
  fillSelect($("vRole"), ROLE_TAGS, true);
  fillSelect($("sRole"), F.ROLES, true);
  fillSelect($("form").elements.category, D.CATEGORIES, true);
  fillSelect($("form").elements.wordpressRelevance, D.RELEVANCE);
  fillSelect($("form").elements.hiringStatus, D.HIRING_STATUSES);
  fillSelect($("form").elements.outreachStatus, D.OUTREACH_STATUSES);
  $("specBoxes").innerHTML = D.SPECIALISATIONS.map((s) => `<label class="check"><input type="checkbox" name="spec" value="${esc(s)}"> ${esc(s)}</label>`).join("");
  $("fCountry").value = state.country; $("fCategory").value = state.category; $("fSpec").value = state.spec;
  $("storageAlert").hidden = canSave;
  opps = window.AFOpps.init({ D, S, F, esc, ext, safe, isUrl, toast, byId, auto, collected,
    agencies: () => agencies, rerender: () => render() });
  outreach = window.AFOutreach.init({ D, S, F, esc, ext, isUrl, toast, byId,
    agencies: () => agencies, persistAgencies: persist, rerender: () => render() });
  showTab(state.tab);
  render();
  loadCheck();
  loadShared();
})();
