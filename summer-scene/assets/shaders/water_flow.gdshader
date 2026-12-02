shader_type canvas_item;
render_mode unshaded;

uniform vec4 foam_color : source_color = vec4(0.48, 0.67, 0.62, 1.0);
uniform float tick_phase = 0.0;
uniform float strength : hint_range(0.0, 1.0) = 0.45;
varying vec4 sprite_tint;

void vertex() {
	sprite_tint = COLOR;
}

void fragment() {
	vec4 base = texture(TEXTURE, UV) * sprite_tint;
	vec2 pixel = floor(UV / TEXTURE_PIXEL_SIZE);
	float streak = mod(pixel.x + floor(tick_phase * 0.5) * 2.0 + floor(pixel.y / 5.0) * 11.0, 32.0);
	float foam = (1.0 - step(5.0, streak)) * (1.0 - step(1.0, mod(pixel.y, 5.0)));
	COLOR = vec4(mix(base.rgb, foam_color.rgb, strength * foam), base.a);
}
