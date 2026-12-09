"""Builds the WordPress Playground blueprints and download zips from site/wordpress/src.

The blueprint writes the theme and plugin files straight into the Playground
filesystem, so it has no external file dependencies and works from any host.
"""
import json, os, zipfile

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wordpress'))
SRC = SITE + '/src'

SEED = r"""<?php
require_once '/wordpress/wp-load.php';
wp_set_current_user( 1 );

function ju_page( $title, $slug, $content ) {
	$found = get_page_by_path( $slug );
	if ( $found ) { return $found->ID; }
	return wp_insert_post( array( 'post_type' => 'page', 'post_status' => 'publish', 'post_title' => $title, 'post_name' => $slug, 'post_content' => $content ) );
}

function ju_exists( $title, $type ) {
	return (bool) get_posts( array( 'post_type' => $type, 'title' => $title, 'post_status' => 'any', 'numberposts' => 1, 'fields' => 'ids' ) );
}

/* Clean out the default sample content */
foreach ( array( 'hello-world' ) as $s ) { $p = get_page_by_path( $s, OBJECT, 'post' ); if ( $p ) { wp_delete_post( $p->ID, true ); } }
$sample = get_page_by_path( 'sample-page' ); if ( $sample ) { wp_delete_post( $sample->ID, true ); }

/* Insert the theme's patterns as real blocks so every section is editable on the page */
$registry = WP_Block_Patterns_Registry::get_instance();
$home_blocks = '';
foreach ( array( 'hero', 'services', 'proof', 'cta' ) as $slug ) {
	$pat = $registry->get_registered( 'joy-studio/' . $slug );
	if ( $pat ) { $home_blocks .= $pat['content'] . "\n\n"; }
}
$home = ju_page( 'Home', 'home', $home_blocks );

$work = ju_page( 'Our work', 'work',
	'<!-- wp:group {"align":"wide","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|60"}}},"layout":{"type":"default"}} -->' .
	'<div class="wp-block-group alignwide" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:heading {"level":1} --><h1 class="wp-block-heading">Our work</h1><!-- /wp:heading -->' .
	'<!-- wp:paragraph --><p>This grid comes from the Project Showcase plugin. Add a project in the dashboard and it appears here, with platform filters built automatically.</p><!-- /wp:paragraph -->' .
	'<!-- wp:shortcode -->[joy_projects count="9"]<!-- /wp:shortcode --></div><!-- /wp:group -->' );

$form_id = 0;
$forms = get_posts( array( 'post_type' => 'wpcf7_contact_form', 'numberposts' => 1 ) );
if ( $forms ) { $form_id = $forms[0]->ID; }
$contact = ju_page( 'Contact', 'contact',
	'<!-- wp:group {"style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained"}} -->' .
	'<div class="wp-block-group" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:heading {"level":1} --><h1 class="wp-block-heading">Book an IT assessment</h1><!-- /wp:heading -->' .
	'<!-- wp:paragraph --><p>Tell us about your team and your current setup. The form below is Contact Form 7.</p><!-- /wp:paragraph -->' .
	( $form_id ? '<!-- wp:shortcode -->[contact-form-7 id="' . $form_id . '"]<!-- /wp:shortcode -->' : '' ) . '</div><!-- /wp:group -->' );

$blog = ju_page( 'Insights', 'insights', '' );

$posts = array(
	array( 'How we move a business to Microsoft 365 without a lost email', 'Most migrations fail on the details: shared mailboxes, old aliases and the one printer that scans to email. Here is the checklist we run before cutover weekend.' ),
	array( 'Five signs your backups would not survive a ransomware attack', 'A backup you have never restored is a hope, not a plan. These are the questions we ask every new client in the first week.' ),
	array( 'What a managed IT contract should include in 2026', 'Flat-fee IT has become the norm. The difference between providers is now in response times, security tooling and who owns the documentation.' ),
);
foreach ( $posts as $i => $p ) {
	if ( ! ju_exists( $p[0], 'post' ) ) {
		wp_insert_post( array( 'post_type' => 'post', 'post_status' => 'publish', 'post_title' => $p[0], 'post_excerpt' => $p[1], 'post_content' => '<!-- wp:paragraph --><p>' . $p[1] . '</p><!-- /wp:paragraph -->', 'post_date' => gmdate( 'Y-m-d H:i:s', time() - ( $i + 1 ) * 9 * DAY_IN_SECONDS ) ) );
	}
}

/* Projects for the Project Showcase plugin: real sites from Joy's portfolio */
$projects = array(
	array( 'Scipio Technologies', 'Managed IT and cybersecurity site for a Tennessee provider.', 'Scipio Technologies', 'https://scipiotech.com', 2026, 'WordPress', 'Built from the client brand system' ),
	array( 'Fuse.Cloud', 'Three product lines for IT, voice and internet under one brand.', 'Fuse.Cloud', 'https://fuse.cloud', 2026, 'WordPress', 'Ongoing SEO and speed care' ),
	array( 'Dialog Telecommunications', 'Business internet and phone for western Kentucky companies.', 'Dialog', 'https://calldialog.com', 2026, 'WordPress', 'Launched with full tracking' ),
	array( 'IJA Destek', 'Recurring donation store with automated record keeping.', 'International Journalists Association', 'https://ijadestek.com', 2025, 'Shopify', 'Stripe and n8n automations' ),
	array( 'Joomla to WordPress migration', 'A 50,000-article multilingual publisher moved off Joomla 3.', 'Publishing client', '', 2025, 'WordPress', 'Zero broken URL paths' ),
	array( 'My Smart Homes', 'Booking-led site for a smart home installer in New Jersey.', 'My Smart Homes', 'https://mysmarthomes.us', 2025, 'WordPress', 'Consultation bookings online' ),
);
foreach ( $projects as $p ) {
	if ( ju_exists( $p[0], 'joy_project' ) ) { continue; }
	$id = wp_insert_post( array( 'post_type' => 'joy_project', 'post_status' => 'publish', 'post_title' => $p[0], 'post_excerpt' => $p[1], 'post_content' => '<!-- wp:paragraph --><p>' . $p[1] . '</p><!-- /wp:paragraph -->' ) );
	update_post_meta( $id, '_joy_client', $p[2] );
	if ( $p[3] ) { update_post_meta( $id, '_joy_url', $p[3] ); }
	update_post_meta( $id, '_joy_year', $p[4] );
	update_post_meta( $id, '_joy_result', $p[6] );
	wp_set_object_terms( $id, $p[5], 'joy_platform' );
}

update_option( 'show_on_front', 'page' );
update_option( 'page_on_front', $home );
update_option( 'page_for_posts', $blog );
update_option( 'joy_site_care', array( 'disable_xmlrpc' => true, 'hide_version' => true, 'disable_editor' => false, 'remove_emoji' => false, 'limit_revisions' => false ) );

/* Navigation menu for the block theme header */
$nav = get_posts( array( 'post_type' => 'wp_navigation', 'numberposts' => 1 ) );
if ( ! $nav ) {
	$links = '';
	foreach ( array( $home => 'Home', $work => 'Our work', $blog => 'Insights', $contact => 'Contact' ) as $pid => $label ) {
		$links .= '<!-- wp:navigation-link {"label":"' . $label . '","type":"page","id":' . $pid . ',"url":"' . get_permalink( $pid ) . '","kind":"post-type"} /-->';
	}
	wp_insert_post( array( 'post_type' => 'wp_navigation', 'post_status' => 'publish', 'post_title' => 'Main menu', 'post_content' => $links ) );
}

/* Yoast and Elementor set up redirects and notices on first run; skip them for a clean tour */
delete_transient( '_wpseo_activation_redirect' );
update_option( 'elementor_onboarded', true );
delete_transient( 'elementor_activation_redirect' );
flush_rewrite_rules();
"""


