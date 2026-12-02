shader_type canvas_item;
render_mode unshaded;

uniform vec4 outline_color : source_color = vec4(0.24, 0.51, 0.96, 1.0);
uniform vec4 hit_color : source_color = vec4(1.0, 0.97, 0.85, 1.0);
uniform vec4 frame_uv = vec4(0.0, 0.0, 1.0, 1.0);
uniform float outline_strength : hint_range(0.0, 1.0) = 0.0;
uniform float hit_strength : hint_range(0.0, 1.0) = 0.0;
uniform float dissolve : hint_range(0.0, 1.0) = 0.0;
varying vec4 sprite_tint;

void vertex() {
	sprite_tint = COLOR;
}

float bounded_alpha(sampler2D tex, vec2 uv) {
	vec2 low = step(frame_uv.xy, uv);
	vec2 high = 1.0 - step(frame_uv.zw, uv);
	return texture(tex, uv).a * low.x * low.y * high.x * high.y;
}

void fragment() {
	vec4 base = texture(TEXTURE, UV) * sprite_tint;
	vec2 px = TEXTURE_PIXEL_SIZE;
	float near_alpha = max(
		max(bounded_alpha(TEXTURE, UV + vec2(px.x, 0.0)), bounded_alpha(TEXTURE, UV - vec2(px.x, 0.0))),
		max(bounded_alpha(TEXTURE, UV + vec2(0.0, px.y)), bounded_alpha(TEXTURE, UV - vec2(0.0, px.y)))
	);
	float edge = max(near_alpha - base.a, 0.0) * outline_strength;
	vec2 cell = floor(UV / px);
	float noise = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
	float visible = step(dissolve, noise) * (1.0 - step(1.0, dissolve));
	vec3 lit = mix(base.rgb, hit_color.rgb, hit_strength);
	COLOR = vec4(mix(outline_color.rgb, lit, step(0.01, base.a)),
		max(base.a, edge * outline_color.a * sprite_tint.a) * visible);
}
