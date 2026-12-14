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

  return { host, siteSearch, findCareers, findWebsite, standard, role, ROLES };
})();
