/* Agency Finder, Stage 3: opportunities.
 * Business opportunities (developer partnerships and advertised contract work), kept apart from vacancies.
 * Potential agency clients are shown with evidence from their own homepage. Offering WordPress services never marks an agency as hiring.
 * Started from agencies.js: AFOpps.init(context) returns { render }.
 */
window.AFOpps = (() => {
  "use strict";

  function init(c) {
    const { D, S, F, esc, ext, safe, isUrl, toast } = c;
    const $ = (id) => document.getElementById(id);
    let opps = S.loadOpportunities();
    let editing = null;
    const st = { view: (S.get("ui", {}).oview) || "pipeline", q: "", country: "", category: "", type: "", tech: "", status: "",
      open: true, pCountry: "", pTech: "", pService: "", pWp: false, pNew: false, dMarket: "" };
    const todayIso = () => new Date().toISOString().slice(0, 10);
    const statusClass = (s) => "status-" + String(s).split(" ")[0];
    const save = () => { if (!S.saveOpportunities(opps)) toast("Couldn't save. This browser isn't allowing storage."); };
    const agencyOf = (o) => c.byId(o.agencyId);
    const isOpen = (o) => !D.OPP_CLOSED.includes(o.status);
    const due = (o) => isOpen(o) && o.nextActionDate && o.nextActionDate <= todayIso();
    const fmt = (d) => (d ? new Date(d + "T12:00:00").toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }) : "");
    const signalsOf = (a) => { const r = c.auto(a); return (r && r.signals) || null; };

    // ---- Pipeline ----
    function matches(o) {
      const a = agencyOf(o), q = st.q.trim().toLowerCase();
      return (!st.country || (a && a.country === st.country)) && (!st.category || o.category === st.category) &&
        (!st.type || o.type === st.type) && (!st.tech || (o.technologies || []).includes(st.tech)) &&
        (!st.status || o.status === st.status) && (!st.open || st.status || isOpen(o)) &&
        (!q || [a ? a.name : o.agencyName, o.description, o.notes, o.nextAction, o.type].join(" ").toLowerCase().includes(q));
    }
    function card(o) {
      const a = agencyOf(o);
      return `<li class="card">
        <div class="tags"><span class="b info">${esc(o.category)}</span><span class="b ${statusClass(o.status)}">${esc(o.status)}</span>${due(o) ? '<span class="b warn">Next action due</span>' : ""}</div>
        <h3 class="name">${esc(a ? a.name : o.agencyName || "Agency removed")}</h3>
        <div class="meta">${esc([o.type, a ? a.country : ""].filter(Boolean).join(" · "))}</div>
        <div>${esc(o.description).replace(/\n/g, "<br>")}</div>
        ${(o.technologies || []).length ? `<div class="tags">${o.technologies.map((t) => `<span class="b">${esc(t)}</span>`).join("")}</div>` : ""}
        <div class="meta">${[o.estimatedValue ? "Value: " + esc(o.estimatedValue) : "", o.dateDiscovered ? "Found " + esc(fmt(o.dateDiscovered)) : ""].filter(Boolean).join(" · ")}</div>
        ${o.nextAction || o.nextActionDate ? `<div class="meta${due(o) ? " due" : ""}">Next: ${esc(o.nextAction || "—")}${o.nextActionDate ? " (" + esc(fmt(o.nextActionDate)) + ")" : ""}</div>` : ""}
        <div class="actions">${isUrl(o.sourceUrl) ? ext(o.sourceUrl, "Source") : ""}${a ? `<button class="linkbtn" type="button" data-details="${esc(a.id)}">Agency details</button>` : ""}
          <button class="linkbtn" type="button" data-editopp="${esc(o.id)}">Edit</button></div>
      </li>`;
    }
    function renderPipeline() {
      const counts = {};
      opps.forEach((o) => { counts[o.status] = (counts[o.status] || 0) + 1; });
      $("oStatusChips").innerHTML = [`<button class="chip" type="button" data-ostatus="" aria-pressed="${!st.status}">All<small>${opps.length}</small></button>`]
        .concat(D.OPP_STATUSES.map((s) => `<button class="chip" type="button" data-ostatus="${esc(s)}" aria-pressed="${st.status === s}">${esc(s)}<small>${counts[s] || 0}</small></button>`)).join("");
      const list = opps.filter(matches).sort((x, y) => (due(y) - due(x)) ||
        String(x.nextActionDate || "9999").localeCompare(String(y.nextActionDate || "9999")) || String(y.updatedAt).localeCompare(String(x.updatedAt)));
      $("oCount").textContent = opps.length ? `Showing ${list.length} of ${opps.length} opportunities` : "";
      $("oList").innerHTML = list.length ? list.map(card).join("")
        : `<li class="empty">${opps.length ? "No opportunities match these filters." : "No opportunities yet. Look through Potential agency clients, or add one with \"+ Add an opportunity\"."}</li>`;
    }

    // ---- Potential agency clients ----
    function prospect(a) {
      const sg = signalsOf(a), r = c.auto(a);
      const wpRoles = c.collected().filter((v) => v.agencyId === a.id && v.status === "Listed" && (v.keywords || []).length).length;
      const tracked = opps.filter((o) => o.agencyId === a.id && isOpen(o)).length;
      const chips = [];
      if (sg && sg.wordpress_site) chips.push(`<span class="b ok">Site runs on WordPress</span>`);
      (sg ? sg.services : []).forEach((s) => chips.push(`<span class="b info">${esc(s)}</span>`));
      (sg ? sg.tech : []).filter((t) => t !== "HTML/CSS").forEach((t) => chips.push(`<span class="b">${esc(t)}</span>`));
      if (wpRoles) chips.push(`<span class="b ok">${wpRoles} WordPress or web ${wpRoles === 1 ? "role" : "roles"} advertised</span>`);
      return `<li class="card">
        <div class="card-head"><div><h3 class="name">${esc(a.name)}</h3>
          <div class="meta">${esc([a.country, a.category].filter(Boolean).join(" · "))}${tracked ? ` · <strong>${tracked} open in your pipeline</strong>` : ""}</div></div></div>
        <div class="tags">${chips.join("") || `<span class="meta">${r ? "No signals found on the homepage." : "Not checked automatically yet."}</span>`}</div>
        ${sg ? `<div class="signal-note">From ${ext(r.final_url || a.website, "the homepage")}, checked ${esc(new Date(r.checked_at).toLocaleDateString())}</div>` : ""}
        <div class="actions"><button class="btn small" type="button" data-addopp="${esc(a.id)}">+ Add opportunity</button>
          <button class="linkbtn" type="button" data-details="${esc(a.id)}">Details</button></div>
        <div class="actions" style="font-weight:500">Search their site: ${F.signalSearches(a).map(([l, u]) => ext(u, l)).join(" ")}</div>
      </li>`;
    }
    function renderProspects() {
      const all = c.agencies();
      const list = all.filter((a) => {
        const sg = signalsOf(a);
        return (!st.pCountry || a.country === st.pCountry) && (!st.pTech || (sg && sg.tech.includes(st.pTech))) &&
          (!st.pService || (sg && sg.services.includes(st.pService))) && (!st.pWp || (sg && sg.wordpress_site)) &&
          (!st.pNew || !opps.some((o) => o.agencyId === a.id));
      }).sort((x, y) => {
        const score = (a) => { const sg = signalsOf(a); return sg ? sg.services.length * 2 + (sg.wordpress_site ? 2 : 0) + sg.tech.length : -1; };
        return score(y) - score(x) || x.name.localeCompare(y.name);
      });
      $("pCount").textContent = `${list.length} of ${all.length} agencies`;
      $("pList").innerHTML = list.length ? list.map(prospect).join("") : `<li class="empty">No agencies match these filters.</li>`;
    }

    // ---- Find more ----
    function renderDiscover() {
      document.querySelectorAll("[data-dmarket]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.dmarket === st.dMarket));
      $("dList").innerHTML = F.discovery(st.dMarket).map(([label, url]) => `<li>${ext(url, label)}<div class="meta">${esc(decodeURIComponent(url.split("q=")[1].split("&")[0]))}</div></li>`).join("");
    }

    const NOTES = {
      pipeline: "Possible business, not vacancies: developer partnerships (no job ad) and advertised contract work. Saved in this browser.",
      prospects: "Agencies sorted by what their own homepage shows: whether the site runs on WordPress, which tools it mentions, and services like white-label work or care plans. This shows the kind of work they do, not that they're hiring or outsourcing.",
      discover: "Google searches for agencies that outsource WordPress work. They open in a new tab, aren't opportunities until you add one, and aren't counted.",
    };
    function render() {
      document.querySelectorAll("[data-oview]").forEach((b) => {
        b.setAttribute("aria-pressed", b.dataset.oview === st.view);
        if (b.dataset.oview === "pipeline") b.textContent = `Your pipeline (${opps.filter(isOpen).length})`;
      });
      $("oNote").textContent = NOTES[st.view];
      $("oPipeline").hidden = st.view !== "pipeline"; $("oProspects").hidden = st.view !== "prospects"; $("oDiscover").hidden = st.view !== "discover";
      if (st.view === "pipeline") renderPipeline();
      if (st.view === "prospects") renderProspects();
      if (st.view === "discover") renderDiscover();
    }

    // ---- Add and edit ----
    function fill(el, values, first) { el.innerHTML = (first || "") + values.map((v) => `<option>${esc(v)}</option>`).join(""); }
    function open(o, agencyId) {
      editing = o || null;
      const f = $("oForm"); f.reset(); $("oError").textContent = "";
      f.elements.agencyId.innerHTML = '<option value="">Choose an agency…</option>' + c.agencies().slice().sort((a, b) => a.name.localeCompare(b.name))
        .map((a) => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join("");
      $("oTitle").textContent = o ? "Edit opportunity" : "Add an opportunity";
      $("oDelete").hidden = !o;
      const v = o || { agencyId: agencyId || "", category: "Developer partnership", type: D.OPP_TYPES[0], status: "New prospect", dateDiscovered: todayIso(), technologies: [] };
      if (!o && agencyId) {  // start from what the homepage showed
        const a = c.byId(agencyId), sg = a && signalsOf(a);
        if (sg) v.technologies = sg.tech.filter((t) => D.TECHNOLOGIES.includes(t));
        if (sg && sg.services.length) v.description = `Their homepage mentions: ${sg.services.join(", ").toLowerCase()}.`;
      }
      ["agencyId", "category", "type", "status", "description", "sourceUrl", "dateDiscovered", "estimatedValue", "nextAction", "nextActionDate", "notes"]
        .forEach((k) => { if (v[k] !== undefined && v[k] !== null) f.elements[k].value = v[k]; });
      f.querySelectorAll("input[name=otech]").forEach((b) => { b.checked = (v.technologies || []).includes(b.value); });
      catNote();
      $("oEditor").showModal(); f.elements.description.focus();
    }
    function catNote() { $("oCatNote").textContent = D.OPP_CATEGORY_NOTES[$("oForm").elements.category.value] || ""; }
    function submit(e) {
      e.preventDefault();
      const f = $("oForm"), val = (k) => f.elements[k].value.trim();
      const err = (m, k) => { $("oError").textContent = m; if (k) f.elements[k].focus(); };
      const a = c.byId(val("agencyId"));
      if (!a) return err("Choose an agency. Add it in the Directory first if it isn't listed.", "agencyId");
      if (!val("description")) return err("Add a short description of the opportunity.", "description");
      if (val("sourceUrl") && !isUrl(val("sourceUrl"))) return err("The link must start with https:// (or http://).", "sourceUrl");
      if (val("category") === "Advertised contract work" && !isUrl(val("sourceUrl"))) return err("Advertised work needs a link to the ad.", "sourceUrl");
      const data = { agencyId: a.id, agencyName: a.name, category: val("category"), type: val("type"), status: val("status"),
        technologies: [...f.querySelectorAll("input[name=otech]:checked")].map((b) => b.value), description: val("description"),
        sourceUrl: val("sourceUrl"), dateDiscovered: val("dateDiscovered") || todayIso(), estimatedValue: val("estimatedValue"),
        nextAction: val("nextAction"), nextActionDate: val("nextActionDate"), notes: val("notes"), updatedAt: new Date().toISOString() };
      const twin = opps.find((o) => o !== editing && o.agencyId === a.id && o.type === data.type && isOpen(o));
      if (twin && !confirm(`You already have an open "${twin.type}" opportunity with ${a.name}. Add another one?`)) return;
      if (editing) Object.assign(editing, data);
      else opps.push(Object.assign({ id: "o" + Date.now().toString(36), createdAt: data.updatedAt }, data));
      save(); $("oEditor").close(); toast(editing ? "Opportunity updated." : `Opportunity added for ${a.name}.`); c.rerender();
    }
    function remove() {
      if (!editing || !confirm("Delete this opportunity? This can't be undone, unless you restore a backup.")) return;
      opps = opps.filter((o) => o !== editing);
      save(); $("oEditor").close(); toast("Opportunity deleted."); c.rerender();
    }

    // ---- Wiring ----
    fill($("oCategory"), D.OPP_CATEGORIES, '<option value="">Both kinds</option>');
    fill($("oType"), D.OPP_TYPES, '<option value="">All types</option>');
    fill($("oTech"), D.TECHNOLOGIES, '<option value="">All technologies</option>');
    fill($("pTech"), D.TECHNOLOGIES, '<option value="">Any technology</option>');
    fill($("pService"), ["White-label work", "Maintenance or care plans", "Works with freelancers", "Partners with agencies", "Outsourcing", "Website migrations"], '<option value="">Any signal</option>');
    const f = $("oForm");
    fill(f.elements.category, D.OPP_CATEGORIES); fill(f.elements.type, D.OPP_TYPES); fill(f.elements.status, D.OPP_STATUSES);
    $("oTechBoxes").innerHTML = D.TECHNOLOGIES.map((t) => `<label class="check"><input type="checkbox" name="otech" value="${esc(t)}"> ${esc(t)}</label>`).join("");
    f.elements.category.addEventListener("change", catNote);
    f.addEventListener("submit", submit);
    $("oDelete").addEventListener("click", remove);
    $("addOpp").addEventListener("click", () => open(null));
    const bind = (id, key, ev, get) => $(id).addEventListener(ev || "change", (e) => { st[key] = get ? get(e) : e.target.value; render(); });
    bind("oQ", "q", "input"); bind("oCountry", "country"); bind("oCategory", "category"); bind("oType", "type"); bind("oTech", "tech");
    bind("oOpen", "open", "change", (e) => e.target.checked);
    bind("pCountry", "pCountry"); bind("pTech", "pTech"); bind("pService", "pService");
    bind("pWp", "pWp", "change", (e) => e.target.checked); bind("pNew", "pNew", "change", (e) => e.target.checked);
    document.addEventListener("click", (e) => {
      const t = e.target;
      const v = t.closest("[data-oview]"); if (v) { st.view = v.dataset.oview; S.set("ui", Object.assign(S.get("ui", {}), { oview: st.view })); render(); }
      const s = t.closest("[data-ostatus]"); if (s) { st.status = s.dataset.ostatus; render(); }
      const d = t.closest("[data-dmarket]"); if (d) { st.dMarket = d.dataset.dmarket; render(); }
      const ad = t.closest("[data-addopp]"); if (ad) open(null, ad.dataset.addopp);
      const ed = t.closest("[data-editopp]"); if (ed) open(opps.find((o) => o.id === ed.dataset.editopp));
    });

    return {
      render,
      reload() { opps = S.loadOpportunities(); },
      forAgency: (id) => opps.filter((o) => o.agencyId === id),
      count: () => opps.filter(isOpen).length,
    };
  }

  return { init };
})();