def files_under(base):
    for root, _, names in os.walk(base):
        for n in sorted(names):
            full = os.path.join(root, n)
            yield full, os.path.relpath(full, base)


def write_steps():
    steps = []
    targets = [
        (SRC + '/themes/joy-studio', '/wordpress/wp-content/themes/joy-studio'),
        (SRC + '/plugins/joy-site-care', '/wordpress/wp-content/plugins/joy-site-care'),
        (SRC + '/plugins/joy-projects', '/wordpress/wp-content/plugins/joy-projects'),
    ]
    for local, remote in targets:
        dirs = sorted({os.path.dirname(rel) for _, rel in files_under(local)})
        steps.append({'step': 'mkdir', 'path': remote})
        for d in dirs:
            if d:
                steps.append({'step': 'mkdir', 'path': remote + '/' + d})
        for full, rel in files_under(local):
            steps.append({'step': 'writeFile', 'path': remote + '/' + rel, 'data': open(full).read()})
    return steps


def blueprint(landing):
    steps = []
    steps += write_steps()
    # Site options go first: Elementor hooks blogname changes and needs a logged-in user.
    steps.append({'step': 'setSiteOptions', 'options': {'blogname': 'Northline IT', 'blogdescription': 'Managed IT for growing teams (demo site)', 'permalink_structure': '/%postname%/'}})
    for slug in ['contact-form-7', 'advanced-custom-fields', 'query-monitor', 'wordpress-seo', 'elementor']:
        steps.append({'step': 'installPlugin', 'pluginData': {'resource': 'wordpress.org/plugins', 'slug': slug}, 'options': {'activate': True}})
    steps.append({'step': 'activateTheme', 'themeFolderName': 'joy-studio'})
    steps.append({'step': 'activatePlugin', 'pluginPath': 'joy-site-care/joy-site-care.php'})
    steps.append({'step': 'activatePlugin', 'pluginPath': 'joy-projects/joy-projects.php'})
    steps.append({'step': 'runPHP', 'code': SEED})
    return {
        '$schema': 'https://playground.wordpress.net/blueprint-schema.json',
        'meta': {'title': 'Joy Udoh WordPress lab', 'author': 'Joy Udoh', 'description': 'Joy Studio block theme, Site Care Toolkit and Project Showcase plugins, with a client-style plugin stack.'},
        'landingPage': landing,
        'preferredVersions': {'php': '8.3', 'wp': 'latest'},
        'features': {'networking': True},
        'login': True,
        'steps': steps,
    }


def zip_dir(src, dest, arc):
    with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
        for full, rel in files_under(src):
            z.write(full, arc + '/' + rel)


os.makedirs(SITE + '/downloads', exist_ok=True)
for name, landing in [('blueprint.json', '/wp-admin/'), ('blueprint-site.json', '/')]:
    with open(SITE + '/' + name, 'w') as f:
        json.dump(blueprint(landing), f, indent=1)
zip_dir(SRC + '/themes/joy-studio', SITE + '/downloads/joy-studio.zip', 'joy-studio')
zip_dir(SRC + '/plugins/joy-site-care', SITE + '/downloads/joy-site-care.zip', 'joy-site-care')
zip_dir(SRC + '/plugins/joy-projects', SITE + '/downloads/joy-projects.zip', 'joy-projects')

print('Built blueprint.json, blueprint-site.json and the download zips.')
