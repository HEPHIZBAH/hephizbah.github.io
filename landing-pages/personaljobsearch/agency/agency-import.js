/* Agency Finder: adding many agencies at once from a JSON or CSV file, and the shared list on GitHub.
 *
 * - An agency already in your list (same website, ignoring www and http/https) is never added twice.
 *   Two rows for the same website in one file count once.
 * - Rows without a usable website are skipped and listed, so you can fix them.
 * - Imported details (category, specialisations) are marked "suggested" until you check them,
 *   because lists made with AI tools can be wrong.
 * - data/agency-list.json is the shared list: agencies in it are added to every browser that opens
 *   the page and are included in the automatic agency check. It is published on your site, so it only
 *   holds public business details (no notes, no outreach, no personal contacts).
 */
window.AFImport = (() => {
  "use strict";

  const UPLOAD_URL = "https://github.com/HEPHIZBAH/hephizbah.github.io/upload/main/landing-pages/personaljobsearch/data";
  const SHARED_FIELDS = ["id", "name", "website", "country", "location", "category", "specialisations", "wordpressRelevance",
    "careersUrl", "contactUrl", "linkedinUrl"];

  /* Column names people (and AI tools) tend to use, mapped to the Agency Finder's own fields */
  const ALIASES = {
    name: ["name", "agency", "agency name", "agencyname", "company", "company name", "business", "business name"],
    website: ["website", "url", "site", "web", "homepage", "website url", "domain", "web address"],
    country: ["country", "country code", "nation", "market"],
    location: ["location", "city", "city/state", "state", "region", "address", "hq", "headquarters"],
    category: ["category", "type", "agency type", "kind", "sector"],
    specialisations: ["specialisations", "specializations", "specialisation", "specialization", "services", "specialties",
      "specialities", "skills", "focus", "tags"],
    wordpressRelevance: ["wordpressrelevance", "wordpress relevance", "wordpress", "relevance"],
    careersUrl: ["careersurl", "careers", "careers url", "careers page", "jobs page", "jobs url", "jobs"],
    contactUrl: ["contacturl", "contact", "contact url", "contact page"],
    linkedinUrl: ["linkedinurl", "linkedin", "linkedin url", "linkedin page"],
    recruitmentEmail: ["recruitmentemail", "recruitment email", "email", "contact email", "business email", "public email"],
    notes: ["notes", "note", "description", "why", "reason", "comments", "about", "summary"],
  };
  const FIELD_OF = {};
  Object.entries(ALIASES).forEach(([field, names]) => names.forEach((n) => { FIELD_OF[key(n)] = field; }));
  function key(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9/]+/g, " ").trim(); }

  const COUNTRIES = {
    US: ["us", "usa", "u s", "u s a", "united states", "united states of america", "america"],
    UK: ["uk", "u k", "gb", "great britain", "united kingdom", "britain", "england", "scotland", "wales", "northern ireland"],
  };
  function country(v) {
    const k = key(v).replace(/\./g, " ");
    if (!k) return "";
    for (const [code, names] of Object.entries(COUNTRIES)) if (names.includes(k)) return code;
    return String(v).trim().replace(/\s+/g, " ").replace(/^./, (c) => c.toUpperCase());
  }

  /* "acme.com", "www.acme.com/about" and "http://acme.com" all become https://acme.com/... */
  function website(v) {
    let s = String(v || "").trim();
    if (!s) return "";
    if (!/^https?:\/\//i.test(s)) s = "https://" + s.replace(/^\/+/, "");
    try {
      const u = new URL(s);
      if (!/\./.test(u.hostname) || /\s/.test(u.hostname)) return "";
      return u.protocol + "//" + u.hostname.toLowerCase() + (u.pathname === "/" ? "/" : u.pathname);
    } catch (e) { return ""; }
  }
  function host(u) { try { return new URL(u).hostname.replace(/^www\./, "").toLowerCase(); } catch (e) { return ""; } }
  function link(v) { const s = String(v || "").trim(); return /^https?:\/\/\S+\.\S+/i.test(s) ? s : ""; }
  function list(v) {
    if (Array.isArray(v)) return v.map((x) => String(x).trim()).filter(Boolean);
    return String(v || "").split(/[;|,]/).map((x) => x.trim()).filter(Boolean);
  }
  const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "agency";

  /* ---- Reading files ---- */

  /* A CSV reader that copes with quotes, commas and line breaks inside quoted cells */
  function parseCsv(text) {
    const rows = [];
    let row = [], cell = "", quoted = false;
    const sep = (text.split("\n")[0].match(/;/g) || []).length > (text.split("\n")[0].match(/,/g) || []).length ? ";" : ",";
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) {
        if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
        else if (c === '"') quoted = false;
        else cell += c;
      } else if (c === '"') quoted = true;
      else if (c === sep) { row.push(cell); cell = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        row.push(cell); cell = "";
        if (row.some((x) => x.trim())) rows.push(row);
        row = [];
      } else cell += c;
    }
    row.push(cell);
    if (row.some((x) => x.trim())) rows.push(row);
    if (rows.length < 2) return [];
    const head = rows[0].map((h) => FIELD_OF[key(h)] || "");
    return rows.slice(1).map((r) => {
      const o = {};
      head.forEach((f, i) => { if (f && r[i] !== undefined && String(r[i]).trim()) o[f] = String(r[i]).trim(); });
      return o;
    });
  }

  function fromObject(o) {
    const out = {};
    Object.entries(o || {}).forEach(([k, v]) => {
      const f = FIELD_OF[key(k)];
      if (f && v !== null && v !== undefined && v !== "" && out[f] === undefined) out[f] = v;
    });
    return out;
  }

  /* Returns { rows, error } where rows are plain objects with the Agency Finder's field names */
  function parse(text, filename) {
    text = String(text || "").replace(/^﻿/, "");
    const looksJson = /\.json$/i.test(filename || "") || /^\s*[[{]/.test(text);
    if (looksJson) {
      let data;
      try { data = JSON.parse(text); } catch (e) { return { rows: [], error: "That JSON file couldn't be read. Check it's valid JSON (a list of agencies)." }; }
      if (data && data.app === "Agency Finder") return { rows: [], error: "That's a full backup file. Use Restore from backup for it." };
      const items = Array.isArray(data) ? data : Array.isArray(data && data.agencies) ? data.agencies : null;
      if (!items) return { rows: [], error: "The JSON needs to be a list of agencies, or an object with an \"agencies\" list." };
      return { rows: items.filter((x) => x && typeof x === "object").map(fromObject), error: "" };
    }
    const rows = parseCsv(text);
    if (!rows.length) return { rows: [], error: "No agencies found. The CSV needs a header row (for example name,website,country) and at least one agency." };
    if (!rows.some((r) => r.name || r.website)) return { rows: [], error: "The CSV has no name or website column. Download the template to see the column names." };
    return { rows, error: "" };
  }

  /* ---- Turning rows into agencies ---- */

  function toAgency(r, D, source) {
    const site = website(r.website);
    const cat = String(r.category || "").trim();
    const known = D.CATEGORIES.find((c) => c.toLowerCase() === cat.toLowerCase());
    const specs = list(r.specialisations).map((s) => D.SPECIALISATIONS.find((x) => x.toLowerCase() === s.toLowerCase()) || s);
    const rel = D.RELEVANCE.find((x) => x.toLowerCase() === String(r.wordpressRelevance || "").trim().toLowerCase());
    const email = String(r.recruitmentEmail || "").trim();
    return {
      name: String(r.name || "").trim().replace(/\s+/g, " ").slice(0, 120),
      website: site, country: country(r.country), location: String(r.location || "").trim().slice(0, 120),
      category: known || cat.slice(0, 80), specialisations: specs.slice(0, 12),
      wordpressRelevance: rel || "Unknown",
      careersUrl: link(r.careersUrl), contactUrl: link(r.contactUrl), linkedinUrl: link(r.linkedinUrl),
      recruitmentEmail: /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? email : "",
      notes: String(r.notes || "").trim().slice(0, 1000),
      hiringStatus: "Not checked yet", outreachStatus: "Not contacted",
      verified: false, saved: false, suggested: true, lastChecked: null, source,
    };
  }

  /* What an import would do, without changing anything: { add, dupes, skipped } */
  function plan(rows, existing, D, source) {
    const hosts = new Set(existing.map((a) => host(a.website)).filter(Boolean));
    const ids = new Set(existing.map((a) => a.id));
    const add = [], dupes = [], skipped = [];
    rows.forEach((r, i) => {
      const a = toAgency(r, D, source);
      const line = i + 2;  // the row number as a spreadsheet shows it (row 1 is the header)
      if (!a.name && !a.website) { skipped.push({ line, name: "", reason: "empty row" }); return; }
      if (!a.website) { skipped.push({ line, name: a.name, reason: r.website ? "website isn't a valid address" : "no website" }); return; }
      const h = host(a.website);
      if (!a.name) a.name = h;
      if (hosts.has(h)) { dupes.push({ line, name: a.name, host: h }); return; }
      let id = slug(a.name);
      if (ids.has(id)) id = slug(a.name + "-" + h);
      let n = 2; const base = id;
      while (ids.has(id)) id = base + "-" + n++;
      a.id = id; a.importedAt = new Date().toISOString();
      hosts.add(h); ids.add(id);
      add.push(a);
    });
    return { add, dupes, skipped };
  }

  function summary(p, total) {
    const parts = [`${p.add.length} new ${p.add.length === 1 ? "agency" : "agencies"} to add`];
    if (p.dupes.length) parts.push(`${p.dupes.length} already in your list (skipped)`);
    if (p.skipped.length) parts.push(`${p.skipped.length} skipped: ${p.skipped.slice(0, 5).map((s) => `row ${s.line}${s.name ? " " + s.name : ""} (${s.reason})`).join(", ")}${p.skipped.length > 5 ? ", …" : ""}`);
    return `${total} ${total === 1 ? "row" : "rows"} read. ` + parts.join(". ") + ".";
  }

  /* ---- The shared list on GitHub ---- */

  function shared(agencies) {
    const rows = agencies.filter((a) => a.source !== "seed" && a.website).map((a) => {
      const o = {};
      SHARED_FIELDS.forEach((f) => { if (a[f] !== undefined && a[f] !== "" && !(Array.isArray(a[f]) && !a[f].length)) o[f] = a[f]; });
      return o;
    });
    return { format: 1, updated_at: new Date().toISOString(), note: "Agencies added to the Agency Finder beyond the 40 starting ones. Public business details only.", agencies: rows };
  }

  /* Adds agencies from data/agency-list.json that this browser doesn't have yet. Returns how many were added. */
  function mergeShared(agencies, data, deleted, D) {
    if (!data || !Array.isArray(data.agencies)) return 0;
    const gone = new Set(deleted || []);
    const hosts = new Set(agencies.map((a) => host(a.website)).filter(Boolean));
    const ids = new Set(agencies.map((a) => a.id));
    let added = 0;
    data.agencies.forEach((s) => {
      if (!s || !s.id || gone.has(s.id) || ids.has(s.id)) return;
      const a = toAgency(s, D, "shared");
      const h = host(a.website);
      if (!a.website || !a.name || hosts.has(h)) return;
      a.id = s.id;
      agencies.push(a); hosts.add(h); ids.add(a.id); added++;
    });
    return added;
  }

  const TEMPLATE = "name,website,country,location,category,specialisations,careersUrl,contactUrl,linkedinUrl,notes\n" +
    "Example Agency,https://example.com,Canada,Toronto,Web Design Agency,WordPress; Web Design,https://example.com/careers,,,Builds WordPress sites for clients\n";

  return { parse, plan, summary, shared, mergeShared, host, website, country, TEMPLATE, UPLOAD_URL };
})();
