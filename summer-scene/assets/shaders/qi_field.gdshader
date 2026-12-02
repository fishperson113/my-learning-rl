shader_type canvas_item;
render_mode unshaded;

uniform vec4 qi_color : source_color = vec4(0.18, 0.83, 0.75, 1.0);
uniform float tick_phase = 0.0;
uniform float strength : hint_range(0.0, 1.0) = 0.7;
uniform float field_size : hint_range(8.0, 128.0, 1.0) = 32.0;

void fragment() {
	vec2 sample_uv = (floor(UV * field_size) + vec2(0.5)) / field_size;
	float radius = length(sample_uv - vec2(0.5));
	float phase = floor(tick_phase);
	float wave = fract(radius * 3.6 - phase * 0.065);
	float ring = step(0.78, wave) * (1.0 - step(0.42, radius));
	float core = (1.0 - step(0.13, radius)) * 0.33;
	COLOR = vec4(qi_color.rgb, qi_color.a * strength * (0.52 * ring + core));
}
