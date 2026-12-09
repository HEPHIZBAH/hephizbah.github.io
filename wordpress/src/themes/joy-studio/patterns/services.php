<?php
/**
 * Title: Three services
 * Slug: joy-studio/services
 * Categories: joy-studio, services
 * Description: Section heading with three service cards.
 *
 * @package JoyStudio
 */

$joy_studio_services = array(
	array( __( 'Managed IT', 'joy-studio' ), __( 'Devices, networks and Microsoft 365 looked after by one team, with a named engineer who knows your setup.', 'joy-studio' ) ),
	array( __( 'Cybersecurity', 'joy-studio' ), __( 'Endpoint protection, phishing training and tested backups, so one bad click does not stop the business.', 'joy-studio' ) ),
	array( __( 'Cloud and voice', 'joy-studio' ), __( 'Move files, phones and line-of-business apps to the cloud without a weekend of downtime.', 'joy-studio' ) ),
);
?>
<!-- wp:group {"anchor":"services","align":"full","style":{"spacing":{"padding":{"top":"var:preset|spacing|60","bottom":"var:preset|spacing|60"}}},"layout":{"type":"constrained"}} -->
<div id="services" class="wp-block-group alignfull" style="padding-top:var(--wp--preset--spacing--60);padding-bottom:var(--wp--preset--spacing--60)"><!-- wp:heading {"textAlign":"left","align":"wide"} -->
<h2 class="wp-block-heading alignwide has-text-align-left"><?php esc_html_e( 'One partner for the whole stack', 'joy-studio' ); ?></h2>
<!-- /wp:heading -->

<!-- wp:columns {"align":"wide"} -->
<div class="wp-block-columns alignwide">
<?php foreach ( $joy_studio_services as $joy_studio_service ) : ?>
<!-- wp:column -->
<div class="wp-block-column"><!-- wp:group {"className":"is-style-card","style":{"spacing":{"padding":{"top":"var:preset|spacing|40","bottom":"var:preset|spacing|40","left":"var:preset|spacing|40","right":"var:preset|spacing|40"}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group is-style-card" style="padding-top:var(--wp--preset--spacing--40);padding-right:var(--wp--preset--spacing--40);padding-bottom:var(--wp--preset--spacing--40);padding-left:var(--wp--preset--spacing--40)"><!-- wp:heading {"level":3} -->
<h3 class="wp-block-heading"><?php echo esc_html( $joy_studio_service[0] ); ?></h3>
<!-- /wp:heading -->

<!-- wp:paragraph {"textColor":"muted"} -->
<p class="has-muted-color has-text-color"><?php echo esc_html( $joy_studio_service[1] ); ?></p>
<!-- /wp:paragraph --></div>
<!-- /wp:group --></div>
<!-- /wp:column -->
<?php endforeach; ?>
</div>
<!-- /wp:columns --></div>
<!-- /wp:group -->
