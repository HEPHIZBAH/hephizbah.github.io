<?php
/**
 * Plugin Name:       Project Showcase
 * Plugin URI:        https://hephizbah.github.io/wordpress/
 * Description:       A Projects post type with client details, admin columns, REST API fields and a [joy_projects] shortcode that renders a filterable portfolio grid.
 * Version:           1.0.0
 * Requires at least: 6.2
 * Requires PHP:      7.4
 * Author:            Joy Udoh
 * Author URI:        https://hephizbah.github.io/
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       joy-projects
 *
 * @package JoyProjects
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Project Showcase plugin.
 */
final class Joy_Projects {

	const CPT   = 'joy_project';
	const TAX   = 'joy_platform';
	const NONCE = 'joy_projects_meta';

	/**
	 * Meta fields: key => label, sanitiser.
	 *
	 * @return array<string, array{0:string,1:callable}>
	 */
	private static function fields() {
		return array(
			'_joy_client' => array( __( 'Client', 'joy-projects' ), 'sanitize_text_field' ),
			'_joy_url'    => array( __( 'Live URL', 'joy-projects' ), 'esc_url_raw' ),
			'_joy_year'   => array( __( 'Year', 'joy-projects' ), 'absint' ),
			'_joy_result' => array( __( 'Result', 'joy-projects' ), 'sanitize_text_field' ),
		);
	}

	/**
	 * Wire up hooks.
	 */
	public static function register() {
		add_action( 'init', array( __CLASS__, 'register_types' ) );
		add_action( 'add_meta_boxes', array( __CLASS__, 'add_box' ) );
		add_action( 'save_post_' . self::CPT, array( __CLASS__, 'save' ), 10, 2 );
		add_filter( 'manage_' . self::CPT . '_posts_columns', array( __CLASS__, 'columns' ) );
		add_action( 'manage_' . self::CPT . '_posts_custom_column', array( __CLASS__, 'column' ), 10, 2 );
		add_shortcode( 'joy_projects', array( __CLASS__, 'shortcode' ) );
		register_activation_hook( __FILE__, array( __CLASS__, 'activate' ) );
	}

	/**
	 * Flush rewrites once so /projects/ works straight away.
	 */
	public static function activate() {
		self::register_types();
		flush_rewrite_rules();
	}

	/**
	 * Post type, platform taxonomy and REST-visible meta.
	 */
	public static function register_types() {
		register_post_type(
			self::CPT,
			array(
				'labels'       => array(
					'name'          => __( 'Projects', 'joy-projects' ),
					'singular_name' => __( 'Project', 'joy-projects' ),
					'add_new_item'  => __( 'Add project', 'joy-projects' ),
					'edit_item'     => __( 'Edit project', 'joy-projects' ),
					'all_items'     => __( 'All projects', 'joy-projects' ),
				),
				'public'       => true,
				'has_archive'  => true,
				'rewrite'      => array( 'slug' => 'projects' ),
				'menu_icon'    => 'dashicons-portfolio',
				'show_in_rest' => true,
				'supports'     => array( 'title', 'editor', 'excerpt', 'thumbnail', 'custom-fields' ),
			)
		);

		register_taxonomy(
			self::TAX,
			self::CPT,
			array(
				'labels'            => array(
					'name'          => __( 'Platforms', 'joy-projects' ),
					'singular_name' => __( 'Platform', 'joy-projects' ),
				),
				'hierarchical'      => false,
				'show_admin_column' => true,
				'show_in_rest'      => true,
				'rewrite'           => array( 'slug' => 'platform' ),
			)
		);

		foreach ( self::fields() as $key => $field ) {
			register_post_meta(
				self::CPT,
				$key,
				array(
					'type'              => '_joy_year' === $key ? 'integer' : 'string',
					'single'            => true,
					'show_in_rest'      => true,
					'sanitize_callback' => $field[1],
					'auth_callback'     => static function () {
						return current_user_can( 'edit_posts' );
					},
				)
			);
		}
	}

	/**
	 * Details box on the edit screen.
	 */
	public static function add_box() {
		add_meta_box( 'joy-project-details', __( 'Project details', 'joy-projects' ), array( __CLASS__, 'render_box' ), self::CPT, 'side' );
	}

