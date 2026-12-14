/* Agency Finder, Stage 4: outreach templates.
 * Copy them, or open them in your own email app. Nothing is ever sent from this page.
 * {first} = contact's first name, {agency}, {role}, {name} = your name, {portfolio} = your portfolio link.
 * Edit the wording here to make it sound like you.
 */
window.AF_TEMPLATES = [
  {
    id: "role",
    label: "Applying for an advertised role",
    subject: "{role} application: {name}",
    body: `Hi {first},

I saw that {agency} is hiring a {role}, and I'd like to apply.

I'm a senior web developer working mainly in WordPress. In my current role I look after more than 90 client websites on WordPress, Webflow and Shopify, covering builds, Elementor and Divi work, WooCommerce, speed improvements and migrations between hosts with no downtime.

My portfolio is here: {portfolio}

I work remotely, and I'd be glad to talk whenever suits you.

Best regards,
{name}`,
  },
  {
    id: "whitelabel",
    label: "White-label or partnership pitch",
    subject: "WordPress development support for {agency}",
    body: `Hi {first},

I'm a senior WordPress developer, and I help agencies with the development side of their client work under their own brand.

That could be building sites in Elementor or Divi, WooCommerce work, plugin fixes, speed improvements or moving sites between hosts. I currently look after more than 90 client sites, so I'm used to working inside an agency's process and deadlines.

If {agency} ever has more WordPress work than the team can take on, I'd be happy to help on a project or monthly basis. Some recent work: {portfolio}

Would a short call be useful?

Best regards,
{name}`,
  },
  {
    id: "overflow",
    label: "Maintenance and overflow support",
    subject: "Help with WordPress maintenance at {agency}",
    body: `Hi {first},

I noticed {agency} offers website care for its clients. If that work ever piles up, I can take some of it on: updates, backups, security checks, speed fixes, broken plugins and hosting or DNS changes in cPanel.

I do this daily for a portfolio of more than 90 sites, and I can work to your checklists and report in whatever format you use.

My portfolio: {portfolio}

Happy to start with a small trial if that helps.

Best regards,
{name}`,
  },
  {
    id: "followup",
    label: "Polite follow-up",
    subject: "Following up: {name}",
    body: `Hi {first},

I'm just following up on my earlier message, in case it got buried. I'd still be glad to help {agency} with WordPress development, whether that's a role or project work.

My portfolio is here if it's useful: {portfolio}

No problem at all if the timing isn't right.

Best regards,
{name}`,
  },
  {
    id: "linkedin",
    label: "LinkedIn connection note (short)",
    subject: "",
    body: `Hi {first}, I'm a senior WordPress developer (Elementor, Divi, WooCommerce, migrations) who works with agencies like {agency}. I'd like to connect in case you ever need extra development help. {name}`,
  },
];
