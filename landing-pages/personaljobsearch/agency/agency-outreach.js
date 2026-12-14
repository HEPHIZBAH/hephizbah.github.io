/* Agency Finder, Stage 4: outreach tracker and templates.
 * Nothing is ever sent from here. "Open in email app" hands a draft to your own email program; you press send.
 * Contacts live only in this browser (af1:outreach), are never published, and are included in backups.
 * Started from agencies.js: AFOutreach.init(context) returns { render, reload, dueCount, forAgency, openNew }.
 */
window.AFOutreach = (() => {
  "use strict";

  function init(c) {
    const { D, S, F, esc, ext, isUrl, toast } = c;
    const T = window.AF_TEMPLATES || [];
    const $ = (id) => document.getElementById(id);
    let list = S.loadOutreach();
    let editing = null;
    const st = { view: "contacts", filter: "", q: "", country: "", status: "", tFor: "" };
    const AWAITING = ["Email sent", "LinkedIn contacted", "Awaiting response"];

    // ---- Dates (local calendar days, as YYYY-MM-DD) ----
    const today = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 10); };
    const addDays = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
    const fmt = (iso) => (iso ? new Date(iso + "T12:00:00").toLocaleDateString(undefined, { day: "numeric", month: "short" }) : "");
    const settings = () => S.settings();

    // ---- Rules for the filters ----
    const last = (r) => r.lastContacted || r.dateFirstContacted || "";
    const closed = (r) => D.OUTREACH_CLOSED.includes(r.status);
    const due = (r) => !closed(r) && (r.status === "Follow-up due" || (!!r.followUpDate && r.followUpDate <= today()));
    const awaiting = (r) => AWAITING.includes(r.status);
    const thisWeek = (r) => !!last(r) && last(r) >= addDays(today(), -6);
    const interested = (r) => D.OUTREACH_INTERESTED.includes(r.status);
    const silent14 = (r) => (awaiting(r) || r.status === "Follow-up due") && !r.responseDate && !!last(r) && last(r) <= addDays(today(), -14);
    const FILTERS = [["", "All", () => true], ["week", "Contacted this week", thisWeek], ["awaiting", "Awaiting response", awaiting],
      ["due", "Follow-up due", due], ["interested", "Interested", interested], ["silent", "No response after 14 days", silent14]];
    const group = (s) => (D.OUTREACH_POSITIVE.includes(s) ? "r-positive" : AWAITING.includes(s) || s === "Follow-up due" ? "r-sent" : ["Rejected", "Archived"].includes(s) ? "r-closed" : "");

    const save = () => { if (!S.saveOutreach(list)) toast("Couldn't save. This browser isn't allowing storage."); };
    /* The agency's outreach status follows its most recently updated contact */
    function sync(agencyId) {
      const a = c.byId(agencyId); if (!a) return;
      const mine = list.filter((r) => r.agencyId === agencyId).sort((x, y) => String(y.updatedAt).localeCompare(String(x.updatedAt)));
      a.outreachStatus = mine.length ? mine[0].status : "Not contacted";
      c.persistAgencies();
    }

    // ---- Contacts ----
    function card(r) {
      const a = c.byId(r.agencyId);
      const contact = [r.contactName, r.contactTitle].filter(Boolean).join(", ");
      const facts = [r.method, r.dateFirstContacted ? "first contacted " + fmt(r.dateFirstContacted) : "not contacted yet",
        r.lastContacted && r.lastContacted !== r.dateFirstContacted ? "last " + fmt(r.lastContacted) : "",
        r.followUpCount ? r.followUpCount + (r.followUpCount === 1 ? " follow-up" : " follow-ups") : ""].filter(Boolean).join(" · ");
      const links = [r.email ? `<a href="mailto:${esc(r.email)}">${esc(r.email)}</a>` : "", isUrl(r.linkedinUrl) ? ext(r.linkedinUrl, "LinkedIn") : "",
        isUrl(r.contactUrl) ? ext(r.contactUrl, "Contact page") : ""].filter(Boolean).join(" · ");
      return `<li class="card">
        <div class="tags"><span class="b ${group(r.status)}">${esc(r.status)}</span>${due(r) ? '<span class="b warn">Follow-up due</span>' : ""}${silent14(r) ? '<span class="b">No reply for 14+ days</span>' : ""}</div>
        <h3 class="name">${esc(a ? a.name : r.agencyName || "Agency removed")}</h3>
        ${contact ? `<div>${esc(contact)}</div>` : ""}
        <div class="meta">${esc(facts)}</div>
        ${links ? `<div class="meta">${links}</div>` : ""}
        ${r.responseDate ? `<div class="meta"><strong>Replied ${esc(fmt(r.responseDate))}</strong>${r.responseNotes ? ": " + esc(r.responseNotes) : ""}</div>` : ""}
        ${r.followUpDate && !closed(r) ? `<div class="meta${due(r) ? " due" : ""}">Follow up ${esc(fmt(r.followUpDate))}</div>` : ""}
        ${r.notes ? `<div class="meta">${esc(r.notes)}</div>` : ""}
        <div class="actions">
          <button class="linkbtn" type="button" data-redit="${esc(r.id)}">Edit</button>
          ${!closed(r) && r.dateFirstContacted ? `<button class="linkbtn" type="button" data-rfollow="${esc(r.id)}">Log a follow-up sent</button>` : ""}
          ${!r.responseDate && r.dateFirstContacted ? `<button class="linkbtn" type="button" data-rreply="${esc(r.id)}">Mark as replied</button>` : ""}
          <button class="linkbtn" type="button" data-rtpl="${esc(r.id)}">Templates</button>
        </div>
      </li>`;
    }
    function renderContacts() {
      const fn = (FILTERS.find((f) => f[0] === st.filter) || FILTERS[0])[2];
      $("rFilters").innerHTML = FILTERS.map(([k, label, f]) => `<button class="chip" type="button" data-rfilter="${k}" aria-pressed="${st.filter === k}">${esc(label)}<small>${list.filter(f).length}</small></button>`).join("");
      const q = st.q.trim().toLowerCase();
      const shown = list.filter((r) => {
        const a = c.byId(r.agencyId);
        return fn(r) && (!st.status || r.status === st.status) && (!st.country || (a && a.country === st.country)) &&
          (!q || [a ? a.name : r.agencyName, r.contactName, r.contactTitle, r.notes, r.responseNotes, r.email].join(" ").toLowerCase().includes(q));
      }).sort((x, y) => (due(y) - due(x)) || String(x.followUpDate || "9999").localeCompare(String(y.followUpDate || "9999")) ||
        String(y.updatedAt).localeCompare(String(x.updatedAt)));
      $("rCount").textContent = list.length ? `Showing ${shown.length} of ${list.length} contacts` : "";
      $("rList").innerHTML = shown.length ? shown.map(card).join("")
        : `<li class="empty">${list.length ? "No contacts match." : "No contacts yet. Add one with \"+ Add a contact\", or from an agency's details."}</li>`;
    }

    // ---- Templates ----
    function fill(text, ctx) {
      const s = settings();
      return text.replace(/\{first\}/g, ctx.first || "there").replace(/\{agency\}/g, ctx.agency || "your agency")
        .replace(/\{role\}/g, ctx.role || "WordPress Developer").replace(/\{name\}/g, s.yourName || "")
        .replace(/\{portfolio\}/g, s.portfolio || "");
    }
    function contextFor(value) {
      const [kind, id] = String(value || "").split(":");
      const r = kind === "c" ? list.find((x) => x.id === id) : null;
      const a = r ? c.byId(r.agencyId) : kind === "a" ? c.byId(id) : null;
      return { r, a, first: r && r.contactName ? r.contactName.trim().split(/\s+/)[0] : "", agency: a ? a.name : "", role: $("tRole").value.trim() };
    }
    async function copy(text) {
      try { await navigator.clipboard.writeText(text); return true; } catch (e) {
        const t = Object.assign(document.createElement("textarea"), { value: text }); t.style.position = "fixed"; t.style.opacity = "0";
        document.body.appendChild(t); t.select(); let ok = false; try { ok = document.execCommand("copy"); } catch (x) { ok = false; } t.remove(); return ok;
      }
    }
    function renderTemplates() {
      const opts = ['<option value="">No one in particular (placeholders stay general)</option>']
        .concat(list.slice().sort((x, y) => String(y.updatedAt).localeCompare(String(x.updatedAt))).map((r) => {
          const a = c.byId(r.agencyId);
          return `<option value="c:${esc(r.id)}">${esc((a ? a.name : r.agencyName) + (r.contactName ? " · " + r.contactName : ""))}</option>`;
        }))
        .concat(c.agencies().slice().sort((x, y) => x.name.localeCompare(y.name)).map((a) => `<option value="a:${esc(a.id)}">${esc(a.name)} (no contact yet)</option>`));
      $("tFor").innerHTML = opts.join(""); $("tFor").value = st.tFor;
      if ($("tFor").value !== st.tFor) { st.tFor = ""; $("tFor").value = ""; }
      const ctx = contextFor(st.tFor);
      $("tList").innerHTML = T.map((t) => {
        const subject = fill(t.subject, ctx), body = fill(t.body, ctx);
        const mail = `mailto:${encodeURIComponent((ctx.r && ctx.r.email) || "")}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
        return `<li class="card tpl">
          <h3 class="name">${esc(t.label)}</h3>
          ${subject ? `<div class="subject"><strong>Subject:</strong> ${esc(subject)}</div>` : ""}
          <pre>${esc(body)}</pre>
          <div class="actions">
            <button class="btn small" type="button" data-copy="${esc(t.id)}">Copy message</button>
            ${subject ? `<button class="btn small ghost" type="button" data-copysubject="${esc(t.id)}">Copy subject</button><a class="btn small ghost" href="${esc(mail)}">Open in email app</a>` : ""}
            ${ctx.r ? `<button class="linkbtn" type="button" data-sent="${esc(t.id)}">I've sent this: update ${esc(ctx.r.contactName || "contact")}</button>` : ""}
          </div>
        </li>`;
      }).join("");
      const s = settings();
      $("setName").value = s.yourName; $("setPortfolio").value = s.portfolio; $("setDays").value = s.followUpDays;
    }
    function markSent(tplId) {
      const ctx = contextFor(st.tFor), r = ctx.r, t = T.find((x) => x.id === tplId);
      if (!r || !t) return;
      const now = today(), days = Number(settings().followUpDays) || 7;
      const msg = (t.subject ? "Subject: " + fill(t.subject, ctx) + "\n\n" : "") + fill(t.body, ctx);
      if (tplId === "followup" && r.dateFirstContacted) r.followUpCount = (Number(r.followUpCount) || 0) + 1;
      else r.messageSent = msg;
      if (!r.dateFirstContacted) r.dateFirstContacted = now;
      r.lastContacted = now;
      r.method = tplId === "linkedin" ? "LinkedIn" : r.method || "Email";
      r.status = tplId === "linkedin" ? "LinkedIn contacted" : tplId === "followup" ? "Awaiting response" : "Email sent";
      r.followUpDate = addDays(now, days);
      r.updatedAt = new Date().toISOString();
      save(); sync(r.agencyId); toast(`Updated: ${r.status.toLowerCase()}, follow up on ${fmt(r.followUpDate)}.`); c.rerender();
    }

    function render() {
      document.querySelectorAll("[data-rview]").forEach((b) => {
        b.setAttribute("aria-pressed", b.dataset.rview === st.view);
        if (b.dataset.rview === "contacts") b.textContent = `Contacts (${list.length})`;
      });
      $("rContacts").hidden = st.view !== "contacts"; $("rTemplates").hidden = st.view !== "templates";
      if (st.view === "contacts") renderContacts(); else renderTemplates();
    }

    // ---- Add and edit ----
    function open(r, agencyId) {
      editing = r || null;
      const f = $("rForm"); f.reset(); $("rError").textContent = "";
      f.elements.agencyId.innerHTML = '<option value="">Choose an agency…</option>' + c.agencies().slice().sort((x, y) => x.name.localeCompare(y.name)).map((a) => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join("");
      $("rTitle").textContent = r ? "Edit contact" : "Add a contact";
      $("rDelete").hidden = !r;
      const a = c.byId((r && r.agencyId) || agencyId);
      const v = r || { agencyId: a ? a.id : "", status: "Researching contact", method: "Email", followUpCount: 0,
        contactUrl: a && isUrl(a.contactUrl) ? a.contactUrl : "", email: a ? a.recruitmentEmail || "" : "" };
      ["agencyId", "status", "contactName", "contactTitle", "email", "linkedinUrl", "contactUrl", "method", "dateFirstContacted",
        "followUpDate", "messageSent", "responseDate", "followUpCount", "responseNotes", "notes"].forEach((k) => { if (v[k] !== undefined && v[k] !== null) f.elements[k].value = v[k]; });
      $("rFollowHint").textContent = `Leave it empty to follow up ${settings().followUpDays} days after you contact them.`;
      $("rEditor").showModal(); f.elements.contactName.focus();
    }
    function submit(e) {
      e.preventDefault();
      const f = $("rForm"), val = (k) => f.elements[k].value.trim();
      const err = (m, k) => { $("rError").textContent = m; if (k) f.elements[k].focus(); };
      const a = c.byId(val("agencyId"));
      if (!a) return err("Choose an agency.", "agencyId");
      if (val("email") && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val("email"))) return err("That email address doesn't look right.", "email");
      for (const k of ["linkedinUrl", "contactUrl"]) if (val(k) && !isUrl(val(k))) return err("Links must start with https:// (or http://).", k);
      if (val("responseDate") && val("dateFirstContacted") && val("responseDate") < val("dateFirstContacted")) return err("The reply can't be before you first contacted them.", "responseDate");
      const status = val("status");
      let first = val("dateFirstContacted"), follow = val("followUpDate");
      if (!first && (AWAITING.includes(status) || status === "Follow-up due")) first = today();
      if (first && !follow && !val("responseDate") && !D.OUTREACH_CLOSED.includes(status)) follow = addDays(first, Number(settings().followUpDays) || 7);
      const data = { agencyId: a.id, agencyName: a.name, status, contactName: val("contactName"), contactTitle: val("contactTitle"),
        email: val("email"), linkedinUrl: val("linkedinUrl"), contactUrl: val("contactUrl"), method: val("method"),
        dateFirstContacted: first, followUpDate: follow, messageSent: f.elements.messageSent.value, responseDate: val("responseDate"),
        followUpCount: Math.max(0, parseInt(val("followUpCount"), 10) || 0), responseNotes: val("responseNotes"), notes: val("notes"),
        updatedAt: new Date().toISOString() };
      if (!editing) {  // the same person at the same agency twice?
        const same = (x, y) => x && y && x.toLowerCase() === y.toLowerCase();
        const twin = list.find((r) => r.agencyId === a.id && (same(r.email, data.email) || same(r.contactName, data.contactName)));
        if (twin && !confirm(`${twin.contactName || twin.email} at ${a.name} is already in your contacts. Add them again anyway?`)) return;
      }
      if (editing) {
        if (first && !editing.lastContacted) data.lastContacted = first;
        const moved = editing.agencyId !== a.id ? editing.agencyId : null;
        Object.assign(editing, data);
        if (moved) sync(moved);
      } else list.push(Object.assign({ id: "r" + Date.now().toString(36), createdAt: data.updatedAt, lastContacted: first }, data));
      save(); sync(a.id); $("rEditor").close(); toast(editing ? "Contact updated." : `Contact added for ${a.name}.`); c.rerender();
    }
    function remove() {
      if (!editing || !confirm("Delete this contact and its history? This can't be undone, unless you restore a backup.")) return;
      const id = editing.agencyId;
      list = list.filter((r) => r !== editing);
      save(); sync(id); $("rEditor").close(); toast("Contact deleted."); c.rerender();
    }
    function logFollowUp(id) {
      const r = list.find((x) => x.id === id); if (!r) return;
      const now = today();
      r.followUpCount = (Number(r.followUpCount) || 0) + 1; r.lastContacted = now; r.status = "Awaiting response";
      r.followUpDate = addDays(now, Number(settings().followUpDays) || 7); r.updatedAt = new Date().toISOString();
      save(); sync(r.agencyId); toast(`Follow-up logged. Next one ${fmt(r.followUpDate)}.`); c.rerender();
    }
    function markReplied(id) {
      const r = list.find((x) => x.id === id); if (!r) return;
      r.responseDate = today(); r.status = "Responded"; r.followUpDate = ""; r.updatedAt = new Date().toISOString();
      save(); sync(r.agencyId); c.rerender();
      open(r); $("rForm").elements.responseNotes.focus();
    }

    // ---- Wiring ----
    $("rStatus").innerHTML += D.OUTREACH_STATUSES.map((s) => `<option>${esc(s)}</option>`).join("");
    const f = $("rForm");
    f.elements.status.innerHTML = D.OUTREACH_STATUSES.map((s) => `<option>${esc(s)}</option>`).join("");
    f.elements.method.innerHTML = D.CONTACT_METHODS.map((s) => `<option>${esc(s)}</option>`).join("");
    $("rInsert").innerHTML += T.map((t) => `<option value="${esc(t.id)}">${esc(t.label)}</option>`).join("");
    $("rInsert").addEventListener("change", (e) => {
      const t = T.find((x) => x.id === e.target.value); e.target.value = ""; if (!t) return;
      const a = c.byId(f.elements.agencyId.value);
      const ctx = { first: f.elements.contactName.value.trim().split(/\s+/)[0], agency: a ? a.name : "", role: $("tRole").value.trim() };
      f.elements.messageSent.value = (t.subject ? "Subject: " + fill(t.subject, ctx) + "\n\n" : "") + fill(t.body, ctx);
    });
    f.addEventListener("submit", submit);
    $("rDelete").addEventListener("click", remove);
    $("addContact").addEventListener("click", () => open(null));
    $("rQ").addEventListener("input", (e) => { st.q = e.target.value; renderContacts(); });
    $("rCountry").addEventListener("change", (e) => { st.country = e.target.value; renderContacts(); });
    $("rStatus").addEventListener("change", (e) => { st.status = e.target.value; renderContacts(); });
    $("tFor").addEventListener("change", (e) => { st.tFor = e.target.value; renderTemplates(); });
    $("tRole").addEventListener("input", () => renderTemplates());
    const saveSetting = (k, v) => { S.set("settings", Object.assign(S.get("settings", {}), { [k]: v })); };
    $("setName").addEventListener("change", (e) => { saveSetting("yourName", e.target.value.trim()); renderTemplates(); });
    $("setPortfolio").addEventListener("change", (e) => {
      if (e.target.value && !isUrl(e.target.value.trim())) { toast("The portfolio link must start with https://"); return; }
      saveSetting("portfolio", e.target.value.trim()); renderTemplates();
    });
    $("setDays").addEventListener("change", (e) => { const n = Math.min(60, Math.max(1, parseInt(e.target.value, 10) || 7)); saveSetting("followUpDays", n); renderTemplates(); });
    document.addEventListener("click", async (e) => {
      const t = e.target;
      const v = t.closest("[data-rview]"); if (v) { st.view = v.dataset.rview; render(); }
      const fl = t.closest("[data-rfilter]"); if (fl) { st.filter = fl.dataset.rfilter; renderContacts(); }
      const ed = t.closest("[data-redit]"); if (ed) open(list.find((r) => r.id === ed.dataset.redit));
      const fu = t.closest("[data-rfollow]"); if (fu) logFollowUp(fu.dataset.rfollow);
      const rp = t.closest("[data-rreply]"); if (rp) markReplied(rp.dataset.rreply);
      const tp = t.closest("[data-rtpl]"); if (tp) { st.tFor = "c:" + tp.dataset.rtpl; st.view = "templates"; render(); }
      const sn = t.closest("[data-sent]"); if (sn) markSent(sn.dataset.sent);
      const cp = t.closest("[data-copy], [data-copysubject]");
      if (cp) {
        const tpl = T.find((x) => x.id === (cp.dataset.copy || cp.dataset.copysubject)), ctx = contextFor(st.tFor);
        const ok = await copy(cp.dataset.copy ? fill(tpl.body, ctx) : fill(tpl.subject, ctx));
        toast(ok ? "Copied. Paste it into your email or LinkedIn." : "Couldn't copy. Select the text and copy it yourself.");
      }
      const ac = t.closest("[data-addcontact]"); if (ac) { if ($("details").open) $("details").close(); open(null, ac.dataset.addcontact); }
    });

    return {
      render,
      reload() { list = S.loadOutreach(); },
      dueCount: () => list.filter(due).length,
      all: () => list,
      resync() { new Set(list.map((r) => r.agencyId)).forEach(sync); },
      forAgency: (id) => list.filter((r) => r.agencyId === id),
    };
  }

  return { init };
})();
