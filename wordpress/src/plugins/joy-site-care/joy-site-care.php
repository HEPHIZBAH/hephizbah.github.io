<?php
/**
 * Plugin Name:       Site Care Toolkit
 * Plugin URI:        https://hephizbah.github.io/wordpress/
 * Description:       A dashboard health report and one-click hardening switches, built from the checklist I use to maintain client sites.
 * Version:           1.0.0
 * Requires at least: 6.2
 * Requires PHP:      7.4
 * Author:            Joy Udoh
 * Author URI:        https://hephizbah.github.io/
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       joy-site-care
 *
 * @package JoySiteCare
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Main plugin class. Everything is hooked from register().
 */
final class Joy_Site_Care {

	const OPTION = 'joy_site_care';
	const PAGE   = 'joy-site-care';

	/**
	 * Switch keys, kept free of translation calls so they are safe before init.
	 */
	const KEYS = array( 'disable_xmlrpc', 'hide_version', 'disable_editor', 'remove_emoji', 'limit_revisions' );

	/**
	 * Hardening switches: option key => label and description.
	 *
	 * @return array<string, array{0:string,1:string}>
	 */
	private static function switches() {
		return array(
			'disable_xmlrpc'   => array( __( 'Turn off XML-RPC', 'joy-site-care' ), __( 'Closes a common brute-force and pingback route. Leave on only if an app such as Jetpack needs it.', 'joy-site-care' ) ),
			'hide_version'     => array( __( 'Hide the WordPress version', 'joy-site-care' ), __( 'Removes the generator tag and version strings from scripts and feeds.', 'joy-site-care' ) ),
			'disable_editor'   => array( __( 'Lock the theme and plugin file editor', 'joy-site-care' ), __( 'Stops code edits from wp-admin, so a stolen login cannot inject PHP.', 'joy-site-care' ) ),
			'remove_emoji'     => array( __( 'Remove emoji scripts', 'joy-site-care' ), __( 'Drops an extra script and style from every page. Browsers already draw emoji.', 'joy-site-care' ) ),
			'limit_revisions'  => array( __( 'Keep 10 revisions per post', 'joy-site-care' ), __( 'Stops the posts table growing without limit on busy sites.', 'joy-site-care' ) ),
		);
	}

	/**
	 * Wire up hooks.
	 */
	public static function register() {
		add_action( 'admin_init', array( __CLASS__, 'register_settings' ) );
		add_action( 'admin_menu', array( __CLASS__, 'add_page' ) );
		add_action( 'wp_dashboard_setup', array( __CLASS__, 'add_widget' ) );
		add_filter( 'plugin_action_links_' . plugin_basename( __FILE__ ), array( __CLASS__, 'action_links' ) );
		self::apply_hardening();
	}

	/**
	 * Saved settings merged over defaults.
	 *
	 * @return array<string, bool>
	 */
	public static function settings() {
		$defaults = array_fill_keys( self::KEYS, false );
		$saved    = get_option( self::OPTION, array() );
		return array_merge( $defaults, is_array( $saved ) ? array_map( 'boolval', $saved ) : array() );
	}

	/**
	 * Apply whichever hardening switches are on.
	 */
	private static function apply_hardening() {
		$s = self::settings();

		if ( $s['disable_xmlrpc'] ) {
			add_filter( 'xmlrpc_enabled', '__return_false' );
			add_filter(
				'wp_headers',
				static function ( $headers ) {
					unset( $headers['X-Pingback'] );
					return $headers;
				}
			);
		}

		if ( $s['hide_version'] ) {
			remove_action( 'wp_head', 'wp_generator' );
			add_filter( 'the_generator', '__return_empty_string' );
			$strip = static function ( $src ) {
				return ( is_string( $src ) && strpos( $src, 'ver=' . get_bloginfo( 'version' ) ) !== false ) ? remove_query_arg( 'ver', $src ) : $src;
			};
			add_filter( 'style_loader_src', $strip, 20 );
			add_filter( 'script_loader_src', $strip, 20 );
		}

		if ( $s['disable_editor'] ) {
			add_filter(
				'map_meta_cap',
				static function ( $caps, $cap ) {
					return in_array( $cap, array( 'edit_themes', 'edit_plugins' ), true ) ? array( 'do_not_allow' ) : $caps;
				},
				10,
				2
			);
		}

		if ( $s['remove_emoji'] ) {
			remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
			remove_action( 'admin_print_scripts', 'print_emoji_detection_script' );
			remove_action( 'wp_print_styles', 'print_emoji_styles' );
			remove_action( 'admin_print_styles', 'print_emoji_styles' );
			remove_filter( 'the_content_feed', 'wp_staticize_emoji' );
			remove_filter( 'wp_mail', 'wp_staticize_emoji_for_email' );
		}

		if ( $s['limit_revisions'] ) {
			add_filter(
				'wp_revisions_to_keep',
				static function ( $num ) {
					return ( $num < 0 || $num > 10 ) ? 10 : $num;
				}
			);
		}
	}

