<?php
/**
 * Joy Studio theme setup.
 *
 * @package JoyStudio
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Theme supports and editor styles.
 */
function joy_studio_setup() {
	add_theme_support( 'wp-block-styles' );
	add_theme_support( 'editor-styles' );
	add_editor_style( 'assets/theme.css' );
	add_theme_support( 'responsive-embeds' );
}
add_action( 'after_setup_theme', 'joy_studio_setup' );

/**
 * Front-end stylesheet for the few rules theme.json cannot express.
 */
function joy_studio_assets() {
	$version = wp_get_theme()->get( 'Version' );
	wp_enqueue_style( 'joy-studio', get_theme_file_uri( 'assets/theme.css' ), array(), $version );
}
add_action( 'wp_enqueue_scripts', 'joy_studio_assets' );

/**
 * Pattern categories so the inserter groups this theme's sections together.
 */
function joy_studio_pattern_categories() {
	register_block_pattern_category( 'joy-studio', array( 'label' => __( 'Joy Studio sections', 'joy-studio' ) ) );
}
add_action( 'init', 'joy_studio_pattern_categories' );

/**
 * Extra block styles editors can pick from the sidebar.
 */
function joy_studio_block_styles() {
	register_block_style(
		'core/group',
		array(
			'name'  => 'card',
			'label' => __( 'Card', 'joy-studio' ),
		)
	);
	register_block_style(
		'core/list',
		array(
			'name'  => 'checks',
			'label' => __( 'Checklist', 'joy-studio' ),
		)
	);
}
add_action( 'init', 'joy_studio_block_styles' );
