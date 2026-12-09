/* Project records for the Work page. One object per site.
   group:  tbg | yildiz | indie
   status: live | offline   (offline sites keep their launch screenshot and lose the link)
   full:   optional full-page screenshot, scrolls on hover
*/
window.JU_GROUPS = {
  tbg: {
    name: 'The Business Growers',
    when: 'Oct 2025 to now',
    note: 'I build and maintain these sites as Senior Web Developer on the TBG web team. Each one starts from a brand system made for that client, then I build it in WordPress and keep it fast, secure and updated after launch.'
  },
  yildiz: {
    name: 'Yildiz Cloud Consulting',
    when: 'Jul 2024 to Oct 2025',
    note: 'Company and product sites I built and managed while on the Yildiz team, plus client e-commerce and migration work for their customers.'
  },
  indie: {
    name: 'Independent and earlier roles',
    when: '2020 to 2024',
    note: 'Client builds from freelance work and earlier roles, across WordPress, React and Laravel.'
  }
};

window.JU_WORK = [
  /* The Business Growers */
  { id: 'scipio', group: 'tbg', status: 'live', name: 'Scipio Technologies', domain: 'scipiotech.com',
    img: 'scipio.webp', full: 'scipio-full.webp', platform: 'wordpress',
    sector: 'Managed IT and cybersecurity', loc: 'Chattanooga, TN',
    summary: 'IT support, security, cloud voice and colocation for small and mid-sized businesses across Tennessee and north Alabama.',
    headline: 'IT Support for Connecting, Protecting & Powering your Business',
    services: ['Managed IT and security', 'Cloud VoIP and unified communications', 'Premium internet', 'Business continuity and disaster recovery', 'Colocation'],
    stack: ['WordPress', 'Divi', 'Elementor', 'GA4'], palette: ['#050505', '#38D430', '#FFFFFF', '#312821', '#948075'] },

  { id: 'fusecloud', group: 'tbg', status: 'live', name: 'Fuse.Cloud', domain: 'fuse.cloud',
    img: 'fusecloud.webp', full: 'fusecloud-full.webp', platform: 'wordpress',
    sector: 'Managed IT, cloud VoIP and internet', loc: 'Jackson, MS',
    summary: 'One partner for managed IT, cloud phones and business internet, for companies replacing three separate vendors.',
    headline: 'Simplifying IT, Voice, & Internet for Modern Businesses',
    services: ['Fuse.IT managed IT', 'Fuse.Go cloud VoIP', 'Fuse.Internet fiber and LTE', 'Cyber Security+'],
    stack: ['WordPress', 'Divi', 'Elementor', 'On-page SEO'], palette: ['#00B2E3', '#F2AC13', '#282A5B', '#112645', '#F4F6F8'] },

  { id: 'aheliotech', group: 'tbg', status: 'live', name: 'AhelioTech', domain: 'aheliotech.com',
    img: 'aheliotech.webp', full: 'aheliotech-full.webp', platform: 'wordpress',
    sector: 'Managed IT, security and connectivity', loc: 'Columbus, OH',
    summary: 'Managed IT, cybersecurity, compliance, voice and fiber for Ohio businesses that want problems caught early.',
    headline: 'Your IT company should know about the problem before you do.',
    services: ['Managed IT', 'Voice and VoIP', 'Internet and fiber', 'Cybersecurity', 'Compliance'],
    stack: ['WordPress', 'Divi', 'Elementor'], palette: ['#FFFFFF', '#EF844B', '#BCC3C9', '#123470', '#6691B5'] },

  { id: 'amatechtel', group: 'tbg', status: 'live', name: 'AMA TechTel', domain: 'amatechtel.com',
    img: 'amatechtel.webp', full: 'amatechtel-full.webp', platform: 'wordpress',
    sector: 'Telecom and managed IT', loc: 'Amarillo, TX',
    summary: 'Internet, voice and managed IT for Texas homes and businesses from one long-standing local provider.',
    headline: 'Serving Texas Homes and Businesses for 30 Years.',
    services: ['Business internet', 'Voice and phone', 'Managed IT', 'Network management'],
    stack: ['WordPress', 'Divi'], palette: ['#FFFFFF', '#444D5C', '#83858D', '#CECED5', '#C84F56'] },

  { id: 'dialog', group: 'tbg', status: 'live', name: 'Dialog Telecommunications', domain: 'calldialog.com',
    img: 'dialog.webp', full: 'dialog-full.webp', platform: 'wordpress',
    sector: 'Business internet, voice and IT', loc: 'Paducah, KY',
    summary: 'Business internet, hosted phones and managed IT for western Kentucky companies that cannot afford downtime.',
    headline: 'Business Internet and Phone Built for Western Kentucky Companies',
    services: ['Business internet', 'Business voice', 'Hosted phone systems', 'Managed IT'],
    stack: ['WordPress', 'Divi', 'Elementor'], palette: ['#1D77BD', '#175F96', '#0E3A5C', '#1B1E21', '#4D4D4D'] },

  { id: 'altaworx', group: 'tbg', status: 'live', name: 'Altaworx', domain: 'altaworx.com',
    img: 'altaworx.webp', full: 'altaworx-full.webp', platform: 'wordpress',
    sector: 'Telecom for channel partners', loc: '',
    summary: 'White label internet, mobility, voice and IoT for channel partners and resellers building their own telecom offer.',
    headline: 'A Telecom Ecosystem Built for Your Growth',
    services: ['White label solutions', 'Internet', 'Mobility', 'Voice', 'IoT'],
    stack: ['WordPress', 'Divi'], palette: ['#FAFAFA', '#849BA9', '#D1D5D9', '#425F83', '#FFFFFF'] },

  /* Yildiz Cloud Consulting */
  { id: 'yildiz', group: 'yildiz', status: 'live', name: 'Yildiz Cloud Consulting', domain: 'yildizconsulting.us',
    img: 'yildiz.webp', platform: 'wordpress',
    sector: 'Cloud, AI agents and app development', loc: 'Wayne, NJ',
    summary: 'The consultancy\'s own website, covering cloud migration, AI agents and custom app development.',
    role: 'WordPress build, hosting and ongoing management',
    stack: ['WordPress', 'Elementor', 'cPanel'] },

  { id: 'insiderwire', group: 'yildiz', status: 'live', name: 'Insider Wire', domain: 'insiderwire.us',
    img: 'insiderwire.webp', platform: 'custom',
    sector: 'Investor research SaaS', loc: '',
    summary: 'A subscription product that brings insider buying, fund filings and congressional trades into one feed, with web and mobile apps.',
    role: 'Web development and site management',
    stack: ['Web platform', 'Subscriptions', 'Analytics'] },

  { id: 'guzelboard', group: 'yildiz', status: 'live', name: 'Guzel Board', domain: 'guzelboard.com',
    img: 'guzelboard.webp', platform: 'custom',
    sector: 'Digital signage software', loc: '',
    summary: 'Free digital signage for Fire TV, Android TV and smart TVs, with a web dashboard for uploading and scheduling content.',
    role: 'Web development and site management',
    stack: ['Custom web platform', 'Product marketing site'] },

  { id: 'mysmarthomes', group: 'yildiz', status: 'live', name: 'My Smart Homes', domain: 'mysmarthomes.us',
    img: 'mysmarthomes.webp', platform: 'wordpress',
    sector: 'Smart home installation', loc: 'North New Jersey',
    summary: 'A booking-led site for a Lutron-certified smart home installer, built to turn visitors into consultations.',
    role: 'WordPress build and ongoing management',
    stack: ['WordPress', 'Elementor', 'Lead forms'] },

  { id: 'ijadestek', group: 'yildiz', status: 'live', name: 'IJA Destek', domain: 'ijadestek.com',
    img: 'ijadestek.webp', platform: 'shopify',
    sector: 'Donations for a journalists association', loc: 'Turkey',
    summary: 'A Shopify store where supporters choose a monthly donation plan from 15 to 500 EUR for the International Journalists Association.',
    role: 'Shopify build, payments and automation',
    stack: ['Shopify', 'Liquid', 'Stripe API', 'Pabbly Connect', 'Zapier', 'n8n'] },

  { id: 'null-glasses', group: 'yildiz', status: 'offline', name: 'NULL AI Glasses', domain: 'nullhereandthere.myshopify.com',
    img: 'null-glasses.webp', platform: 'shopify',
    sector: 'E-commerce for an AI glasses brand', loc: 'Singapore',
    summary: 'A product-drop store for an AI eyewear company, connected to TikTok Shop and shipping. The store has since closed.',
    role: 'Shopify build and integrations',
    stack: ['Shopify', 'Liquid', 'Stripe API', 'TikTok Shop', 'EasyParcel', 'Zapier'] },

  /* Independent and earlier */
  { id: 'alphascientific', group: 'indie', status: 'live', name: 'Alpha Scientific', domain: 'alphascientific.co.uk',
    img: 'alphascientific.webp', platform: 'wordpress',
    sector: 'Water testing laboratory', loc: 'United Kingdom',
    summary: 'An online presence for a UKAS-accredited water and air testing company serving healthcare and commercial clients.',
    role: 'WordPress design and build',
    stack: ['WordPress', 'Nicepage', 'UI design'] },

  { id: 'trypinc', group: 'indie', status: 'live', name: 'TRYP Transportation', domain: 'trypinc.ca',
    img: 'trypinc.webp', platform: 'react',
    sector: 'Transport platform', loc: 'Canada',
    summary: 'A ride and transport platform for moving people around Canadian cities.',
    role: 'Front-end development',
    stack: ['React', 'CSS3', 'Bootstrap', 'MySQL'] },

  { id: 'dentcare', group: 'indie', status: 'offline', name: 'Dentalcare Foundation', domain: 'dentcarefoundation.org',
    img: 'dentcare.webp', platform: 'wordpress',
    sector: 'Oral health NGO', loc: 'Nigeria',
    summary: 'A website for a nonprofit providing free oral care in underserved Nigerian communities, with programmes, volunteers and donations.',
    role: 'Web and WordPress developer',
    stack: ['WordPress', 'Elementor', 'UI design'] },

  { id: 'anitaseries', group: 'indie', status: 'offline', name: 'The Anita Series', domain: 'theanitaseries.com',
    img: 'anitaseries.webp', platform: 'wordpress',
    sector: 'Children\'s books', loc: '',
    summary: 'A site promoting a series of children\'s storybooks about oral health, with songs and videos.',
    role: 'WordPress design and build',
    stack: ['WordPress', 'Elementor', 'UI design'] },

  { id: 'smartnutrichoice', group: 'indie', status: 'offline', name: 'SmartNutrichoices', domain: 'smartnutrichoice.com',
    img: 'smartnutrichoice.webp', platform: 'wordpress',
    sector: 'Nutrition blog and consultancy', loc: '',
    summary: 'A nutrition blog and consultancy site organised by audience, from athletes to children.',
    role: 'Software engineer',
    stack: ['WordPress', 'Elementor', 'UI design'] },

  { id: 'diptot', group: 'indie', status: 'offline', name: 'Diptot International', domain: 'apply.diptotinternationalconsult.ca',
    img: 'diptot.webp', platform: 'react',
    sector: 'Online courses', loc: 'Canada',
    summary: 'An education platform for buying and taking professional courses in the Canadian market.',
    role: 'Front-end development',
    stack: ['React', 'CSS3', 'Bootstrap', 'MySQL'] },

  { id: 'esolution', group: 'indie', status: 'offline', name: 'E-Solutions Technologies', domain: 'esolutiontec.com',
    img: 'esolution.webp', platform: 'react',
    sector: 'Software development firm', loc: 'United Kingdom',
    summary: 'A UI overhaul for a UK software development company\'s marketing site.',
    role: 'React developer',
    stack: ['React', 'CSS3', 'Bootstrap'] },

  { id: 'buzplace', group: 'indie', status: 'offline', name: 'Buzplace', domain: 'buzplace.com',
    img: 'buzplace.webp', platform: 'laravel',
    sector: 'Business networking app', loc: '',
    summary: 'A web application with a payment gateway and custom email-based sign-in for a business networking platform.',
    role: 'Full-stack development',
    stack: ['Laravel', 'PHP', 'HTML5', 'Bootstrap'] },

  { id: 'ovation', group: 'indie', status: 'offline', name: 'Ovation Cleaning', domain: 'cleaning.ovationint.co.uk',
    img: 'ovation.webp', platform: 'wordpress',
    sector: 'Cleaning services', loc: '',
    summary: 'A lead-generating site for a commercial and residential cleaning company.',
    role: 'WordPress design and build',
    stack: ['WordPress', 'Nicepage', 'UI design'] }
];