	/**
	 * Settings API registration with sanitising callback.
	 */
	public static function register_settings() {
		register_setting(
			self::PAGE,
			self::OPTION,
			array(
				'type'              => 'array',
				'sanitize_callback' => array( __CLASS__, 'sanitize' ),
				'default'           => array(),
			)
		);
	}

	/**
	 * Keep only known keys, stored as booleans.
	 *
	 * @param mixed $input Raw form input.
	 * @return array<string, bool>
	 */
	public static function sanitize( $input ) {
		$clean = array();
		foreach ( self::KEYS as $key ) {
			$clean[ $key ] = ! empty( $input[ $key ] );
		}
		return $clean;
	}

	/**
	 * Tools > Site Care.
	 */
	public static function add_page() {
		add_management_page(
			__( 'Site Care', 'joy-site-care' ),
			__( 'Site Care', 'joy-site-care' ),
			'manage_options',
			self::PAGE,
			array( __CLASS__, 'render_page' )
		);
	}

	/**
	 * Link to settings from the plugins list.
	 *
	 * @param string[] $links Existing links.
	 * @return string[]
	 */
	public static function action_links( $links ) {
		array_unshift( $links, '<a href="' . esc_url( admin_url( 'tools.php?page=' . self::PAGE ) ) . '">' . esc_html__( 'Settings', 'joy-site-care' ) . '</a>' );
		return $links;
	}

