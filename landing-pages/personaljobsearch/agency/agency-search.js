/* Agency Finder: search links. These open Google in a new tab. They are shortcuts, never counted as vacancies. */
window.AFSearch = (() => {
  "use strict";
  const G = "https://www.google.com/search?q=";

  function host(url) {
    try { return new URL(url).hostname.replace(/^www\./, ""); } catch (e) { return ""; }
  }

  /* site:agency.com plus words, e.g. siteSearch(a, "WordPress developer careers") */
  function siteSearch(agency, words) {
    const h = host(agency.website);
    return h ? G + encodeURIComponent(`site:${h} ${words}`.trim()) : "";
  }

  /* Used when no careers page is known yet */
  function findCareers(agency) {
    const h = host(agency.website);
    return h ? G + encodeURIComponent(`site:${h} (careers OR jobs OR "join us" OR vacancies)`) : G + encodeURIComponent(`"${agency.name}" careers`);
  }

  function findWebsite(name) { return G + encodeURIComponent(`"${name}" agency`); }

  /* The seven standard searches for every agency */
  const STANDARD = [["WordPress", "WordPress"], ["Developer", "developer"], ["Careers", "careers"], ["Jobs", "jobs"],
    ["Vacancy", "vacancy OR vacancies"], ["Elementor", "Elementor"], ["PHP", "PHP"]];

  /* The roles to look for */
  const ROLES = ["WordPress Developer", "Senior WordPress Developer", "Junior WordPress Developer", "Elementor Developer",
    "Divi Developer", "WooCommerce Developer", "PHP Developer", "Frontend Developer", "Website Developer",
    "Website Maintenance Specialist", "WordPress Support Specialist", "WordPress Plugin Developer", "Website Designer",
    "Web Developer", "Technical SEO Specialist"];

  function standard(agency) { return STANDARD.map(([label, words]) => [label, siteSearch(agency, words)]); }
  function role(agency, title) { return siteSearch(agency, `"${title}"`); }

  /* Stage 3: signs an agency might outsource, searched on its own site */
  const SIGNALS = [["White label", '"white label" OR "white-label"'], ["Partners", 'partner OR partnership OR "for agencies"'],
    ["Outsourcing", "outsource OR outsourcing"], ["Freelancers", "freelance OR freelancer OR contractor"],
    ["Maintenance plans", '"maintenance plan" OR "care plan" OR "support plan" OR retainer'], ["Elementor", "Elementor"],
    ["Migrations", "migration OR migrate"]];
  function signalSearches(agency) { return SIGNALS.map(([label, words]) => [label, siteSearch(agency, words)]); }

  /* Finding new agencies that outsource, across the web. market: "", "US" or "UK" */
  const DISCOVERY = [
    ["White-label WordPress agencies", '"white label" WordPress development agency'],
    ["Agencies looking for WordPress subcontractors", '"WordPress" subcontractor OR "sub-contractor" agency'],
    ["Overflow development partners", '"overflow" development partner WordPress agency'],
    ["Agencies hiring freelance WordPress developers", 'agency "freelance WordPress developer"'],
    ["WordPress maintenance for agencies", '"WordPress maintenance" "for agencies"'],
    ["Outsourced WordPress development", '"outsourced WordPress development" agency'],
    ["Agency partner programmes", 'WordPress "agency partner" programme OR program'],
    ["Remote contract WordPress developers wanted", '"contract WordPress developer" remote agency'],
  ];
  function discovery(market) {
    const where = market === "UK" ? " UK" : market === "US" ? ' ("United States" OR USA)' : "";
    const gl = market === "UK" ? "&gl=uk" : market === "US" ? "&gl=us" : "";
    return DISCOVERY.map(([label, q]) => [label, G + encodeURIComponent(q + where) + gl]);
  }

  return { host, siteSearch, findCareers, findWebsite, standard, role, ROLES, signalSearches, discovery };
})();
