shader_type canvas_item;
render_mode unshaded;

uniform float tick_phase = 0.0;
uniform float anchor_uv = 0.81;
uniform float strength : hint_range(0.0, 3.0) = 1.8;
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	float bend = clamp((anchor_uv - UV.y) * 2.0, 0.0, 1.0);
	float offset = round(sin(tick_phase) * bend * strength) * TEXTURE_PIXEL_SIZE.x;
	vec2 sample_uv = UV - vec2(offset, 0.0);
	vec2 bounds = step(vec2(0.0), sample_uv) * (1.0 - step(vec2(1.0), sample_uv));
	COLOR = texture(TEXTURE, sample_uv) * tint * bounds.x * bounds.y;
}