	/**
	 * Details box markup.
	 *
	 * @param WP_Post $post Current post.
	 */
	public static function render_box( $post ) {
		wp_nonce_field( self::NONCE, self::NONCE );
		foreach ( self::fields() as $key => $field ) {
			$id = 'joy' . $key;
			printf(
				'<p><label for="%1$s"><strong>%2$s</strong></label><br><input class="widefat" type="%3$s" id="%1$s" name="%4$s" value="%5$s"></p>',
				esc_attr( $id ),
				esc_html( $field[0] ),
				'_joy_url' === $key ? 'url' : ( '_joy_year' === $key ? 'number' : 'text' ),
				esc_attr( $key ),
				esc_attr( (string) get_post_meta( $post->ID, $key, true ) )
			);
		}
	}

	/**
	 * Save the details box.
	 *
	 * @param int     $post_id Post ID.
	 * @param WP_Post $post    Post object.
	 */
	public static function save( $post_id, $post ) {
		if ( ! isset( $_POST[ self::NONCE ] ) || ! wp_verify_nonce( sanitize_key( wp_unslash( $_POST[ self::NONCE ] ) ), self::NONCE ) ) {
			return;
		}
		if ( ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) || ! current_user_can( 'edit_post', $post_id ) || self::CPT !== $post->post_type ) {
			return;
		}
		foreach ( self::fields() as $key => $field ) {
			if ( isset( $_POST[ $key ] ) ) {
				$value = call_user_func( $field[1], wp_unslash( $_POST[ $key ] ) ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotSanitized
				if ( '' === $value || 0 === $value ) {
					delete_post_meta( $post_id, $key );
				} else {
					update_post_meta( $post_id, $key, $value );
				}
			}
		}
	}

	/**
	 * Admin list columns.
	 *
	 * @param string[] $cols Existing columns.
	 * @return string[]
	 */
	public static function columns( $cols ) {
		$date = $cols['date'];
		unset( $cols['date'] );
		$cols['joy_client'] = __( 'Client', 'joy-projects' );
		$cols['joy_year']   = __( 'Year', 'joy-projects' );
		$cols['date']       = $date;
		return $cols;
	}

	/**
	 * Admin list column values.
	 *
	 * @param string $col     Column key.
	 * @param int    $post_id Post ID.
	 */
	public static function column( $col, $post_id ) {
		if ( 'joy_client' === $col ) {
			echo esc_html( (string) get_post_meta( $post_id, '_joy_client', true ) );
		} elseif ( 'joy_year' === $col ) {
			echo esc_html( (string) get_post_meta( $post_id, '_joy_year', true ) );
		}
	}

