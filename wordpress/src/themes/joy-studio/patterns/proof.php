<?php
/**
 * Title: Proof numbers
 * Slug: joy-studio/proof
 * Categories: joy-studio, about
 * Description: Four short facts with a number and a label. Replace with the client's real figures.
 *
 * @package JoyStudio
 */

$joy_studio_facts = array(
	array( '15 min', __( 'average first response on help desk tickets', 'joy-studio' ) ),
	array( '120+', __( 'businesses supported across the region', 'joy-studio' ) ),
	array( '99.9%', __( 'uptime on monitored servers last year', 'joy-studio' ) ),
	array( '20 yrs', __( 'serving local companies', 'joy-studio' ) ),
);
?>
<!-- wp:group {"align":"full","backgroundColor":"contrast","textColor":"base","style":{"spacing":{"padding":{"top":"var:preset|spacing|50","bottom":"var:preset|spacing|50"}},"elements":{"heading":{"color":{"text":"var:preset|color|base"}}}},"layout":{"type":"constrained"}} -->
<div class="wp-block-group alignfull has-base-color has-contrast-background-color has-text-color has-background" style="padding-top:var(--wp--preset--spacing--50);padding-bottom:var(--wp--preset--spacing--50)"><!-- wp:columns {"align":"wide"} -->
<div class="wp-block-columns alignwide">
<?php foreach ( $joy_studio_facts as $joy_studio_fact ) : ?>
<!-- wp:column -->
<div class="wp-block-column"><!-- wp:heading {"level":3,"textColor":"highlight","fontSize":"x-large"} -->
<h3 class="wp-block-heading has-highlight-color has-text-color has-x-large-font-size"><?php echo esc_html( $joy_studio_fact[0] ); ?></h3>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p><?php echo esc_html( $joy_studio_fact[1] ); ?></p>
<!-- /wp:paragraph --></div>
<!-- /wp:column -->
<?php endforeach; ?>
</div>
<!-- /wp:columns --></div>
<!-- /wp:group -->