	/**
	 * Run every health check.
	 *
	 * @return array<int, array{status:string,label:string,detail:string}>
	 */
	public static function checks() {
		$checks = array();

		// Core version.
		$core_updates = function_exists( 'get_core_updates' ) ? get_core_updates() : array();
		$core_behind  = is_array( $core_updates ) && isset( $core_updates[0]->response ) && 'upgrade' === $core_updates[0]->response;
		$checks[]     = array(
			'status' => $core_behind ? 'warn' : 'good',
			'label'  => __( 'WordPress core', 'joy-site-care' ),
			/* translators: %s: WordPress version. */
			'detail' => $core_behind ? __( 'An update is available.', 'joy-site-care' ) : sprintf( __( 'Running %s, up to date.', 'joy-site-care' ), get_bloginfo( 'version' ) ),
		);

		// PHP version.
		$php_ok   = version_compare( PHP_VERSION, '8.1', '>=' );
		$checks[] = array(
			'status' => $php_ok ? 'good' : 'warn',
			'label'  => __( 'PHP version', 'joy-site-care' ),
			/* translators: %s: PHP version. */
			'detail' => sprintf( $php_ok ? __( 'PHP %s is supported.', 'joy-site-care' ) : __( 'PHP %s is near end of life. Ask the host for 8.2 or newer.', 'joy-site-care' ), PHP_VERSION ),
		);

		// Plugin updates.
		$plugin_updates = get_site_transient( 'update_plugins' );
		$pending        = ( is_object( $plugin_updates ) && ! empty( $plugin_updates->response ) ) ? count( $plugin_updates->response ) : 0;
		$checks[]       = array(
			'status' => $pending ? 'warn' : 'good',
			'label'  => __( 'Plugin updates', 'joy-site-care' ),
			/* translators: %d: number of plugins. */
			'detail' => $pending ? sprintf( _n( '%d plugin needs updating.', '%d plugins need updating.', $pending, 'joy-site-care' ), $pending ) : __( 'All plugins are current.', 'joy-site-care' ),
		);

		// Inactive plugins.
		if ( ! function_exists( 'get_plugins' ) ) {
			require_once ABSPATH . 'wp-admin/includes/plugin.php';
		}
		$inactive = count( get_plugins() ) - count( (array) get_option( 'active_plugins', array() ) );
		$checks[] = array(
			'status' => $inactive > 0 ? 'warn' : 'good',
			'label'  => __( 'Unused plugins', 'joy-site-care' ),
			/* translators: %d: number of plugins. */
			'detail' => $inactive > 0 ? sprintf( _n( '%d inactive plugin. Delete it if it is not needed.', '%d inactive plugins. Delete any that are not needed.', $inactive, 'joy-site-care' ), $inactive ) : __( 'No inactive plugins installed.', 'joy-site-care' ),
		);

		// HTTPS.
		$https    = wp_is_using_https();
		$checks[] = array(
			'status' => $https ? 'good' : 'bad',
			'label'  => __( 'HTTPS', 'joy-site-care' ),
			'detail' => $https ? __( 'Site and admin load over HTTPS.', 'joy-site-care' ) : __( 'The site address is not HTTPS. Install a certificate and update Settings > General.', 'joy-site-care' ),
		);

		// Debug display.
		$debug_on = defined( 'WP_DEBUG_DISPLAY' ) ? ( WP_DEBUG && WP_DEBUG_DISPLAY ) : WP_DEBUG;
		$checks[] = array(
			'status' => $debug_on ? 'bad' : 'good',
			'label'  => __( 'Error display', 'joy-site-care' ),
			'detail' => $debug_on ? __( 'PHP errors show to visitors. Turn off WP_DEBUG_DISPLAY on production.', 'joy-site-care' ) : __( 'Errors are hidden from visitors.', 'joy-site-care' ),
		);

		// Default admin username.
		$admin_user = get_user_by( 'login', 'admin' );
		$checks[]   = array(
			'status' => $admin_user ? 'warn' : 'good',
			'label'  => __( 'Admin username', 'joy-site-care' ),
			'detail' => $admin_user ? __( 'An account called "admin" exists. It is the first name attackers try.', 'joy-site-care' ) : __( 'No account uses the default "admin" name.', 'joy-site-care' ),
		);

		// Search visibility.
		$hidden   = ! get_option( 'blog_public' );
		$checks[] = array(
			'status' => $hidden ? 'warn' : 'good',
			'label'  => __( 'Search engines', 'joy-site-care' ),
			'detail' => $hidden ? __( 'Search engines are asked not to index this site. Fine on staging, wrong after launch.', 'joy-site-care' ) : __( 'The site is open to search engines.', 'joy-site-care' ),
		);

		// Hardening switches.
		$on       = count( array_filter( self::settings() ) );
		$all      = count( self::KEYS );
		$checks[] = array(
			'status' => $on === $all ? 'good' : 'warn',
			'label'  => __( 'Hardening', 'joy-site-care' ),
			/* translators: 1: switches on, 2: total switches. */
			'detail' => sprintf( __( '%1$d of %2$d switches on in Tools > Site Care.', 'joy-site-care' ), $on, $all ),
		);

		return $checks;
	}

	/**
	 * Score out of 100, weighting failures above warnings.
	 *
	 * @param array $checks Results from checks().
	 * @return int
	 */
	private static function score( $checks ) {
		$points = 0;
		foreach ( $checks as $c ) {
			$points += ( 'good' === $c['status'] ) ? 2 : ( ( 'warn' === $c['status'] ) ? 1 : 0 );
		}
		return (int) round( $points / ( count( $checks ) * 2 ) * 100 );
	}

	/**
	 * Shared markup for the checks list.
	 *
	 * @param array $checks Results from checks().
	 */
	private static function render_checks( $checks ) {
		$labels = array(
			'good' => __( 'Good', 'joy-site-care' ),
			'warn' => __( 'Review', 'joy-site-care' ),
			'bad'  => __( 'Fix now', 'joy-site-care' ),
		);
		echo '<ul class="jsc-list">';
		foreach ( $checks as $c ) {
			printf(
				'<li class="jsc-%1$s"><span class="jsc-pill">%2$s</span><strong>%3$s</strong><span class="jsc-detail">%4$s</span></li>',
				esc_attr( $c['status'] ),
				esc_html( $labels[ $c['status'] ] ),
				esc_html( $c['label'] ),
				esc_html( $c['detail'] )
			);
		}
		echo '</ul>';
	}

