/* Agency Finder: page logic (Stage 1: overview, directory, details, add and edit, saved, settings). */
(() => {
  "use strict";
  const D = window.AF_DATA, S = window.AFStore, F = window.AFSearch;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isUrl = (u) => /^https?:\/\/[^\s.]+\.[^\s]+$/i.test(u || "");
  const safe = (u) => (isUrl(u) ? esc(u) : "#");
  const ext = (u, text) => `<a href="${safe(u)}" target="_blank" rel="noopener noreferrer">${esc(text)}</a>`;
  const COUNTRY = { US: "United States", UK: "United Kingdom", Other: "Other" };
  const POSITIVE = ["Responded", "Interested", "Opportunity discussed", "Partnership established"];

  const canSave = S.available();
  let agencies = S.loadAgencies();
  const ui = S.get("ui", {});
  const state = { tab: ui.tab || "overview", q: "", country: ui.country || "", category: ui.category || "",
    spec: ui.spec || "", savedOnly: false, view: ui.view || "cards" };
  let current = null;  // agency open in the details or editor

  function persist() {
    if (!S.saveAgencies(agencies)) toast("Couldn't save. This browser isn't allowing storage.");
  }
  function keepUi() { S.set("ui", { tab: state.tab, country: state.country, category: state.category, spec: state.spec, view: state.view }); }
  function toast(msg) {
    const t = $("toast");
    t.textContent = msg; t.hidden = false;
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => { t.hidden = true; }, 3200);
  }
  const byId = (id) => agencies.find((a) => a.id === id);

  // ---- Overview ----
  function renderOverview() {
    const n = (f) => agencies.filter(f).length;
    const checked = n((a) => a.verified || a.lastChecked);
    const cards = [
      [agencies.length, "Total agencies"],
      [n((a) => a.country === "US"), "US agencies"],
      [n((a) => a.country === "UK"), "UK agencies"],
      [n((a) => isUrl(a.careersUrl)), "Careers pages available"],
      ["—", "New vacancies discovered", "Tracked from Stage 2"],
      [n((a) => a.outreachStatus === "Ready to contact"), "Agencies to contact"],
      ["—", "Follow-ups due", "Tracked from Stage 4"],
      [n((a) => POSITIVE.includes(a.outreachStatus)), "Positive responses"],
    ];
    $("stats").innerHTML = cards.map(([v, l, s]) => `<div class="stat"><b>${esc(v)}</b><span>${esc(l)}</span>${s ? `<small>${esc(s)}</small>` : ""}</div>`).join("");
    $("checkState").textContent = `${checked} of ${agencies.length} agencies checked so far. `
      + "Automatic checks of websites and careers pages start in Stage 2. You can mark an agency as checked yourself when editing it.";
  }

  // ---- Directory ----
  function matches(a) {
    const q = state.q.trim().toLowerCase();
    return (!state.country || a.country === state.country) &&
      (!state.category || a.category === state.category) &&
      (!state.spec || (a.specialisations || []).includes(state.spec)) &&
      (!state.savedOnly || a.saved) &&
      (!q || [a.name, a.website, a.category, a.location, a.notes, (a.specialisations || []).join(" ")].join(" ").toLowerCase().includes(q));
  }

  function statusBadge(a) {
    if (a.verified) return `<span class="b ok">Checked ${a.lastChecked ? esc(new Date(a.lastChecked).toLocaleDateString()) : ""}</span>`;
    return `<span class="b">${esc(a.hiringStatus || "Not checked yet")}</span>`;
  }

  function careersLink(a) {
    return isUrl(a.careersUrl) ? ext(a.careersUrl, "Careers page") : ext(F.findCareers(a), "Find careers page");
  }

  function card(a) {
    const host = F.host(a.website);
    const tags = (a.specialisations || []).map((s) => `<span class="b info">${esc(s)}</span>`).join("");
    const cat = a.category ? esc(a.category) + (a.suggested && !a.verified ? " (suggested)" : "") : "Not categorised";
    return `<li class="card">
      <div class="card-head">
        <div><h3 class="name">${esc(a.name)}</h3>
          <div class="meta">${esc(COUNTRY[a.country] || a.country || "")} · ${cat}</div></div>
        <button class="save" type="button" data-save="${esc(a.id)}" aria-pressed="${!!a.saved}" aria-label="${a.saved ? "Remove from saved" : "Save"}: ${esc(a.name)}">${a.saved ? "★" : "☆"}</button>
      </div>
      <div class="meta">${host ? ext(a.website, host) : ext(F.findWebsite(a.name), "Find website")}</div>
      ${tags ? `<div class="tags">${tags}</div>` : ""}
      <div class="tags">${statusBadge(a)}${a.wordpressRelevance && a.wordpressRelevance !== "Unknown" ? `<span class="b">WordPress: ${esc(a.wordpressRelevance)}</span>` : ""}${a.outreachStatus && a.outreachStatus !== "Not contacted" ? `<span class="b warn">${esc(a.outreachStatus)}</span>` : ""}</div>
      <div class="actions">${careersLink(a)}${ext(F.siteSearch(a, "WordPress developer"), "Search their site")}
        <button class="linkbtn" type="button" data-details="${esc(a.id)}">Details</button></div>
    </li>`;
  }

  function table(list) {
    return `<div class="table-wrap"><table>
      <thead><tr><th scope="col">Agency</th><th scope="col">Country</th><th scope="col">Category</th><th scope="col">Specialisations</th><th scope="col">WordPress</th><th scope="col">Careers</th><th scope="col">Status</th><th scope="col"><span class="sr">Actions</span></th></tr></thead>
      <tbody>${list.map((a) => `<tr>
        <td><span class="name">${esc(a.name)}</span><br>${F.host(a.website) ? ext(a.website, F.host(a.website)) : ""}</td>
        <td>${esc(a.country)}</td>
        <td>${esc(a.category || "—")}${a.category && a.suggested && !a.verified ? "<br><small>suggested</small>" : ""}</td>
        <td>${esc((a.specialisations || []).join(", ") || "—")}</td>
        <td>${esc(a.wordpressRelevance || "Unknown")}</td>
        <td>${careersLink(a)}</td>
        <td>${statusBadge(a)}</td>
        <td><button class="save" type="button" data-save="${esc(a.id)}" aria-pressed="${!!a.saved}" aria-label="${a.saved ? "Remove from saved" : "Save"}: ${esc(a.name)}">${a.saved ? "★" : "☆"}</button>
          <button class="linkbtn" type="button" data-details="${esc(a.id)}">Details</button></td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  function renderDirectory() {
    const list = agencies.filter(matches).sort((a, b) => a.name.localeCompare(b.name));
    $("dirCount").textContent = `Showing ${list.length} of ${agencies.length} agencies`;
    document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.view === state.view));
    if (!list.length) {
      $("dirList").innerHTML = `<ul class="grid"><li class="empty">No agencies match these filters. <button class="linkbtn" type="button" data-reset>Reset filters</button></li></ul>`;
      return;
    }
    $("dirList").innerHTML = state.view === "table" ? table(list) : `<ul class="grid">${list.map(card).join("")}</ul>`;
  }

  function renderSaved() {
    const list = agencies.filter((a) => a.saved).sort((a, b) => a.name.localeCompare(b.name));
    $("savedCount").textContent = list.length ? `${list.length} saved ${list.length === 1 ? "agency" : "agencies"}` : "";
    $("savedList").innerHTML = list.length ? list.map(card).join("") : `<li class="empty">No saved agencies yet. Tap ☆ on an agency to keep it here.</li>`;
  }

  function renderSettings() {
    const last = S.get("lastBackup", null);
    $("lastBackup").textContent = last ? "Last backup downloaded " + new Date(last).toLocaleString() + "." : "No backup downloaded from this browser yet.";
  }

  function render() { renderOverview(); renderDirectory(); renderSaved(); renderSettings(); }

  // ---- Details ----
  function openDetails(id) {
    const a = byId(id); if (!a) return;
    current = a;
    const row = (label, value) => `<dt>${esc(label)}</dt><dd>${value || "<span class='meta'>Not known yet</span>"}</dd>`;
    $("dTitle").textContent = a.name;
    $("dBody").innerHTML = `${a.suggested && !a.verified ? `<p class="notice">Starting record: the category, specialisations and WordPress relevance are suggestions. Check them on the agency's website, then edit and tick "I've checked these details".</p>` : ""}
      <dl class="fields">
        ${row("Website", isUrl(a.website) ? ext(a.website, a.website) : "")}
        ${row("Country", esc(COUNTRY[a.country] || a.country))}
        ${row("Location", esc(a.location))}
        ${row("Category", esc(a.category))}
        ${row("Specialisations", esc((a.specialisations || []).join(", ")))}
        ${row("WordPress relevance", esc(a.wordpressRelevance))}
        ${row("Careers page", isUrl(a.careersUrl) ? ext(a.careersUrl, a.careersUrl) : ext(F.findCareers(a), "Search Google for it"))}
        ${row("Contact page", isUrl(a.contactUrl) ? ext(a.contactUrl, a.contactUrl) : "")}
        ${row("Recruitment email", a.recruitmentEmail ? `<a href="mailto:${esc(a.recruitmentEmail)}">${esc(a.recruitmentEmail)}</a>` : "")}
        ${row("LinkedIn", isUrl(a.linkedinUrl) ? ext(a.linkedinUrl, "LinkedIn page") : "")}
        ${row("Hiring page status", esc(a.hiringStatus))}
        ${row("Last checked", a.lastChecked ? esc(new Date(a.lastChecked).toLocaleString()) : "")}
        ${row("Checked by you", a.verified ? "Yes" : "No")}
        ${row("Outreach status", esc(a.outreachStatus))}
        ${row("Notes", esc(a.notes).replace(/\n/g, "<br>"))}
        ${row("Added", a.source === "seed" ? "Starting list" : "Added by you")}
      </dl>`;
    $("details").showModal();
  }

  // ---- Add and edit ----
  function fillSelect(el, values, keepFirst) {
    const first = keepFirst ? el.options[0].outerHTML : "";
    el.innerHTML = first + values.map((v) => `<option>${esc(v)}</option>`).join("");
  }
  function openEditor(a) {
    current = a || null;
    const f = $("form");
    f.reset();
    $("formError").textContent = "";
    $("eTitle").textContent = a ? "Edit " + a.name : "Add an agency";
    const v = a || { country: "US", wordpressRelevance: "Unknown", hiringStatus: "Not checked yet", outreachStatus: "Not contacted", specialisations: [] };
    ["name", "website", "country", "location", "category", "wordpressRelevance", "careersUrl", "contactUrl",
      "recruitmentEmail", "linkedinUrl", "hiringStatus", "outreachStatus", "notes"].forEach((k) => { f.elements[k].value = v[k] || (k === "category" ? "" : f.elements[k].value); });
    f.elements.verified.checked = !!v.verified;
    f.querySelectorAll("input[name=spec]").forEach((c) => { c.checked = (v.specialisations || []).includes(c.value); });
    $("details").close();
    $("editor").showModal();
    f.elements.name.focus();
  }

  function slug(s) { return s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "agency"; }

  function saveForm(e) {
    e.preventDefault();
    const f = $("form"), val = (k) => f.elements[k].value.trim();
    const err = (m, k) => { $("formError").textContent = m; if (k) f.elements[k].focus(); };
    if (!val("name")) return err("Add the agency's name.", "name");
    if (!isUrl(val("website"))) return err("Add the official website, starting with https://", "website");
    for (const k of ["careersUrl", "contactUrl", "linkedinUrl"]) {
      if (val(k) && !isUrl(val(k))) return err("Links must start with https:// (or http://).", k);
    }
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
      Object.assign(current, data);
      toast(`Saved changes to ${data.name}.`);
    } else {
      let id = slug(data.name), n = 2;
      while (byId(id)) id = slug(data.name) + "-" + n++;
      agencies.push(Object.assign({ id, saved: false, source: "added", suggested: false, lastChecked: verified ? new Date().toISOString() : null }, data));
      toast(`Added ${data.name}.`);
    }
    persist();
    $("editor").close();
    render();
  }

  function remove() {
    const a = current; if (!a) return;
    if (!confirm(`Delete ${a.name}? This can't be undone, unless you restore a backup.`)) return;
    agencies = agencies.filter((x) => x !== a);
    if (a.source === "seed") S.remember(a.id);
    persist();
    $("details").close();
    toast(`Deleted ${a.name}.`);
    render();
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
    const cl = t.closest("[data-close]"); if (cl) cl.closest("dialog").close();
    const vw = t.closest("[data-view]"); if (vw) { state.view = vw.dataset.view; keepUi(); renderDirectory(); }
  });
  function resetFilters() {
    Object.assign(state, { q: "", country: "", category: "", spec: "", savedOnly: false });
    $("q").value = ""; $("fCountry").value = ""; $("fCategory").value = ""; $("fSpec").value = ""; $("fSaved").checked = false;
    keepUi(); renderDirectory();
  }
  $("q").addEventListener("input", (e) => { state.q = e.target.value; renderDirectory(); });
  $("fCountry").addEventListener("change", (e) => { state.country = e.target.value; keepUi(); renderDirectory(); });
  $("fCategory").addEventListener("change", (e) => { state.category = e.target.value; keepUi(); renderDirectory(); });
  $("fSpec").addEventListener("change", (e) => { state.spec = e.target.value; keepUi(); renderDirectory(); });
  $("fSaved").addEventListener("change", (e) => { state.savedOnly = e.target.checked; renderDirectory(); });
  $("resetFilters").addEventListener("click", resetFilters);
  $("dEdit").addEventListener("click", () => openEditor(current));
  $("dDelete").addEventListener("click", remove);
  $("form").addEventListener("submit", saveForm);

  $("backup").addEventListener("click", () => {
    download(`agency-finder-backup-${today()}.json`, JSON.stringify(S.backup(), null, 1), "application/json");
    S.set("lastBackup", new Date().toISOString()); renderSettings();
  });
  $("csv").addEventListener("click", () => download(`agencies-${today()}.csv`, S.csv(agencies), "text/csv"));
  $("restoreBtn").addEventListener("click", () => $("restoreFile").click());
  $("restoreFile").addEventListener("change", async (e) => {
    const file = e.target.files[0]; e.target.value = "";
    if (!file) return;
    let obj;
    try { obj = JSON.parse(await file.text()); } catch (err) { toast("That file isn't a readable backup."); return; }
    if (!confirm("Replace everything in this browser with the backup? Your current list will be overwritten.")) return;
    const problem = S.restore(obj);
    if (problem) { toast(problem); return; }
    agencies = S.loadAgencies(); render(); toast("Backup restored.");
  });
  $("reset").addEventListener("click", () => {
    if (!confirm("Reset to the original 40 agencies? Your edits, saved and added agencies will be removed.")) return;
    agencies = S.reset(); render(); toast("Reset to the original 40 agencies.");
  });

  // ---- Start ----
  fillSelect($("fCategory"), D.CATEGORIES, true);
  fillSelect($("fSpec"), D.SPECIALISATIONS, true);
  fillSelect($("form").elements.category, D.CATEGORIES, true);
  fillSelect($("form").elements.wordpressRelevance, D.RELEVANCE);
  fillSelect($("form").elements.hiringStatus, D.HIRING_STATUSES);
  fillSelect($("form").elements.outreachStatus, D.OUTREACH_STATUSES);
  $("specBoxes").innerHTML = D.SPECIALISATIONS.map((s) => `<label class="check"><input type="checkbox" name="spec" value="${esc(s)}"> ${esc(s)}</label>`).join("");
  $("fCountry").value = state.country; $("fCategory").value = state.category; $("fSpec").value = state.spec;
  $("storageAlert").hidden = canSave;
  showTab(state.tab);
  render();
})();
