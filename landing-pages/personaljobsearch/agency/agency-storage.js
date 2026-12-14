/* Agency Finder: everything you change is kept in this browser (localStorage, keys starting "af1:").
 * It is not synced between devices or browsers, and it is never sent to GitHub.
 * Use Settings > Download backup to keep a copy or move it to another device.
 */
window.AFStore = (() => {
  "use strict";
  const P = "af1:";
  const D = window.AF_DATA;
  const get = (k, d) => { try { const v = localStorage.getItem(P + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } };
  const set = (k, v) => { try { localStorage.setItem(P + k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const copy = (o) => JSON.parse(JSON.stringify(o));

  function available() {
    try { localStorage.setItem(P + "test", "1"); localStorage.removeItem(P + "test"); return true; } catch (e) { return false; }
  }

  /* Your agency list. First visit: the 40 starting agencies. Later seed versions only add new ones. */
  function loadAgencies() {
    let list = get("agencies", null);
    if (!Array.isArray(list)) {
      list = copy(D.SEED);
      set("agencies", list);
      set("seedVersion", D.SEED_VERSION);
      return list;
    }
    if (get("seedVersion", 0) < D.SEED_VERSION) {
      const have = new Set(list.map((a) => a.id));
      const deleted = new Set(get("deleted", []));
      D.SEED.forEach((a) => { if (!have.has(a.id) && !deleted.has(a.id)) list.push(copy(a)); });
      set("agencies", list);
      set("seedVersion", D.SEED_VERSION);
    }
    return list;
  }

  function saveAgencies(list) { return set("agencies", list); }

  /* Vacancies you add yourself (collected ones come from data/agency-status.json and aren't stored here) */
  function loadVacancies() { const v = get("vacancies", []); return Array.isArray(v) ? v : []; }
  function saveVacancies(list) { return set("vacancies", list); }

  /* Opportunities you track (Stage 3) */
  function loadOpportunities() { const v = get("opportunities", []); return Array.isArray(v) ? v : []; }
  function saveOpportunities(list) { return set("opportunities", list); }

  /* Outreach contacts (Stage 4). Only ever in this browser: never published, never sent anywhere. */
  function loadOutreach() { const v = get("outreach", []); return Array.isArray(v) ? v : []; }
  function saveOutreach(list) { return set("outreach", list); }
  function settings() {
    return Object.assign({ yourName: "Joy Udoh", portfolio: "https://hephizbah.github.io/", followUpDays: 7 }, get("settings", {}));
  }

  function remember(id) {  // a deleted starting agency stays deleted when the seed list grows
    const deleted = get("deleted", []);
    if (!deleted.includes(id)) { deleted.push(id); set("deleted", deleted); }
  }

  function backup() {
    return {
      app: "Agency Finder", format: 1, exported_at: new Date().toISOString(),
      data: { agencies: get("agencies", []), vacancies: loadVacancies(), opportunities: loadOpportunities(), outreach: loadOutreach(), deleted: get("deleted", []),
        seedVersion: get("seedVersion", D.SEED_VERSION), settings: get("settings", {}) },
    };
  }

  /* Checks a backup file before anything is replaced. Returns an error message, or "" when it worked. */
  function restore(obj) {
    if (!obj || obj.app !== "Agency Finder" || !obj.data || !Array.isArray(obj.data.agencies)) return "This isn't an Agency Finder backup file.";
    const bad = obj.data.agencies.find((a) => !a || typeof a.id !== "string" || typeof a.name !== "string");
    if (bad) return "The backup file is damaged: an agency is missing its name.";
    set("agencies", obj.data.agencies);
    set("vacancies", Array.isArray(obj.data.vacancies) ? obj.data.vacancies : []);
    set("opportunities", Array.isArray(obj.data.opportunities) ? obj.data.opportunities : []);
    set("outreach", Array.isArray(obj.data.outreach) ? obj.data.outreach : []);
    set("deleted", Array.isArray(obj.data.deleted) ? obj.data.deleted : []);
    set("seedVersion", obj.data.seedVersion || D.SEED_VERSION);
    set("settings", obj.data.settings || {});
    return "";
  }

  function reset() {
    ["agencies", "deleted", "seedVersion"].forEach((k) => { try { localStorage.removeItem(P + k); } catch (e) { /* ignore */ } });
    return loadAgencies();
  }

  const AGENCY_COLS = ["name", "website", "country", "location", "category", "specialisations", "wordpressRelevance", "careersUrl",
    "contactUrl", "recruitmentEmail", "linkedinUrl", "hiringStatus", "lastChecked", "verified", "outreachStatus", "saved", "notes"];
  const OUTREACH_COLS = ["agencyName", "contactName", "contactTitle", "email", "linkedinUrl", "contactUrl", "dateFirstContacted",
    "lastContacted", "method", "messageSent", "responseDate", "responseNotes", "followUpDate", "followUpCount", "status", "notes"];
  function csv(list, cols) {
    cols = cols || AGENCY_COLS;
    const cell = (v) => {
      const s = Array.isArray(v) ? v.join("; ") : v === null || v === undefined ? "" : String(v);
      return /[",\n;]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    };
    return [cols.join(",")].concat(list.map((a) => cols.map((c) => cell(a[c])).join(","))).join("\n");
  }

  return { get, set, available, loadAgencies, saveAgencies, loadVacancies, saveVacancies, loadOpportunities, saveOpportunities, loadOutreach, saveOutreach, settings, OUTREACH_COLS, remember, backup, restore, reset, csv };
})();