	/**
	 * Inline admin styles, kept small so the plugin is one file.
	 */
	private static function styles() {
		echo '<style>
		.jsc-score{display:flex;align-items:baseline;gap:10px;margin:4px 0 12px}
		.jsc-score b{font-size:34px;line-height:1}
		.jsc-list{margin:0}
		.jsc-list li{display:grid;grid-template-columns:72px 140px 1fr;gap:10px;align-items:start;padding:8px 0;border-top:1px solid #e2e4e7;margin:0}
		.jsc-pill{display:inline-block;text-align:center;border-radius:99px;padding:1px 8px;font-size:11px;font-weight:600}
		.jsc-good .jsc-pill{background:#d7f2e4;color:#0a5c38}.jsc-warn .jsc-pill{background:#fdf0cf;color:#7a5400}.jsc-bad .jsc-pill{background:#fbd9d6;color:#8a1f11}
		.jsc-detail{color:#50575e}
		@media(max-width:782px){.jsc-list li{grid-template-columns:72px 1fr}.jsc-detail{grid-column:2}}
		</style>';
	}

	/**
	 * Dashboard widget.
	 */
	public static function add_widget() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		wp_add_dashboard_widget( 'joy_site_care', __( 'Site Care report', 'joy-site-care' ), array( __CLASS__, 'render_widget' ) );
	}

	/**
	 * Dashboard widget body.
	 */
	public static function render_widget() {
		$checks = self::checks();
		self::styles();
		/* translators: %d: score out of 100. */
		echo '<p class="jsc-score"><b>' . esc_html( self::score( $checks ) ) . '</b><span>' . esc_html__( 'out of 100', 'joy-site-care' ) . '</span></p>';
		self::render_checks( $checks );
		echo '<p><a class="button button-primary" href="' . esc_url( admin_url( 'tools.php?page=' . self::PAGE ) ) . '">' . esc_html__( 'Open Site Care', 'joy-site-care' ) . '</a></p>';
	}

	/**
	 * Tools > Site Care page.
	 */
	public static function render_page() {
		if ( ! current_user_can( 'manage_options' ) ) {
			return;
		}
		$s      = self::settings();
		$checks = self::checks();
		self::styles();
		?>
		<div class="wrap">
			<h1><?php esc_html_e( 'Site Care', 'joy-site-care' ); ?></h1>
			<p><?php esc_html_e( 'The checks and switches I run on every site I maintain. Turn a switch on, save, and the report updates.', 'joy-site-care' ); ?></p>

			<h2><?php esc_html_e( 'Health report', 'joy-site-care' ); ?></h2>
			<p class="jsc-score"><b><?php echo esc_html( self::score( $checks ) ); ?></b><span><?php esc_html_e( 'out of 100', 'joy-site-care' ); ?></span></p>
			<?php self::render_checks( $checks ); ?>

			<h2 style="margin-top:28px"><?php esc_html_e( 'Hardening switches', 'joy-site-care' ); ?></h2>
			<form method="post" action="options.php">
				<?php settings_fields( self::PAGE ); ?>
				<table class="form-table" role="presentation">
					<?php foreach ( self::switches() as $key => $meta ) : ?>
						<tr>
							<th scope="row"><label for="jsc-<?php echo esc_attr( $key ); ?>"><?php echo esc_html( $meta[0] ); ?></label></th>
							<td>
								<input type="checkbox" id="jsc-<?php echo esc_attr( $key ); ?>" name="<?php echo esc_attr( self::OPTION . '[' . $key . ']' ); ?>" value="1" <?php checked( $s[ $key ] ); ?>>
								<p class="description"><?php echo esc_html( $meta[1] ); ?></p>
							</td>
						</tr>
					<?php endforeach; ?>
				</table>
				<?php submit_button( __( 'Save switches', 'joy-site-care' ) ); ?>
			</form>
		</div>
		<?php
	}
}

Joy_Site_Care::register();