	/**
	 * [joy_projects count="6" platform="wordpress"] renders a grid with platform filters.
	 *
	 * @param array|string $atts Shortcode attributes.
	 * @return string
	 */
	public static function shortcode( $atts ) {
		$atts = shortcode_atts(
			array(
				'count'    => 6,
				'platform' => '',
			),
			$atts,
			'joy_projects'
		);

		$args = array(
			'post_type'      => self::CPT,
			'posts_per_page' => max( 1, min( 24, absint( $atts['count'] ) ) ),
			'no_found_rows'  => true,
		);
		if ( $atts['platform'] ) {
			$args['tax_query'] = array( // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_tax_query
				array(
					'taxonomy' => self::TAX,
					'field'    => 'slug',
					'terms'    => sanitize_title( $atts['platform'] ),
				),
			);
		}
		$query = new WP_Query( $args );
		if ( ! $query->have_posts() ) {
			return '<p>' . esc_html__( 'No projects yet. Add one under Projects in the dashboard.', 'joy-projects' ) . '</p>';
		}

		$uid       = wp_unique_id( 'joy-projects-' );
		$platforms = array();
		$cards     = '';
		while ( $query->have_posts() ) {
			$query->the_post();
			$id    = get_the_ID();
			$terms = wp_get_post_terms( $id, self::TAX );
			$slugs = array();
			foreach ( $terms as $t ) {
				$platforms[ $t->slug ] = $t->name;
				$slugs[]               = $t->slug;
			}
			$url    = get_post_meta( $id, '_joy_url', true );
			$result = get_post_meta( $id, '_joy_result', true );
			$cards .= sprintf(
				'<article class="joy-p" data-platforms="%1$s"><div class="joy-p-img">%2$s</div><div class="joy-p-body"><p class="joy-p-meta">%3$s</p><h3>%4$s</h3><p>%5$s</p>%6$s%7$s</div></article>',
				esc_attr( implode( ' ', $slugs ) ),
				has_post_thumbnail() ? get_the_post_thumbnail( $id, 'medium_large', array( 'loading' => 'lazy' ) ) : '<span aria-hidden="true">' . esc_html( mb_substr( get_the_title(), 0, 1 ) ) . '</span>',
				esc_html( trim( get_post_meta( $id, '_joy_client', true ) . ' ' . get_post_meta( $id, '_joy_year', true ) ) ),
				esc_html( get_the_title() ),
				esc_html( get_the_excerpt() ),
				$result ? '<p class="joy-p-result">' . esc_html( $result ) . '</p>' : '',
				$url ? '<a href="' . esc_url( $url ) . '" target="_blank" rel="noopener">' . esc_html__( 'Visit live site', 'joy-projects' ) . '</a>' : ''
			);
		}
		wp_reset_postdata();

		$filters = '';
		if ( count( $platforms ) > 1 ) {
			$filters .= '<div class="joy-p-filters" role="group" aria-label="' . esc_attr__( 'Filter projects by platform', 'joy-projects' ) . '"><button type="button" aria-pressed="true" data-f="">' . esc_html__( 'All', 'joy-projects' ) . '</button>';
			foreach ( $platforms as $slug => $name ) {
				$filters .= '<button type="button" aria-pressed="false" data-f="' . esc_attr( $slug ) . '">' . esc_html( $name ) . '</button>';
			}
			$filters .= '</div>';
		}

		ob_start();
		?>
		<style>
		.joy-ps{--joy-line:#d7e0e8;--joy-ink:#0e2a47;--joy-acc:#0c8b8b}
		.joy-p-filters{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}
		.joy-p-filters button{border:1.5px solid var(--joy-line);background:#fff;color:var(--joy-ink);border-radius:99px;padding:8px 16px;font:inherit;font-weight:600;cursor:pointer}
		.joy-p-filters button[aria-pressed="true"]{background:var(--joy-ink);border-color:var(--joy-ink);color:#fff}
		.joy-p-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:22px}
		.joy-p{border:1px solid var(--joy-line);border-radius:14px;overflow:hidden;background:#fff;display:flex;flex-direction:column}
		.joy-p[hidden]{display:none}
		.joy-p-img{aspect-ratio:16/10;background:linear-gradient(135deg,#0e2a47,#0c8b8b);display:grid;place-items:center;color:#fff;font-size:56px;font-weight:700}
		.joy-p-img img{width:100%;height:100%;object-fit:cover}
		.joy-p-body{padding:18px 20px 22px}
		.joy-p-body h3{margin:4px 0 8px;font-size:1.2rem}
		.joy-p-body p{margin:0 0 10px}
		.joy-p-meta{font-size:.85rem;color:#4c6177}
		.joy-p-result{font-weight:600;color:var(--joy-acc)}
		</style>
		<div class="joy-ps" id="<?php echo esc_attr( $uid ); ?>">
			<?php echo $filters; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escaped above. ?>
			<div class="joy-p-grid"><?php echo $cards; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped -- escaped above. ?></div>
		</div>
		<script>
		( function () {
			var root = document.getElementById( <?php echo wp_json_encode( $uid ); ?> );
			if ( ! root ) { return; }
			root.addEventListener( 'click', function ( e ) {
				var b = e.target.closest( '[data-f]' );
				if ( ! b ) { return; }
				var f = b.getAttribute( 'data-f' );
				root.querySelectorAll( '[data-f]' ).forEach( function ( x ) { x.setAttribute( 'aria-pressed', x === b ? 'true' : 'false' ); } );
				root.querySelectorAll( '.joy-p' ).forEach( function ( c ) {
					c.hidden = !! f && ( ' ' + c.getAttribute( 'data-platforms' ) + ' ' ).indexOf( ' ' + f + ' ' ) === -1;
				} );
			} );
		} )();
		</script>
		<?php
		return (string) ob_get_clean();
	}
}

Joy_Projects::register();
